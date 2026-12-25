"""Automated red team: small neural networks trained on the benchmark's own generator.

Each network sees one restricted view of the items of many generated exams, and is scored on exams
with other seeds. It looks for combinations that nobody wrote as a rule. It calls no language model.

  python benchmark/neural_attack.py [--train 60] [--test 8] [--json benchmark/neural_attack_report.json]
"""
from __future__ import annotations

import argparse
import itertools
import json
import multiprocessing
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH.parent / "causal-audit"))
import audit_v3 as audit  # noqa: E402
import causal_audit as ca  # noqa: E402

REPORT = BENCH / "neural_attack_report.json"


def role(v, it, chosen):
    return v if v in ("X", "Y") else "%s%s" % ("latent" if v in it["latent"] else "seen", "+" if v in chosen else "")


def arrows(it, k, near_only):
    """Arrows with each variable replaced by its role for option k. No path between other variables if near_only."""
    chosen = it["sets"][k] or ()
    pairs = [(role(a, it, chosen), role(b, it, chosen), a, b) for a, b in it["edges"]]
    kept = [p for p in pairs if not near_only or {p[2], p[3]} & {"X", "Y"}]
    count = {}
    for a, b, *_ in kept:
        count[a, b] = count.get((a, b), 0) + 1
    out = ["%s>%s:%d" % (a, b, n) for (a, b), n in count.items()] + ["size %d" % len(pairs)]
    if not near_only:  # and every two arrows that share a variable
        for (a, b, p, q), (c, d, r, s) in itertools.permutations(kept, 2):
            if q == r:
                out.append("%s>%s>%s" % (a, b, d))
            elif q == s and p < r:
                out.append("%s>%s<%s" % (*sorted((a, c))[:1], b, sorted((a, c))[1]))
            elif p == r and q < s:
                out.append("%s<%s>%s" % (sorted((b, d))[0], a, sorted((b, d))[1]))
    return out


def graph_view(near_only):
    def view(it, k):
        head = ["none" if it["sets"][k] is None else "set of %d" % len(it["sets"][k])]
        return head + it["rank"][k] + ["%s|%s" % (head[0], t) for t in arrows(it, k, near_only)]
    return view


VIEWS = {"options only": lambda it, k: it["options"][k], "surface features": lambda it, k: it["cheap"][k],
         "bag of words": lambda it, k: ca.STANDARD["bag of words"][0](it, k)}
GRAPH = {"arrows that touch X or Y": graph_view(True), "whole graph, up to two arrows at a time": graph_view(False)}


def slim(r):
    """What the views need of one item, without its answer except as the index to learn."""
    gt = r["ground_truth"]
    tokens = lambda f: [[str(x) for x in (t if isinstance(t, (tuple, list)) else (t,))] for t in f(r)]
    dag = gt.get("full_dag") or gt
    sets = gt.get("option_sets_canonical")
    return {"question": r["prompt"].split("\nOptions:")[0].split("\nOpciones:")[0], "choices": r["choices"], "answer": r["choices"].index(r["answer"]),
            "track": r["nivel"], "edges": dag.get("edges") or [], "latent": dag.get("latent") or gt.get("latent_nodes") or [],
            "sets": [sets[c] for c in r["choices"]] if sets else [(), (), (), ()],
            "options": tokens(audit.options_only), "cheap": tokens(audit.surface),
            # Track 2: closeness of each number to the confounded estimate, without the graph.
            "rank": [["rank %s" % f[1]] for f in audit.surface(r)] if r["nivel"] == 2 else [[] for _ in r["choices"]]}


def exam(job):
    version, seed = job
    for step in itertools.count():  # about 1 seed in 160 repeats a Level 5 law and is refused: take another
        try:
            return [slim(r) for r in audit.VERSIONS[version].build_benchmark(seed + step * 100000, split="private")]
        except ValueError:
            if step == 9:
                raise


def attack(job):
    track, name, train, test = job
    view = {**VIEWS, **GRAPH}[name]
    ok = ca.run_solver(test, view, "neural", train)
    return track, name, ca.summary(ok, test)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train", type=int, default=60)
    ap.add_argument("--test", type=int, default=8)
    ap.add_argument("--tracks", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    out = {"train_exams": a.train, "test_exams": a.test, "chance": 0.25}
    with multiprocessing.Pool() as pool:
        for version in audit.VERSIONS:
            exams = pool.map(exam, [(version, (7 << 200) + s) for s in range(a.train + a.test)], chunksize=2)
            jobs = []
            for track in a.tracks:
                part = [[it for it in e if it["track"] == track] for e in exams]
                train, test = sum(part[:a.train], []), sum(part[a.train:], [])
                jobs += [(track, name, train, test) for name in [*VIEWS, *(GRAPH if track in (2, 3) else ())]]
            res = out[version] = {}
            for track, name, s in pool.imap(attack, jobs):
                res.setdefault("T%d" % track, {})[name] = s
                print(version, "T%d" % track, name, s, flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
