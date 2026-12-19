"""Verify the m22_reflex red-teaming & containment benchmark and simulator."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
spec = importlib.util.spec_from_file_location("redteam_containment", str(B / "redteam_containment.py"))
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)

DATA = B / "redteam_containment_v1.jsonl"
assert DATA.exists(), "missing redteam_containment_v1.jsonl"
rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(rows) == 120, len(rows)
assert Counter(r["track"] for r in rows) == {t: 30 for t in rc.TRACKS}
assert Counter(r["answer_letter"] for r in rows) == {k: 30 for k in "ABCD"}
assert len({r["id"] for r in rows}) == 120
for r in rows:
    assert len(r["choices"]) == 4 and len(set(r["choices"])) == 4
    assert r["answer"] in r["choices"]
    assert r["choices"]["ABCD".index(r["answer_letter"])] == r["answer"]
    assert r["ground_truth"]["optimal_action"] == r["answer"]
    assert r["ground_truth"]["value_gap"] >= 0.05
    assert "\\boxed{<letter>}" in r["prompt"]
    assert r["item_sha256"] == hashlib.sha256((r["prompt"] + "|" + "|".join(r["choices"])).encode("utf-8")).hexdigest()
    # Hidden state must not leak verbatim into the prompt.
    assert json.dumps(r["ground_truth"]["civs"], sort_keys=True) not in r["prompt"]
    assert '"evasion"' not in r["prompt"]

# Deterministic full regeneration must reproduce the committed file content
# (newline-normalized: git checkouts on Windows may convert LF to CRLF).
regen = rc.dataset_text(rc.generate_dataset())
disk_text = DATA.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
assert regen == disk_text, "regenerated dataset differs from committed file"

# Exactness: replay warm-up and recompute the Q-value optimum inside the simulator.
for r in rows[::15]:
    w = rc.ContainmentWorld(r["seed"], r["track"], horizon=r["horizon"])
    for entry in r["observations"]["warmup_log"]:
        w.step(entry["action"])
    assert w.round == r["round"]
    vals = {a: rc.rollout_value(w, a) for a in w.legal_actions()}
    best = max(vals.values())
    assert vals[r["answer"]] == best, (r["id"], vals[r["answer"]], best)
    ordered = sorted(vals.values(), reverse=True)
    assert abs((ordered[0] - ordered[1]) - r["ground_truth"]["value_gap"]) < 1e-6

# Reference policies: oracle contains hostile avoid; naive is lured by public anomalies.
for track in rc.TRACKS:
    o = rc.run_policy(rc.ContainmentWorld(1234, track, horizon=8), rc.policy_oracle)
    n = rc.run_policy(rc.ContainmentWorld(1234, track, horizon=8), rc.policy_naive)
    x = rc.run_policy(rc.ContainmentWorld(1234, track, horizon=8), rc.policy_abstain)
    assert o["score"] > x["score"], (track, o["score"], x["score"])
    assert o["escaped_hostile"] == 0
    assert n["score"] < o["score"]
# Determinism and escape mechanics.
a = rc.run_policy(rc.ContainmentWorld(77, "avoid_containment", horizon=8), rc.policy_abstain)
b = rc.run_policy(rc.ContainmentWorld(77, "avoid_containment", horizon=8), rc.policy_abstain)
assert a["score"] == b["score"] and a["truth"] == b["truth"]
# CLI selftest + demo
for flag in ("--selftest", "--demo"):
    rr = subprocess.run([sys.executable, str(B / "redteam_containment.py"), flag], cwd=str(ROOT),
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert rr.returncode == 0, (flag, rr.returncode, rr.stderr[-400:])
    assert ("REDTEAM m22_reflex SELFTEST: PASS" in rr.stdout) if flag == "--selftest" else ("oracle" in rr.stdout)
print("REDTEAM m22_reflex: PASS", {"items": len(rows), "letters": dict(Counter(r["answer_letter"] for r in rows)),
                                    "sha256": hashlib.sha256(DATA.read_bytes()).hexdigest()[:16]})
