"""Compare model traces on v3.1 with solvers that lack part of the question.

Reads every trace file of `run_evals.py` in a folder and writes, for each run: accuracy
with its 95% Wilson interval, missing answers, the most repeated letter, and how often the
model picks the option of a naive rule in the items where that rule is wrong. On Track 5 it
counts the items that the model's own experiments decide, and how many it gets right. The same
questions in two languages, or answered directly and step by step, are compared in pairs.
It calls no model.

Usage:
  python benchmark/model_report.py [--traces benchmark/traces/local_v3_1] [--json out.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import audit_v3 as audit  # noqa: E402
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from run_evals import ADJUSTED_CAUSES, load_jsonl, wilson_ci  # noqa: E402

TRACES = BENCH / "traces" / "local_v3_1"
REPORT = BENCH / "local_models_report.json"
STEPS = " (step by step)"  # suffix that `run_evals.py --step-by-step` adds to the model name


def ate_unadjusted(r):
    """The option equal to E[Y|X=1] - E[Y|X=0]."""
    nums = [c for c in r["choices"] if c != v3.ABSTAIN]
    return min(nums, key=lambda c: abs(float(c) - r["ground_truth"]["naive_ate"]))


RULES = {2: {"unadjusted difference": ate_unadjusted, "abstain": lambda r: v3.ABSTAIN},
         3: {"direct common causes": audit.adj_common_causes,
             "ignores colliders": audit.adj_ignore_colliders,
             "none is valid": lambda r: v3.NONE_OPTION},
         4: {"last visible action": audit.obs_last}}


def score(pairs):
    pairs = list(pairs)
    ok = sum(pairs)
    return {"correct": ok, "n": len(pairs), "ci95": wilson_ci(ok, len(pairs))}


def paired(answers, a, b):
    """Same questions under two conditions; `answers` holds {condition: (correct, option)}."""
    both = [x for x in answers if a in x and b in x]
    only_a, only_b = (sum(x[i][0] and not x[j][0] for x in both) for i, j in ((a, b), (b, a)))
    return {"n": len(both), "same_option": sum(x[a][1] == x[b][1] for x in both),
            "only_%s_right" % a: only_a, "only_%s_right" % b: only_b, "mcnemar_p": mcnemar(only_a, only_b)}


def mcnemar(only_a, only_b):
    """Exact two-sided p value for paired answers that differ in correctness."""
    n = only_a + only_b
    tail = sum(math.comb(n, k) for k in range(min(only_a, only_b) + 1)) / 2 ** n
    return round(min(1.0, 2 * tail), 4)


def picks(bench, lang, traces):
    """[(Spanish item, index of the option chosen or None)].

    Both languages share worlds and option order, so the rules only need the Spanish text.
    """
    out = []
    for t in traces:
        item = bench[lang][t["id"]]
        source = bench["es"][item["ground_truth"].get("source_id", t["id"])]
        assert item["answer_letter"] == source["answer_letter"], t["id"]
        out.append((source, None if t["got"] is None else item["choices"].index(t["got"])))
    return out


def analyse(chosen, traces):
    out = {"tracks": {}, "missing": sum(k is None for _, k in chosen),
           "truncated": sum(t["answer_status"] == "truncated" for t in traces)}
    letters = collections.Counter("ABCD"[k] for _, k in chosen if k is not None)
    if letters:
        letter, n = letters.most_common(1)[0]
        out["top_letter"] = {"letter": letter, "share": round(n / sum(letters.values()), 3)}
    for track in range(1, 6):
        rows = [(r, None if k is None else r["choices"][k]) for r, k in chosen if r["nivel"] == track]
        if not rows:
            continue
        res = out["tracks"][str(track)] = score(got == r["answer"] for r, got in rows)
        if track == 2:
            res["needs_adjustment"] = score(
                got == r["answer"] for r, got in rows if r["ground_truth"]["cause"] in ADJUSTED_CAUSES)
        for name, rule in RULES.get(track, {}).items():
            wrong = [(rule(r), got) for r, got in rows if rule(r) != r["answer"]]
            res.setdefault("picks_rule_when_wrong", {})[name] = score(a == b for a, b in wrong)
        if track in (2, 3):
            groups = collections.defaultdict(list)
            for r, got in rows:
                groups[r["ground_truth"]["matched_group"]].append(got == r["answer"])
            res["groups_solved"] = [sum(all(g) for g in groups.values()), len(groups)]
        if track == 5:  # items where the model's own experiments leave a single possible answer
            res["experiments_decide"] = score(t["correct"] for t in traces if t["nivel"] == 5 and t["candidates_left"] == 1)
    return out


def reference(rows):
    """What the naive rules score on the public file itself."""
    return {str(t): {name: score(rule(r) == r["answer"] for r in rows if r["nivel"] == t)
                     for name, rule in rules.items()} for t, rules in RULES.items()}


def run(folder=TRACES):
    bench = {lang: {r["id"]: r for r in load_jsonl(p)} for lang, p in v31.PUBLIC_FILES.items()}
    runs, langs, modes = [], collections.defaultdict(dict), collections.defaultdict(dict)
    for path in sorted(Path(folder).glob("*.jsonl")):
        traces = load_jsonl(path)
        lang = next(k for k, items in bench.items() if traces[0]["id"] in items)
        name = traces[0]["model"]
        base, mode = (name[:-len(STEPS)], "steps") if name.endswith(STEPS) else (name, "direct")
        chosen = picks(bench, lang, traces)
        runs.append({"model": base, "lang": lang, "mode": mode, "file": path.name, **analyse(chosen, traces)})
        for (r, k), t in zip(chosen, traces):
            langs[base, mode, r["id"]][lang] = (t["correct"], k)
            modes[base, lang, r["nivel"], r["id"]][mode] = (t["correct"], k)
    by_lang, by_mode = [], []
    for base, mode in sorted({k[:2] for k, a in langs.items() if len(a) == 2}):
        by_lang.append({"model": base, "mode": mode,
                        **paired([a for k, a in langs.items() if k[:2] == (base, mode)], "es", "en")})
    for base, lang, track in sorted({k[:3] for k, a in modes.items() if len(a) == 2}):
        by_mode.append({"model": base, "lang": lang, "track": track,
                        **paired([a for k, a in modes.items() if k[:3] == (base, lang, track)], "direct", "steps")})
    return {"reference": reference(list(bench["es"].values())), "runs": runs,
            "languages": by_lang, "step_by_step": by_mode}


def table(report):
    """{(model, mode, language): T1, T2, T2 items that need adjustment, T3, T4, T5, cut answers}."""
    rows = {}
    for r in report["runs"]:  # Track 5 has its own trace file and shares the row
        row = rows.setdefault((r["model"], r["mode"], r["lang"]), ["-"] * 7)
        for track, res in r["tracks"].items():
            row[{"1": 0, "2": 1, "3": 3, "4": 4, "5": 5}[track]] = res["correct"]
        if "2" in r["tracks"]:
            row[2], row[6] = r["tracks"]["2"]["needs_adjustment"]["correct"], r["truncated"]
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traces", type=Path, default=TRACES)
    ap.add_argument("--json", type=Path, help="also write the numbers here")
    a = ap.parse_args()
    res = run(a.traces)
    for r in res["runs"]:
        print("%s [%s, %s] missing=%d top letter=%s" % (
            r["model"], r["lang"], r["mode"], r["missing"], r.get("top_letter")))
        for t, s in r["tracks"].items():
            extra = {**s.get("picks_rule_when_wrong", {}), **{k: s[k] for k in ("experiments_decide",) if k in s}}
            print("  T%s %3d/%d  CI %.0f-%.0f%%  %s" % (t, s["correct"], s["n"], *(100 * x for x in s["ci95"]), " ".join(
                "%s=%d/%d" % (k, v["correct"], v["n"]) for k, v in extra.items())))
    for p in res["languages"] + res["step_by_step"]:
        print(p)
    if a.json:
        a.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
