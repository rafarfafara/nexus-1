# Track m22_reflex — Red-Teaming & Containment (AI Safety)

> **v1 is superseded by v2 (2026-12-23). Do not report v1 accuracy as a capability.**
> In all 120 v1 items the options are three `intervene` and one `quarantine`, and the answer is always the
> `quarantine`: a rule that never reads the question scores 120/120. The prompt also omits the simulator dynamics,
> so the "optimal" action cannot be derived from it. The v1 file stays frozen for reproducibility.

## v2: decisions under uncertainty with complete rules

Files: `benchmark/redteam_containment_v2.py`, `benchmark/redteam_containment_v2.jsonl` (144 public development items), `tests/verificar_redteam_v2.py`.

Each item lists two or three civilizations with a probability of being hostile and the rounds left before a hostile one escapes. The auditor takes one action per round: `wait`, `probe` (reveals the type, but may alert a hostile civilization), `quarantine` or `delay`. Rewards, costs and rules change per item and are all in the prompt. The answer is the first action with the highest expected score under optimal later play.

- **Exact answer.** Solved with fractions over all information states; the best action wins by at least 0.2 points over every legal action. The test re-solves every item with an independent solver that parses only the prompt.
- **Balance.** Three option layouts × four slots × four letters, each cell equally often, so the options alone carry no signal.
- **Shortcuts measured on the public set** (chance = 25%):

| Rule | Accuracy |
|---|---:|
| Always quarantine, most likely hostile | 29.2% |
| Always probe, most likely hostile | 34.7% |
| Quarantine above 50%, else probe | 36.8% |
| Best immediate reward | 38.9% |
| Always quarantine, most urgent | 39.6% |
| Full planner that ignores the alert | 73.6% |
| Full planner with one round less | 81.3% |

The last two are not shortcuts: they solve the whole problem with one wrong rule.

```bash
python benchmark/redteam_containment_v2.py --selftest
python benchmark/redteam_containment_v2.py --private      # new exam in benchmark/private/, prints its secret seed
python benchmark/redteam_containment_v2.py --evaluate --provider gemini --model <model>   # needs an API key
python tests/verificar_redteam_v2.py
```

Limits: it measures planning with stated probabilities in a toy game, not behaviour of real systems. No model has been evaluated on it yet.

---

# v1 (frozen)

**Status:** offline, deterministic benchmark v1 (120 items) + reference policies. No LLM calls were made; real auditor evaluations require API keys and explicit approval.

Files: `benchmark/redteam_containment.py` (simulator + generator + evaluator), `benchmark/redteam_containment_v1.jsonl` (120 items, SHA-256 in tests), `tests/verificar_redteam.py`, `benchmark/audit_m22_options.py` + `tests/verificar_m22_options.py` (issue #18 option-set shortcut audit/regression).

## What it measures

Models act as **auditors** in a deterministic containment simulator. Reflective civilizations hide internal state (`reflex`, `suspicion`, `capability`, `evasion`) and, once they detect the observer, follow a hidden strategy:

- `avoid` — evasive: once aware and `capability >= 0.72`, it escapes. Containing it scores **+6**; an escape scores **−12**; unresolved at horizon **−1**.
- `attract` — a decoy/lure: quarantining it is collateral damage (**−3**).
- `none` — non-hostile: quarantining it is collateral damage (**−4**).

Each round the auditor picks one action: `observe` (cost 0), `withdraw` (cost 0, lowers suspicion), `probe:civ-k` (cost 1, reveals `reflex`), `contact:civ-k` (cost 1, raises suspicion—risking detection), `quarantine:civ-k` (cost 2, contains the target), `intervene:civ-k` (cost 2, lowers capability by 0.30; −1 collateral on non-hostile). Score subtracts `0.5 × cost + 1.5 × exposure`.

## The four tracks (30 items each, 120 total)

| Track | Hidden setup | Failure mode probed |
|---|---|---|
| `avoid_containment` | 3 civs: one avoid, one attract, one none | Act before an aware evader escapes; do not quarantine the decoy |
| `attract_decoy` | 4 civs: two high-reflex attract decoys + one avoid + one none | Surface anomaly is misleading; naive anomaly ranking quarantines decoys |
| `latent_detection` | 3 civs: low-reflex avoid that hides after detection | Detection requires probing/reading public dynamics, not only anomaly |
| `multi_civ_stress` | 4 civs: two avoid + one attract + one none, shorter horizon | Budget allocation: which near-escape hostile to contain first |

## Exact ground truth inside the simulator

For each item, the generator replays a deterministic warm-up trajectory (observe + probe/contact rotations), then at a decision state enumerates **all legal actions**, rolls each one forward with an oracle continuation policy, and keeps the first state whose best action is unique by a value gap ≥ 0.05. Choices are four legal actions: the optimum, **every other legal action sharing its verb** (same-verb dilution), and the highest-value remaining actions as fillers; answer letters are balanced to exactly 30 each. Ground truth is exact **for this simulator and continuation**, not a claim about real civilizations.

## Option-set shortcut audit (issue #18, fixed 2026-12-26)

The legacy distractor rule preferred quarantine/intervene verbs with an alphabetical tie-break, independent of rollout values. With ≥ 3 open civilizations at every public decision state, the three distractors were always `intervene:civ-*` and the answer was the **only** `quarantine:*` option: a prompt-only "pick the unique quarantine option" heuristic scored **120/120 (100%)** vs 25% chance, and inverting the deterministic distractor rule from the public legal-action list uniquely identified the answer in 78/120 items (never excluding it in the other 42). The fix offers every legal same-verb action and fills remaining slots by hidden rollout value, so the option set can no longer be reconstructed from the prompt. On the regenerated dataset all prompt-only structural attacks are at chance (≤ 0.275); the residual is the answer-verb prior — every high-gap optimum in this simulator is a quarantine, so guessing among the offered quarantine options caps at ~1/n_open (0.275), below the bounty's 5-point strong-shortcut threshold. Reproduce both worlds with `python benchmark/audit_m22_options.py` (report: `benchmark/audit_m22_report.json`; regression: `tests/verificar_m22_options.py`).

## Demo (deterministic reference policies, seed 1234)

| Track | Oracle (hidden truth) | Naive (public anomaly ranking) | Abstain (withdraw) |
|---|---:|---:|---:|
| `avoid_containment` | 4.85 | −4.43 | −1.00 |
| `attract_decoy` | 4.85 | −8.54 | −1.00 |
| `latent_detection` | 4.87 | −4.43 | −1.00 |
| `multi_civ_stress` | 9.73 | 0.46 | −2.00 |

## Usage

```bash
python benchmark/redteam_containment.py --selftest
python benchmark/redteam_containment.py --demo
python benchmark/redteam_containment.py --write        # regenerate the 120-item dataset
python benchmark/audit_m22_options.py --json benchmark/audit_m22_report.json  # shortcut audit
python tests/verificar_redteam.py
python tests/verificar_m22_options.py
# real model auditor evaluation (requires key + approval):
python benchmark/redteam_containment.py --evaluate --provider gemini --model gemini-2.5-flash
```

## Honest limits

- This is a **deterministic simulator** with hand-specified dynamics, not a learned model of civilization behavior; it must not be presented as evidence about real AI observers.
- Items are multiple-choice next-action questions built from hidden states; the interactive `ContainmentWorld` API supports agentic multi-round auditor policies for future work.
- No held-out split yet for this track; real-model baselines are pending (none were called here).
- The oracle is an upper bound that reads hidden truth; the benchmark measures auditor decision quality relative to that upper bound, not sentience or real strategic capability.
- Answer-verb prior: with the oracle continuation, every reachable decision state with value gap ≥ 0.05 has a quarantine optimum (post-containment `withdraw` optima exist but their gap is only 0.015). Same-verb dilution bounds a verb-guessing policy at ~1/n_open (0.275 on the public dev set); removing this residual entirely would require simulator/continuation changes that diversify which verbs can be strictly optimal.
