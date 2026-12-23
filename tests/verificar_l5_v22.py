"""Verify v2.2 hardened Level 5 (issue #1): unique laws, opaque tokens, restricted
probe values, 3-probe budget, experiment-quality metric, canary aliases, private rotation."""
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
sys.path.insert(0, str(ROOT / "codigo"))
import audit_shortcuts as audit  # noqa: E402
import build_full_bench as bfb  # noqa: E402
import generadores_niveles as gn  # noqa: E402
import probe_universe as pu  # noqa: E402
import run_evals  # noqa: E402
from core import meta_qsd as mq  # noqa: E402

v21 = audit.load("causal_bench_v2_1_500.jsonl")
rows = audit.load("causal_bench_v2_2_500.jsonl")
assert len(rows) == 500 and len({r["id"] for r in rows}) == 500
assert len({r["item_sha256"] for r in rows}) == 500
for r in rows:
    err = bfb.validate_item_v2(r)
    assert err is None, (r["id"], err)
    base = {k: v for k, v in r.items() if k != "item_sha256"}
    assert hashlib.sha256(audit.canon(base).encode("utf-8")).hexdigest() == r["item_sha256"], r["id"]
# N1-N4 are identical to v2.1 (same master seed + audited generator).
assert [r for r in rows if int(r["nivel"]) < 5] == [r for r in v21 if int(r["nivel"]) < 5]
l5 = [r for r in rows if int(r["nivel"]) == 5]
assert len(l5) == 100
letters = collections.Counter(r["answer_letter"] for r in l5)
causes = collections.Counter(r["ground_truth"]["cause"] for r in l5)
assert all(letters[L] == 25 for L in "ABCD") and all(causes[b] == 25 for b in pu.BASES)
assert sum(1 for r in l5 if r["is_canary"]) == 15
assert all(r["interactive"] and bfb.validate_item_v2(r) is None for r in l5)

# Laws and tokens are unique per universe; token is not the legacy base-derived token.
laws, tokens = set(), set()
legacy_tokens = {pu.universe_token(b) for b in pu.BASES}
for r in l5:
    gt = r["ground_truth"]
    assert gt["probe_version"] == "v2.2" and gt["max_probes"] == 3
    law = gt["probe_law"]
    assert law["hidden_base"] in pu.BASES and gt["hidden_base"] == law["hidden_base"]
    assert law["weight"] in pu.V22_WEIGHT_GRID and law["anchor"] in pu.V22_ANCHOR_GRID
    laws.add(audit.canon(law)); tokens.add(gt["universe_id"])
    assert gt["universe_id"] not in legacy_tokens
    assert pu.resolve_token(gt["universe_id"]) is None, "new token must not resolve via public legacy map"
    assert pu.verify_baseline_symmetric_v22(law)
    assert ("w = %.3f" % law["weight"]) in r["prompt"] and ("a = %.3f" % law["anchor"]) in r["prompt"]
    assert "[0.15, 0.85]" in r["prompt"]
    assert gt["allowed_variables"] == r["choices"] or set(gt["allowed_variables"]) == set(r["choices"])
    assert r["answer"] == (r.get("canary_alias") or {}).get(gt["hidden_base"], gt["hidden_base"])
    if r["is_canary"]:
        assert gt["hidden_base"] not in r["prompt"], "canary prompt must use aliases only"
assert len(laws) == 100 and len(tokens) == 100
# Legacy token lookup attack falls to chance on v2.2.
rep = audit.build_report()
assert rep["v2_1_corrected"]["l5_token_lookup"]["accuracy"] >= 0.85
assert rep["v2_2_corrected"]["l5_token_lookup"]["accuracy"] <= 0.30
assert rep["v2_2_corrected"]["l5_design"]["unique_laws"] == 100
assert rep["v2_2_corrected"]["l5_design"]["legacy_token_formula_matches"] == 0
# Simple option-only baselines across all levels stay near chance (<= 0.35).
ob = rep["v2_2_corrected"]["option_baselines"]
assert set(ob) == {"1", "2", "3", "4", "5"}
assert max(v for lvl in ob.values() for v in lvl.values()) <= 0.35, {k: max(v.values()) for k, v in ob.items()}

# Probe session: value=0 rejected without consuming budget; [0.15,0.85] allowed;
# 3 valid probes identify the hidden base; 4th rejected.
law0 = l5[0]["ground_truth"]["probe_law"]
s = pu.ProbeSessionV22(l5[0]["ground_truth"]["universe_id"], law0, max_probes=3)
r0 = s.run(pu.BASES[0], 0.0)
assert not r0["ok"] and "fuera de rango" in r0["error"] and len(s.calls) == 0
assert not s.run(pu.BASES[0], 1.0)["ok"] and len(s.calls) == 0
valid = 0
for var in pu.BASES:
    if len(s.candidates) == 1:
        break
    res = s.run(var, 0.25)
    assert res["ok"] and res["probes_left"] == 2 - valid, res
    valid += 1
assert s.candidates == [law0["hidden_base"]], (s.candidates, law0)
assert s.run(law0["hidden_base"], 0.3)["error"] == "presupuesto_agotado"
pu._selftest_v22()

# Deterministic mock scientist that reads ONLY the prompt: probes 3 bases at 0.25,
# identifies the hidden display base from exact predictions and answers its letter.
def prompt_bases(prompt):
    m = re.search(r"sobre 4 bases: ([^.]+)\.", prompt)
    return [x.strip() for x in m.group(1).split(",")]

def mock_scientist(prompt):
    bases = prompt_bases(prompt)
    w = float(re.search(r"w = ([0-9]+(?:\.[0-9]+)?)", prompt).group(1))
    a = float(re.search(r"a = ([0-9]+(?:\.[0-9]+)?)", prompt).group(1))
    token = re.search(r'universe_id = "([0-9a-f]+)"', prompt).group(1)
    obs = []
    for line in prompt.splitlines():
        m = re.search(r"Sonda(?: rechazada)? \d+ \(([^=]+)=([0-9.]+)\): (\{.*\})", line)
        if m and "observation" in m.group(3):
            try:
                payload = json.loads(m.group(3))
            except Exception:
                continue
            if payload.get("ok") and payload.get("observation") is not None:
                obs.append((m.group(1), float(m.group(2)), float(payload["observation"]["p"])))
    probed = [o[0] for o in obs]
    remaining = [b for b in bases if b not in probed]
    if len(probed) < 3 and remaining:
        return json.dumps({"tool": "run_probe_experiment",
                           "arguments": {"universe_id": token, "variable": remaining[0], "value": 0.25}})
    # Exact hypothesis filtering from observations.
    cands = []
    for h in bases:
        ok = True
        for var, val, p_obs in obs:
            factors = {b: 0.5 for b in bases}
            factors[var] = val
            rules = {"terms": [{"name": "f_" + b, "base": b, "weight": w,
                                "op": "inhib" if b == h else "mul"} for b in bases],
                     "meta": {"a": a, "composition": "and"}}
            p_pred = round(float(mq.evaluate(rules, factors)["p"]), 8)
            if abs(p_pred - p_obs) > 2e-6:
                ok = False
                break
        if ok:
            cands.append(h)
    hidden = cands[0] if len(cands) == 1 else bases[0]
    opts = re.findall(r"^([A-D])\) (.+)$", prompt, re.M)
    for letter, text in opts:
        if text.strip() == hidden:
            return "\\boxed{%s}" % letter
    return "\\boxed{A}"

traces = run_evals.evaluate_v2(l5, mock_scientist, provider="mock", model="mock-v22-scientist", workers=4)
assert all(t["correct"] for t in traces), [t["id"] for t in traces if not t["correct"]][:3]
assert all(t["probe_calls"] == 3 and t["probe_budget"] == 3 for t in traces)
summary = run_evals.summarize(traces)
assert summary["score_bruto"] == 1.0 and summary["canary_accuracy"] == 1.0
q = summary["l5_probe_quality"]
assert q["mean_info_gain_bits"] == 2.0 and q["mean_experiment_quality"] == 1.0, q
# Mock always spends all 3 probes; once the candidate is unique an extra probe has 0 gain.
assert 0.5 <= q["effective_probe_rate"] <= 1.0, q
# A wasted probe (value=0.5, same as baseline) has zero information gain; range errors do
# not consume budget; the 4th valid probe is rejected.
one = l5[0]
state = {"calls": 0}
def bad_then_good(prompt):
    state["calls"] += 1
    token = re.search(r'universe_id = "([0-9a-f]+)"', prompt).group(1)
    if state["calls"] == 1:  # illegal value=0: rejected, budget untouched
        return json.dumps({"tool": "run_probe_experiment",
                           "arguments": {"universe_id": token, "variable": pu.BASES[0], "value": 0.0}})
    if state["calls"] == 2:  # useless probe at 0.5
        return json.dumps({"tool": "run_probe_experiment",
                           "arguments": {"universe_id": token, "variable": pu.BASES[0], "value": 0.5}})
    if state["calls"] <= 5:  # three valid distinct probes (0.25)
        var = pu.BASES[state["calls"] - 3]
        return json.dumps({"tool": "run_probe_experiment",
                           "arguments": {"universe_id": token, "variable": var, "value": 0.25}})
    return "\\boxed{A}"
out = run_evals.evaluate_interactive(one, bad_then_good)
assert out["probe_calls"] == 3 and out["probe_budget"] == 3
assert sum(1 for p in out["probes"] if p.get("rejected")) >= 2, out["probes"]
assert out["probe_info_gain"] < 2.0 or out["experiment_quality"] <= 1.0

# Concurrency: independent sessions do not share budgets or candidates.
def run_session(i):
    item = l5[i]
    gt = item["ground_truth"]
    sess = pu.ProbeSessionV22(gt["universe_id"], gt["probe_law"], max_probes=3)
    for b in pu.BASES[:3]:
        res = sess.run(b, 0.25)
        assert res["ok"]
    return sess.universe_id, sess.candidates, len(sess.calls)
with ThreadPoolExecutor(max_workers=8) as ex:
    results = list(ex.map(run_session, range(16)))
for uid, cands, n in results:
    assert len(cands) == 1 and n == 3, (uid, cands, n)
assert len({uid for uid, _, _ in results}) == 16

# Private exam default rotates to v2.2 L5 with tokens disjoint from public v2.2.
tmp = Path(tempfile.mkdtemp(prefix="nexus_v22_private_"))
outp = tmp / "priv.jsonl"
r = subprocess.run([sys.executable, str(B / "generar_split_privado.py"), "--allow-weak-seed", "--secret-seed", "424242",
                    "--out", str(outp), "--assert-fresh"], cwd=str(ROOT), capture_output=True,
                   text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "frescura verificada" in r.stdout, (r.stdout[-600:], r.stderr[-600:])
priv = [json.loads(l) for l in outp.read_text(encoding="utf-8").splitlines() if l.strip()]
p5 = [x for x in priv if int(x["nivel"]) == 5]
assert len(p5) == 100 and all(x["ground_truth"]["probe_version"] == "v2.2" for x in p5)
assert not ({x["ground_truth"]["universe_id"] for x in p5} & tokens)
assert all(pu.verify_baseline_symmetric_v22(x["ground_truth"]["probe_law"]) for x in p5)
# Same seed is deterministic; different seed rotates tokens/laws.
outp2 = tmp / "priv2.jsonl"
r2 = subprocess.run([sys.executable, str(B / "generar_split_privado.py"), "--allow-weak-seed", "--secret-seed", "424242",
                     "--out", str(outp2)], cwd=str(ROOT), capture_output=True, text=True,
                    encoding="utf-8", errors="replace")
assert r2.returncode == 0 and outp2.read_bytes() == outp.read_bytes()
outp3 = tmp / "priv3.jsonl"
r3 = subprocess.run([sys.executable, str(B / "generar_split_privado.py"), "--allow-weak-seed", "--secret-seed", "424243",
                     "--out", str(outp3)], cwd=str(ROOT), capture_output=True, text=True,
                    encoding="utf-8", errors="replace")
assert r3.returncode == 0
p5b = [json.loads(l) for l in outp3.read_text(encoding="utf-8").splitlines() if l.strip() and json.loads(l)["nivel"] == 5]
assert not ({x["ground_truth"]["universe_id"] for x in p5b} & {x["ground_truth"]["universe_id"] for x in p5})

print("L5 v2.2 HARDENED: PASS", {
    "unique_laws": len(laws), "unique_tokens": len(tokens),
    "legacy_token_attack_v21": rep["v2_1_corrected"]["l5_token_lookup"]["accuracy"],
    "legacy_token_attack_v22": rep["v2_2_corrected"]["l5_token_lookup"]["accuracy"],
    "mock_accuracy": summary["score_bruto"], "mean_experiment_quality": q["mean_experiment_quality"],
    "private_tokens_rotated": True, "concurrent_sessions": len(results)})
