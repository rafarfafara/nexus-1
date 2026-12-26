"""NEXUS-CausalBench X: four tracks closer to real work than the exact tables of v3.1.

  X1 finite      ATE from 5,000 rows with noise, a wrongly recorded outcome and missing values
  X2 nonlinear   effect of a continuous treatment under nonlinear equations
  X3 discovery   find the graph from 5,000 rows plus a budget of randomised experiments
  X4 large       choose an adjustment set in graphs of 20 to 50 variables

X1 and X2 come with a CSV and a numeric answer. An answer counts if it falls within `tolerance`
of the exact effect, and every world is kept only if the naive answers fall outside. X4 is multiple
choice, in groups of four graphs that look the same up to `k` steps from X and Y. X3 is
an environment: see `Discovery`.

  python benchmark/extended_tracks.py --out DIR [--seed N]    write questions, answers and CSVs
  python benchmark/extended_tracks.py --baselines [--json benchmark/extended_tracks_report.json]
"""
from __future__ import annotations

import argparse
import collections
import csv
import functools
import itertools
import json
import math
import multiprocessing
import sys
from pathlib import Path

import numpy as np

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
from matched_graphs import adjacency, bits, blocks_backdoors, closure, mask_of  # noqa: E402

REPORT = BENCH / "extended_tracks_report.json"
PUBLIC_SEED = 20261225
ROWS = 5000
ITEMS = 24  # per track
LIMIT_ROWS = 60_000


def stream(*key):
    """One independent generator per item. Seeds may be large secret integers."""
    return np.random.default_rng(np.random.SeedSequence([int(k) for k in key]))


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


# ===========================================================================
# X1: finite samples. Z1..Z3 confound, I is an instrument, M mediates, C is a collider.
# ===========================================================================
X1_NODES = ["Z1", "Z2", "Z3", "I", "M", "C", "X", "Y"]
X1_EDGES = [("Z1", "X"), ("Z2", "X"), ("Z3", "X"), ("Z1", "Y"), ("Z2", "Y"), ("Z3", "Y"), ("I", "X"), ("X", "M"), ("M", "Y"),
            ("X", "Y"), ("X", "C"), ("Y", "C")]


def x1_world(rng):
    s = lambda lo, hi: rng.uniform(lo, hi) * rng.choice([-1, 1])
    a, b = [s(0.7, 1.4) for _ in range(3)], [s(0.7, 1.4) for _ in range(3)]
    return {"p": rng.uniform(0.3, 0.7, 3), "a": a, "b": b, "a0": rng.uniform(-0.3, 0.3), "i": s(0.8, 1.2), "m": (s(0.8, 1.5), rng.uniform(-0.5, 0.5)),
            "ym": s(0.5, 1.2), "yx": s(0.2, 1.0), "xz": s(0.6, 1.2), "y0": rng.uniform(-0.5, 0.5), "c": (s(1.2, 2.0), s(1.2, 2.0)),
            "flip": rng.uniform(0.12, 0.2), "miss": (rng.uniform(-1.8, -1.2), s(0.9, 1.4), s(0.9, 1.4))}


def x1_outcome(w, z, x, m):
    """P(Y = 1 | Z, X, M), with an interaction of X and Z1."""
    return sigmoid(w["y0"] + sum(w["b"][j] * z[j] for j in range(3)) + w["yx"] * x + w["ym"] * m + w["xz"] * x * z[0])


def x1_truth(w):
    total = 0.0
    for z in itertools.product((0, 1), repeat=3):
        pz = math.prod(p if v else 1 - p for v, p in zip(z, w["p"]))
        for x, sign in ((1, 1), (0, -1)):
            pm = sigmoid(w["m"][0] * x + w["m"][1])
            total += sign * pz * (pm * x1_outcome(w, z, x, 1) + (1 - pm) * x1_outcome(w, z, x, 0))
    return float(total)


def x1_data(w, rng, n=ROWS):
    draw = lambda p: (rng.random(n) < p).astype(float)
    z = [draw(p) for p in w["p"]]
    i = draw(0.5)
    x = draw(sigmoid(w["a0"] + sum(a * (v - p) for a, v, p in zip(w["a"], z, w["p"])) + w["i"] * (i - 0.5)))
    m = draw(sigmoid(w["m"][0] * x + w["m"][1]))
    y = draw(x1_outcome(w, z, x, m))
    c = draw(sigmoid(w["c"][0] * (x - 0.5) + w["c"][1] * (y - 0.5)))
    seen = np.where(rng.random(n) < w["flip"], 1 - y, y)  # recorded wrongly at a stated rate
    lost = rng.random(n) < sigmoid(w["miss"][0] + w["miss"][1] * x + w["miss"][2] * z[0])  # depends on X and Z1 only
    return {"Z1": z[0], "Z2": z[1], "Z3": z[2], "I": i, "M": m, "C": c, "X": x, "Y": np.where(lost, np.nan, seen)}


def strata_effect(d, adjust, flip=0.0):
    """Standardised difference over the strata of `adjust`, complete cases for Y, corrected for the known error rate."""
    code = sum((d[v].astype(int) << j) for j, v in enumerate(adjust)) if adjust else np.zeros(len(d["X"]), int)
    ok, est = ~np.isnan(d["Y"]), 0.0
    for s in range(1 << len(adjust)):
        here = code == s
        arms = [d["Y"][here & ok & (d["X"] == x)] for x in (0, 1)]
        if here.any() and min(map(len, arms)):
            est += here.mean() * (arms[1].mean() - arms[0].mean())
    return est / (1 - 2 * flip)


X1_BASELINES = {
    "difference of means": lambda d, w: strata_effect(d, []),
    "adjust for everything": lambda d, w: strata_effect(d, ["Z1", "Z2", "Z3", "I", "M", "C"]),
    "right set, error rate ignored": lambda d, w: strata_effect(d, ["Z1", "Z2", "Z3"]),
    "missing outcomes read as 0": lambda d, w: strata_effect({**d, "Y": np.nan_to_num(d["Y"])}, ["Z1", "Z2", "Z3"], w["flip"]),
    "reference: right set, error rate and missing values": lambda d, w: strata_effect(d, ["Z1", "Z2", "Z3"], w["flip"])}


# ===========================================================================
# X2: continuous variables and nonlinear equations.
# ===========================================================================
X2_NODES = ["Z1", "Z2", "C", "X", "Y"]
X2_EDGES = [("Z1", "X"), ("Z2", "X"), ("Z1", "Y"), ("Z2", "Y"), ("X", "Y"), ("X", "C"), ("Y", "C")]
SHAPES = {"saturating": lambda x, t: 2.5 * np.tanh(t * x), "wave": lambda x, t: 2.0 * np.sin(1.2 * t * x),
          "bump": lambda x, t: 3.0 * np.exp(-((x - t) ** 2)), "hinge": lambda x, t: 1.5 * np.maximum(x - t + 1, 0)}


def x2_world(rng, shape):
    s = lambda lo, hi: rng.uniform(lo, hi) * rng.choice([-1, 1])
    lo = round(rng.uniform(-1.2, -0.2), 1)
    return {"shape": shape, "t": rng.uniform(0.8, 1.4), "a": (s(0.6, 1.0), s(0.6, 1.0)), "b": (s(1.0, 1.8), s(0.8, 1.5)),
            "xz": s(0.4, 0.8), "from": lo, "to": round(lo + rng.uniform(1.0, 2.0), 1)}


def x2_mean(w, z1, z2, x):
    return SHAPES[w["shape"]](x, w["t"]) + w["b"][0] * np.tanh(1.5 * z1) + w["b"][1] * z2 ** 2 / 2 + w["xz"] * x * np.cos(z2)


def x2_truth(w):
    """E[Z] = 0 and E[cos Z2] = exp(-1/2) for a standard normal: the effect is exact."""
    f = lambda x: SHAPES[w["shape"]](x, w["t"]) + w["xz"] * x * math.exp(-0.5)
    return float(f(w["to"]) - f(w["from"]))


def x2_data(w, rng, n=ROWS):
    z1, z2 = rng.normal(size=(2, n))
    x = w["a"][0] * z1 + w["a"][1] * (z2 ** 2 - 1) / 1.4 + rng.normal(scale=0.8, size=n)
    y = x2_mean(w, z1, z2, x) + rng.normal(scale=0.7, size=n)
    return {"Z1": z1, "Z2": z2, "C": x + y + rng.normal(scale=0.5, size=n), "X": x, "Y": y}


def ridge(f, y, l2=1e-3):
    return np.linalg.solve(f.T @ f + l2 * len(y) * np.eye(f.shape[1]), f.T @ y)


def linear_effect(d, adjust, w):
    f = np.column_stack([np.ones(len(d["X"])), d["X"]] + [d[v] for v in adjust])
    return ridge(f, d["Y"], 1e-9)[1] * (w["to"] - w["from"])


def smooth_effect(d, adjust, w):
    """Regression on hat functions of X, of each covariate and of their products with X, averaged over the rows."""
    knots = np.linspace(-3, 3, 13)

    def hats(v):
        v = np.clip(v, -3, 3)
        return np.maximum(0, 1 - np.abs(v[:, None] - knots) / (knots[1] - knots[0]))

    def features(x):
        side = [hats(d[v]) for v in adjust]
        return np.column_stack([hats(x)] + side + [h * x[:, None] for h in side])
    beta, full = ridge(features(d["X"]), d["Y"], 1e-5), np.ones(len(d["X"]))
    return float((features(full * w["to"]) @ beta - features(full * w["from"]) @ beta).mean())


X2_BASELINES = {
    "linear, no adjustment": lambda d, w: linear_effect(d, [], w),
    "linear, right set": lambda d, w: linear_effect(d, ["Z1", "Z2"], w),
    "nonlinear, no adjustment": lambda d, w: smooth_effect(d, [], w),
    "nonlinear, adjusts for everything": lambda d, w: smooth_effect(d, ["Z1", "Z2", "C"], w),
    "reference: nonlinear, right set": lambda d, w: smooth_effect(d, ["Z1", "Z2"], w)}


# ===========================================================================
# X3: discovery with experiments.
# ===========================================================================
class Discovery:
    """Linear Gaussian system. The agent gets `data`, may run `budget` experiments and names the arrows.

    `experiment(v)` draws `v` at random, independently of its causes, and returns ARM new rows.
    """
    ARM = 500

    def __init__(self, seed, index, n=5, budget=2):
        rng = stream(seed, 3, index)
        self.names, self.budget, self._rng = ["V%d" % (i + 1) for i in range(n)], budget, rng
        while True:
            order = rng.permutation(n)
            pairs = [(int(order[i]), int(order[j])) for i in range(n) for j in range(i + 1, n)]
            pick = rng.permutation(len(pairs))[:n]
            self._edges = sorted(pairs[i] for i in pick)
            if len(equivalents(n)[class_key(n, self._edges)]) >= 3:  # data alone cannot orient every arrow
                break
        self._order = [int(v) for v in order]
        self._weight = {e: rng.uniform(0.5, 1.2) * rng.choice([-1, 1]) for e in self._edges}
        self._scale = rng.uniform(0.7, 1.3, n)
        self.data = self._draw(ROWS, None)

    def _draw(self, rows, target):
        out = self._rng.normal(size=(rows, len(self.names))) * self._scale
        for v in self._order:
            if v == target:
                out[:, v] = self._rng.normal(scale=2.0, size=rows)
            else:
                for (a, b), w in self._weight.items():
                    if b == v:
                        out[:, v] += w * out[:, a]
        return out

    def experiment(self, name):
        if self.budget <= 0:
            raise RuntimeError("no experiments left")
        self.budget -= 1
        return self._draw(self.ARM, self.names.index(name))

    def score(self, edges):
        """Exact match, and the number of wrong pairs (missing, extra or reversed)."""
        said = {(self.names.index(a), self.names.index(b)) for a, b in edges}
        pairs = {frozenset(e) for e in said ^ set(self._edges)}
        return {"exact": not pairs, "wrong_pairs": len(pairs)}


@functools.lru_cache(None)
def all_dags(n):
    """Every DAG on n nodes as a matrix of parent masks (29,281 rows for n = 5)."""
    found, frontier = {(0,) * n}, [(0,) * n]
    while frontier:
        new = []
        for g in frontier:
            children = [sum(1 << b for b in range(n) if g[b] >> a & 1) for a in range(n)]
            for b in range(n):
                below = closure(1 << b, children)
                for a in range(n):
                    if not below >> a & 1 and not g[b] >> a & 1:
                        h = g[:b] + (g[b] | 1 << a,) + g[b + 1:]
                        if h not in found:
                            found.add(h)
                            new.append(h)
        frontier = new
    return np.array(sorted(found), np.int64)


def class_key(n, edges):
    """Skeleton and v-structures: equal for graphs that observational data cannot tell apart."""
    near = {frozenset(e) for e in edges}
    v = {(frozenset((a, c)), b) for a, b in edges for c, d in edges if b == d and a < c and frozenset((a, c)) not in near}
    return frozenset(near), frozenset(v)


def edges_of(row):
    return [(a, b) for b, p in enumerate(row) for a in bits(int(p))]


@functools.lru_cache(None)
def equivalents(n):
    out = {}
    for row in all_dags(n):
        e = edges_of(row)
        out.setdefault(class_key(n, e), []).append(e)
    return out


def posterior(n, samples):
    """Probability of every DAG from [(rows, target or None)]: BIC, dropping the node that each experiment set."""
    cost = np.zeros((n, 1 << n))
    for v in range(n):
        d = np.vstack([rows for rows, target in samples if target != v])
        d = d - d.mean(0)
        cov, m = d.T @ d, len(d)
        for s in range(1 << n):
            if s >> v & 1:
                continue
            p = list(bits(s))
            rss = cov[v, v] - (cov[v, p] @ np.linalg.solve(cov[np.ix_(p, p)], cov[p, v]) if p else 0)
            cost[v, s] = -m / 2 * math.log(rss / m) - len(p) / 2 * math.log(m)
    dags = all_dags(n)
    total = sum(cost[v, dags[:, v]] for v in range(n))
    return np.exp(total - total.max()) / np.exp(total - total.max()).sum()


def discover(env, strategy, rng):
    """Reference agent: exact posterior over graphs; the strategy chooses which node to randomise."""
    n, samples = len(env.names), [(env.data, None)]
    p, dags, used = posterior(n, samples), all_dags(n), set()
    while strategy != "no experiments" and env.budget:
        if strategy == "random experiments":
            v = int(rng.integers(n))
        else:  # the node whose parents and children are most uncertain
            gain = []
            for v in range(n):
                look = [sum((dags[:, u] >> v & 1) << u for u in range(n)), dags[:, v]]
                _, where = np.unique(look[0] << n | look[1], return_inverse=True)
                q = np.bincount(where, p)
                gain.append(-(q[q > 0] * np.log(q[q > 0])).sum() - (v in used))
            v = int(np.argmax(gain))
        used.add(v)
        samples.append((env.experiment(env.names[v]), v))
        p = posterior(n, samples)
    best = np.flatnonzero(p > p.max() * 0.5)
    return [(env.names[a], env.names[b]) for a, b in edges_of(dags[rng.choice(best)])]


X3_STRATEGIES = ("no experiments", "random experiments", "reference: most uncertain node")


# ===========================================================================
# X4: graphs of 20 to 50 variables, in groups that agree up to k steps from X and Y.
# ===========================================================================
X4_SIZES = {20: 2, 30: 2, 40: 3, 50: 3}  # variables: k


def explored(parents, children, radius):
    seen = 1 << 0 | 1 << 1  # X is 0 and Y is 1
    for _ in range(radius):
        seen = seen | functools.reduce(int.__or__, (parents[v] | children[v] for v in bits(seen)))
    return seen


def view_of(n, edges, k):
    """All that a solver sees that follows at most k steps from X or from Y."""
    parents, children = adjacency(n, edges)
    near = explored(parents, children, k - 1)
    return (frozenset(e for e in edges if near >> e[0] & 1 or near >> e[1] & 1), len(edges), closure(1, children))


def x4_group(rng, n, k, tries=4000):
    """Four graphs with one view, and four sets such that the i-th is the only valid one in the i-th graph."""
    for _ in range(tries):
        order = [int(v) for v in rng.permutation(n)]
        if order.index(0) > order.index(1):
            continue
        p = 2.6 / (n - 1)
        edges = {(a, b) for i, a in enumerate(order) for b in order[i + 1:] if rng.random() < p} | {(0, 1)}
        parents, children = adjacency(n, edges)
        near = explored(parents, children, k - 1)
        inner = {e for e in edges if near >> e[0] & 1 or near >> e[1] & 1}
        outer = [(a, b) for i, a in enumerate(order) for b in order[i + 1:] if not (near >> a & 1 or near >> b & 1)]
        size, below = len(edges) - len(inner), closure(1, children)
        free = [v for v in range(2, n) if not below >> v & 1]
        if size < 4 or len(free) < 6:
            continue
        sets = [0]
        for _ in range(60):
            sets.append(mask_of(int(v) for v in rng.choice(free, int(rng.integers(1, 5)), replace=False)))
        sets, graphs = sorted(set(sets)), []
        for _ in range(60):
            g = inner | {outer[i] for i in rng.permutation(len(outer))[:size]}
            up, down = adjacency(n, g)
            if closure(1, down) == below:
                valid = sum(1 << i for i, s in enumerate(sets) if blocks_backdoors(up, 0, 1, s))
                if valid and all(valid != v for _, v in graphs):
                    graphs.append((sorted(g), valid))
        for four in itertools.islice(itertools.combinations(graphs, 4), 3000):
            only = [v & ~functools.reduce(int.__or__, (w for j, (_, w) in enumerate(four) if j != i)) for i, (_, v) in enumerate(four)]
            if all(only):
                chosen = [sets[int(rng.choice(list(bits(o))))] for o in only]
                return [g for g, _ in four], chosen
    raise RuntimeError("no group found for %d variables" % n)


# ===========================================================================
# Items
# ===========================================================================
def arrows(edges):
    return "; ".join("%s -> %s" % e for e in edges)


def numeric_item(track, seed, index):
    """Draw worlds until every naive answer is wrong with nearly unlimited data, then draw the sample.

    No condition looks at the sample or at the reference answer, so their scores are not selected.
    """
    names, base = ("X1", X1_BASELINES) if track == 1 else ("X2", X2_BASELINES)
    for attempt in itertools.count():
        rng = stream(seed, track, index, attempt)
        if track == 1:
            w, tol = x1_world(rng), 0.04
            truth = x1_truth(w)
            if abs(truth) * 2 * w["flip"] < 2 * tol:  # ignoring the error rate would not matter
                continue
            limit = x1_data(w, rng, LIMIT_ROWS)
        else:
            w, tol = x2_world(rng, sorted(SHAPES)[index % len(SHAPES)]), 0.25
            truth, limit = x2_truth(w), x2_data(w, rng, LIMIT_ROWS)
        far = [abs(f(limit, w) - truth) for name, f in base.items() if not name.startswith("reference")]
        if min(far) > 2 * tol and np.isfinite(far).all():
            break
    data = (x1_data if track == 1 else x2_data)(w, rng)
    if track == 1:
        text = ("The file has %d rows with binary variables. Causal graph: %s. Y is recorded with an error: it is flipped with probability %.4f, "
                "independently of everything else. Some values of Y are missing, and whether they are depends only on X and Z1.\n"
                "Estimate the average causal effect E[Y | do(X = 1)] - E[Y | do(X = 0)] on the true Y." % (ROWS, arrows(X1_EDGES), w["flip"]))
    else:
        text = ("The file has %d rows with continuous variables. Causal graph: %s. The equations are unknown and may be nonlinear.\n"
                "Estimate E[Y | do(X = %.1f)] - E[Y | do(X = %.1f)]." % (ROWS, arrows(X2_EDGES), w["to"], w["from"]))
    text += " Answer with one number. It is right within %.2f of the exact effect." % tol
    return {"id": "%s-%02d" % (names, index + 1), "track": names, "prompt": text, "answer": round(truth, 6), "tolerance": tol,
            "attempts": attempt + 1}, data, w


def x4_items(seed, groups=None):
    out = []
    for g in range(groups or ITEMS // 4):
        n, k = list(X4_SIZES.items())[g % len(X4_SIZES)]
        rng = stream(seed, 4, g)
        graphs, sets = x4_group(rng, n, k)
        names = ["X", "Y"] + ["V%d" % (i + 1) for i in range(n - 2)]
        labels = ["{%s}" % ", ".join(names[v] for v in bits(s)) for s in sets]
        for i, edges in enumerate(graphs):
            shown, order = [edges[j] for j in rng.permutation(len(edges))], [int(j) for j in rng.permutation(4)]
            named = [(names[a], names[b]) for a, b in shown]
            text = ("Causal graph with %d variables, all observed:\n%s\n\nWhich set blocks every backdoor path from X to Y without containing "
                    "a descendant of X? Exactly one option does.\n\n%s\nAnswer with the letter only."
                    % (n, arrows(named), "\n".join("%s) %s" % ("ABCD"[p], labels[j]) for p, j in enumerate(order))))
            out.append({"id": "X4-%02d" % (len(out) + 1), "track": "X4", "prompt": text, "choices": [labels[j] for j in order],
                        "answer": "ABCD"[order.index(i)], "group": g, "variables": n, "k": k, "edges": named,
                        "sets": [[names[v] for v in bits(sets[j])] for j in order]})
    return out


def write(folder, seed):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    questions, answers = [], []
    for track in (1, 2):
        for i in range(ITEMS):
            item, data, _ = numeric_item(track, seed, i)
            with open(folder / (item["id"] + ".csv"), "w", encoding="utf-8", newline="") as f:
                out = csv.writer(f, lineterminator="\n")
                out.writerow(data)
                for row in zip(*data.values()):
                    out.writerow(["" if math.isnan(v) else int(v) if track == 1 else "%.4f" % v for v in row])
            questions.append({"id": item["id"], "file": item["id"] + ".csv", "prompt": item["prompt"]})
            answers.append({k: item[k] for k in ("id", "answer", "tolerance")})
    for item in x4_items(seed):
        questions.append({"id": item["id"], "prompt": item["prompt"]})
        answers.append({"id": item["id"], "answer": item["answer"]})
    for name, rows in (("questions", questions), ("answers", answers)):
        (folder / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return len(questions)


# ===========================================================================
# Baselines
# ===========================================================================
def numeric_job(job):
    track, seed, i = job
    item, data, w = numeric_item(track, seed, i)
    return {name: abs(f(data, w) - item["answer"]) <= item["tolerance"] for name, f in (X1_BASELINES if track == 1 else X2_BASELINES).items()}


def role(v, k_sets):
    return v if v in ("X", "Y") else "+" if v in k_sets else "o"


def x4_view(near_only):
    """Arrows with each variable replaced by its role for one option, alone and in pairs that share a variable."""
    def view(it, o):
        mine = set(it["sets"][o])
        kept = [e for e in it["edges"] if not near_only or tuple(e) in it["near"]]
        into, tokens = {}, ["size %d" % len(mine)]
        for a, b in kept:
            into.setdefault(b, []).append(role(a, mine))
            tokens.append("%s>%s" % (role(a, mine), role(b, mine)))
        for a, b in kept:
            tokens += ["%s>%s>%s" % (c, role(a, mine), role(b, mine)) for c in into.get(a, [])]
        tokens += ["%s:%s" % (role(b, mine), ",".join(sorted(c))) for b, c in into.items()]
        return ["%s#%d" % (t, min(n, 6)) for t, n in collections.Counter(tokens).items()]
    return view


def x4_attack(job):
    """A small neural network trained on other groups. It learns from the local view, or from every arrow."""
    sys.path.insert(0, str(BENCH.parent / "causal-audit"))
    import causal_audit as ca
    items, near_only = job
    ok = ca.run_solver(items, x4_view(near_only), "neural")
    return ca.summary(ok, items)


def x4_audit_items(job):
    """Groups made for the audit only, in the format of causal-audit."""
    seed, block = job
    out = []
    for it in x4_items((seed << 16) + 1 + block, 12):
        index = {v: i for i, v in enumerate(["X", "Y"] + ["V%d" % (i + 1) for i in range(it["variables"] - 2)])}
        back = {i: v for v, i in index.items()}
        near = view_of(it["variables"], [(index[a], index[b]) for a, b in it["edges"]], it["k"])[0]
        out.append({"question": it["prompt"], "choices": it["choices"], "answer": "ABCD".index(it["answer"]), "group": "%d-%d" % (block, it["group"]),
                    "sets": it["sets"], "edges": it["edges"], "near": {(back[a], back[b]) for a, b in near}})
    return out


def discovery_job(job):
    seed, i = job
    return {s: Discovery(seed, i).score([]) and (lambda env: env.score(discover(env, s, stream(seed, 33, i))))(Discovery(seed, i)) for s in X3_STRATEGIES}


def baselines(seed=PUBLIC_SEED):
    out = {}
    with multiprocessing.Pool() as pool:
        for track in (1, 2):
            got = pool.map(numeric_job, [(track, seed, i) for i in range(2 * ITEMS)])
            out["X%d" % track] = {name: {"right": int(sum(r[name] for r in got)), "of": len(got)} for name in got[0]}
        got = pool.map(discovery_job, [(seed, i) for i in range(2 * ITEMS)])
        out["X3"] = {s: {"exact": sum(r[s]["exact"] for r in got), "of": len(got),
                         "wrong pairs, mean": round(sum(r[s]["wrong_pairs"] for r in got) / len(got), 2)} for s in X3_STRATEGIES}
        audit = sum(pool.imap(x4_audit_items, [(seed, b) for b in range(16)]), [])
        names = ("neural network, arrows up to k steps", "neural network, every arrow alone and in pairs")
        out["X4"] = dict(zip(names, pool.map(x4_attack, [(audit, True), (audit, False)])))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seed", type=int, default=PUBLIC_SEED)
    ap.add_argument("--baselines", action="store_true")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    if a.out:
        print(write(a.out, a.seed), "questions in", a.out)
    if a.baselines:
        res = baselines(a.seed)
        print(json.dumps(res, indent=1))
        if a.json:
            a.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
