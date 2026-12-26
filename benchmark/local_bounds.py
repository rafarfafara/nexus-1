"""Bounds for solvers that see only k steps around the treatment X and the outcome Y.

View V_k: every arrow with an end at distance less than k from X or Y, plus the numbers of
variables and arrows and the descendants of X. The proofs are in the appendix of
preprint/causalbench.tex. This file checks the construction by computer and measures the bound
on random graphs. It uses no model.

  python benchmark/local_bounds.py [--json benchmark/local_bounds_report.json]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
from pathlib import Path

REPORT = Path(__file__).resolve().parent / "local_bounds_report.json"


def ball(edges, roots, radius):
    """Nodes at undirected distance <= radius from the roots."""
    seen = set(roots)
    for _ in range(radius):
        seen |= {b for a, b in edges if a in seen} | {a for a, b in edges if b in seen}
    return seen


def local_view(edges, k):
    near = ball(edges, ("X", "Y"), k - 1)
    return frozenset(e for e in edges if e[0] in near or e[1] in near)


def descendants(edges, v):
    out, stack = set(), [v]
    while stack:
        a = stack.pop()
        for p, q in edges:
            if p == a and q not in out:
                out.add(q)
                stack.append(q)
    return out


def blocks(edges, given):
    """`given` blocks every backdoor path from X to Y (moral graph, without the arrows out of X)."""
    edges = [e for e in edges if e[0] != "X"]
    keep = {"X", "Y", *given}
    while True:
        more = {a for a, b in edges if b in keep} - keep
        if not more:
            break
        keep |= more
    link = {frozenset(e) for e in edges if set(e) <= keep}
    parents = {v: [a for a, b in edges if b == v] for v in keep}
    link |= {frozenset(p) for v in keep for p in itertools.combinations(parents[v], 2)}
    seen, stack = {"X"}, ["X"]
    while stack:
        v = stack.pop()
        for w in keep - seen - set(given):
            if frozenset((v, w)) in link:
                seen.add(w)
                stack.append(w)
    return "Y" not in seen


def paths_graph(k, forks):
    """X -> Y and one long path per entry of `forks`: open at a fork M_i, or blocked at a collider M_i."""
    edges = {("X", "Y")}
    for i, fork in enumerate(forks):
        left = ["X"] + ["a%d_%d" % (i, j) for j in range(1, k + 1)]
        right = ["Y"] + ["b%d_%d" % (i, j) for j in range(1, k + 1)]
        for side in (left, right):
            edges |= {(side[j + 1], side[j]) for j in range(k)}  # every arrow points to X or to Y
            edges.add(("m%d" % i, side[-1]) if fork else (side[-1], "m%d" % i))
    return edges


def check_construction(k, p):
    """The 2^p graphs share the view; in each one a different set of middle nodes is the only valid one."""
    views, answers = set(), []
    middle = ["m%d" % i for i in range(p)]
    subsets = [frozenset(s) for n in range(p + 1) for s in itertools.combinations(middle, n)]
    sizes = set()
    for forks in itertools.product((False, True), repeat=p):
        g = paths_graph(k, forks)
        views.add((local_view(g, k), frozenset(descendants(g, "X"))))
        sizes.add((len({v for e in g for v in e}), len(g)))
        valid = [s for s in subsets if blocks(g, s)]
        assert valid == [frozenset(m for m, f in zip(middle, forks) if f)]
        answers += valid
    assert len(views) == 1 and len(sizes) == 1 and len(set(answers)) == 2 ** p
    assert len({local_view(paths_graph(k, f), k + 1) for f in itertools.product((False, True), repeat=p)}) == 2 ** p
    return {"k": k, "paths": p, "variables": sizes.pop()[0], "graphs with the same view": 2 ** p, "bound": 2.0 ** -p}


def confounded(up, x, y):
    """Is there an open backdoor path from x to y given nothing? Nodes are in causal order, x < y."""
    above, stack = set(), [x]
    while stack:
        for a in up[stack.pop()]:
            if a not in above:
                above.add(a)
                stack.append(a)
    seen, stack = {y}, [y]
    while stack:
        for a in up[stack.pop()]:
            if a in above:
                return True
            if a != x and a not in seen:
                seen.add(a)
                stack.append(a)
    return False


def random_bound(n, degree, k, views=400, redraws=101, seed=0):
    """Upper bound on the accuracy of any k-local solver at: "is {} a valid adjustment set?".

    Arrows are independent, so given the view the arrows between unexplored nodes keep their
    distribution and can be drawn again. "reached" is the score of a local solver that does so. The mean of the larger share over `redraws` overestimates
    the Bayes accuracy, so the bound holds even with few redraws. The solver may know the causal
    order of the variables, which the view does not show.
    """
    rng, q = random.Random(seed), degree / (n - 1)
    share, base, reach = [], [], []
    for _ in range(views):
        x, y = sorted(rng.sample(range(n), 2))
        up = [{a for a in range(b) if rng.random() < q} for b in range(n)]
        near = [set(u) for u in up]
        for b, u in enumerate(up):
            for a in u:
                near[a].add(b)
        known = {x, y}
        for _ in range(k - 1):
            known |= {w for v in known for w in near[v]}
        hidden = [v for v in range(n) if v not in known]
        fixed = [{a for a in up[b] if b in known or a in known} for b in range(n)]
        hits, first = 0, 0
        for turn in range(redraws):
            again = [set(u) for u in fixed]
            for i, b in enumerate(hidden):
                again[b].update(a for a in hidden[:i] if rng.random() < q)
            hits += confounded(again, x, y)
            if turn == redraws // 2 - 1:
                first = hits
        share.append(max(hits, redraws - hits) / redraws)
        base.append(hits / redraws)
        half = redraws // 2  # decide with one half, score with the other: what an ideal local solver gets
        rest = (hits - first) / (redraws - half)
        reach.append(rest if 2 * first > half else 1 - rest)
    mean, p = sum(share) / views, sum(base) / views
    slack = math.sqrt(math.log(1 / 0.05) / (2 * views))  # Hoeffding, one-sided, 95%
    return {"variables": n, "mean degree": degree, "k": k, "bound": round(mean, 3), "bound, 95% limit": round(min(1, mean + slack), 3),
            "reached": round(sum(reach) / views, 3), "always the commoner answer": round(max(p, 1 - p), 3)}


class Parents(dict):
    """Parents of each node of a random ordered graph, drawn only when a search asks for them."""

    def __init__(self, rng, q):
        super().__init__()
        self.rng, self.q = rng, q

    def __missing__(self, v):
        # The gaps between successes of independent draws are geometric.
        out, a = set(), -1
        while True:
            a += 1 + int(math.log(1 - self.rng.random()) / math.log(1 - self.q))
            if a >= v:
                self[v] = out
                return out
            out.add(a)


def sparse_share(n, degree, draws=20000, seed=0):
    """Share of random graphs with an open backdoor path, next to the bound n q^2 (1 + q)^(2n) of the appendix."""
    rng, q, hits = random.Random(seed), degree / (n - 1), 0
    for _ in range(draws):
        x, y = sorted(rng.sample(range(n), 2))
        hits += confounded(Parents(rng, q), x, y)
    return {"variables": n, "mean degree": degree, "open backdoor path": round(hits / draws, 4), "limit": round(min(1, n * q * q * (1 + q) ** (2 * n)), 4)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = {"construction": [check_construction(k, p) for k in (1, 2, 3, 4) for p in (1, 2, 3)],
           "random graphs": [random_bound(n, d, k) for n, d in ((10, 2), (20, 2), (50, 2), (50, 3)) for k in (1, 2, 3)],
           "sparse graphs": [sparse_share(n, 2) for n in (50, 200, 1000, 5000, 20000)]}
    for part in res.values():
        for row in part:
            print(row)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
