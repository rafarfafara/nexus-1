[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Rust + Python](https://img.shields.io/badge/Rust%20%2B%20Python-133M%20draws%2Fs-4fd1c5)](#key-numbers)
[![Benchmark: 500 items](https://img.shields.io/badge/NEXUS--CausalBench%20v2-500%20items%20%C2%B7%2075%20canaries-7c3aed)](benchmark/causal_bench_v2_500.jsonl)
[![Tests: 274 OK](https://img.shields.io/badge/tests-274%20OK-brightgreen)](tests/)

# NEXUS-1

**English** · [Leer en Español](README_ES.md)

**Bit-exact deterministic counterfactual worlds with auditable causal provenance — and a 500-item Causal AI benchmark (v2.2 corrected) with a public dev set, an explicit answer-masked copy (NOT held-out), fresh private-seed exams and exact-SCM v3 worlds.**

NEXUS-1 couples a 22-module complex-systems simulator (Rust core + Python engine) with a causal DAG validator, mutable Meta-QSD social laws and NEXUS-CausalBench v2: 5 levels × 100 items covering causal attribution, Pearl counterfactuals, hidden-law induction, observer evasion and interactive agentic probing.

No LLM runs inside the engine. Every event reports its equation, coefficients, factors and RNG branch; not emerging is also a recorded outcome.

### Key numbers

| 133M draws/s | 7 spontaneous leaps | 500 items · 75 canaries | 0.0 diff |
|---|---|---|---|
| Rust batch RNG, bit-exact across seeds (`65.5M draws/s` single-thread, **271.6x** vs Python) | `salto_arquitectonico` events in Stage 2: 4 seeds × 5.8M years, years 3.22M–4.84M | NEXUS-CausalBench v2, 5 levels × 100, 25 correct answers per letter A/B/C/D | byte-identical deterministic re-runs (`PYTHONHASHSEED=0` vs `1`) |

![Rust vs Python RNG speedup](docs/assets/speedup_rust_vs_python.svg)
![NEXUS-CausalBench local baseline](docs/assets/causal_leaderboard.svg)

### Quickstart

```bash
git clone https://github.com/rafarfafara/nexus-1 && cd nexus-1
pip install -r requirements.txt
python benchmark/run_evals.py --selftest        # offline pipeline check, no API keys needed
# one-command self-contained Python package (vendored engine + exact SCM worlds + v2 data):
pip install ./nexus-causal && nexus-causal selftest
```

Fresh 500-item private exam: `python benchmark/generar_split_privado.py --secret-seed <N> --assert-fresh`.
Evaluate a frontier model: `python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash` (needs your key).

## NEXUS-CausalBench v2 — "La Prueba Máxima" (5 levels × 100 items)

Files: **`benchmark/causal_bench_v2_500.jsonl`** is the frozen **v2.0 public development set** (answers included; legacy: known Level-4 option-only shortcut, do not use for new rankings). **`benchmark/causal_bench_v2_1_500.jsonl`** is **v2.1** (Level-4 option symmetry and Level-3 abstention fixed, but superseded: its Level-5 token was publicly derivable from the hidden base). **`benchmark/causal_bench_v2_2_500.jsonl`** is **v2.2 corrected** (same v2.1 Levels 1–4 + hardened Level 5: unique law per universe with weights/anchor, opaque per-exam tokens not derived from the base, probe values restricted to `[0.15, 0.85]`, strict 3-probe budget and information-gain experiment-quality metrics). `*_answer_masked.jsonl` are the **same 500 questions as their dev file** with answers removed — **NOT held-out**. Live Seed / private-seed exams are generated privately (`benchmark/generar_split_privado.py --secret-seed <private>`, v2.2 Level 5 by default); exact binary-SCM worlds live in the v3 prototype (`benchmark/causal_worlds.py`; fresh private SCM exam: `benchmark/generar_examen_scm_privado.py`).
Dataset: [Hugging Face](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) (currently hosts configs `default` = v2.0 dev, `answer_masked_legacy`, `v2_1`, `v2_1_answer_masked`; `blind_test` removed; the **v2.2** files and card are in this repository and bundled in the local `nexus-causal` 1.2.0 build, with HF upload pending authorization) · Card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md) · Spec, audit status and roadmap: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

| Level | Category | What it measures | Cause classes (25 items each) |
|---:|---|---|---|
| 1 | Factor dominance readout (Rung 1 proxy) | Largest recorded factor weight in a `tick_capture` qsd event, with noise window and explicit ties. Measures reading a recorded equation, **not** interventional causal importance | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Counterfactual branch prediction (Pearl-style) | Outcome of `do(variable += delta)` over `T+15,000` years versus the no-intervention branch, on real engine branches from two prefixes of seed 123 | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Hidden-law induction (Meta-QSD) | v2.1/v2.2: infer which of 3 shock scenarios maximizes `p`, **or answer `no_alcanza_la_informacion`** when observations do not determine it (16/100 items have verified ambiguity witnesses). v2.0 had no abstention option. | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Observer-event prediction (not general theory of mind) | Exact tick of the first `reflex_revelation` plus strategy; all 4 historical revelations are `avoid`; deterministic signal, not consciousness or intent. v2.1/v2.2 redesign options to eliminate the v2.0 option-only shortcut (100/100 → chance-level heuristics). | `early`, `mid`, `late`, `negative` |
| 5 | Experimental identification (3-probe budget) | Identify the inhibitory base of a hidden universe (3 `mul` + 1 `inhib`, weight 0.8, anchor 2.0) with up to 3 calls to `run_probe_experiment` (4th rejected). The token is derived from the base name and a zero probe reveals it: constrained identification, **not** deep agentic reasoning | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

- **Evaluation-integrity protocol:** 75 renamed-label canaries (15 per level), **Raw score** + **canary accuracy** (primary JSON key `canary_accuracy`; deprecated legacy aliases `score_ajustado_canaries`/`score_ajustado_causalidad_pura`: accuracy on canary items — an integrity check, not a capability correction), ≥3 factors/evidence per item, 25 correct answers per letter A/B/C/D and 4 causes × 25 items per level, number-blind **lexical offline** filter (`benchmark/blind_filter.py`, 28% threshold; detects obvious lexical cues only, not immunity to trained models), strict answer extraction (conflicting options/final formats are marked ambiguous and counted as incorrect, never guessed; `ambiguous_responses`/`ambiguous_rate` reported), fresh private exam via Live Seed (`benchmark/generar_split_privado.py --secret-seed N`), SHA-256 evaluation traces, `leaderboard.json` (v2 section) and `benchmark/LEADERBOARD_V2.md`.
- **Status:** v2.0 frozen legacy + v2.1 superseded (Level-5 token leak) + **v2.2 corrected** (`benchmark/causal_bench_v2_2_500.jsonl`; verified by `tests/verificar_l5_v22.py`, `tests/verificar_ataques.py`, `tests/verificar_splits.py`, `tests/verificar_bench_v2.py`). The **first real leaderboard** was run on 2026-12-19 on v2.0 public dev with available successors of the requested legacy models using stratified pilot subsets (N=170 Gemini / N=50 Groq) because of free-tier quotas; raw traces are public, all four models show a negative canary drop, and rows with different N are **not** a cross-model ranking. The offline `--selftest` uses a simulated scientist, not a capability measurement. v2.2 has no frontier results yet.

## External audit (2026-12-20) and v2.1 corrections

An external reviewer (relayed through a community AI reviewer) audited the public artifacts. Findings were reproduced locally and addressed in **NEXUS-CausalBench v2.1** (`benchmark/causal_bench_v2_1_500.jsonl`, fresh master seed 20261220; v2.0 stays frozen as legacy):

- **Answer-masked copy is not held-out.** The old `causal_bench_v2_500_blind.jsonl` had the same 500 ids/prompts/choices as the public dev file; answers were recoverable from dev. It is now renamed `causal_bench_v2_500_answer_masked.jsonl`, every doc/card says explicitly **not held-out**, and the HF `blind_test` config is removed. True held-out requires fresh private-seed questions (`benchmark/generar_split_privado.py --secret-seed <private>`) or exact SCM worlds (v3).
- **Level 4 option-only shortcut fixed.** v2.0 allowed a rule (prefer no-date option; else repeated year + most repeated strategy) to score **100/100** without reading the world history. v2.1 uses four same-syntax options: `sin_evento; none` appears in every item, dated options have three distinct years, and decoys use the other two strategies. All tested option-only heuristics fall to chance (max 0.25); regression in `benchmark/audit_shortcuts.py` and `tests/verificar_ataques.py`.
- **Level 3 non-identifiability made explicit.** v2.1 offers three scenarios plus `no_alcanza_la_informacion`; 16/100 items have a verified alternative law that matches every displayed observation (rounded to 6 decimals) but changes the winning scenario, so abstention is the correct answer (witnesses stored in `ground_truth.ambiguity_witness`; ambiguity rate reported: 16%).
- **Pilot leaderboard presentation and traces.** Raw pilot traces are now public in `benchmark/traces/public_pilot_2026-12-19/`; the leaderboard shows N and no longer presents N=170/50 pilot subsets as a single cross-model ranking. The v2.0 pilot is legacy; v2.1 has no frontier results yet (free-tier quotas).

## Follow-up audit (2026-12-21): Level-5 token leak in v2.1 and v2.2 fix

A self-audit found a major Level-5 shortcut in v2.0 and v2.1: `universe_id` was `sha256("nexus-probe-v1|<base>")[:16]`, so mapping the prompt token through the public base→token function recovered the hidden inhibitory base without probes — **85/85 non-canary L5 items (90/100 L5 overall)** were solved by token lookup alone (reproduced in `benchmark/audit_shortcuts.py`). **v2.2** fixes this:

- **Unique law per universe:** each item has its own (weight, anchor, hidden base); 100/100 distinct laws; baseline observations stay symmetric across the 4 hypotheses.
- **Opaque tokens:** `universe_id` is derived from the secret exam seed + item key, not from the base; legacy token lookup scores chance (25/100 L5). Private exams rotate tokens and laws.
- **No zero-probe shortcut:** probe values are restricted to `[0.15, 0.85]`; `value=0.0` is rejected without spending budget (the old selftest shortcut fails).
- **Experiment-quality metric:** the evaluator filters hypotheses exactly and reports per-probe information gain, normalized `experiment_quality` and effective-probe rate; 3-probe mock scientist gets 100% and quality 1.0, a 4th probe is rejected.
- v2.1 is kept frozen as superseded; v2.2 keeps its audited Levels 1–4 unchanged. Details: `benchmark/PRUEBA_MAXIMA_V2.md`, `tests/verificar_l5_v22.py`.


## Stage 2 — 7 spontaneous architectural leaps

With the five feature flags enabled, 4 seeds selected from a ten-seed Stage 1 screen ran 5.8M years each:

- **107,392 events**, 9,440 `tick_capture`, 0 collapses, 1,022 Meta-QSD mutations, 424 institutional vector mutations.
- **7 `institutional_novelty_emerged` events** with `op=salto_arquitectonico`, `leap=true`, `novel=true`, between years **3.22M and 4.84M**; all 7 new institutional hashes differ from the 4 legacy baselines. In Stage 1 (only the DAG flag) the same seeds reached at most 5.4–6.0 and produced no leap.
- Per-seed leaps: 3 (seed 173829461057), 2 (seed 194827365), 1 (seed 7391842), 1 (seed 14725836921).

| Leap year | Seed | Before hash → after hash |
|---:|---:|---|
| 3.22M | 173829461057 | `5a615b384ef89053` → `b2a1ada19cdeea71` |
| 3.68M | 194827365 | `b2ac994d93b4806b` → `1065fa08a53bbc57` |
| 3.76M | 173829461057 | `d74869c920b620fa` → `1524f6714b5b61c2` |
| 3.80M | 194827365 | `e830a4993b18aaaa` → `dd2012964d2e33bd` |
| 4.10M | 173829461057 | `1e760fd67a400660` → `2a5772049f5e9a4e` |
| 4.32M | 7391842 | `8f3aa585ddf2c275` → `bcbf64cd05a87fb2` |
| 4.84M | 14725836921 | `086ae3583c43fcfb` → `c578fb255ff18c46` |

Full data: [`benchmark/stage2_resultados.json`](benchmark/stage2_resultados.json). Interactive cards: [GitHub Pages demo](https://rafarfafara.github.io/nexus-1/).

## Experimental — NEXUS Generalization Challenge (v3 prototype)

A first step toward genuinely new causal worlds: `benchmark/causal_worlds.py` generates fresh binary SCMs from a seed with 4 structural templates (observed confounder, front-door, mediator, latent confounder) and 4 mechanism families split into **dev** (`linear`, `threshold`) vs **held-out** (`inhibitory`, `interaction`). Ground truth is exact by enumeration; the causal solver uses backdoor/front-door adjustment or **abstains** (`not_identifiable`) when the effect is not identifiable.

Demo (`--demo --n 24`): **causal solver 100% within tolerance on dev and held-out families (max error ~1e-11), 100% abstention on unidentifiable items; naive conditioning 33%, MAE 0.17/0.09, 6/6 overconfident answers.** This is an isolated prototype (binary variables, known observed DAG, not yet wired to LLM evaluation or the published v2 dataset). Spec, limits and roadmap: [`benchmark/GENERALIZATION_V3.md`](benchmark/GENERALIZATION_V3.md) · tracking issue [#2](https://github.com/rafarfafara/nexus-1/issues/2).

## Ecosystem, tracks and new artifacts (2026-12-19)

- **Live WebAssembly world (GitHub Pages, tab 4):** `docs/assets/nexus_core.wasm` compiles Rust `nexus-core` to `wasm32-unknown-unknown` (no wasm-bindgen). In the browser you pick a seed, one of 6 crisis channels (energy shock, institutional collapse, pandemic, solar flare, resource boom, observer contact), a crisis year and horizon; the baseline and crisis branches share common random numbers and bifurcate only after the intervention. Rebuild with `python scripts/build_wasm.py`; verify with `node scripts/wasm_selftest.mjs` and `tests/verificar_wasm.py`. Demo: <https://rafarfafara.github.io/nexus-1/>.
- **Packages (one command, no clone/compile):** `nexus-causal` 1.1.0 is **published on PyPI** (<https://pypi.org/project/nexus-causal/1.1.0/>; sdist + wheel, verified by an isolated install from PyPI running `nexus-causal selftest`). A **1.2.0 local build** adds the v2.2 dev/answer-masked datasets and updated `bench-info`/audit notes (prepared and packaging-tested locally; PyPI publication pending authorization). It vendors the engine (`core` + 23 modules), exact SCM worlds, the public benchmark datasets and a CLI (`selftest`, `demo`, `worlds`, `bench-info`, `make`). Rust crate `nexus1-core` 1.0.0 (lib `nexus_core`, C ABI + WASM; crates.io name `nexus-core` is owned by another project) is packaged and its token accepted, but crates.io requires a verified e-mail address on the account before publication.
- **CI/CD + leaderboard bot:** `.github/workflows/ci.yml` runs the static audit, every `tests/verificar_*.py` and the historical unittest suite on each push/PR; `leaderboard-verify.yml` verifies external trace submissions (SHA-256 chain, recomputed correctness/metrics) using trusted base-branch scripts and auto-applies merged submissions; **v2.2 is the default submission target** (`leaderboard.json` section `v2_2`, `LEADERBOARD_V2_2.md`), while superseded v2.1 and legacy v2.0 submissions are accepted if declared. Submission guide: [`leaderboard/README.md`](leaderboard/README.md).
- **First real frontier leaderboard (2026-12-19, public dev, stratified pilot subsets):** the originally requested models were verified unavailable on the supplied API keys ? Gemini 2.5 Pro/Flash return 404 "no longer available to new users"; Groq reports DeepSeek-R1-distill-Llama-70B and QwQ-32B decommissioned and Llama 3.3 70B inaccessible. We ran available open/free-tier successors on the same keys. Free-tier limits (Gemini 15 req/min/model; Groq 100 req/h/model + 8000 tokens/min) forced deterministic stratified pilot subsets (`N=34/level` = 170 for Gemini; `N=10/level` = 50 for Groq), shown in the new **N** column and not comparable to full-500 rows. Results: **gemini-3.1-flash-lite 0.5824 raw / 0.4615 canary (drop ?0.1427)**, **gemini-3.5-flash-lite 0.5529 / 0.4615 (?0.1079)**, **qwen/qwen3.8-27b 0.4600 / 0.2000 (?0.3250)**, **openai/gpt-oss-120b 0.4200 / 0.3000 (?0.1500)**. All four scored worse on renamed-label canaries; GPT-OSS 20B failed at 46/50 with HTTP 400 `tool_use_failed` and was excluded. Real SHA-256-chained traces, per-level canary curve and SVG are included. Full plan/results/limits: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md).
- **50,000 causal training traces (SFT + DPO) ? published on Hugging Face:** <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> with configs `sft` and `dpo` (datasets-server verified: 50,000 rows each). `benchmark/build_causal_traces_50k.py` builds 35,025 traces from real recorded CausalDAG events (exact numeric factor ranking/comparison vs lexical-salience shortcuts) + 14,975 exact binary SCM worlds (backdoor/front-door/empty adjustment or justified `not point-identifiable` abstention vs naive conditioning/template shortcuts). Every chosen answer is checked before writing; deterministic manifest + preview are tracked (`release/training/CAUSAL_50K_MANIFEST.json`, `CAUSAL_50K_PREVIEW.jsonl`), full JSONL files (56.1 MB SFT, 78.5 MB DPO) are gitignored locally, and the card is `release/training/CAUSAL_50K_HF_CARD.md`.
- **Track m22_reflex — Red-Teaming & Containment (AI Safety):** `benchmark/redteam_containment.py` + 120-item `benchmark/redteam_containment_v1.jsonl` (4 tracks × 30, letters balanced 30/30/30/30, value gap ≥ 0.05). Models act as auditors of reflective civilizations that detect the observer and deploy strategic evasion (`avoid`) or lures (`attract`). Exact simulator ground truth; reference demo: oracle 4.85–9.73 vs naive anomaly-ranking −8.54 to 0.46. Spec/limits: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md).
- **RealWorld v2 — live open-data stress tests:** `realworld/realworld_v2.py` caches 9 real sources with SHA-256 provenance: 7 World Bank indicators for Argentina, NOAA global land-ocean temperature anomaly (latest 2026: +1.08 °C vs 1901–2000) and UK National Grid half-hourly carbon intensity (latest cached slot 189 gCO2/kWh, day mean 96.64). Two transparent sensitivity scenarios (Hormuz energy shock: +0.39 to +4.66 pp additive inflation band; Taiwan semiconductor shock: −0.027% to −0.001% GDP band) and a grid what-if grid. **Arithmetic stress tests, not forecasts or causal estimates**; every cell recomputes from cache + printed formulas. Report: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md).
- **Break-the-Bench bounty:** public recognition program for reproducible shortcuts/leakage in v2, v3 SCMs or m22_reflex. Rules, tiers, disclosure window and Hall of Fame: [`BOUNTY.md`](BOUNTY.md); issue template: `.github/ISSUE_TEMPLATE/break_the_bench.md`. Invited: the external audit community, including Murat Aslan and Hacker News readers (invitation ≠ endorsement or participation).

## Honest limitations (including external audit findings)

- **The public dev set includes answers; the answer-masked copy is NOT held-out.** `causal_bench_v2_500.jsonl` (v2.0, frozen legacy), `causal_bench_v2_1_500.jsonl` (v2.1, superseded) and `causal_bench_v2_2_500.jsonl` (v2.2, corrected) are development sets, not held-out or "uncontaminated". Their `*_answer_masked.jsonl` files repeat the same 500 questions with answers removed; answers are recoverable from dev, so they are convenience copies only. For real held-out evaluation use a fresh private-seed exam (`benchmark/generar_split_privado.py --secret-seed <private>`, v2.2 Level 5 by default, key in gitignored `benchmark/private/`) or the v3 exact-SCM worlds, including the fresh private SCM exam generator (`benchmark/generar_examen_scm_privado.py --secret-seed <private> --assert-fresh`: new worlds per seed, questions without answers, separate private key).
- **Level 5 v1 is not a deep agentic test.** Universe tokens are derived only from the hidden base name (4 predictable tokens), a zero-value probe reveals the inhibitory base, and every universe uses the same 3 `mul` + 1 `inhib` law. MCP probe budgets are now isolated per `session_id` (with a lock). Per-universe hidden laws, session-opaque tokens and competing hypotheses remain future work.
- **Live Seed varies questions, not worlds.** It changes selection, windows, decoys, option order and labels over fixed real pools; it does not re-simulate the engine or generate new causal worlds per secret seed.
- **Level scope is narrower than the headline names (v2.2).** N1 measures reading a recorded qsd equation (not interventional importance); N2 covers real branches from two prefixes of seed 123; v2.1/v2.2 N3 gives explicit abstention credit on 16/100 witness-verified ambiguous items but the witness search is not a proof of uniqueness for the other 84; N4 has only 4 historical positive revelations, all `avoid` — it is observer-event prediction, not general theory of mind (v2.1/v2.2 fix its option cue but not the underlying depth); v2.2 N5 hardens the experimental-identification task (unique laws, opaque tokens, restricted probe values, information-gain quality) but remains a small 4-base product-law universe, not deep agency. v2.2 Level-4 heuristics are at chance but this is not proof against unknown shortcuts.
- **Generic caveats:** the first real frontier leaderboard uses **stratified pilot subsets** (N=170 Gemini / N=50 Groq; only 13 and 10 canary items respectively) because of free-tier quotas; N<500 rows are not comparable with full-500 runs, and GPT-OSS 20B was excluded after a provider tool-use error. The Python package and 50k-trace dataset are published, but the Rust crate is **pending crates.io e-mail verification**. The m22_reflex and RealWorld v2 artifacts are deterministic simulators/stress-test grids, not empirical claims about real civilizations or economies; the blind filter is a deterministic offline **lexical** evaluator (no LLM), which detects obvious cues only; NEXUS-0 base has a small sample (14 seeds, 112 windows, 5?10 splits), an unoptimized engine (~5,000 years/s), a passive observer and no external validation.- **Roadmap:** per-universe Level 5 laws + identifiability checks, a generator of genuinely new causal worlds with held-out mechanism families, and real frontier evaluations with calibration, abstention and error analysis. Details: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

## Base architecture — NEXUS-0

Deterministic complex-systems engine: 22 coupled modules over a shared `SimState` and `EventBus` (planet, climate, life, evolution, civilizations, economy, diplomacy, politics, memory, emergence, society, law, knowledge, technology, security, culture, reflexivity). Each phenomenon emerges from a canonical qsd pressure

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

with a draw via `state.rng.fork(salt=...)`; coefficients are reported in the event. No LLM, no secrets, no external dependencies in the engine (Python 3.11+ stdlib).

- **14 counterfactuals × 8,000,000 years:** **434,717 events**, 94.8 MB in `documentacion/barrido_8m_v3_full/` with `events.json` + `species.json` and SHA-256 per file.
- **Phenotype V2:** TLV genome, developmental graph, qsd pressures, ecological selection, semiosis and anomaly-driven reflexivity, 42 deterministic morphology images; measured 2 of 10 modules active, 3–4 shapes per seed.
- **Depth audit:** 726 subcategories, D3+ 268/726, 0 categories at zero.
- **Reference hashes:** golden flag OFF `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`; historical v3 golden `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef` (byte-identical under `PYTHONHASHSEED=0` and `1`). Suite: **274 tests OK**.
- **Rust core:** `nexus-core/src/batch.rs` runs seeds in parallel with `std::thread::scope` (zero external crates, exact batch-vs-sequential parity); `nexus-core/src/dag.rs` validates acyclicity with an iterative three-colour DFS (seed 7: 5,845 events, 17,529 edges in ~1.6 ms, 0 errors).
- **NEXUS-CausalBench v1:** **311 questions** in `benchmark/causal_bench_v1.jsonl` (Task 1: 242, Task 2: 5, Task 3: 40, Task 4: 24), ≥3-factor filter, `tick_capture` ground truth, `item_sha256`, strict balance (max 25% per option). Adapters for Inspect AI + lm-eval, stdlib MCP server, canary-aware evaluator, SVG charts and SFT/DPO traces included.

Engine layout:

```
codigo/
├── core/        # config, engine, state, RNG, events, types, computation modules
├── modules/     # m1…m22, one per subsystem, setup()/tick()
├── scripts/     # sim_runner, determinism_check, operator_agent, labs
├── tests/       # unit tests, including golden and mutation tests
└── run_mega.py
```

Reproduce a run and verify determinism:

```bash
PYTHONHASHSEED=0 python codigo/scripts/sim_runner.py codigo/tests/config_sweep_v3sp_999.toml \
  --checkpoint <temp>/sweep_v3sp_999.pkl --budget 1800 --stop-at 8000000
python documentacion/verificar_profundidad.py   # 102 headers / 726 rows / 0 inconsistencies
python documentacion/verificar_paper.py         # tables, totals, golden checks
python codigo/scripts/determinism_check.py out.json --stop-at 1600000
cd codigo && python -m unittest discover -s tests -q   # 274 tests
```

Technical paper: [`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md) ·
Status: [`documentacion/ESTADO.md`](documentacion/ESTADO.md) ·
Depth audit: [`documentacion/PROFUNDIDAD.md`](documentacion/PROFUNDIDAD.md) ·
Determinism fix: [`documentacion/DETERMINISMO_FIX.md`](documentacion/DETERMINISMO_FIX.md) ·
Counterfactual sample: [`documentacion/MUESTRA_CONTRAFACTUALES.md`](documentacion/MUESTRA_CONTRAFACTUALES.md) ·
Seed sweep (historical): [`documentacion/BARRIDO_SEMILLAS_8M.md`](documentacion/BARRIDO_SEMILLAS_8M.md) ·
Backlog: [`documentacion/BACKLOG_PROFUNDIDAD.md`](documentacion/BACKLOG_PROFUNDIDAD.md).
`barrido_8m/` and `modelo_final.json` are v1 and are not used in any figure.

## Links

- Repository: <https://github.com/rafarfafara/nexus-1> (Apache 2.0, [`LICENSE`](LICENSE))
- DOI v1.0.0: <https://doi.org/10.5281/zenodo.25423451> (concept, all versions: <https://doi.org/10.5281/zenodo.25423450>)
- Live demo (GitHub Pages): <https://rafarfafara.github.io/nexus-1/>
- Preprint PDF: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf) (source: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- v1.0.0 release notes: [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Hugging Face dataset (500 items): <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))
- Hugging Face 50k trace dataset: <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> · PyPI (latest published): <https://pypi.org/project/nexus-causal/1.1.0/> · local package 1.2.0 prepared (pending publication)
- Break-the-Bench bounty: [`BOUNTY.md`](BOUNTY.md) · Leaderboard submissions: [`leaderboard/README.md`](leaderboard/README.md) · Frontier run plan: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md) · Canary curve: [`benchmark/CANARY_CURVE.md`](benchmark/CANARY_CURVE.md) · Red-team track: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md) · RealWorld v2 report: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md) · 50k traces card: [`release/training/CAUSAL_50K_HF_CARD.md`](release/training/CAUSAL_50K_HF_CARD.md)

## Citation

```bibtex
@software{romera_cordo_nexus1_2026,
  title  = {NEXUS-1: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)},
  author = {Romera Cordo, Rafael Argentino},
  year   = {2026},
  doi    = {10.5281/zenodo.25423451},
  url    = {https://github.com/rafarfafara/nexus-1}
}
```
