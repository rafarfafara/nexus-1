"""Bounds for k-local solvers: the construction holds, and the fast test of confounding agrees with d-separation."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmark"))
import local_bounds as lb  # noqa: E402

rep = json.loads(lb.REPORT.read_text(encoding="utf-8"))
assert rep["construction"][:6] == [lb.check_construction(k, p) for k in (1, 2) for p in (1, 2, 3)]
rng = random.Random(0)
seen = [0, 0]
for _ in range(400):
    n = rng.randint(3, 8)
    up = [{a for a in range(b) if rng.random() < 0.35} for b in range(n)]
    x, y = sorted(rng.sample(range(n), 2))
    name = {x: "X", y: "Y"}
    edges = {(name.get(a, a), name.get(b, b)) for b in range(n) for a in up[b]}
    got = lb.confounded(up, x, y)
    assert got == (not lb.blocks(edges, ())), (edges, got)
    seen[got] += 1
assert min(seen) > 50
again = lb.random_bound(20, 2, 1)
assert again in rep["random graphs"] and again["always the commoner answer"] <= again["reached"] <= again["bound"]
few = [lb.sparse_share(n, 2, 4000) for n in (50, 1000)]
assert few[0]["open backdoor path"] > 5 * few[1]["open backdoor path"] and all(f["open backdoor path"] <= f["limit"] for f in few + rep["sparse graphs"])
plain = sum(lb.confounded([{a for a in range(b) if rng.random() < 2 / 49} for b in range(50)], *sorted(rng.sample(range(50), 2))) for _ in range(4000)) / 4000
assert abs(plain - few[0]["open backdoor path"]) < 0.02  # drawing parents on demand changes nothing
print("LOCAL BOUNDS: PASS", len(rep["construction"]), "constructions,", seen, "graphs without and with confounding")
