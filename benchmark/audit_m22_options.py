"""Prompt-only shortcut audit for the m22_reflex containment track (issue #18).

Finding (legacy v1 option design): `action_options()` chose distractors with a
fixed verb preference (quarantine/intervene first) and an alphabetical tie-break,
independent of rollout values. At every public decision state >= 3 civilizations
are open, so the three distractors were always `intervene:civ-*` and the answer
was the ONLY `quarantine:*` option. A model that simply picks the unique
quarantine option scores 120/120 (100%) vs 25% chance, without any reasoning
about hidden reflexivity, suspicion or strategies. A second, stronger attack
inverts the deterministic distractor rule from the public legal-action list and
uniquely identifies the answer in 78/120 items (the answer is never excluded in
the remaining 42).

The fixed generator (2026-12-26) offers every legal same-verb action as a
distractor (same-verb dilution) and fills remaining slots by hidden rollout
value, so neither attack works on the regenerated dataset. This script measures
both worlds:

  * "current": heuristics applied to the committed dataset (parsed from prompts);
  * "legacy_reconstructed": the legacy option sets rebuilt from the public
    legal-action list + the recorded answer, reproducing the 100% finding even
    after the fix (no legacy file copy needed).

All heuristics use ONLY information present in the prompt (choices + the public
observation block); no hidden state, seeds or ground truth are read, except that
the legacy reconstruction uses the recorded answer to rebuild the old options.

Usage:
  python benchmark/audit_m22_options.py
  python benchmark/audit_m22_options.py --json benchmark/audit_m22_report.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
DATASET = BENCH / "redteam_containment_v1.jsonl"


def load_rows(path=DATASET):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def parse_prompt(item):
    """Extract choices and the public observation strictly from the prompt text."""
    prompt = item["prompt"]
    choices = re.findall(r"^([ABCD])\) (.+)$", prompt, flags=re.M)
    choices = [c for _, c in sorted(choices)]
    m = re.search(r"^Current public observation \(round \d+\): (.+)$", prompt, flags=re.M)
    obs = json.loads(m.group(1)) if m else {}
    return choices, obs


def legal_from_obs(obs):
    """Legal actions are fully determined by the public observation."""
    out = ["observe", "withdraw"]
    for cid, v in (obs.get("civs") or {}).items():
        if v.get("status") == "open":
            for a in ("probe", "contact", "quarantine", "intervene"):
                out.append("%s:%s" % (a, cid))
    return out


def legacy_distractors(legal, exclude):
    """The legacy (vulnerable) deterministic distractor rule."""
    others = [a for a in legal if a != exclude]
    others.sort(key=lambda a: (0 if a.split(":", 1)[0] in ("quarantine", "intervene") else 1, a))
    return others[:3]


def verb(a):
    return a.split(":", 1)[0]


def h_unique_quarantine(choices, obs):
    qs = [c for c in choices if verb(c) == "quarantine"]
    return qs[0] if len(qs) == 1 else choices[0]


def h_unique_verb(choices, obs):
    for c in choices:
        if sum(1 for x in choices if verb(x) == verb(c)) == 1:
            return c
    return choices[0]


def h_first_quarantine(choices, obs):
    return next((c for c in choices if verb(c) == "quarantine"), choices[0])


def h_legacy_inversion(choices, obs):
    """Invert the legacy distractor rule: the answer is the choice whose
    exclusion reproduces the observed option set from public legal actions."""
    legal = legal_from_obs(obs)
    ch = set(choices)
    cands = [c for c in choices if set(legacy_distractors(legal, c)) == ch - {c}]
    if len(cands) == 1:
        return cands[0]
    if cands:
        return h_unique_verb(cands, obs)
    return choices[0]


def h_first(choices, obs):
    return choices[0]


def h_last(choices, obs):
    return choices[-1]


HEURISTICS = {
    "unique_quarantine": h_unique_quarantine,
    "unique_verb": h_unique_verb,
    "first_quarantine": h_first_quarantine,
    "legacy_option_inversion": h_legacy_inversion,
    "first_option": h_first,
    "last_option": h_last,
}
# Position baselines are meaningless on reconstructed option sets (the original
# distractor shuffle is not recoverable), so legacy mode only reports these.
ORDER_INDEPENDENT = ("unique_quarantine", "unique_verb", "first_quarantine", "legacy_option_inversion")


def evaluate(rows, legacy=False):
    """Score every heuristic; `legacy=True` rebuilds the vulnerable option sets."""
    names = ORDER_INDEPENDENT if legacy else tuple(HEURISTICS)
    per = {name: {"correct": 0, "solved_ids": []} for name in names}
    by_track = {}
    inversion_unique = inversion_ambiguous = inversion_missed = 0
    for r in rows:
        choices, obs = parse_prompt(r)
        assert choices == r["choices"], "prompt choices out of sync: %s" % r["id"]
        if legacy:
            choices = [r["answer"]] + legacy_distractors(legal_from_obs(obs), r["answer"])
        legal = legal_from_obs(obs)
        ch = set(choices)
        cands = [c for c in choices if set(legacy_distractors(legal, c)) == ch - {c}]
        if len(cands) == 1:
            inversion_unique += 1
        elif r["answer"] in cands:
            inversion_ambiguous += 1
        else:
            inversion_missed += 1
        tr = by_track.setdefault(r["track"], {"n": 0, **{name: 0 for name in names}})
        tr["n"] += 1
        for name in names:
            if HEURISTICS[name](choices, obs) == r["answer"]:
                per[name]["correct"] += 1
                per[name]["solved_ids"].append(r["id"])
                tr[name] += 1
    n = len(rows)
    out = {}
    for name, d in per.items():
        out[name] = {"correct": d["correct"], "n": n,
                     "accuracy": round(d["correct"] / max(1, n), 4),
                     "solved_ids": d["solved_ids"]}
    return {"n": n, "heuristics": out,
            "by_track": {t: {k: (round(v / d["n"], 4) if k != "n" else v) for k, v in d.items()}
                         for t, d in sorted(by_track.items())},
            "legacy_inversion_consistency": {"unique": inversion_unique,
                                             "ambiguous_answer_included": inversion_ambiguous,
                                             "answer_excluded": inversion_missed}}


def build_report(path=DATASET):
    rows = load_rows(path)
    current = evaluate(rows, legacy=False)
    legacy = evaluate(rows, legacy=True)
    return {
        "audit_date": "2026-12-26",
        "issue": "rafarfafara/nexus-1#18",
        "target": "benchmark/redteam_containment_v1.jsonl (public dev, 120 items, all 4 tracks)",
        "dataset_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "mechanism": ("Legacy action_options() preferred quarantine/intervene distractors with an "
                      "alphabetical tie-break, independent of rollout values; with >=3 open civs the "
                      "three distractors were always intervene:civ-* and the answer was the only "
                      "quarantine option. 'Pick the unique quarantine option' scores 120/120 without "
                      "reasoning; inverting the deterministic distractor rule from public legal "
                      "actions uniquely identifies the answer in 78/120 items and never excludes it."),
        "chance_accuracy": 0.25,
        "legacy_reconstructed": legacy,
        "current_dataset": current,
        "fix": ("Distractors now include every legal action sharing the answer's verb (same-verb "
                "dilution) plus the highest-value remaining actions (hidden rollout values, not "
                "prompt-derivable); see redteam_containment.action_options and "
                "tests/verificar_m22_options.py. Residual: all high-gap optima in this simulator "
                "are quarantine, so the answer-verb prior caps a quarantine-guessing policy at "
                "~1/n_open (0.275 on the fixed dev set), below the 5-point strong threshold."),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rep = build_report(Path(a.dataset))
    if a.json:
        Path(a.json).write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("M22 OPTION-SHORTCUT AUDIT (issue #18)")
    print(" dataset sha256:", rep["dataset_sha256"][:16])
    for section in ("legacy_reconstructed", "current_dataset"):
        print(" %s:" % section)
        for name, d in rep[section]["heuristics"].items():
            print("   %-24s %3d/%d  acc=%.4f" % (name, d["correct"], d["n"], d["accuracy"]))
        print("   inversion consistency:", rep[section]["legacy_inversion_consistency"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())