"""External-audit shortcut regression checks (2026-12-20 findings).

Reproduces the option-only shortcut on the frozen legacy v2.0 Level 4 and
verifies that the corrected v2.1 option design blocks it and other simple
option-only heuristics. Also reports Level 3 non-identifiability witnesses and
the answer-masked/dev overlap (the masked copy is NOT a held-out split).

Usage:
  python benchmark/audit_shortcuts.py
  python benchmark/audit_shortcuts.py --json benchmark/audit_v21_report.json
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
sys.path.insert(0, str(ROOT / "codigo"))
sys.path.insert(0, str(BENCH))
from core import meta_qsd as mq  # noqa: E402
import probe_universe as pu  # noqa: E402


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load(name):
    return [json.loads(l) for l in (BENCH / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def parse_option(c: str):
    m = re.match(r"^(\d+);\s*(.+)$", c)
    return (int(m.group(1)), m.group(2)) if m else None


def h_no_event(choices):
    return next((c for c in choices if parse_option(c) is None), choices[0])


def h_old_rule(choices):
    """Legacy shortcut reported by the external audit: prefer a no-date option;
    otherwise pick the year that appears twice and the most repeated strategy."""
    nod = [c for c in choices if parse_option(c) is None]
    if nod:
        return nod[0]
    parsed = [parse_option(c) for c in choices]
    ys = [p[0] for p in parsed if p]
    yc = collections.Counter(ys)
    rep = [y for y, n in yc.items() if n == 2]
    cand = [c for c, p in zip(choices, parsed) if p and p[0] in rep] or list(choices)
    sc = collections.Counter(p[1] for p in parsed if p)
    top = sc.most_common(1)[0][0] if sc else None
    for c in cand:
        p = parse_option(c)
        if p and p[1] == top and (not rep or p[0] in rep):
            return c
    return cand[0]


def h_most_strategy(choices):
    sc = collections.Counter(parse_option(c)[1] for c in choices if parse_option(c))
    if not sc:
        return choices[0]
    top = sc.most_common(1)[0][0]
    return next(c for c in choices if parse_option(c) and parse_option(c)[1] == top)


def h_least_strategy(choices):
    sc = collections.Counter(parse_option(c)[1] for c in choices if parse_option(c))
    if not sc:
        return choices[0]
    low = sorted(sc.items(), key=lambda kv: (kv[1], kv[0]))[0][0]
    return next(c for c in choices if parse_option(c) and parse_option(c)[1] == low)


def h_dated_first(choices):
    return next((c for c in choices if parse_option(c)), choices[0])


def h_dated_last(choices):
    return next((c for c in reversed(choices) if parse_option(c)), choices[0])


def h_first(choices):
    return choices[0]


def h_last(choices):
    return choices[-1]


HEURISTICS = {
    "no_event_option": h_no_event,
    "old_repeated_year_most_strategy": h_old_rule,
    "most_common_strategy": h_most_strategy,
    "least_common_strategy": h_least_strategy,
    "dated_first": h_dated_first,
    "dated_last": h_dated_last,
    "first_option": h_first,
    "last_option": h_last,
}


def l4_heuristic_report(rows):
    l4 = [r for r in rows if int(r["nivel"]) == 4]
    out = {}
    for name, fn in HEURISTICS.items():
        ok = sum(1 for r in l4 if fn(r["choices"]) == r["answer"])
        can = sum(1 for r in l4 if r.get("is_canary") and fn(r["choices"]) == r["answer"])
        out[name] = {"correct": ok, "n": len(l4), "accuracy": round(ok / max(1, len(l4)), 4),
                     "canary_correct": can, "canary_n": sum(1 for r in l4 if r.get("is_canary"))}
    return out


def l3_undetermined(rows):
    """Items where a second law fits every observation and gives another answer (lower bound)."""
    from generadores_niveles import _l3_witness
    gts = [r["ground_truth"] for r in rows if int(r["nivel"]) == 3]
    return sum(_l3_witness(g["rules"], g["observations"], g["scenarios"], g["winner"]) is not None for g in gts)


def l3_ambiguity_report(rows):
    l3 = [r for r in rows if int(r["nivel"]) == 3]
    bad, ambiguous = 0, 0
    for r in l3:
        gt = r["ground_truth"]
        w = gt.get("ambiguity_witness")
        if not w:
            if not gt.get("identifiable") or r["answer"] != gt["winner"]:
                bad += 1
            continue
        ambiguous += 1
        rules = copy.deepcopy(gt["rules"])
        rules["terms"][w["term_index"]]["weight"] = w["alternative_weight"]
        rules["meta"]["a"] = w["alternative_meta_a"]
        fits = all(abs(round(mq.evaluate(rules, o["factores"])["p"], 6) - o["p"]) <= 2e-6
                   for o in gt["observations"])
        ps = [mq.evaluate(rules, f)["p"] for f in gt["scenarios"]]
        alt_win = "escenario_%d" % (ps.index(max(ps)) + 1)
        if not fits or alt_win != w["alternative_winner"] or r["answer"] != "no_alcanza_la_informacion":
            bad += 1
    return {"n": len(l3), "identifiable": len(l3) - ambiguous, "ambiguous_not_identifiable": ambiguous,
            "ambiguity_rate": round(ambiguous / max(1, len(l3)), 4),
            "no_info_answers": sum(1 for r in l3 if r["answer"] == "no_alcanza_la_informacion"),
            "invalid": bad}


def option_baselines_report(rows):
    """Simple option-only baselines per level (first/last/longest/shortest)."""
    heur = {
        "first_option": lambda r: r["choices"][0],
        "last_option": lambda r: r["choices"][-1],
        "longest_option": lambda r: max(r["choices"], key=lambda c: len(c)),
        "shortest_option": lambda r: min(r["choices"], key=lambda c: len(c)),
    }
    out = {}
    for lvl in range(1, 6):
        rs = [r for r in rows if int(r.get("nivel", 0)) == lvl]
        if not rs:
            continue
        out[str(lvl)] = {name: round(sum(1 for r in rs if fn(r) == r["answer"]) / len(rs), 4)
                         for name, fn in heur.items()}
    return out


def l5_token_report(rows):
    """Attack: map prompt universe_id through the public legacy base->token function
    and answer the matching base (falling back to the first option)."""
    l5 = [r for r in rows if int(r.get("nivel", 0)) == 5]
    tok2base = {pu.universe_token(b): b for b in pu.BASES}
    matches, ok, ok_non, n_non, ok_can, n_can = 0, 0, 0, 0, 0, 0
    for r in l5:
        m = re.search(r'universe_id = "([0-9a-f]+)"', r.get("prompt", ""))
        tok = m.group(1) if m else ""
        base = tok2base.get(tok)
        if base is not None:
            matches += 1
        pred = base if base in r["choices"] else r["choices"][0]
        hit = (pred == r["answer"])
        ok += hit
        if r.get("is_canary"):
            n_can += 1
            ok_can += hit
        else:
            n_non += 1
            ok_non += hit
    n = len(l5)
    return {"n": n, "legacy_token_matches": matches,
            "correct": ok, "accuracy": round(ok / max(1, n), 4),
            "non_canary_correct": ok_non, "non_canary_n": n_non,
            "non_canary_accuracy": round(ok_non / max(1, n_non), 4),
            "canary_correct": ok_can, "canary_n": n_can,
            "canary_accuracy": round(ok_can / max(1, n_can), 4)}


def l5_design_stats(rows):
    l5 = [r for r in rows if int(r.get("nivel", 0)) == 5]
    laws, tokens = set(), set()
    legacy_matches, non_symmetric = 0, 0
    for r in l5:
        gt = r.get("ground_truth") or {}
        if gt.get("probe_version") == "v2.2":
            laws.add(canon(gt.get("probe_law")))
            tokens.add(gt.get("universe_id"))
            if gt.get("universe_id") in {pu.universe_token(b) for b in pu.BASES}:
                legacy_matches += 1
            if not pu.verify_baseline_symmetric_v22(gt.get("probe_law")):
                non_symmetric += 1
    return {"n": len(l5), "unique_laws": len(laws), "unique_tokens": len(tokens),
            "legacy_token_formula_matches": legacy_matches,
            "non_symmetric_baselines": non_symmetric}


def masked_overlap_report(dev_rows, masked_rows):
    return {
        "dev_n": len(dev_rows), "masked_n": len(masked_rows),
        "same_ids": dev_rows and masked_rows and [r["id"] for r in dev_rows] == [r["id"] for r in masked_rows],
        "same_prompts": dev_rows and masked_rows and [r["prompt"] for r in dev_rows] == [r["prompt"] for r in masked_rows],
        "same_choices": dev_rows and masked_rows and [r["choices"] for r in dev_rows] == [r["choices"] for r in masked_rows],
        "is_answer_masked_copy": True,
        "is_held_out": False,
    }


def build_report():
    v20 = load("causal_bench_v2_500.jsonl")
    v21 = load("causal_bench_v2_1_500.jsonl")
    m20 = load("causal_bench_v2_500_answer_masked.jsonl")
    m21 = load("causal_bench_v2_1_500_answer_masked.jsonl")
    v22_path = BENCH / "causal_bench_v2_2_500.jsonl"
    v22 = load("causal_bench_v2_2_500.jsonl") if v22_path.exists() else []
    return {
        "audit_date": "2026-12-20",
        "summary": ("External audit findings reproduced on frozen v2.0 and fixed in v2.1: "
                    "v2.0 Level 4 option-only shortcut reached 100/100; v2.1 option-only heuristics "
                    "are at chance. v2.1 Level 3 adds explicit no_alcanza_la_informacion with "
                    "witness pairs; the answer-masked files are the same questions as public dev, "
                    "NOT held-out."),
        "v2_0_legacy": {
            "l4_option_only": l4_heuristic_report(v20),
            "l3_undetermined_items": l3_undetermined(v20),
            "masked_overlap": masked_overlap_report(v20, m20),
            "note": "v2.0 is frozen as legacy: do not use for new rankings; use v2.1 or fresh private exams.",
        },
        "v2_1_corrected": {
            "sha256_dev": __import__("hashlib").sha256((BENCH / "causal_bench_v2_1_500.jsonl").read_bytes()).hexdigest(),
            "l4_option_only": l4_heuristic_report(v21),
            "l3_ambiguity": l3_ambiguity_report(v21),
            "l5_token_lookup": l5_token_report(v21),
            "masked_overlap": masked_overlap_report(v21, m21),
            "note": ("v2.1 fixes option symmetry in Level 4 and makes non-identifiability an explicit "
                     "answer in Level 3. Superseded by v2.2: its Level-5 token is still derivable from "
                     "the hidden base with the public legacy token function (85/85 non-canary L5 items "
                     "solved by token lookup)."),
        },
        "v2_2_corrected": {
            "sha256_dev": (__import__("hashlib").sha256(v22_path.read_bytes()).hexdigest() if v22 else ""),
            "l4_option_only": l4_heuristic_report(v22),
            "l3_ambiguity": l3_ambiguity_report(v22),
            "l5_token_lookup": l5_token_report(v22),
            "l5_design": l5_design_stats(v22),
            "option_baselines": option_baselines_report(v22),
            "masked_overlap": (masked_overlap_report(v22, load("causal_bench_v2_2_500_answer_masked.jsonl"))
                               if (BENCH / "causal_bench_v2_2_500_answer_masked.jsonl").exists() else {}),
            "note": ("v2.2 keeps the v2.1 Level-3/Level-4 fixes and hardens Level 5: unique laws, "
                     "opaque tokens, probe values restricted to [0.15,0.85] (value=0 rejected) and "
                     "information-gain experiment quality. Legacy token lookup falls to chance."),
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rep = build_report()
    if a.json:
        Path(a.json).write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("AUDIT SHORTCUTS REPORT")
    print(" v2.0 legacy L3 items not determined by the observations (no abstention offered):",
          rep["v2_0_legacy"]["l3_undetermined_items"])
    print(" v2.0 legacy L4 option-only:", {k: v["accuracy"] for k, v in rep["v2_0_legacy"]["l4_option_only"].items()})
    print(" v2.1 corrected L4 option-only:", {k: v["accuracy"] for k, v in rep["v2_1_corrected"]["l4_option_only"].items()})
    print(" v2.1 corrected L3 ambiguity:", rep["v2_1_corrected"]["l3_ambiguity"])
    print(" v2.1 L5 legacy token lookup:", rep["v2_1_corrected"]["l5_token_lookup"])
    if rep.get("v2_2_corrected", {}).get("sha256_dev"):
        print(" v2.2 corrupted L4 option-only:", {k: v["accuracy"] for k, v in rep["v2_2_corrected"]["l4_option_only"].items()})
        print(" v2.2 L3 ambiguity:", rep["v2_2_corrected"]["l3_ambiguity"])
        print(" v2.2 L5 legacy token lookup:", rep["v2_2_corrected"]["l5_token_lookup"])
        print(" v2.2 L5 design:", rep["v2_2_corrected"]["l5_design"])
    print(" answer-masked overlap v2.0/v2.1:",
          rep["v2_0_legacy"]["masked_overlap"]["same_ids"], rep["v2_1_corrected"]["masked_overlap"]["same_ids"],
          "(same 500 questions; NOT held-out)")
    print(" v2.1 sha256 dev:", rep["v2_1_corrected"]["sha256_dev"][:16])
    if rep.get("v2_2_corrected", {}).get("sha256_dev"):
        print(" v2.2 sha256 dev:", rep["v2_2_corrected"]["sha256_dev"][:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
