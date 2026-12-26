"""The attack by small networks: the views show what they say, the network finds the flaw of v3, and v3.1 respects its bounds."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import neural_attack as na  # noqa: E402

near, whole = na.graph_view(True), na.graph_view(False)
exams = {v: [na.exam((v, (11 << 200) + s)) for s in range(7)] for v in ("v3", "v3.1")}
for version, track in (("v3", 3), ("v3.1", 3), ("v3.1", 2)):
    items = [it for it in exams[version][0] if it["track"] == track]
    for it in items:
        # Of the arrows that touch neither X nor Y, the near view keeps only how many arrows there are in total.
        cut = {**it, "edges": [e for e in it["edges"] if {"X", "Y"} & set(e)]}
        for k in range(4):
            full, less = ([t for t in near(i, k) if "size" not in t] for i in (it, cut))
            assert full == less and near(it, k) == near({**it, "answer": None}, k)
    assert any([whole(it, k) for k in range(4)] != [whole({**it, "edges": [e for e in it["edges"] if {"X", "Y"} & set(e)]}, k) for k in range(4)] for it in items)


def score(version, track, name):
    part = [[it for it in e if it["track"] == track] for e in exams[version]]
    return na.attack((track, name, sum(part[:5], []), sum(part[5:], [])))[2]["accuracy"]


assert score("v3", 3, "surface features") > 0.95  # five exams are enough to find the flaw
assert score("v3.1", 3, "arrows that touch X or Y") <= 0.31 + 0.08 and score("v3.1", 1, "options only") < 0.35

rep = json.loads(na.REPORT.read_text(encoding="utf-8"))
get = lambda v, t, n: rep[v][t][n]["accuracy"]
assert get("v3.1", "T3", "arrows that touch X or Y") <= 0.3101 and get("v3.1", "T2", "arrows that touch X or Y") <= 0.5
assert get("v3", "T3", "bag of words") == 1.0 and get("v3.1", "T4", "bag of words") > 0.6  # the limitation stated in the paper
print("NEURAL ATTACK: PASS", rep["train_exams"], "training exams in the report")
