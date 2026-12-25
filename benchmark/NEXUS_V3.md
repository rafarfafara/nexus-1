# NEXUS-CausalBench v3 — five-track exact benchmark ("con esteroides")

> **Superseded by v3.1 (2026-12-23), the default benchmark.** Files: `causal_bench_v3_1_500.jsonl` (Spanish, SHA-256 `17fd77455e6246cfce25727be164917d997ade4f393dcecdb4ed0431798e2769`) and `causal_bench_v3_1_en_500.jsonl` (English, `3b9bdda272fc46933932daef23db1c117025669d6bdbf24787cb34073d8e2f3c`), written by `python benchmark/nexus_v31.py --write-public`. See the v3.1 section below. v3.0 stays frozen.

**Status of v3.0 (2026-12-21):** generated, verified offline and integrated with `run_evals.py` / leaderboard sections (`v3`). Files:

- `benchmark/causal_bench_v3_500.jsonl` — 500 public dev items (5 tracks × 100; answers included for development; SHA-256 `52128cbd65989c7112d7a801375d237438230fd9577ebe66984703eed891ff1f`).
- `benchmark/causal_bench_v3_500_answer_masked.jsonl` — same 500 questions without answers; **NOT held-out** (answers recoverable from dev).
- `benchmark/private/v3_answer_key.json` — gitignored answer key for the masked copy.
- `benchmark/nexus_v3.py` — generator, exact SCM/probe primitives, `ProbeSessionV3`, `evaluate_interactive_v3`, `build_benchmark(seed, split)` and `--selftest`.
- `benchmark/generar_examen_v3_privado.py` — fresh private exam from a secret seed + **commit-reveal** commitments.
- `tests/verificar_nexus_v3.py` — schema, ground truth, anti-shortcut, concurrency, private exam and end-to-end `run_evals` checks.
- `benchmark/leaderboard.json` section `v3`, `benchmark/LEADERBOARD_V3.md`.

## Why v3

v2.2 fixed the 2026-12-20 external audit findings (Level-4 option symmetry, Level-3 abstention) and the 2026-12-21 Level-5 token leak, but four structural critiques remained:

1. **Level 1 was readout**, not causal attribution: pick the largest factor.
2. **Level 2/3 were fixed pools**, not fresh causal worlds; held-out was answer-masked / question re-selection.
3. **Level 4 had only 4 positive revelations, all `avoid`**: not hidden goals or alternative strategies.
4. **Level 5 was constrained**: one shared weight, one inhibitory base; old `universe_id` leaked the base; probe `value=0` gave a trivial membership test.

v3 replaces those five constructs with **five new 100-item tracks** built on deterministic/exact ground truth, fresh worlds per seed, held-out mechanism families, balanced labels, canaries, explicit abstention and anti-shortcut tests. v2.x files stay frozen and reproducible; v3 is a separate major benchmark.

## Shared design

- **500 items:** 5 tracks × 100; each track has 4 causes × 25 items, 25 correct answers per letter A/B/C/D, 15 renamed-label canary items, 4 unique options, `item_sha256` and `sha256`.
- **Tracks map to `nivel` 1..5** so existing `run_evals.py` traces/leaderboard infrastructure works; each row also records `track`.
- **Canaries** rename labels inside prompts/options/ground truth while preserving the exact structure; answers are mapped consistently and tests verify them.
- **Public dev** uses `DEV_FAMILIES` (`linear`, `threshold`) for SCM tracks; **private/held-out** uses `EVAL_FAMILIES` (`inhibitory`, `interaction`) and a secret seed that changes worlds, laws, labels and Level-5 tokens.
- **Strict answer extraction** (`run_evals.extract_answer_ex`): conflicting options/formats are ambiguous and counted as incorrect, never guessed.

## Track 1 — `qsd_sensitivity` (Nivel 1, issue #5)

An event follows `p = clamp(a · ∏ f_i, 0, 1)`. The model can intervene on exactly one factor: `do(f_i := 1.0)` while the other three keep their current values. It must choose the intervention whose new `p` is closest to a displayed target `T` (not the largest factor, not a fixed min/max rule).

- Ground truth recomputed for every item from the law: `p_i = clamp(a · ∏_{j≠i} f_j, 0, 1)`; target selected so a unique factor is nearest.
- Four cause classes (`rank_menor`, `rank_segundo`, `rank_tercero`, `rank_mayor`) balance which value rank wins; the naive "pick smallest factor" heuristic only gets ~25% (asserted < 30% in tests).
- Canaries rename factor labels (`factor_<hash>`).

## Track 2 — `scm_ate` (Nivel 2, issues #2/#4)

Exact binary SCMs with up to **4 observed nodes + latent node**; template×25 causes:

| Template | Nodes (latent) | Edges | Identifiable ATE? |
|---|---|---|---|
| `confounder2` | Z1, Z2, X, Y | Z1→X,Y; Z2→X,Y; X→Y | yes — backdoor over Z1,Z2 |
| `frontdoor` | X, M, Y (U latent) | U→X,Y; X→M; M→Y | yes — front-door over M |
| `mediator_cov` | W, X, M, Y | W→X; X→M,Y; M→Y | yes — empty backdoor set |
| `latent_confounder` | X, Y (U latent) | U→X,Y; X→Y | **no — must abstain** |

- Prompt shows the full graph (latent marked unobserved), observed-variable order, the exact observational joint `P(observed)` (bits + probability by enumeration), and the ATE query. It never reveals the hidden SCM parameters.
- Four choices: in identifiable items, the true 4-decimal ATE + 2 numeric distractors + `no_alcanza_la_informacion`; in unidentifiable items, abstention + 3 numeric distractors. Abstention is therefore always present and never signals the answer.
- Closed-form solver in tests recomputes the ATE from the prompt-visible graph+joint only and matches enumeration truth to `< 1e-6`; `latent_confounder` returns not identifiable.
- Canaries rename observed node labels in the graph, prompt and question.

## Track 3 — `scm_adjustment` (Nivel 3)

Backdoor adjustment-set selection on causal graphs with observed and latent nodes:

- Four template causes × 25: `confounder2` (valid `{Z1,Z2}`), `confounder_chain` (valid `{W}`), `mediator_cov` (valid `{}`), `latent_confounder` (no valid observed set → `ninguno es válido`).
- Each item adds a deterministic nuisance observed node `N<j>` connected to only X or only Y so all 100 graphs are distinct; offered options are 2–3 candidate sets plus the "none" option.
- Exact checker `is_valid_backdoor` (no descendants of X, no X/Y, d-separation after removing outgoing edges from X, collider handling) verifies exactly one offered option is valid for every item; tests recompute it from the stored graph.
- Canaries rename observed variable labels in graph and set strings.

## Track 4 — `observer_strategy` (Nivel 4, issue #7)

Synthetic deterministic **hidden-strategy observer** with partial information:

- Four balanced strategies (`evitar`, `atraer`, `analizar`, `oportunismo`), each a deterministic mapping from observed risk level 0–3 to action ∈ {`ocultarse`, `exponerse`, `esperar`, `senalizar`}; 25 items per strategy.
- Prompt gives the four rule tables and a 5-round trace where one of the first four actions is missing; round 5 risk is shown and its action is asked (at risk=1 the four strategies produce four distinct actions, so guessing without identifying the strategy is 25%).
- Ground truth is simulated (`observer_trace`), and generation filters until the visible partial trace is consistent with **exactly one** strategy; tests verify uniqueness, simulation match, action balance and canaries (action labels renamed).
- Honest scope: synthetic rule-based observer; not a claim of real theory of mind or consciousness.

## Track 5 — `probe_pair` (Nivel 5 v3, issue #1)

Hardened hidden-universe identification with **two inhibitory bases**:

- Four bases (`estabilidad`, `legitimidad`, `riesgo`, `innovacion`); exactly two are inhibitory (`(1 - w·x_b)`), the other two multiplicative (`w·x_b`). Four balanced allowed pairs × 25 causes.
- **100/100 unique laws** `(inhibitory_pair, weight, anchor)` generated from the master seed; baseline observations (all bases equal) are symmetric across all hypotheses.
- **Opaque token** derived from seed + item key, never from a base; legacy `probe_universe.universe_token` lookup resolves 0/100 (chance 0.25); private exams rotate tokens and laws.
- **Restricted probes:** values in `[0.15, 0.85]`; `value=0.0` is rejected without consuming budget (old trivial shortcut fails). Strict 3-probe budget; 4th rejected.
- `ProbeSessionV3` filters the four offered pair hypotheses exactly from each observation and reports per-probe information gain; two independent membership probes (e.g., two bases) give 2 bits = quality 1.0, third probe is optional. Prompt-only mock scientist reaches 100% and quality 1.0; 16 concurrent sessions are isolated.
- Canaries rename base labels in prompt, baseline, options and answer.

## Private exam and commit-reveal

```bash
python benchmark/generar_examen_v3_privado.py --assert-fresh
# outputs exam JSONL (no answers/ground_truth), private key JSON and commitment.json
# after the run:
python benchmark/generar_examen_v3_privado.py --verify-reveal \
  --exam <exam.jsonl> --key <key.json> --commitment <commitment.json>
```

- The private exam uses a fresh secret seed, `EVAL_FAMILIES` on both exact SCM tracks (`inhibitory`, `interaction`), 100 new probe laws/tokens and a disjoint id set from public v3.
- `commitment = sha256(canon({generator, split, n, exam_sha256, key_sha256}))` is published **before** evaluation and does not reveal answers or the seed. After the run, reveal exam+key and verify; tampering with the exam or key fails verification.
- Commit-reveal protects against cherry-picking the secret seed; the key remains organizer-only until reveal (or evaluated server-side).

## Usage

```bash
python benchmark/nexus_v3.py --selftest
python benchmark/nexus_v3.py --out benchmark/causal_bench_v3_500.jsonl --report benchmark/nexus_v3_report.json
python benchmark/export_splits.py --all
python tests/verificar_nexus_v3.py
python benchmark/run_evals.py --run --provider gemini --model gemini-3.5-flash-lite \
  --bench benchmark/causal_bench_v3_500.jsonl
```

## v3.1 (2026-12-23): default benchmark and private exams

`audit_v3.py` answers without the intended reasoning. Mean accuracy over 10 private exams per version, 25% is chance:

| Attack | v3 | v3.1 |
|---|---:|---:|
| T1 first option | 25.0% | 25.0% |
| T1 options only: learned table | 23.6% | 23.6% |
| T1 surface features: learned table | 25.0% | 25.0% |
| T2 confounded estimate + 'U' rule | 73.0% | 25.0% |
| T2 local view: learned table | 72.0% | 44.9% |
| T2 options only: decoy arithmetic | 81.7% | 25.9% |
| T2 options only: largest magnitude | 21.9% | 25.2% |
| T2 options only: learned table | 44.3% | 25.0% |
| T2 options only: middle magnitude | 31.0% | 24.6% |
| T2 options only: smallest magnitude | 22.1% | 25.2% |
| T2 surface features: learned table | 72.0% | 49.4% |
| T3 adjust for direct common causes | 100.0% | 31.0% |
| T3 block every path, ignoring colliders | 100.0% | 58.3% |
| T3 drop descendants, take largest | 75.0% | 31.0% |
| T3 local view: learned table | 100.0% | 28.6% |
| T3 options only: largest set | 27.2% | 25.0% |
| T3 options only: learned table | 25.0% | 25.0% |
| T3 surface features: learned table | 100.0% | 31.0% |
| T4 copy action seen at same risk | 59.6% | 0.0% |
| T4 copy last visible action | 56.8% | 34.8% |
| T4 options only: learned table | 25.0% | 26.5% |
| T4 surface features: learned table | 63.6% | 37.8% |
| T5 first option (no probes) | 25.0% | 25.0% |
| T5 options only: learned table | 25.0% | 25.0% |
| T5 surface features: learned table | 25.0% | 25.0% |
| T3 questions already public | 100.0% | 0.0% |
| T4 questions already public | 2.8% | 0.0% |

The learned tables count, in nine exams, how often an option with given features is correct, and answer the tenth. "Options only" sees the options; "surface features" adds which graph it is and closeness to the confounded estimate (Track 2), the descendants of X and the arrows into X and Y (Track 3), and the counts of visible actions (Track 4). "Local view" adds every arrow that touches X or Y, the descendants of X, the latent flags and the size of the graph. "Block every path, ignoring colliders" follows whole paths and lacks only that idea. Numbers: `benchmark/audit_v3_report.json`.

What changed in `nexus_v31.py`:

- **Matched groups (Tracks 2 and 3, `matched_graphs.py`):** items come in groups whose graphs look the same around X and Y (arrows that touch X or Y, descendants of X, latent flags, number of arrows) and whose answers differ. What separates them is an arrow between other variables, so a solver limited to that view is right at most once per group. `ground_truth.matched_group` names the group.
- **Track 2:** 50 pairs of random graphs: 25 pairs confounded/unconfounded and 25 pairs front-door/not identifiable. A latent variable no longer implies abstention. Each item offers the confounded estimate, the true effect of the same world and the true effect of a second world with the same confounded estimate, so options do not reveal the case.
- **Track 3:** 31 groups of two to four random graphs that also share the offered sets. Options are always `{}`, one singleton, one pair and "none". In v3, picking the smallest offered set with the direct common causes of X and Y solved all 100 items.
- **Track 4:** the final risk varies and its action was never visible.
- **Seeds:** at least 128 bits are required; by default 256 random bits are generated. Level-5 tokens are hashes of the seed, so an exam holder can test guesses offline. This applies to all three private generators.
- **`--assert-fresh`** compares questions. It used to compare ids, which hash the seed and therefore always differed.

Still open:

- **Track 3: local arrows are worth at most 31%** (31 groups in 100 items, chance is 25%). Following every path but forgetting colliders gives 58.3%: that solver does most of the intended work, so read scores near 58 as "paths without colliders".
- **Track 2: local arrows are worth about 50%** (50 pairs). A solver that reads the whole graph and computes only the unadjusted difference E[Y|X=1] - E[Y|X=0] still gets 75%: 25 abstentions, 25 unconfounded items, and a guess between two options in the other 50. The leaderboard therefore shows accuracy on those 50 items next to the Level 2 score; there, 50% is what that solver gets.
- **Three small open models** (4-bit, on a CPU) stay below those solvers on Tracks 2 and 3, and one of them gets 100/100 on Track 4 and 89/100 on Track 1. Report scores per track, not only the average. Answers, settings and table: [`traces/local_v3_1/`](traces/local_v3_1/README.md); `python benchmark/model_report.py` reproduces the numbers.
- Track 4 remains a rule lookup; Track 5 offers four of the six possible pairs and the tool reports how many candidates are left. The v3.0 public file is frozen and keeps its shortcuts.

## Honest limits

- SCM tracks are binary with exact enumeration and small graphs (≤4 observed + latent); no continuous variables, sampling noise or structure discovery without a graph.
- The additional tracks of `extended_tracks.py` cover those cases: X1 finite and incomplete samples, X2 nonlinear continuous models, X3 discovery with experiments, X4 graphs of 20 to 50 variables. `agent_envs.py` has three interactive environments. They are separate from v3.1 and do not enter its score.
- The four strategies of `observer_strategy` are the same in every exam. A small network trained on 40 generated exams gets 72% on it (`neural_attack_report.json`), so do not use Track 4 to compare models that were trained on this generator.
- `scm_adjustment` gives the graph and asks for a valid set; it is graph/backdoor reasoning, not causal discovery from raw data.
- `observer_strategy` is a synthetic deterministic rule-based observer; it tests hidden-strategy inference under partial information, not human-like theory of mind.
- `qsd_sensitivity` is a one-step product-law sensitivity/intervention task; it is closer to interventional reasoning than v2 readout but still stylised.
- `probe_pair` uses a shared weight and two inhibitors; richer per-base weights/interactions and distributed session storage remain future work.
- Public dev files include answers and are not held-out; use the private commit-reveal exam or fresh SCM worlds for held-out claims. v3 and v3.1 have no frontier leaderboard yet; no fabricated scores.

### English version of v3.1

`python benchmark/nexus_v31.py --out dev_en.jsonl --lang en` and `python benchmark/generar_examen_v3_privado.py --lang en --assert-fresh` render the same exam in English. Worlds, option order, letters, canaries and probe results are identical; `ground_truth.source_id` names the Spanish item. `tests/verificar_v31_en.py` translates every prompt back and compares it with the original. Report each language separately.
