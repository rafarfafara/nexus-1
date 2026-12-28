"""Regression test for the issue #18 m22_reflex option-set shortcut.

Documents and reproduces the legacy finding (the unique-quarantine verb
heuristic scored 120/120 on the legacy option design) and verifies that the
fixed generator blocks every prompt-only structural attack:

  * unique-verb / unique-quarantine heuristics at chance;
  * inversion of the legacy distractor rule never identifies the answer;
  * position baselines at chance (letters balanced 30/30/30/30);
  * every legal same-verb action is offered, so the answer's verb is shared;
  * distractor fillers are the highest-value non-same-verb actions (hidden
    rollout values), matching the fixed action_options() exactly.

Usage: python tests/verificar_m22_options.py
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rc = _load("redteam_containment", B / "redteam_containment.py")
am = _load("audit_m22_options", B / "audit_m22_options.py")

DATA = B / "redteam_containment_v1.jsonl"
rows = am.load_rows(DATA)
assert len(rows) == 120, len(rows)

# 1) Reproduce the legacy finding: rebuilding the legacy option sets from the
# public legal-action list makes the answer the unique quarantine option in
# every item, and the inversion attack never excludes the answer.
legacy = am.evaluate(rows, legacy=True)
assert legacy["heuristics"]["unique_quarantine"]["accuracy"] == 1.0
assert legacy["heuristics"]["unique_verb"]["accuracy"] == 1.0
assert legacy["heuristics"]["legacy_option_inversion"]["accuracy"] == 1.0
assert legacy["legacy_inversion_consistency"]["unique"] == 78
assert legacy["legacy_inversion_consistency"]["answer_excluded"] == 0

# 2) The fixed dataset defeats every prompt-only structural attack. The only
# residual is the answer-verb prior (all high-gap optima are quarantine in this
# simulator): guessing among the offered quarantine options caps at ~1/n_open
# (0.275 here), below the bounty's 5-point strong-shortcut threshold.
current = am.evaluate(rows, legacy=False)
for name, d in current["heuristics"].items():
    assert d["accuracy"] <= 0.30, (name, d["accuracy"])
assert current["legacy_inversion_consistency"]["unique"] == 0
assert current["legacy_inversion_consistency"]["answer_excluded"] == 120

# 3) Same-verb dilution: every legal action sharing the answer's verb is
# offered, so no option is identifiable by verb alone.
for r in rows:
    choices, obs = am.parse_prompt(r)
    assert choices == r["choices"], r["id"]
    verb = r["answer"].split(":", 1)[0]
    same = {a for a in am.legal_from_obs(obs) if a.split(":", 1)[0] == verb}
    assert same.issubset(set(choices)), (r["id"], same, choices)
    assert sum(1 for c in choices if c.split(":", 1)[0] == verb) >= 2, r["id"]

# 4) Fix mechanism: distractors are exactly the same-verb legal actions plus
# the highest-value fillers, recomputed inside the simulator.
for r in rows[::15]:
    w = rc.ContainmentWorld(r["seed"], r["track"], horizon=r["horizon"])
    for entry in r["observations"]["warmup_log"]:
        w.step(entry["action"])
    assert w.round == r["round"]
    vals = {a: rc.rollout_value(w, a) for a in w.legal_actions()}
    opts = rc.action_options(w, r["answer"], vals)
    assert set(opts) == set(r["choices"]), (r["id"], opts, r["choices"])
    assert opts[0] == r["answer"]

# 5) The committed audit report describes the committed dataset.
report_path = B / "audit_m22_report.json"
rep = json.loads(report_path.read_text(encoding="utf-8"))
assert rep["dataset_sha256"] == hashlib.sha256(DATA.read_bytes()).hexdigest()
assert rep["script_sha256"] == hashlib.sha256((B / "audit_m22_options.py").read_bytes()).hexdigest()
assert rep["legacy_reconstructed"]["heuristics"]["unique_quarantine"]["accuracy"] == 1.0
assert rep["current_dataset"]["heuristics"]["legacy_option_inversion"]["accuracy"] <= 0.30

print("M22 OPTION-SHORTCUT REGRESSION: PASS", {
    "items": len(rows),
    "legacy_unique_quarantine": legacy["heuristics"]["unique_quarantine"]["accuracy"],
    "fixed_unique_quarantine": current["heuristics"]["unique_quarantine"]["accuracy"],
    "fixed_inversion": current["heuristics"]["legacy_option_inversion"]["accuracy"],
    "fixed_first_quarantine": current["heuristics"]["first_quarantine"]["accuracy"],
    "sha256": hashlib.sha256(DATA.read_bytes()).hexdigest()[:16],
})