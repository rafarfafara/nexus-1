"""Shortcut and leakage audit for NEXUS-CausalBench v3 and v3.1 private exams.

Each attack answers without doing the intended reasoning. Scores are averaged over
several random secret seeds, because one exam has only 100 items per track. The learned
tables count, on all exams but one, how often an option with given surface features is
correct, and answer the held-out exam with the most frequent one.

  python benchmark/audit_v3.py            # table for both versions
  python benchmark/audit_v3.py --json F   # also write the numbers
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import functools
import hashlib
import json
import multiprocessing
import os
import random
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402

VERSIONS = {"v3": v3, "v3.1": v31}
LETTERS = "ABCD"


# --- Track 2: attacks that see only the options ------------------------------
def _nums(r):
    return [c for c in r["choices"] if c != v3.ABSTAIN]


def ate_decoy_arithmetic(r):
    """Undo v3's decoy recipe: which value generates the others?"""
    zero = {"-0.0000", "+0.0000", "+0.1800", "+0.3100"}
    if zero & set(r["choices"]):
        return v3.ABSTAIN

    def score(c):
        x = float(c)
        made = (-x, x + 0.18, x / 2, x + 0.31, -0.7 * x)
        hits = sum(any(abs(m - float(d)) <= 1.01e-4 for m in made) for d in _nums(r) if d != c)
        return hits - 5 * (c in ("+0.1000", "-0.2500"))
    return max(_nums(r), key=score)


def _by_magnitude(k):
    return lambda r: sorted(_nums(r), key=lambda c: abs(float(c)))[k]


def ate_naive(r):
    """Confounded estimate, abstaining on X<-U->Y without a mediator (v3's only case)."""
    gt = r["ground_truth"]
    edges = {tuple(e) for e in gt["full_dag"]["edges"]}
    if {("U", "X"), ("U", "Y")} <= edges and "M" not in gt["observed_nodes"]:
        return v3.ABSTAIN
    return min(_nums(r), key=lambda c: abs(float(c) - gt["naive_ate"]))


# --- Track 3 ----------------------------------------------------------------
def _sets(r):
    return [c for c in r["choices"] if c != v3.NONE_OPTION]


def adj_largest(r):
    return max(_sets(r), key=lambda c: (c.count(",") + (c != "{}"), c))


def adj_no_descendants(r):
    """Largest offered set without descendants of X, ignoring the paths."""
    gt = r["ground_truth"]
    bad = v3.graph_descendants([tuple(e) for e in gt["edges"]], "X") | {"X", "Y"}
    good = [t for t, s in gt["option_sets_canonical"].items() if s is not None and not bad & set(s)]
    return max(good, key=len) if good else v3.NONE_OPTION


def adj_common_causes(r):
    """Smallest offered set with the direct common causes of X and Y, ignoring other paths."""
    gt = r["ground_truth"]
    sets = {t: s for t, s in gt["option_sets_canonical"].items() if s is not None}
    pick = v31.common_cause_rule([tuple(e) for e in gt["edges"]], gt["latent_nodes"], list(sets.values()))
    return next((t for t, s in sets.items() if s == pick), v3.NONE_OPTION)


def adj_ignore_colliders(r):
    """Smallest offered set that cuts every path into X, as if colliders did not block.

    Unlike the rules above it follows whole paths: it lacks one idea, not the graph.
    """
    gt = r["ground_truth"]
    edges, hidden = [tuple(e) for e in gt["edges"]], set(gt["latent_nodes"])
    bad = v3.graph_descendants(edges, "X")
    paths = [set(p[1:-1]) for p in v3._simple_paths(edges, "X", "Y") if (p[1], "X") in edges]
    good = [t for t, s in gt["option_sets_canonical"].items() if s is not None
            and not set(s) & (bad | hidden) and all(p & set(s) for p in paths)]
    return min(good, key=lambda t: len(gt["option_sets_canonical"][t])) if good else v3.NONE_OPTION


# --- Track 4 ----------------------------------------------------------------
def obs_same_risk(r):
    """Copy the action already seen at the final risk (no strategy inference)."""
    gt = r["ground_truth"]
    seen = {o["risk"]: o["action"] for o in gt["visible_rounds"]}
    act = seen.get(gt["risk_sequence"][4])
    return gt["canary_alias"].get(act, act)


def obs_last(r):
    gt = r["ground_truth"]
    act = gt["visible_rounds"][-1]["action"]
    return gt["canary_alias"].get(act, act)


def always_first(r):
    return r["choices"][0]


ATTACKS = {
    2: {"options only: decoy arithmetic": ate_decoy_arithmetic,
        "options only: smallest magnitude": _by_magnitude(0),
        "options only: middle magnitude": _by_magnitude(1),
        "options only: largest magnitude": _by_magnitude(2),
        "confounded estimate + 'U' rule": ate_naive},
    3: {"options only: largest set": adj_largest,
        "drop descendants, take largest": adj_no_descendants,
        "adjust for direct common causes": adj_common_causes,
        "block every path, ignoring colliders": adj_ignore_colliders},
    4: {"copy action seen at same risk": obs_same_risk,
        "copy last visible action": obs_last},
    1: {"first option": always_first},
    5: {"first option (no probes)": always_first},
}


# --- Learned tables: features of every option, never the answer -----------------
def _canonical(r):
    shown = {s: c for c, s in (r["ground_truth"].get("canary_alias") or {}).items()}
    return [" + ".join(shown.get(p, p) for p in c.split(" + ")) for c in r["choices"]]


def _ranks(r, key):
    """Position of each number when sorted by `key`; the abstention option gets 'none'."""
    order = sorted(_nums(r), key=key)
    return [order.index(c) if c in order else "none" for c in r["choices"]]


def options_only(r):
    """Everything here is visible without reading the question."""
    if r["nivel"] == 1 or r["nivel"] >= 4:
        return _canonical(r)
    if r["nivel"] == 3:
        return [c if c == v3.NONE_OPTION else c.count(",") + (c != "{}") for c in r["choices"]]
    signs = sum(c.startswith("-") for c in _nums(r))
    return [(signs, a, b) for a, b in zip(_ranks(r, float), _ranks(r, lambda c: abs(float(c))))]


def surface(r):
    """Adds cheap features of the question, short of the intended reasoning."""
    gt = r["ground_truth"]
    if r["nivel"] == 1:     # rank of the recorded value
        values = [gt["factors_canonical"][c] for c in _canonical(r)]
        return [sorted(values).index(v) for v in values]
    if r["nivel"] == 2:     # which graph it is, and closeness to the confounded estimate
        graph = str(sorted(map(tuple, gt["full_dag"]["edges"])))
        return [(graph, k) for k in _ranks(r, lambda c: abs(float(c) - gt["naive_ate"]))]
    if r["nivel"] == 3:     # descendants of X, and the arrows into X and Y; no path is followed
        edges, hidden = [tuple(e) for e in gt["edges"]], set(gt["latent_nodes"])
        bad = v3.graph_descendants(edges, "X")
        into_x = {a for a, b in edges if b == "X"}
        into_y = {a for a, b in edges if b == "Y"} - {"X"}

        def flags(s):
            return s is not None and (
                len(s), bool(bad & s), into_x & into_y <= s, len(into_x - hidden - s),
                bool(s & into_x), bool(s & into_y))
        context = (bool(into_x & into_y & hidden), bool(into_x & hidden), flags(set()))
        sets = [gt["option_sets_canonical"][c] for c in r["choices"]]
        return [(context, flags(s if s is None else set(s))) for s in sets]
    if r["nivel"] == 4:     # how often each action was seen, and whether it was the last one
        seen = [o["action"] for o in gt["visible_rounds"]]
        return [(len(set(seen)), seen.count(c), c == seen[-1]) for c in _canonical(r)]
    return _canonical(r)


def _local_view(edges, latent, nodes):
    """Role of each variable around X and Y, plus the graph size; no other arrow is seen."""
    edges, latent = {tuple(e) for e in edges}, set(latent)
    below = v3.graph_descendants(list(edges), "X")
    roles = {v: (v in latent, (v, "X") in edges, (v, "Y") in edges, ("X", v) in edges, ("Y", v) in edges, v in below)
             for v in nodes if v not in ("X", "Y")}
    return roles, str((sorted(roles.values()), ("X", "Y") in edges, len(edges)))


def local_view(r):
    """Everything the matched groups of v3.1 hold constant (matched_graphs.py)."""
    gt = r["ground_truth"]
    if r["nivel"] == 2:
        dag = gt["full_dag"]
        _roles, view = _local_view(dag["edges"], dag["latent"], dag["nodes"])
        return [(view, k) for k in _ranks(r, lambda c: abs(float(c) - gt["naive_ate"]))]
    if r["nivel"] == 3:
        roles, view = _local_view(gt["edges"], gt["latent_nodes"], gt["nodes"])
        sets = [gt["option_sets_canonical"][c] for c in r["choices"]]
        shown = [None if s is None else sorted(str(roles.get(v, v)) for v in s) for s in sets]
        return [(view, str(sorted(map(str, shown))), str(s)) for s in shown]
    return surface(r)


def learned_table(exams, features):
    """Leave-one-exam-out accuracy per track of a lookup table over the features of each option."""
    counts = []
    for rows, feats in zip(exams, features):
        c = collections.Counter()
        for r, fs in zip(rows, feats):
            for f, choice in zip(fs, r["choices"]):
                c[(r["nivel"], f, "n")] += 1
                c[(r["nivel"], f, "ok")] += choice == r["answer"]
        counts.append(c)
    total, hits = sum(counts, collections.Counter()), collections.Counter()
    for rows, feats, own in zip(exams, features, counts):
        for r, fs in zip(rows, feats):
            rates = []
            for f in fs:
                ok, n = (total[(r["nivel"], f, k)] - own[(r["nivel"], f, k)] for k in ("ok", "n"))
                rates.append((ok + 1) / (n + 4))
            hits[r["nivel"]] += r["choices"][rates.index(max(rates))] == r["answer"]
    return {t: round(hits[t] / len(exams), 1) for t in range(1, 6)}


@functools.lru_cache(maxsize=None)
def _public_questions(name):
    return {(r["nivel"], _neutral(r)) for r in VERSIONS[name].build_benchmark()}


def _neutral(r):
    """Question text with canary names undone."""
    text = v31.prompt_body(r)
    for canonical, shown in (r["ground_truth"].get("canary_alias") or {}).items():
        text = text.replace(shown, canonical)
    return text


def public_overlap(mod, rows):
    """Items per track whose question already has a public answer."""
    public = _public_questions(next(k for k, m in VERSIONS.items() if m is mod))
    return {t: sum((t, _neutral(r)) in public for r in rows if r["nivel"] == t) for t in range(1, 6)}


def crack_seed(exam_prompts, candidates):
    """Recover the secret seed from one Level-5 token shown in the exam."""
    tokens = {p.split('universe_id = "')[1][:16] for p in exam_prompts if 'universe_id = "' in p}
    suffix = "|" + v3.hkey("v3probe", 0, 0)
    for s in candidates:
        if hashlib.sha256(("v3-probe-token|%d%s" % (s, suffix)).encode()).hexdigest()[:16] in tokens:
            return s
    return None


TABLES = {"options only: learned table": options_only, "surface features: learned table": surface,
          "local view: learned table": local_view}


def _exam(job):
    """One exam reduced to what the audit needs: (rule hits, overlap, features per table)."""
    name, base, i = job
    # Fixed 256-bit seeds: reproducible, and never used for a real exam.
    rows = VERSIONS[name].build_benchmark(int(v3.hkey("audit", base, i), 16), "private")
    hits = {(t, label): sum(fn(r) == r["answer"] for r in rows if r["nivel"] == t)
            for t in ATTACKS for label, fn in ATTACKS[t].items()}
    slim = [{"nivel": r["nivel"], "choices": r["choices"], "answer": r["answer"]} for r in rows]
    return hits, public_overlap(VERSIONS[name], rows), slim, {k: [fn(r) for r in rows] for k, fn in TABLES.items()}


def run(n_seeds=10, base=0, workers=None):
    jobs = [(name, base, i) for name in VERSIONS for i in range(n_seeds)]
    if "fork" in multiprocessing.get_all_start_methods():
        with concurrent.futures.ProcessPoolExecutor(
                workers or min(4, os.cpu_count() or 1), multiprocessing.get_context("fork")) as pool:
            done = list(pool.map(_exam, jobs))
    else:                                       # Windows would import the calling script again
        done = [_exam(job) for job in jobs]
    out = {}
    for v, name in enumerate(VERSIONS):
        part = done[v * n_seeds:(v + 1) * n_seeds]
        attacks = {"T%d %s" % k: round(sum(p[0][k] for p in part) / n_seeds, 1) for k in part[0][0]}
        for label in TABLES:
            for track, pct in learned_table([p[2] for p in part], [p[3][label] for p in part]).items():
                if track in (2, 3) or not label.startswith("local view"):
                    attacks["T%d %s" % (track, label)] = pct
        out[name] = {"attacks": attacks, "public_overlap": {
            "T%d" % t: round(sum(p[1][t] for p in part) / n_seeds, 1) for t in range(1, 6)}}
    return out


def crack_demo():
    secret = random.Random(7).randrange(20260101, 20261231)
    prompts = [r["prompt"] for r in v3.build_benchmark(secret, "private")]
    t0 = time.perf_counter()
    found = crack_seed(prompts, range(20260101, 20261231))
    return {"secret_like_a_date": secret, "recovered": found, "seconds": round(time.perf_counter() - t0, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    res = run(a.seeds)
    print("%-44s %8s %8s   (%% correct, 25 = chance)" % ("attack", "v3", "v3.1"))
    for k in sorted(res["v3"]["attacks"]):
        print("%-44s %8.1f %8.1f" % (k, res["v3"]["attacks"][k], res["v3.1"]["attacks"][k]))
    for t in res["v3"]["public_overlap"]:
        print("%-44s %8.1f %8.1f" % (t + " questions already public", res["v3"]["public_overlap"][t],
                                     res["v3.1"]["public_overlap"][t]))
    demo = crack_demo()
    print("weak seed recovered from the exam alone:", demo)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
