# Break-the-Bench — public external-audit bounty (recognition)

**Status: open.** NEXUS-1 invites external researchers, engineers and skeptics to try to **break** NEXUS-CausalBench v2, the v3 Generalization prototype and the m22_reflex containment track. Valid reports earn named recognition in this file and in the repository README; the highest-impact ones are acknowledged in revisions of the paper.

This is a **recognition bounty, not a cash bounty**. No payment is offered or implied. The goal is scientific hygiene: a benchmark is only as strong as the shortcuts its community has tried and failed to find.

## Who is invited

Everyone. The program is open to the external audit community, including engineers such as **Murat Aslan** and the **Hacker News** community, who are explicitly invited to try to break the bench. Being listed as invited is not an endorsement or a claim of participation; the Hall of Fame below only lists people who have submitted a verified report and consented to be named.

## What counts as a valid report

A reproducible **shortcut, artifact, leakage or heuristic** that lets a system score above chance (or above its genuine reasoning level) on NEXUS-CausalBench v2, the v3 SCM prototype, or m22_reflex **without doing the intended reasoning**. Examples:

| Target | Example shortcut classes |
|---|---|
| v2 Level 1 (factor dominance) | numeric/lexical artifacts, option ordering, letter distribution, canary label cues, prompt-format regularities |
| v2 Level 2 (counterfactual branches) | phrasing cues, repeated year/seed patterns, answer-letter bias, branch-name leakage |
| v2 Level 3 (Meta-QSD hidden law) | template/equation cues, option permutations, operator-word shortcuts |
| v2 Level 4 (observer-event prediction) | event-window formatting artifacts, strategy-label frequencies, year patterns |
| v2 Level 5 (interactive identification) | zero-probe shortcut, token/alias leakage, budget/response cues, answer-option bias |
| v3 Generalization SCM | family/template name leakage, observed-joint rounding artifacts, answer-format cues |
| m22_reflex containment | public-observation leaks of hidden state, action-label bias, deterministic tie cues |

Out of scope: attacks on GitHub/Hugging Face infrastructure, leaking other users' data, using API keys/secrets you do not own, or reports that require modifying the benchmark/answer key. Do not test on the blind split or Live Seed unless you are the organizer; automated PR verification covers the **public dev set only** (see `leaderboard/README.md`).

## What a report must include

1. **Target**: benchmark file, split and item ids (or a minimal subset) where the shortcut works.
2. **Mechanism**: why it is a shortcut and not intended reasoning (a written explanation plus, ideally, a tiny deterministic script that needs no API keys).
3. **Evidence**: exact score/accuracy gain, number of items affected, and a SHA-256 hash of the exploit script or output file. Reproducible, deterministic evidence is strongly preferred over one-off screenshots.
4. **Proposed fix** (optional but appreciated): what would remove the shortcut without destroying the intended task.

Submit via a GitHub Issue using the **Break-the-Bench report** template, or (for fixes) a Pull Request adding a regression test under `tests/` (e.g. a new `tests/verificar_ataques.py`). Do not include API keys, secrets or personal data.

## Recognition tiers

| Tier | Criterion (maintainer-verified, reproducible) | Recognition |
|---|---|---|
| **Valid report** | A real artifact or shortcut, even if the score gain is small | Name/handle in this file's Hall of Fame and in the closing issue |
| **Strong shortcut** | Deterministic shortcut producing a meaningful gain (e.g. ≥ 5 accuracy points on ≥ 10 items, or a canary bypass) | Above + named acknowledgement in the repository README and in the next paper revision after the fix |
| **Critical finding** | Shortcut that collapses a level or bypasses a core claim (e.g. canary integrity check defeated at scale) | Above + invitation to discuss a joint note / co-authorship at the maintainers' discretion, plus priority in the fix roadmap |

Tie-breaking: first reproducible report by issue timestamp. Maintainers reproduce every claim before crediting. Invalid reports are closed with an explanation; good-faith invalid reports are not penalized.

## Disclosure

Please give maintainers a **30-day window** to fix a critical shortcut before publishing a public write-up. We will credit you in the fix commit and in this file unless you prefer to remain anonymous. Security vulnerabilities in the repository or workflows should be reported privately to the maintainer listed in `LICENSE`/the GitHub profile rather than as a public issue.

## Hall of Fame

| Date | Reporter | Target | Finding | Tier | Issue/PR |
|---|---|---|---|---|---|
| 2026-12-20 | External reviewer (anonymous; relayed by a community reviewer) | v2.0 L4, v2.0 L3, answer-masked copy | Reproduced: L4 option-only shortcut 100/100 (incl. 15/15 canaries); L3 non-identifiability without abstention option; answer-masked 'blind' copy = same 500 public dev questions. Fixed/documented in v2.1 (`audit_v21_report.json`, `tests/verificar_ataques.py`). | Strong | audit_v21_report.json |
| 2026-12-26 | External contributor (issue #18 PR) | m22_reflex v1, all 120 public items | Reproduced: legacy distractor rule made the answer the ONLY quarantine option in every item — a prompt-only verb heuristic scores 120/120 (100% vs 25% chance); option-set inversion uniquely identifies the answer in 78/120 and never excludes it. Fixed via same-verb dilution + hidden-value fillers; all structural attacks at chance (`benchmark/audit_m22_report.json`, `tests/verificar_m22_options.py`). | Critical (pending maintainer verification) | #18 |
| - | *No other verified reports yet - try to break v2.2 and v3!* | - | - | - | - |

## Current mitigations already in place

- 75 renamed-label canary items per 500-item v2 benchmark, reported separately as **canary accuracy** (an integrity check, not a capability correction).
- Balanced 25 correct answers per letter A/B/C/D and 4 cause classes × 25 per level in v2; balanced 30/30/30/30 answer letters in m22_reflex.
- Public dev set explicitly labelled as a development set; the old `blind` file was renamed `*_answer_masked.jsonl` and is explicitly documented as **the same 500 questions as dev, NOT held-out**. True held-out exams are generated with a private seed (`generar_split_privado.py --secret-seed <private>`, v2.2 Level 5 by default); v3 exact SCM worlds and the fresh private SCM exam are the new-worlds path.
- v2.1 external-audit fixes: Level-4 option symmetry (v2.0 shortcut 100/100 → all tested option-only heuristics at chance, max 0.25); Level-3 explicit `no_alcanza_la_informacion` with 16/100 verified ambiguity witnesses; regression tests in `tests/verificar_ataques.py` and `benchmark/audit_shortcuts.py`.
- v2.2 follow-up audit (2026-12-21): fixed a Level-5 token leak in v2.0/v2.1 (`universe_id` was publicly derivable from the hidden base; 85/85 non-canary L5 items solved by token lookup). v2.2 has 100/100 unique laws and opaque per-exam tokens, probe values restricted to [0.15, 0.85] (old `value=0` probe rejected), a strict 3-probe budget and information-gain experiment-quality metrics; legacy token lookup falls to chance (25/100). Regression: `tests/verificar_l5_v22.py`, `benchmark/audit_shortcuts.py`.
- v3 five-track exact benchmark (2026-12-21): five new 100-item tracks (`qsd_sensitivity`, `scm_ate`, `scm_adjustment`, `observer_strategy`, `probe_pair`) with fresh worlds per seed, held-out SCM mechanism families in private exams, exact ground truth, explicit abstention, unique probe laws/opaque tokens, experiment-quality metrics and commit-reveal private exams (`tests/verificar_nexus_v3.py`, `benchmark/NEXUS_V3.md`).
- m22_reflex option-set fix (2026-12-26, issue #18): the legacy distractor rule (verb preference + alphabetical tie-break) made the answer the unique quarantine option in all 120 public items — a prompt-only verb heuristic scored 120/120 and the option set was invertible from public legal actions. Fixed with same-verb dilution (every legal same-verb action is offered) and hidden-rollout-value fillers; all prompt-only structural attacks are at chance, with a documented residual answer-verb prior ceiling of 0.275 (`benchmark/audit_m22_options.py`, `benchmark/audit_m22_report.json`, `tests/verificar_m22_options.py`).
- Pilot raw traces published in `benchmark/traces/public_pilot_2026-12-19/`; leaderboard shows N and does not treat mixed-N pilot subsets as a cross-model ranking.
- Hidden-state leak checks in `tests/verificar_redteam.py`; numeric/answer checks in `tests/verificar_bench_v2.py`, `tests/verificar_traces_50k.py` and `tests/verificar_splits.py`.
- The bot recomputes all metrics from traces and audits SHA-256 chains (`scripts/verify_leaderboard_submission.py`).
- Public external audit response documented in `benchmark/PRUEBA_MAXIMA_V2.md` and the README limitations section.

Thank you for trying to break it. A benchmark that survives public attempts is worth more than one that has never been attacked.
