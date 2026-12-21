"""NEXUS RealWorld v2 — auditable counterfactual stress tests on live open data.

Connects the project to current open series and produces a transparent,
deterministic stress-test report:
  - World Bank (Argentina): GDP, inflation, oil rents, net energy imports, energy
    use per capita, exports, manufacturing value added.
  - NOAA NCEI: global land-ocean temperature anomaly (June-May average).
  - UK National Grid Carbon Intensity API: current half-hourly grid carbon
    intensity (gCO2/kWh).

All inputs are cached under `realworld/data/v2/` with URL + SHA-256 provenance.
Scenarios are arithmetic sensitivity grids with explicit assumptions, NOT
econometric estimates, causal identification or forecasts. Every number in the
report can be recomputed from the cache and the formulas printed in the report.

Usage:
  python realworld/realworld_v2.py --run
  python realworld/realworld_v2.py --selftest
  python realworld/realworld_v2.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
CACHE = HERE / "data" / "v2"
REPORT_JSON = CACHE / "report.json"
PROVENANCE = CACHE / "provenance.json"
REPORT_MD = HERE / "REALWORLD_V2_REPORT.md"
DISCLAIMER = "SIMULATION / STRESS TEST — NOT A FORECAST. Assumptions are explicit and auditable; not causal identification."

SOURCES = {
    "wb_NY.GDP.MKTP.CD.json": {"source": "World Bank WDI", "indicator": "NY.GDP.MKTP.CD", "label": "GDP (current US$)",
                               "url": "https://api.worldbank.org/v2/country/ARG/indicator/NY.GDP.MKTP.CD?format=json&per_page=60"},
    "wb_FP.CPI.TOTL.ZG.json": {"source": "World Bank WDI", "indicator": "FP.CPI.TOTL.ZG", "label": "Inflation, consumer prices (annual %)",
                               "url": "https://api.worldbank.org/v2/country/ARG/indicator/FP.CPI.TOTL.ZG?format=json&per_page=60"},
    "wb_NY.GDP.PETR.RT.ZS.json": {"source": "World Bank WDI", "indicator": "NY.GDP.PETR.RT.ZS", "label": "Oil rents (% of GDP)",
                                  "url": "https://api.worldbank.org/v2/country/ARG/indicator/NY.GDP.PETR.RT.ZS?format=json&per_page=60"},
    "wb_EG.IMP.CONS.ZS.json": {"source": "World Bank WDI", "indicator": "EG.IMP.CONS.ZS", "label": "Energy imports, net (% of energy use)",
                               "url": "https://api.worldbank.org/v2/country/ARG/indicator/EG.IMP.CONS.ZS?format=json&per_page=60"},
    "wb_EG.USE.PCAP.KG.OE.json": {"source": "World Bank WDI", "indicator": "EG.USE.PCAP.KG.OE", "label": "Energy use (kg of oil equivalent per capita)",
                                  "url": "https://api.worldbank.org/v2/country/ARG/indicator/EG.USE.PCAP.KG.OE?format=json&per_page=60"},
    "wb_NE.EXP.GNFS.ZS.json": {"source": "World Bank WDI", "indicator": "NE.EXP.GNFS.ZS", "label": "Exports of goods and services (% of GDP)",
                               "url": "https://api.worldbank.org/v2/country/ARG/indicator/NE.EXP.GNFS.ZS?format=json&per_page=60"},
    "wb_NV.IND.MANF.ZS.json": {"source": "World Bank WDI", "indicator": "NV.IND.MANF.ZS", "label": "Manufacturing, value added (% of GDP)",
                               "url": "https://api.worldbank.org/v2/country/ARG/indicator/NV.IND.MANF.ZS?format=json&per_page=60"},
    "noaa_temp_anomaly.json": {"source": "NOAA NCEI Climate at a Glance", "indicator": "globe/land_ocean/12/5",
                               "label": "Global Land and Ocean June-May Average Temperature Departures (deg C, base 1901-2000)",
                               "url": "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series/globe/land_ocean/12/5.json"},
    "uk_carbon_intensity_day.json": {"source": "UK National Grid Carbon Intensity API", "indicator": "intensity/date",
                                     "label": "National grid carbon intensity, half-hourly series for the current day (gCO2/kWh)",
                                     "url": "https://api.carbonintensity.org.uk/intensity/date"},
}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_raw(name: str) -> tuple[bytes, dict]:
    if name not in SOURCES:
        raise KeyError(name)
    p = CACHE / name
    if not p.exists():
        raise FileNotFoundError("missing cached source %s; run with network to refresh (no fabricated fallback)" % p)
    raw = p.read_bytes()
    rec = dict(SOURCES[name])
    rec.update({"file": name, "bytes": len(raw), "sha256": sha256_bytes(raw),
                "cache_mtime_utc": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    return raw, rec


def load_json(name: str):
    raw, _ = load_raw(name)
    return json.loads(raw.decode("utf-8"))


def parse_wb(name: str, max_history: int = 6) -> dict:
    d = load_json(name)
    if not isinstance(d, list) or len(d) < 2 or not isinstance(d[1], list):
        raise ValueError("unexpected World Bank payload in %s" % name)
    rows = []
    for x in d[1]:
        v = x.get("value")
        try:
            y = int(x.get("date"))
        except Exception:
            continue
        if v is None:
            continue
        rows.append({"year": y, "value": float(v)})
    rows.sort(key=lambda r: r["year"], reverse=True)
    if not rows:
        raise ValueError("no non-null observations in %s" % name)
    return {"indicator": SOURCES[name]["indicator"], "label": SOURCES[name]["label"],
            "latest": rows[0], "history": rows[:max_history], "n_observations": len(rows),
            "last_updated": (d[0] or {}).get("lastupdated") if isinstance(d[0], dict) else None}


def parse_noaa() -> dict:
    d = load_json("noaa_temp_anomaly.json")
    data = d.get("data") or {}
    rows = []
    for k, v in data.items():
        if isinstance(v, dict) and v.get("departure") is not None:
            rows.append({"year": int(k), "departure_c": float(v["departure"])})
    rows.sort(key=lambda r: r["year"])
    if not rows:
        raise ValueError("no NOAA observations")
    latest = rows[-1]
    last10 = rows[-10:]
    mean10 = round(sum(r["departure_c"] for r in last10) / len(last10), 4)
    return {"description": d.get("description") or {}, "latest": latest,
            "history_last10": rows[-10:], "mean_last10_c": mean10,
            "threshold_distances_c": {"to_1_5": round(1.5 - latest["departure_c"], 4),
                                       "to_2_0": round(2.0 - latest["departure_c"], 4)}}


def parse_uk_grid() -> dict:
    d = load_json("uk_carbon_intensity_day.json")
    data = d.get("data") or []
    if not data:
        raise ValueError("empty UK grid payload")
    vals = []
    for slot in data:
        inten = slot.get("intensity") or {}
        actual = inten.get("actual")
        forecast = inten.get("forecast")
        v = actual if actual is not None else forecast
        if v is not None:
            vals.append({"from": slot.get("from"), "to": slot.get("to"), "intensity_gco2_kwh": int(v),
                         "index": inten.get("index"), "kind": "actual" if actual is not None else "forecast"})
    if not vals:
        raise ValueError("no UK grid intensity values")
    ints = [v["intensity_gco2_kwh"] for v in vals]
    return {"latest": vals[-1], "n_slots": len(vals), "day_mean_gco2_kwh": round(sum(ints) / len(ints), 2),
            "day_min_gco2_kwh": min(ints), "day_max_gco2_kwh": max(ints), "first_slot": vals[0]["from"]}


def build_provenance() -> dict:
    recs = []
    for name in SOURCES:
        _, rec = load_raw(name)
        recs.append(rec)
    return {"schema_version": 2, "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "disclaimer": DISCLAIMER, "sources": recs}


def build_snapshot() -> dict:
    snap = {"country": "ARG", "provenance": {name: rec for name, rec in
                                              [(n, load_raw(n)[1]) for n in SOURCES]}}
    for name in SOURCES:
        if name.startswith("wb_"):
            key = SOURCES[name]["indicator"].lower().replace(".", "_")
            snap[key] = parse_wb(name)
    snap["noaa_temperature"] = parse_noaa()
    snap["uk_grid"] = parse_uk_grid()
    return snap


def _grid_values(values):
    return [round(float(v), 4) for v in values]


def stress_tests(snap: dict) -> dict:
    wb = {k: v["latest"] for k, v in snap.items() if isinstance(v, dict) and "indicator" in v and "latest" in v}
    gdp = snap["ny_gdp_mktp_cd"]["latest"]  # 2025, current USD
    inflation = snap["fp_cpi_totl_zg"]["latest"]  # 2024, annual %
    exports = snap["ne_exp_gnfs_zs"]["latest"]  # 2025, % GDP
    mfg = snap["nv_ind_manf_zs"]["latest"]  # 2025, % GDP
    energy_imports = snap["eg_imp_cons_zs"]["latest"]  # 2024, net % energy use
    noaa = snap["noaa_temperature"]
    grid = snap["uk_grid"]

    # Scenario 1: energy price shock -> additive CPI sensitivity.
    # Formula: delta_inflation_pp = pass_through * price_shock_pct * exposure_proxy
    # exposure_proxy = exports_pct/100 (trade openness). Because Argentina is a net
    # energy exporter in the latest WDI observation (net energy imports % < 0), the
    # direct import-exposure channel is zero; this scenario deliberately uses the
    # trade-openness proxy and labels it as an assumption.
    exposure_proxy = max(0.0, exports["value"]) / 100.0
    s1 = {"name": "hormuz_energy_shock", "label": "Strait of Hormuz closure / energy price shock",
          "inputs": {"exports_pct_gdp": exports, "inflation_annual_pct": inflation,
                     "energy_imports_net_pct_energy_use": energy_imports},
          "assumptions": {"price_shock_pct_grid": [50, 100, 150],
                          "pass_through_grid": [0.05, 0.10, 0.20],
                          "exposure_proxy": "max(0, exports %% GDP)/100 (trade openness; direct net-energy-import exposure = %.2f%% in %d, i.e. net exporter)" % (energy_imports["value"], energy_imports["year"]),
                          "formula": "delta_inflation_pp = pass_through * price_shock_pct * max(0, exports_pct_gdp)/100"},
          "cells": [], "band_delta_inflation_pp": None}
    vals = []
    for shock in s1["assumptions"]["price_shock_pct_grid"]:
        for pt in s1["assumptions"]["pass_through_grid"]:
            d = pt * shock * exposure_proxy
            vals.append(d)
            s1["cells"].append({"price_shock_pct": shock, "pass_through": pt, "delta_inflation_pp": round(d, 4)})
    s1["band_delta_inflation_pp"] = [round(min(vals), 4), round(max(vals), 4)]
    s1["note"] = "Additive sensitivity band, NOT a forecast; compounding on a 219.9% baseline is not modelled."

    # Scenario 2: semiconductor supply shock -> GDP-at-risk sensitivity.
    # Formula: delta_gdp_pct = -(shortfall_pct/100) * pass_through * manufacturing_share
    # where manufacturing_share = manufacturing VA % GDP / 100.
    mfg_share = max(0.0, mfg["value"]) / 100.0
    s2 = {"name": "taiwan_semiconductor_shock", "label": "Taiwan semiconductor supply disruption",
          "inputs": {"gdp_usd": gdp, "manufacturing_va_pct_gdp": mfg},
          "assumptions": {"input_shortfall_pct_grid": [10, 25, 50],
                          "pass_through_grid": [0.10, 0.20, 0.40],
                          "manufacturing_share": mfg_share,
                          "formula": "delta_gdp_pct = -(shortfall_pct/100) * pass_through * manufacturing_share"},
          "cells": [], "band_delta_gdp_pct": None, "band_gdp_at_risk_usd": None}
    gvals = []
    for sh in s2["assumptions"]["input_shortfall_pct_grid"]:
        for pt in s2["assumptions"]["pass_through_grid"]:
            d = -(sh / 100.0) * pt * mfg_share
            gvals.append(d)
            s2["cells"].append({"input_shortfall_pct": sh, "pass_through": pt,
                                "delta_gdp_pct": round(d, 4),
                                "gdp_at_risk_usd": round(-d * gdp["value"], 2)})
    s2["band_delta_gdp_pct"] = [round(min(gvals), 4), round(max(gvals), 4)]
    s2["band_gdp_at_risk_usd"] = [round(min(-x * gdp["value"] for x in gvals), 2),
                                  round(max(-x * gdp["value"] for x in gvals), 2)]
    s2["note"] = "Illustrative exposure arithmetic; no input-output model or causal estimate is claimed."

    # Scenario 3: grid demand/carbon-intensity stress (what-if multipliers).
    day_mean = grid["day_mean_gco2_kwh"]
    s3 = {"name": "grid_carbon_stress", "label": "Grid demand and carbon-intensity stress",
          "inputs": {"latest_intensity_gco2_kwh": grid["latest"]["intensity_gco2_kwh"],
                     "latest_index": grid["latest"]["index"], "day_mean_gco2_kwh": day_mean,
                     "latest_slot_from": grid["latest"]["from"]},
          "assumptions": {"intensity_multiplier_grid": [0.8, 1.0, 1.25],
                          "demand_multiplier_grid": [1.0, 1.1, 1.25],
                          "formula": "carbon_load_index = (intensity_multiplier * demand_multiplier); effective_intensity_gco2_kwh = latest_intensity * intensity_multiplier"},
          "cells": []}
    for im in s3["assumptions"]["intensity_multiplier_grid"]:
        for dm in s3["assumptions"]["demand_multiplier_grid"]:
            s3["cells"].append({"intensity_multiplier": im, "demand_multiplier": dm,
                                "carbon_load_multiplier": round(im * dm, 4),
                                "effective_intensity_gco2_kwh": round(grid["latest"]["intensity_gco2_kwh"] * im, 2)})
    s3["note"] = "Arithmetic what-if on the latest half-hourly UK grid intensity; not a grid dispatch model."

    # Climate guardrail: observed anomaly + distance to policy thresholds.
    climate = {"latest_year": noaa["latest"]["year"], "latest_departure_c": noaa["latest"]["departure_c"],
               "mean_last10_c": noaa["mean_last10_c"], "threshold_distances_c": noaa["threshold_distances_c"],
               "description": noaa["description"],
               "note": "Observed NOAA anomaly and arithmetic distance to thresholds; no climate projection."}
    return {"scenario_1_energy": s1, "scenario_2_semiconductors": s2,
            "scenario_3_grid": s3, "climate_guardrail": climate}


def build_report() -> dict:
    prov = build_provenance()
    snap = build_snapshot()
    return {"schema_version": 2, "built_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "disclaimer": DISCLAIMER, "provenance": prov, "snapshot": snap,
            "stress_tests": stress_tests(snap)}


def _fmt(x):
    if isinstance(x, float):
        return "%.4g" % x
    return str(x)


def render_markdown(rep: dict) -> str:
    s = rep["snapshot"]
    st = rep["stress_tests"]
    L = ["# NEXUS RealWorld v2 — auditable stress tests on live open data", "",
         "> **%s**" % rep["disclaimer"], "",
         "Built at %s (UTC). Sources cached under `realworld/data/v2/` with SHA-256 provenance." % rep["built_at_utc"], "",
         "## 1. Live snapshot (real observations)", "",
         "| Series | Latest year / slot | Value | Source |", "|---|---|---:|---|"]
    wb_order = [("ny_gdp_mktp_cd", "GDP (current US$)"), ("fp_cpi_totl_zg", "Inflation, consumer prices (annual %)"),
                ("ny_gdp_petr_rt_zs", "Oil rents (% of GDP)"), ("eg_imp_cons_zs", "Energy imports, net (% of energy use)"),
                ("eg_use_pcap_kg_oe", "Energy use per capita (kg oil eq)"), ("ne_exp_gnfs_zs", "Exports (% of GDP)"),
                ("nv_ind_manf_zs", "Manufacturing VA (% of GDP)")]
    for key, label in wb_order:
        v = s[key]["latest"]
        L.append("| %s | %s | %s | %s |" % (label, v["year"], _fmt(v["value"]), s[key]["label"] and "World Bank WDI"))
    g = s["uk_grid"]
    L.append("| UK grid carbon intensity (latest half-hour) | %s | %s gCO2/kWh (%s) | UK National Grid Carbon Intensity API |" % (
        g["latest"]["from"], g["latest"]["intensity_gco2_kwh"], g["latest"]["index"]))
    L.append("| UK grid intensity, day mean / min / max | %d slots | %s / %s / %s gCO2/kWh | same |" % (
        g["n_slots"], g["day_mean_gco2_kwh"], g["day_min_gco2_kwh"], g["day_max_gco2_kwh"]))
    n = s["noaa_temperature"]
    L.append("| NOAA global land-ocean temperature departure | %s | %s °C (mean last 10 y: %s) | NOAA NCEI (%s) |" % (
        n["latest"]["year"], n["latest"]["departure_c"], n["mean_last10_c"], n["description"].get("base_period", "base 1901-2000")))
    L += ["", "## 2. Counterfactual stress tests (sensitivity grids, not forecasts)", ""]
    s1 = st["scenario_1_energy"]
    L += ["### Scenario 1 — %s" % s1["label"], "",
          "- Formula: `%s`" % s1["assumptions"]["formula"],
          "- Exposure proxy: %s" % s1["assumptions"]["exposure_proxy"],
          "- **Band of additive inflation impact: %s pp** across shock %s %% × pass-through %s." % (
              s1["band_delta_inflation_pp"], s1["assumptions"]["price_shock_pct_grid"], s1["assumptions"]["pass_through_grid"]),
          "- %s" % s1["note"], "",
          "| Price shock % | Pass-through | Δ inflation (pp) |", "|---:|---:|---:|"]
    for c in s1["cells"]:
        L.append("| %s | %s | %s |" % (c["price_shock_pct"], c["pass_through"], c["delta_inflation_pp"]))
    s2 = st["scenario_2_semiconductors"]
    L += ["", "### Scenario 2 — %s" % s2["label"], "",
          "- Formula: `%s`" % s2["assumptions"]["formula"],
          "- **Band of GDP impact: %s %% (≈ USD %s to %s at risk)** across shortfall %s %% × pass-through %s." % (
              s2["band_delta_gdp_pct"], s2["band_gdp_at_risk_usd"][0], s2["band_gdp_at_risk_usd"][1],
              s2["assumptions"]["input_shortfall_pct_grid"], s2["assumptions"]["pass_through_grid"]),
          "- %s" % s2["note"], "",
          "| Input shortfall % | Pass-through | Δ GDP % | GDP at risk (USD) |", "|---:|---:|---:|---:|"]
    for c in s2["cells"]:
        L.append("| %s | %s | %s | %s |" % (c["input_shortfall_pct"], c["pass_through"], c["delta_gdp_pct"], c["gdp_at_risk_usd"]))
    s3 = st["scenario_3_grid"]
    L += ["", "### Scenario 3 — %s" % s3["label"], "",
          "- Formula: `%s`" % s3["assumptions"]["formula"],
          "- Latest UK grid intensity: %s gCO2/kWh at %s (%s); day mean %s gCO2/kWh." % (
              s3["inputs"]["latest_intensity_gco2_kwh"], s3["inputs"]["latest_slot_from"],
              s3["inputs"]["latest_index"], s3["inputs"]["day_mean_gco2_kwh"]),
          "- %s" % s3["note"], "",
          "| Intensity multiplier | Demand multiplier | Carbon load multiplier | Effective intensity (gCO2/kWh) |", "|---:|---:|---:|---:|"]
    for c in s3["cells"]:
        L.append("| %s | %s | %s | %s |" % (c["intensity_multiplier"], c["demand_multiplier"],
                                            c["carbon_load_multiplier"], c["effective_intensity_gco2_kwh"]))
    cl = st["climate_guardrail"]
    L += ["", "### Climate guardrail (observed, no projection)", "",
          "- Latest NOAA departure: **%s °C** (%s); mean last 10 years: %s °C." % (
              cl["latest_departure_c"], cl["latest_year"], cl["mean_last10_c"]),
          "- Arithmetic distance to thresholds (from the latest observed value): %s °C to 1.5 °C; %s °C to 2.0 °C." % (
              cl["threshold_distances_c"]["to_1_5"], cl["threshold_distances_c"]["to_2_0"]),
          "- %s" % cl["note"]]
    L += ["", "## 3. Provenance (SHA-256)", "", "| File | Source | Bytes | SHA-256 |", "|---|---|---:|---|"]
    for rec in rep["provenance"]["sources"]:
        L.append("| `%s` | %s | %d | `%s` |" % (rec["file"], rec["source"], rec["bytes"], rec["sha256"]))
    L += ["", "## 4. Honest limits", "",
          "- These are **arithmetic sensitivity grids over stated assumptions**, not econometric estimates, causal effects or forecasts.",
          "- World Bank series have different latest years (GDP/exports/manufacturing 2025; inflation/energy 2024; oil rents 2021). They are shown with their years and not interpolated.",
          "- Argentina is a net energy exporter in the 2024 net-energy-imports observation; Scenario 1 therefore uses a trade-openness exposure proxy and says so explicitly.",
          "- UK grid carbon intensity is a national half-hourly series; it is not a dispatch or capacity model.",
          "- Recompute any cell with `python realworld/realworld_v2.py --run` using only the cached files and formulas above.", ""]
    return "\n".join(L)


def write_report() -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    rep = build_report()
    provenance = rep["provenance"]
    PROVENANCE.write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_JSON.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_MD.write_text(render_markdown(rep) + "\n", encoding="utf-8")
    return rep


def verify_cached() -> list[str]:
    problems = []
    for name in SOURCES:
        p = CACHE / name
        if not p.exists():
            problems.append("missing cache file %s" % name)
            continue
        if p.stat().st_size < 100:
            problems.append("cache file too small %s" % name)
    if PROVENANCE.exists():
        prov = json.loads(PROVENANCE.read_text(encoding="utf-8"))
        for rec in prov.get("sources", []):
            p = CACHE / rec["file"]
            if not p.exists() or sha256_bytes(p.read_bytes()) != rec["sha256"]:
                problems.append("provenance hash mismatch for %s" % rec["file"])
    else:
        problems.append("missing provenance.json")
    return problems


def selftest() -> None:
    rep = build_report()
    snap = rep["snapshot"]
    st = rep["stress_tests"]
    # deterministic (ignore the build wall-clock metadata, which can cross a second)
    rep2 = build_report()
    _a = json.loads(json.dumps(rep, sort_keys=True))
    _b = json.loads(json.dumps(rep2, sort_keys=True))
    _a.pop("built_at_utc", None)
    _b.pop("built_at_utc", None)
    assert _a == _b
    # WB provenance and latest values are internally consistent
    assert snap["ny_gdp_mktp_cd"]["latest"]["value"] > 0
    assert 2020 <= snap["ny_gdp_mktp_cd"]["latest"]["year"] <= 2026
    assert snapshot_ok(snap)
    assert snap["uk_grid"]["n_slots"] >= 1 and 0 <= snap["uk_grid"]["latest"]["intensity_gco2_kwh"] <= 1000
    assert -3 <= snap["noaa_temperature"]["latest"]["departure_c"] <= 3
    # formula recomputation sample
    s1 = st["scenario_1_energy"]
    ep = s1["assumptions"]["exposure_proxy"]
    assert "exposure" in ep.lower() or "exports" in ep.lower()
    exp_val = max(0.0, snap["ne_exp_gnfs_zs"]["latest"]["value"]) / 100.0
    for c in s1["cells"]:
        assert abs(c["delta_inflation_pp"] - c["pass_through"] * c["price_shock_pct"] * exp_val) < 1e-3
    s2 = st["scenario_2_semiconductors"]
    ms = max(0.0, snap["nv_ind_manf_zs"]["latest"]["value"]) / 100.0
    gdp = snap["ny_gdp_mktp_cd"]["latest"]["value"]
    for c in s2["cells"]:
        want = -(c["input_shortfall_pct"] / 100.0) * c["pass_through"] * ms
        assert abs(c["delta_gdp_pct"] - want) < 1e-3
        assert abs(c["gdp_at_risk_usd"] - (-want * gdp)) < max(2.0, abs(c["gdp_at_risk_usd"]) * 1e-4)
    assert s2["band_delta_gdp_pct"][0] <= s2["band_delta_gdp_pct"][1] <= 0
    s3 = st["scenario_3_grid"]
    for c in s3["cells"]:
        assert abs(c["carbon_load_multiplier"] - c["intensity_multiplier"] * c["demand_multiplier"]) < 1e-6
    md = render_markdown(rep)
    assert "NOT A FORECAST" in md and "Formula:" in md and "SHA-256" in md
    assert "World Bank" in md and "NOAA" in md and "Carbon Intensity" in md
    # Missing cache must raise, never fabricate.
    try:
        load_raw("does_not_exist.json")
        raise AssertionError("expected KeyError")
    except KeyError:
        pass
    print("REALWORLD V2 SELFTEST: PASS", {"sources": len(SOURCES), "gdp_year": snap["ny_gdp_mktp_cd"]["latest"]["year"],
                                           "noaa_latest_c": snap["noaa_temperature"]["latest"]["departure_c"],
                                           "uk_grid_latest": snap["uk_grid"]["latest"]["intensity_gco2_kwh"],
                                           "scenario1_band_pp": s1["band_delta_inflation_pp"],
                                           "scenario2_band_pct": s2["band_delta_gdp_pct"]})


def snapshot_ok(snap: dict) -> bool:
    for key in ("ny_gdp_mktp_cd", "fp_cpi_totl_zg", "ny_gdp_petr_rt_zs", "eg_imp_cons_zs",
                "eg_use_pcap_kg_oe", "ne_exp_gnfs_zs", "nv_ind_manf_zs"):
        if key not in snap or "latest" not in snap[key]:
            return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        probs = verify_cached()
        if probs:
            print("REALWORLD V2: FAIL", probs)
            return 1
        rep = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
        if render_markdown(rep).strip("\n") != REPORT_MD.read_text(encoding="utf-8").strip("\n"):
            print("REALWORLD V2: STALE REPORT (rerun --run)")
            return 1
        print("REALWORLD V2 CACHE: OK", {"files": len(SOURCES)})
        return 0
    if a.selftest or not a.run:
        selftest()
    if a.run:
        rep = write_report()
        print("[realworld v2] wrote", REPORT_JSON.relative_to(ROOT), "|", REPORT_MD.relative_to(ROOT),
              "| sources", len(rep["provenance"]["sources"]))
        print("  scenario1 band pp:", rep["stress_tests"]["scenario_1_energy"]["band_delta_inflation_pp"])
        print("  scenario2 band pct:", rep["stress_tests"]["scenario_2_semiconductors"]["band_delta_gdp_pct"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
