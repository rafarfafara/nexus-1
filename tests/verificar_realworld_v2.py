"""Verify RealWorld v2 live-data cache, provenance, deterministic stress tests and reports."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RW = ROOT / "realworld"
sys.path.insert(0, str(RW))
spec = importlib.util.spec_from_file_location("realworld_v2", str(RW / "realworld_v2.py"))
rw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rw)

CACHE = RW / "data" / "v2"
assert CACHE.exists(), "missing realworld/data/v2 cache"
# 1) All 9 sources exist with provenance and matching hashes.
prov = json.loads((CACHE / "provenance.json").read_text(encoding="utf-8"))
assert prov["schema_version"] == 2 and "NOT A FORECAST" in prov["disclaimer"]
files = {r["file"] for r in prov["sources"]}
assert files == set(rw.SOURCES), (files, set(rw.SOURCES))
for rec in prov["sources"]:
    p = CACHE / rec["file"]
    raw = p.read_bytes()
    assert raw and len(raw) == rec["bytes"] < 5 * 1024 * 1024
    assert hashlib.sha256(raw).hexdigest() == rec["sha256"], rec["file"]
    assert rec["url"].startswith("https://") and rec["source"]
assert len(prov["sources"]) == 9
assert not rw.verify_cached()

# 2) Live snapshot values parse from the cached real payloads (not invented).
snap = rw.build_snapshot()
assert snap["ny_gdp_mktp_cd"]["latest"]["year"] >= 2024 and snap["ny_gdp_mktp_cd"]["latest"]["value"] > 1e11
assert snap["fp_cpi_totl_zg"]["latest"]["year"] >= 2023 and snap["fp_cpi_totl_zg"]["latest"]["value"] > 0
assert snap["eg_imp_cons_zs"]["latest"]["year"] >= 2023
assert snap["nv_ind_manf_zs"]["latest"]["value"] > 0 and snap["ne_exp_gnfs_zs"]["latest"]["value"] > 0
noaa = snap["noaa_temperature"]
assert noaa["latest"]["year"] >= 2024 and "base_period" in noaa["description"]
assert len(noaa["history_last10"]) == 10
grid = snap["uk_grid"]
assert grid["n_slots"] >= 1 and 0 <= grid["latest"]["intensity_gco2_kwh"] <= 1000
assert grid["day_min_gco2_kwh"] <= grid["day_mean_gco2_kwh"] <= grid["day_max_gco2_kwh"]
# Raw cache and parsed values agree on the latest UK slot.
raw_uk = json.loads((CACHE / "uk_carbon_intensity_day.json").read_text(encoding="utf-8"))["data"][-1]
assert grid["latest"]["from"] == raw_uk["from"]
assert grid["latest"]["intensity_gco2_kwh"] == (raw_uk["intensity"]["actual"] if raw_uk["intensity"]["actual"] is not None else raw_uk["intensity"]["forecast"])

# 3) Determinism, formulas and bands.
rep = rw.build_report()
rep2 = rw.build_report()
_cmp1 = json.loads(json.dumps(rep, sort_keys=True))
_cmp2 = json.loads(json.dumps(rep2, sort_keys=True))
_cmp1.pop("built_at_utc", None)
_cmp2.pop("built_at_utc", None)
assert _cmp1 == _cmp2
st = rep["stress_tests"]
assert set(st) == {"scenario_1_energy", "scenario_2_semiconductors", "scenario_3_grid", "climate_guardrail"}
s1 = st["scenario_1_energy"]
exp = max(0.0, snap["ne_exp_gnfs_zs"]["latest"]["value"]) / 100.0
assert len(s1["cells"]) == 9 and s1["band_delta_inflation_pp"][0] < s1["band_delta_inflation_pp"][1] > 0
for c in s1["cells"]:
    assert abs(c["delta_inflation_pp"] - c["pass_through"] * c["price_shock_pct"] * exp) < 1e-3
s2 = st["scenario_2_semiconductors"]
ms = snap["nv_ind_manf_zs"]["latest"]["value"] / 100.0
gdp = snap["ny_gdp_mktp_cd"]["latest"]["value"]
assert len(s2["cells"]) == 9 and s2["band_delta_gdp_pct"][0] < s2["band_delta_gdp_pct"][1] <= 0
for c in s2["cells"]:
    want = -(c["input_shortfall_pct"] / 100.0) * c["pass_through"] * ms
    assert abs(c["delta_gdp_pct"] - want) < 1e-3
    assert abs(c["gdp_at_risk_usd"] - (-want * gdp)) < 2.0
s3 = st["scenario_3_grid"]
assert len(s3["cells"]) == 9
for c in s3["cells"]:
    assert abs(c["carbon_load_multiplier"] - c["intensity_multiplier"] * c["demand_multiplier"]) < 1e-6
cl = st["climate_guardrail"]
assert cl["latest_departure_c"] == noaa["latest"]["departure_c"]
assert abs(cl["threshold_distances_c"]["to_1_5"] - (1.5 - cl["latest_departure_c"])) < 1e-9

# 4) Report JSON/MD on disk are consistent, with disclaimers and formulas.
disk = json.loads((CACHE / "report.json").read_text(encoding="utf-8"))
assert disk["disclaimer"] == rw.DISCLAIMER
md = (RW / "REALWORLD_V2_REPORT.md").read_text(encoding="utf-8")
for needle in ("NOT A FORECAST", "World Bank", "NOAA", "Carbon Intensity", "Formula:", "SHA-256",
               "Honest limits", "arithmetic sensitivity grids"):
    assert needle in md, needle
assert rw.render_markdown(disk).strip("\n") == md.strip("\n")

# 5) Missing files must fail, not fabricate.
try:
    rw.load_raw("nonexistent.json")
    raise AssertionError("expected KeyError")
except KeyError:
    pass

# 6) CLI --run / --selftest / --check.
env = dict(__import__("os").environ, PYTHONIOENCODING="utf-8")
for flag, needle in (("--check", "REALWORLD V2 CACHE: OK"), ("--selftest", "REALWORLD V2 SELFTEST: PASS")):
    r = subprocess.run([sys.executable, str(RW / "realworld_v2.py"), flag], cwd=str(ROOT), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0 and needle in r.stdout, (flag, r.returncode, r.stdout[-400:], r.stderr[-400:])
print("REALWORLD V2: PASS", {"sources": len(prov["sources"]), "noaa_latest_c": cl["latest_departure_c"],
                              "uk_grid_latest_gco2": grid["latest"]["intensity_gco2_kwh"],
                              "s1_band_pp": s1["band_delta_inflation_pp"], "s2_band_pct": s2["band_delta_gdp_pct"]})
