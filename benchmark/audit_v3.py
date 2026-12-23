"""Shortcut and leakage audit for NEXUS-CausalBench v3 and v3.1 private exams.

Each attack answers without doing the intended reasoning. Scores are averaged over
several random secret seeds, because one exam has only 100 items per track.

  python benchmark/audit_v3.py            # table for both versions
  python benchmark/audit_v3.py --json F   # also write the numbers
"""
from __future__ import annotations

import argparse
import hashlib
import json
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
        "adjust for direct common causes": adj_common_causes},
    4: {"copy action seen at same risk": obs_same_risk,
        "copy last visible action": obs_last},
    1: {"first option": always_first},
    5: {"first option (no probes)": always_first},
}


def public_overlap(mod, rows):
    """Items per track whose question already has a public answer (canary names undone)."""
    def norm(r):
        text = v31.prompt_body(r)
        for canonical, shown in (r["ground_truth"].get("canary_alias") or {}).items():
            text = text.replace(shown, canonical)
        return text
    public = {(r["nivel"], norm(r)) for r in mod.build_benchmark()}
    return {t: sum((t, norm(r)) in public for r in rows if r["nivel"] == t) for t in range(1, 6)}


def crack_seed(exam_prompts, candidates):
    """Recover the secret seed from one Level-5 token shown in the exam."""
    tokens = {p.split('universe_id = "')[1][:16] for p in exam_prompts if 'universe_id = "' in p}
    suffix = "|" + v3.hkey("v3probe", 0, 0)
    for s in candidates:
        if hashlib.sha256(("v3-probe-token|%d%s" % (s, suffix)).encode()).hexdigest()[:16] in tokens:
            return s
    return None


def run(n_seeds=10, base=0):
    out = {}
    for name, mod in VERSIONS.items():
        # Fixed 256-bit seeds: reproducible, and never used for a real exam.
        exams = [mod.build_benchmark(int(v3.hkey("audit", base, i), 16), "private") for i in range(n_seeds)]
        res = {"attacks": {}, "public_overlap": {}}
        for track in sorted(ATTACKS):
            for label, fn in ATTACKS[track].items():
                hits = [sum(fn(r) == r["answer"] for r in rows if r["nivel"] == track) for rows in exams]
                res["attacks"]["T%d %s" % (track, label)] = round(sum(hits) / len(hits), 1)
        overlaps = [public_overlap(mod, rows) for rows in exams]
        for t in range(1, 6):
            res["public_overlap"]["T%d" % t] = round(sum(o[t] for o in overlaps) / n_seeds, 1)
        out[name] = res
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
    for k in res["v3"]["attacks"]:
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
