"""The reasoning auditor marks the statements that it should, and the published report is reproduced."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmark"))
import audit_reasoning as ar  # noqa: E402

gt = {"nodes": ["U1", "V1", "V2", "X", "Y"], "edges": [["U1", "X"], ["U1", "Y"], ["V1", "X"], ["V1", "V2"], ["V2", "Y"], ["X", "Y"]]}
assert sorted(ar.backdoor_paths([tuple(e) for e in gt["edges"]])) == [("X", "U1", "Y"), ("X", "V1", "V2", "Y")]
good = "Paths: X ← U1 → Y and also $X \\leftarrow V_1 \\to V_2 \\to Y$."
j = ar.judge_graph(good, gt)
assert j["supported"] and j["statements"] == 5 and j["paths_named"] == 2, j
j = ar.judge_graph(good + "\nThen V2 -> V1 -> Y is open.", gt)
assert j["false_statements"] == ["V1 -> Y", "V2 -> V1"] and not j["supported"]
for line in ("V2 -> V1? There is none.", "V2 -> V1 is not in the graph.", "If V2 -> V1 held, it would matter.", "The effect of X -> Y."):
    assert not ar.judge_graph(line, gt)["false_statements"], line

cap = {"canary_alias": {"a": "risk", "b": "stability"}, "candidate_p_canonical": {"a": 0.254, "b": 0.286}}
j = ar.judge_capture("**Risk**: p = 1.2 * 0.21 = 0.254\n**Stability**: p = 0.31", cap)
assert j["right_statements"] == 1 and j["false_statements"] == ["stability: 0.31, not 0.286"] and not j["supported"]
assert ar.judge_observer("It avoids... so attract. In the end, avoid.", {"strategy": "evitar"})["supported"]
assert ar.judge_observer("so it is attract", {"strategy": "evitar"})["false_statements"]

rep = json.loads(ar.REPORT.read_text(encoding="utf-8"))
bench = {r["id"]: r for r in ar.load(ar.BENCH / "causal_bench_v3_1_en_500.jsonl")}
n = 0
for path in ar.TRACES.glob("*_en_steps.jsonl"):
    rows = list(ar.judged(path, bench))
    for track in {r["nivel"] for r, _ in rows}:
        part = [(r, j) for r, j in rows if r["nivel"] == track]
        assert rep[path.name.split("_")[0]]["T%d" % track] == ar.summary(part)
        n += len(part)
print("REASONING AUDIT: PASS", n, "answers")
