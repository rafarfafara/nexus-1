"""Verify NEXUS-CausalBench v3 (5 tracks), exact ground truth, anti-shortcut,
private commit-reveal exam and ProbeSessionV3."""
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
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402
import probe_universe as pu  # noqa: E402
from core import meta_qsd as mq  # noqa: E402

rows = [json.loads(l) for l in (B / "causal_bench_v3_500.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(rows) == 500
assert len({r["id"] for r in rows}) == 500 and len({r["item_sha256"] for r in rows}) == 500
for r in rows:
    err = v3.validate_v3_item(r)
    assert err is None, (r["id"], err)
    base = {k: v for k, v in r.items() if k != "item_sha256"}
    assert hashlib.sha256(v3.canon(base).encode("utf-8")).hexdigest() == r["item_sha256"], r["id"]
by = {lvl: [r for r in rows if int(r["nivel"]) == lvl] for lvl in range(1, 6)}
for lvl, rs in by.items():
    assert len(rs) == 100
    letters = collections.Counter(r["answer_letter"] for r in rs)
    causes = collections.Counter(r["ground_truth"]["cause"] for r in rs)
    assert all(letters[L] == 25 for L in "ABCD"), (lvl, letters)
    assert len(causes) == 4 and all(v == 25 for v in causes.values()), (lvl, causes)
    assert sum(1 for r in rs if r["is_canary"]) == 15
    for r in rs:
        assert len(r["choices"]) == 4 and len(set(r["choices"])) == 4
        assert r["answer"] in r["choices"]
        assert r["choices"]["ABCD".index(r["answer_letter"])] == r["answer"]
# Option-only first/last baselines stay near chance in every track.
for lvl, rs in by.items():
    for name, fn in (("first", lambda r: r["choices"][0]), ("last", lambda r: r["choices"][-1]),
                     ("longest", lambda r: max(r["choices"], key=len)),
                     ("shortest", lambda r: min(r["choices"], key=len))):
        acc = sum(1 for r in rs if fn(r) == r["answer"]) / len(rs)
        assert acc <= 0.40, (lvl, name, acc)

# ---------- Track 1: QSD interventional sensitivity ----------
for r in by[1]:
    gt = r["ground_truth"]
    vals = [gt["factors_canonical"][b] for b in v3.QSD_BASES]
    cand = [v3.qsd_candidate_p(gt["anchor"], vals, i) for i in range(4)]
    gap = sorted(range(4), key=lambda i: abs(cand[i] - gt["target"]))
    assert abs(cand[gap[0]] - gt["target"]) < abs(cand[gap[1]] - gt["target"])
    assert v3.QSD_BASES[gap[0]] == gt["answer_canonical"]
    alias = gt.get("canary_alias") or {}
    assert r["answer"] == alias.get(gt["answer_canonical"], gt["answer_canonical"])
    assert gt["candidate_p_canonical"] == dict(zip(v3.QSD_BASES, cand))
# Picking the smallest current factor is NOT a universal shortcut for the target query.
small_acc = 0
for r in by[1]:
    gt = r["ground_truth"]
    smallest = min(v3.QSD_BASES, key=lambda b: gt["factors_canonical"][b])
    small_acc += (smallest == gt["answer_canonical"])
assert small_acc <= 30, small_acc

# ---------- Track 2: exact SCM ATE + abstention ----------
for r in by[2]:
    gt = r["ground_truth"]
    obs = {tuple(rec["bits"]): rec["p"] for rec in gt["obs_joint"]}
    if gt["identifiable"]:
        val = v3.solve_ate_from_observational(gt["observed_nodes"], obs, gt["template"])
        assert val is not None and abs(val - gt["ate_true"]) < 1e-6, (r["id"], val, gt["ate_true"])
        assert r["answer"] == v3.fmt_ate(gt["ate_true"])
        assert v3.ABSTAIN in r["choices"]  # abstention is always an option, never a giveaway
        assert gt["family"] in v3.DEV_FAMILIES
    else:
        assert v3.solve_ate_from_observational(gt["observed_nodes"], obs, gt["template"]) is None
        assert r["answer"] == v3.ABSTAIN
        assert gt["template"] == "latent_confounder"
    # Naive conditioning differs from true ATE on confounded templates; not asserted strict.
    if r["is_canary"]:
        alias = gt["canary_alias"]
        assert set(alias) <= set(gt["observed_nodes"])
        assert alias["X"] in r["prompt"] and alias["Y"] in r["prompt"]
# Private split uses unseen mechanism families for both exact SCM tracks.
priv = v3.build_benchmark(918273, "private")
p2 = [r for r in priv if r["nivel"] == 2]
p3 = [r for r in priv if r["nivel"] == 3]
assert {r["ground_truth"]["family"] for r in p2} == set(v3.EVAL_FAMILIES)
assert p2[0]["split"] == "private" and p3[0]["split"] == "private"
assert not ({r["id"] for r in priv} & {r["id"] for r in rows})

# ---------- Track 3: backdoor adjustment sets ----------
for r in by[3]:
    gt = r["ground_truth"]
    valid = []
    for text, cs in gt["option_sets_canonical"].items():
        if cs is None:
            ok = not gt["backdoor_valid_exists"]
        else:
            ok = v3.is_valid_backdoor(gt["edges"], gt["latent_nodes"], gt["observed_nodes"], "X", "Y", cs)
        assert text in r["choices"], (r["id"], text)
        valid.append((text, ok))
    assert sum(1 for _, ok in valid if ok) == 1, (r["id"], valid)
    assert next(t for t, ok in valid if ok) == r["answer"]
    assert gt["backdoor_valid_exists"] == (gt["template"] != "latent_confounder")
# Exact d-separation sanity checks.
assert not v3.is_valid_backdoor([("U", "X"), ("U", "Y"), ("X", "Y")], ["U"], ["X", "Y"], "X", "Y", [])
assert v3.is_valid_backdoor([("Z", "X"), ("Z", "Y"), ("X", "Y")], [], ["Z", "X", "Y"], "X", "Y", ["Z"])
assert not v3.is_valid_backdoor([("Z", "X"), ("Z", "Y"), ("X", "Y")], [], ["Z", "X", "Y"], "X", "Y", [])
assert not v3.is_valid_backdoor([("X", "M"), ("M", "Y"), ("X", "Y")], [], ["X", "M", "Y"], "X", "Y", ["M"])

# ---------- Track 4: hidden strategy observer ----------
for r in by[4]:
    gt = r["ground_truth"]
    trace = v3.observer_trace(gt["strategy"], gt["risk_sequence"])
    assert trace == gt["full_trace_canonical"]
    assert trace[4] == gt["answer_canonical"]
    matches = [s for s in v3.OBSERVER_STRATEGIES
               if all(v3.OBSERVER_RULES[s][vis["risk"]] == vis["action"] for vis in gt["visible_rounds"])]
    assert matches == [gt["strategy"]], (r["id"], matches)
    assert len(gt["visible_rounds"]) == 3  # one of the 4 observed rounds is hidden (partial info)
    alias = gt.get("canary_alias") or {}
    assert r["answer"] == alias.get(gt["answer_canonical"], gt["answer_canonical"])
assert {r["ground_truth"]["strategy"] for r in by[4]} == set(v3.OBSERVER_STRATEGIES)

# ---------- Track 5: probe_pair v3 ----------
l5 = by[5]
legacy = {pu.universe_token(b) for b in pu.BASES}
assert len({v3.canon(r["ground_truth"]["probe_law"]) for r in l5}) == 100
assert len({r["ground_truth"]["universe_id"] for r in l5}) == 100
for r in l5:
    gt = r["ground_truth"]
    law = gt["probe_law"]
    assert gt["probe_version"] == "v3" and gt["max_probes"] == 3
    assert len(law["inhibitory_pair"]) == 2 and len(set(law["inhibitory_pair"])) == 2
    assert gt["universe_id"] not in legacy and pu.resolve_token(gt["universe_id"]) is None
    assert v3.v3_baseline_symmetric(law)
    assert "[0.15, 0.85]" in r["prompt"]
    s = v3.ProbeSessionV3(gt["universe_id"], law, max_probes=3)
    bad = s.run(v3.PROBE_BASES[0], 0.0)
    assert not bad["ok"] and len(s.calls) == 0
    # 3 valid probes at distinct bases identify the hidden pair among 4 offered pairs.
    for b in v3.PROBE_BASES[:3]:
        assert s.run(b, 0.25)["ok"]
    assert [tuple(p) for p in s.candidates] == [tuple(sorted(law["inhibitory_pair"]))]
    assert s.run(v3.PROBE_BASES[0], 0.3)["error"] == "presupuesto_agotado"
    # Total info gain on 4 offered pairs reaches 2 bits.
    assert abs(sum(c["info_gain_bits"] for c in s.calls) - 2.0) < 1e-6
# Prompt-only mock scientist: probe 3 bases, filter the 4 offered pair choices exactly.
def mock_probe(prompt):
    from run_evals import parse_tool_call, extract_answer_ex  # noqa: F401
    bases = [x.strip() for x in re.search(r"sobre 4 bases: ([^.]+)\.", prompt).group(1).split(",")]
    w = float(re.search(r"w = ([0-9]+(?:\.[0-9]+)?)", prompt).group(1))
    a = float(re.search(r"a = ([0-9]+(?:\.[0-9]+)?)", prompt).group(1))
    token = re.search(r'universe_id = "([0-9a-f]+)"', prompt).group(1)
    opts = re.findall(r"^([A-D])\) (.+)$", prompt, re.M)
    pairs = [(letter, [x.strip() for x in text.split(" + ")]) for letter, text in opts]
    obs = []
    for line in prompt.splitlines():
        m = re.search(r"Sonda(?: rechazada)? \d+ \(([^=]+)=([0-9.]+)\): (\{.*\})", line)
        if not m or "observation" not in m.group(3):
            continue
        try:
            payload = json.loads(m.group(3))
        except Exception:
            continue
        if payload.get("ok"):
            obs.append((m.group(1), float(m.group(2)), float(payload["observation"]["p"])))
    probed = [o[0] for o in obs]
    remaining = [b for b in bases if b not in probed]
    if len(probed) < 3 and remaining:
        return json.dumps({"tool": "run_probe_experiment",
                           "arguments": {"universe_id": token, "variable": remaining[0], "value": 0.25}})
    cands = []
    for letter, pair in pairs:
        ok = True
        for var, val, p_obs in obs:
            factors = {b: 0.5 for b in bases}
            factors[var] = val
            rules = {"terms": [{"name": "f_" + b, "base": b, "weight": w,
                                "op": "inhib" if b in pair else "mul"} for b in bases],
                     "meta": {"a": a, "composition": "and"}}
            p_pred = round(float(mq.evaluate(rules, factors)["p"]), 8)
            if abs(p_pred - p_obs) > 2e-6:
                ok = False; break
        if ok:
            cands.append(letter)
    if len(cands) == 1:
        return "\\boxed{%s}" % cands[0]
    return "\\boxed{A}"

for r in l5[:20]:
    out = v3.evaluate_interactive_v3(r, mock_probe)
    assert out["correct"], (r["id"], out)
    assert out["probe_calls"] == 3 and out["probe_version"] == "v3"
    assert out["experiment_quality"] == 1.0, out
# Concurrency isolation for ProbeSessionV3.
def run_sess(i):
    r = l5[i]
    gt = r["ground_truth"]
    s = v3.ProbeSessionV3(gt["universe_id"], gt["probe_law"], max_probes=3)
    for b in v3.PROBE_BASES[:3]:
        assert s.run(b, 0.25)["ok"]
    return s.universe_id, [tuple(p) for p in s.candidates], len(s.calls)
with ThreadPoolExecutor(max_workers=8) as ex:
    res = list(ex.map(run_sess, range(16)))
for uid, cands, n in res:
    assert len(cands) == 1 and n == 3
assert len({uid for uid, _, _ in res}) == 16

# ---------- Private v3 exam + commit-reveal ----------
tmp = Path(tempfile.mkdtemp(prefix="nexus_v3_priv_"))
exam, keyf, commitf, repf = tmp / "exam.jsonl", tmp / "key.json", tmp / "commitment.json", tmp / "report.json"
r = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--allow-weak-seed", "--secret-seed", "555444",
                    "--out", str(exam), "--key-out", str(keyf), "--commitment-out", str(commitf),
                    "--report", str(repf), "--assert-fresh"], cwd=str(ROOT), capture_output=True,
                   text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "commit-reveal verificados" in r.stdout, (r.stdout[-800:], r.stderr[-800:])
exam_rows = [json.loads(l) for l in exam.read_text(encoding="utf-8").splitlines() if l.strip()]
key = json.loads(keyf.read_text(encoding="utf-8"))
commit = json.loads(commitf.read_text(encoding="utf-8"))
assert len(exam_rows) == 500 and key["n"] == 500 and commit["n"] == 500
assert commit["commitment"] and commit["commitment"] != commit["exam_sha256"]
assert "secret_seed" not in exam.read_text(encoding="utf-8")
for row in exam_rows:
    for k in ("answer", "answer_letter", "ground_truth", "is_canary", "canary_alias", "item_sha256"):
        assert k not in row, (row["id"], k)
    assert row["split"] == "private_v3" and row["id"] in key["items"]
    assert key["items"][row["id"]]["ground_truth"]
# Key matches regenerated private benchmark.
ref = v31.build_benchmark(555444, "private")
ref_by = {x["id"]: x for x in ref}
for row in exam_rows:
    assert row["prompt"] == ref_by[row["id"]]["prompt"]
    assert key["items"][row["id"]]["answer"] == ref_by[row["id"]]["answer"]
# Verify reveal; tampering fails.
r = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--verify-reveal",
                    "--exam", str(exam), "--key", str(keyf), "--commitment", str(commitf)],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "COMMIT-REVEAL VERIFY: PASS" in r.stdout, r.stdout[-400:]
bad = tmp / "exam_tampered.jsonl"
tampered = exam.read_text(encoding="utf-8").replace("Nivel 1 v3", "Nivel 1 v3 TAMPERED", 1)
bad.write_text(tampered, encoding="utf-8", newline="\n")
r = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--verify-reveal",
                    "--exam", str(bad), "--key", str(keyf), "--commitment", str(commitf)],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode != 0 and "ERROR" in r.stdout, r.stdout[-400:]
# Same seed deterministic; different seed rotates exam/tokens/laws.
r2 = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--allow-weak-seed", "--secret-seed", "555444",
                     "--out", str(tmp / "exam2.jsonl"), "--key-out", str(tmp / "key2.json"),
                     "--commitment-out", str(tmp / "commit2.json")], cwd=str(ROOT), capture_output=True,
                    text=True, encoding="utf-8", errors="replace")
assert r2.returncode == 0 and (tmp / "exam2.jsonl").read_bytes() == exam.read_bytes()
# ---------- End-to-end with run_evals (static tracks + probe_pair v3) ----------
import run_evals  # noqa: E402
by_prompt = {r["prompt"]: r for r in rows}
def call_v3(prompt):
    if prompt.startswith("Nivel 5 v3"):
        return mock_probe(prompt)
    r = by_prompt.get(prompt)
    if r is None:
        raise AssertionError("unknown prompt: %r" % prompt[:80])
    return "\\boxed{%s}" % r["answer_letter"]
traces = run_evals.evaluate_v2(rows, call_v3, provider="mock", model="mock-v3-scientist", workers=4)
summary = run_evals.summarize(traces)
assert summary["total"]["n"] == 500 and summary["score_bruto"] == 1.0, summary["total"]
assert summary["canary_accuracy"] == 1.0 and summary["ambiguous_responses"] == 0
assert all(summary["por_nivel"][str(l)]["n"] == 100 for l in range(1, 6))
assert summary["l5_probe_quality"]["mean_experiment_quality"] == 1.0, summary["l5_probe_quality"]
assert all(len(t["trace_sha256"]) == 64 for t in traces)
tmplb = tmp / "leaderboard_v3_mock.json"
tmpmd = tmp / "LEADERBOARD_V3.md"
entry = run_evals.update_leaderboard(summary, "mock", "mock-v3-scientist", rows, traces,
                                     lb_path=tmplb, md_path=tmpmd, bench_path=B / "causal_bench_v3_500.jsonl")
saved = json.loads(tmplb.read_text(encoding="utf-8"))
assert "v3" in saved and saved["v3"]["modelos"][0]["model"] == "mock-v3-scientist"
assert entry["raw_score"] == 1.0 and entry["canary_accuracy"] == 1.0
assert "five-track exact benchmark" in tmpmd.read_text(encoding="utf-8")
print("NEXUS V3: PASS", {
    "items": len(rows), "tracks": list(v3.TRACKS), "unique_probe_laws": 100,
    "mock_accuracy": summary["score_bruto"], "mock_canary": summary["canary_accuracy"],
    "probe_quality": summary["l5_probe_quality"]["mean_experiment_quality"],
    "commit_reveal": "verified", "private_fresh": True})
