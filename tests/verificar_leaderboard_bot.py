"""Verify the leaderboard verification bot, trace SHA-256 audit and canary curve."""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
sys.path.insert(0, str(ROOT / "scripts"))
import run_evals  # noqa: E402
spec = importlib.util.spec_from_file_location("canary_curve", str(B / "canary_curve.py"))
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

BENCH = B / "causal_bench_v2_500.jsonl"
LB = B / "leaderboard.json"
assert (ROOT / "leaderboard" / "README.md").exists()
assert (ROOT / "leaderboard" / "template" / "submission.json").exists()
for wf in ("ci.yml", "leaderboard-verify.yml", "release-packages.yml"):
    assert (ROOT / ".github" / "workflows" / wf).exists(), wf

rows = run_evals.load_jsonl(BENCH)
lb_real = json.loads(LB.read_text(encoding="utf-8"))
bench_sha = lb_real["v2"]["bench_sha256"]
by_prompt = {r["prompt"]: r for r in rows}

# Deterministic synthetic model: correct on ~64% of items, always returns boxed letters.
def mock_model(prompt):
    r = by_prompt.get(prompt)
    if r is None:
        # interactive item prompt may have extra tool text (none for boxed-only mock)
        r = next((x for x in rows if x["prompt"] in prompt), None)
    if r is None:
        return "\\boxed{A}"
    h = int(hashlib.sha256(("mocksubmit|" + r["id"]).encode()).hexdigest(), 16) % 100
    if h < 64:
        ans = r["answer"]
    else:
        ans = next(c for c in r["choices"] if c != r["answer"])
    letter = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[r["choices"].index(ans)]
    return "\\boxed{%s}" % letter

traces = run_evals.evaluate_v2(rows, mock_model, provider="mock-provider", model="mock-submit-64", workers=2)
summary = run_evals.summarize(traces)
assert summary["total"]["n"] == 500
assert 0.55 < summary["score_bruto"] < 0.75, summary["score_bruto"]

tmp = Path(tempfile.mkdtemp(prefix="nexus_lb_test_"))
sub = tmp / "submissions" / "mock-submit-64"
sub.mkdir(parents=True)
(sub / "traces.jsonl").write_text("".join(run_evals.canon(t) + "\n" for t in traces), encoding="utf-8")
submission = {
    "schema_version": 1, "model": "mock-submit-64", "provider": "mock-provider",
    "benchmark": BENCH.name, "bench_sha256": bench_sha, "traces_file": "traces.jsonl",
    "submitted_by": "test", "claimed": {"raw_score": summary["score_bruto"],
                                         "canary_accuracy": summary["canary_accuracy"]},
}
(sub / "submission.json").write_text(json.dumps(submission, indent=2), encoding="utf-8")
lb = tmp / "leaderboard.json"
md = tmp / "LEADERBOARD_V2.md"
shutil.copyfile(LB, lb)
shutil.copyfile(B / "LEADERBOARD_V2.md", md)
env = dict(os.environ, PYTHONIOENCODING="utf-8")

def run_verify(extra):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_leaderboard_submission.py"),
                           "--bench", str(BENCH), "--leaderboard", str(lb), "--md", str(md),
                           "--curve-json", str(tmp / "curve.json"), "--curve-md", str(tmp / "CURVE.md"),
                           "--curve-svg", str(tmp / "curve.svg")] + extra,
                          cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")

r = run_verify(["--submission-dir", str(sub), "--apply", "--update-curve"])
assert r.returncode == 0 and "LEADERBOARD VERIFY: PASS" in r.stdout, (r.returncode, r.stdout[-600:], r.stderr[-600:])
lb2 = json.loads(lb.read_text(encoding="utf-8"))
assert lb2["total_preguntas"] == 311 and lb2["v2"]["bench_sha256"] == bench_sha
entry = [m for m in lb2["v2"]["modelos"] if m["model"] == "mock-submit-64"][0]
assert abs(entry["raw_score"] - summary["score_bruto"]) < 1e-9
assert abs(entry["score_bruto"] - summary["score_bruto"]) < 1e-9  # deprecated alias
assert abs(entry["canary_accuracy"] - summary["canary_accuracy"]) < 1e-9
assert abs(entry["score_ajustado_canaries"] - summary["canary_accuracy"]) < 1e-9  # deprecated alias
assert entry["ambiguous_responses"] == 0 and entry["ambiguous_rate"] == 0.0
assert entry["n_trazas"] == 500 and len(entry["traces_sha256_root"]) == 64
assert "mock-submit-64" in md.read_text(encoding="utf-8")
# Canary curve derived from the applied entry (real leaderboard file untouched).
curve = json.loads((tmp / "curve.json").read_text(encoding="utf-8"))
assert curve["status"] == "ok" and curve["n_models"] == len(lb_real["v2"]["modelos"]) + 1
m = next(x for x in curve["models"] if x["model"] == "mock-submit-64")
assert abs(m["canary_accuracy"] - summary["canary_accuracy"]) < 1e-3
assert abs(m["canary_drop"] - (m["canary_accuracy"] - m["non_canary_accuracy"])) < 0.002
assert m["non_canary_n"] == 425 and m["canary_n"] == 75
ET.parse(str(tmp / "curve.svg"))
# Original leaderboard file was not modified by the test.
assert json.loads(LB.read_text(encoding="utf-8"))["v2"]["modelos"] == lb_real["v2"]["modelos"]

# Tampering: changing an answer without fixing trace_sha256 must fail.
tr = list(traces)
bad = dict(tr[0]); bad["got"] = bad["answer"] if bad.get("got") != bad["answer"] else "___"
tr[0] = bad
(sub / "traces.jsonl").write_text("".join(run_evals.canon(t) + "\n" for t in tr), encoding="utf-8")
r = run_verify(["--submission-dir", str(sub)])
assert r.returncode != 0 and "trace_sha256 mismatch" in r.stdout, r.stdout[-400:]
# Restore, then tamper a recomputed score claim.
(sub / "traces.jsonl").write_text("".join(run_evals.canon(t) + "\n" for t in traces), encoding="utf-8")
submission["claimed"]["raw_score"] = round(summary["score_bruto"] + 0.2, 4)
(sub / "submission.json").write_text(json.dumps(submission, indent=2), encoding="utf-8")
r = run_verify(["--submission-dir", str(sub)])
assert r.returncode != 0 and "claimed raw_score" in r.stdout, r.stdout[-400:]
# Wrong benchmark hash / blind submission must be rejected.
submission["claimed"]["raw_score"] = summary["score_bruto"]
submission["bench_sha256"] = "0" * 64
(sub / "submission.json").write_text(json.dumps(submission, indent=2), encoding="utf-8")
r = run_verify(["--submission-dir", str(sub)])
assert r.returncode != 0 and "bench_sha256" in r.stdout, r.stdout[-400:]
# Missing trace id must fail coverage.
submission["bench_sha256"] = bench_sha
(sub / "submission.json").write_text(json.dumps(submission, indent=2), encoding="utf-8")
(sub / "traces.jsonl").write_text("".join(run_evals.canon(t) + "\n" for t in traces[:-1]), encoding="utf-8")
r = run_verify(["--submission-dir", str(sub)])
assert r.returncode != 0 and ("expected exactly 500" in r.stdout or "cover all 500" in r.stdout), r.stdout[-400:]

# Canary curve on an empty leaderboard is explicitly pending (no fabricated model).
empty_lb = tmp / "empty_leaderboard.json"
empty_lb.write_text(json.dumps({"v2": {"modelos": []}}), encoding="utf-8")
empty_curve = cc.compute_curve(empty_lb)
assert empty_curve["status"] == "pending_api_keys" and empty_curve["n_models"] == 0
ET.fromstring(cc.render_svg(empty_curve))
# The real, committed leaderboard now has real model results (at least four models).
real_curve = cc.compute_curve(LB)
assert real_curve["status"] == "ok" and real_curve["n_models"] >= 4
ET.fromstring(cc.render_svg(real_curve))
mock_curve = next(x for x in cc.compute_curve(lb)["models"] if x["model"] == "mock-submit-64")
print("LEADERBOARD BOT + CANARY CURVE: PASS", {"mock_raw": summary["score_bruto"],
                                               "mock_canary": summary["canary_accuracy"],
                                               "real_models": real_curve["n_models"],
                                               "mock_drop": round(summary["canary_accuracy"] - mock_curve["non_canary_accuracy"], 4)})
