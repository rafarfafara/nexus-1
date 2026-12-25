"""The audit of other benchmarks: its solvers do what they say, and the report is consistent.

The benchmarks are not in the repository, so their scores are not computed again here. Run
benchmark/external_audit.py --data DIR for that.
"""
import itertools
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import external_audit as xa  # noqa: E402

r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT / "causal-audit", capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-1500:]


def separated(up, a, b, given):
    """d-separation through the moral graph of the ancestors. The solver uses v-structures instead."""
    keep = {a, b, *given}.union(*(xa.ancestors(up, v) for v in (a, b, *given)))
    near = {v: set() for v in keep}
    for v in keep:
        for p, q in itertools.permutations(up[v] | {v}, 2):
            near[p].add(q)
    seen, stack = {a}, [a]
    while stack:
        for w in near[stack.pop()] - seen - set(given):
            seen.add(w)
            stack.append(w)
    return b not in seen


def facts(up):
    out = {}
    for a, b in itertools.combinations(up, 2):
        rest = [v for v in up if v not in (a, b)]
        s = {frozenset(z) for n in range(len(rest) + 1) for z in itertools.combinations(rest, n) if separated(up, a, b, z)}
        if s:
            out[frozenset((a, b))] = s
    return out


# The exact solver of Corr2Cause finds the same classes as a brute force over all graphs of 4 variables.
names, classes, n = "ABCD", {}, 0
pairs = list(itertools.combinations(names, 2))
for way in itertools.product((0, 1, 2), repeat=6):
    up = {v: set() for v in names}
    for (a, b), w in zip(pairs, way):
        if w:
            up[b if w == 1 else a].add(a if w == 1 else b)
    if any(v in xa.ancestors(up, v) for v in names):
        continue
    n += 1
    f = facts(up)
    classes.setdefault(frozenset((k, frozenset(v)) for k, v in f.items()), (f, []))[1].append(up)
assert n == 543 and len(classes) == 185  # known counts of DAGs and of equivalence classes
key = lambda graphs: sorted(sorted((v, sorted(p)) for v, p in g.items()) for g in graphs)
assert all(key(xa.equivalent_graphs(names, f)) == key(graphs) for f, graphs in classes.values())

# A public item of the test split whose label (0) is wrong: every equivalent graph has the collider.
premise = ("Suppose there is a closed system of 4 variables, A, B, C and D. All the statistical relations among these 4 variables are as follows: "
           "A correlates with B. A correlates with C. A correlates with D. B correlates with C. B correlates with D. C correlates with D. "
           "However, C and D are independent given A and B.")
graphs = xa.equivalent_graphs(*xa.independences(premise))
assert len(graphs) > 1 and all(all(xa.readings("has_collider", up, "A", "B")) for up in graphs)

# The solver of CLadder reads the numbers and the last sentence. Nothing else.
item = {"numbers": [26.0, 76.0], "ask": "Will zuph increase the chance of glimx?"}
assert xa.by_count(item) == 0.5
assert xa.by_count({**item, "ask": "For those who are zuph, would it be more likely to see glimx if the individual was not zuph?"}) == -0.5
assert abs(xa.by_count({**item, "numbers": [23, 57, 43, 79, 17]}) - (0.83 * 0.34 + 0.17 * 0.36)) < 1e-9
assert xa.by_count({"numbers": [], "ask": "To understand how a affects b, is it more correct to use the Method 1 than Method 2?"}) is None

rep = json.loads(xa.REPORT.read_text(encoding="utf-8"))
assert set(rep) == set(xa.AUDITS)
assert rep["cladder"]["kind of question read from its wording"] == 1.0
assert rep["cladder"]["solvers"]["formula chosen by the count of numbers, no graph"]["questions with numbers"]["accuracy"] > 0.95
assert rep["corr2cause"]["labels"]["test"] == {"n": 1162, "premises": 21, "label wrong under every reading": 16, "label wrong under the first reading": 44}
for s in rep["causalflip"]["structures"].values():
    assert s["solvers"]["official split: reverse the training answer for the same events"]["accuracy"] > 0.99
print("EXTERNAL AUDIT: PASS", n, "graphs,", len(classes), "classes")
