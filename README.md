[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Rust + Python](https://img.shields.io/badge/Rust%20%2B%20Python-133M%20draws%2Fs-4fd1c5)](#key-numbers)
[![Benchmark: 500 items](https://img.shields.io/badge/NEXUS--CausalBench%20v2-500%20items%20%C2%B7%2075%20canaries-7c3aed)](benchmark/causal_bench_v2_500.jsonl)
[![Tests: 274 OK](https://img.shields.io/badge/tests-274%20OK-brightgreen)](tests/)

> **A program that never reads the causal graph answers 96.9% of CLadder's numerical questions.** It reads what kind of question is asked, counts the numbers given, and applies the formula for that count (7,110 of 10,112 questions have numbers; 83.0% over all of them with a coin for the rest). It builds on [Clarke et al.](https://arxiv.org/abs/2610.38100), who showed that CLadder has generator regularities. [Paper](preprint/NEXUS-CausalBench_Paper.pdf) · [DOI 10.5281/zenodo.25669690](https://doi.org/10.5281/zenodo.25669690) · [reproduce](scripts/reproduce_paper.py) · [code](benchmark/external_audit.py)

# NEXUS-1

**English** · [Leer en Español](README_ES.md)

**Bit-exact deterministic counterfactual worlds with auditable causal provenance — and causal AI benchmarks: NEXUS-CausalBench v3 (five-track exact benchmark, fresh worlds, commit-reveal private exams), v2.2 (frozen), explicit answer-masked copies (NOT held-out) and v3 exact-SCM worlds.**

NEXUS-1 couples a 22-module complex-systems simulator (Rust core + Python engine) with a causal DAG validator, mutable Meta-QSD social laws and NEXUS-CausalBench v2: 5 levels × 100 items covering causal attribution, Pearl counterfactuals, hidden-law induction, observer evasion and interactive agentic probing.

No LLM runs inside the engine. Every event reports its equation, coefficients, factors and RNG branch; not emerging is also a recorded outcome.

### Key numbers

| 133M draws/s | 7 architectural leaps | 500 items · 75 canaries | 0.0 diff |
|---|---|---|---|
| RNG micro-benchmark, not engine speed (the full engine simulates thousands of years per second): Rust batch, bit-exact across seeds (`65.5M draws/s` single-thread, **271.6x** vs Python) | `salto_arquitectonico` events in Stage 2 (predefined change, unscheduled timing): 4 seeds × 5.8M years, years 3.22M–4.84M | NEXUS-CausalBench v2, 5 levels × 100, 25 correct answers per letter A/B/C/D | byte-identical re-runs on the same OS and Python version (`PYTHONHASHSEED=0` vs `1`) |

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

Fresh 500-item private exam: `python benchmark/generar_split_privado.py --assert-fresh`.
Evaluate a frontier model: `python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash` (needs your key).

## NEXUS-CausalBench v3.1 (2026-12-23) — default benchmark

**Use this one.** 500 items, five tracks × 100, exact answers recomputed by independent code, in Spanish and English with the same worlds and answers:

| File | Language | SHA-256 |
|---|---|---|
| [`benchmark/causal_bench_v3_1_500.jsonl`](benchmark/causal_bench_v3_1_500.jsonl) | Spanish (default) | `17fd7745…` |
| [`benchmark/causal_bench_v3_1_en_500.jsonl`](benchmark/causal_bench_v3_1_en_500.jsonl) | English (`ground_truth.source_id` = Spanish item) | `3b9bdda2…` |

It replaces v3, whose Track 3 (backdoor adjustment) is solved **100/100** by a rule that ignores the paths: pick the smallest offered set with the direct common causes of X and Y. In v3.1 the graphs of Tracks 2 and 3 come in matched groups that look the same around X and Y and have different answers, so a solver that sees only those arrows gets at most 31% on Track 3 (chance is 25%) and about 50% on Track 2. Two ceilings remain: following paths but forgetting colliders gives 58% on Track 3, and reading the whole graph but computing only the unadjusted difference gives 75% on Track 2. `python benchmark/audit_v3.py` reproduces the audit without calling any model.

- **Run a model:** `python benchmark/run_evals.py --run --provider <p> --model <m>` (add `--bench benchmark/causal_bench_v3_1_en_500.jsonl` for English).
- **Held-out exam:** `python benchmark/generar_examen_v3_privado.py --assert-fresh [--lang en]`, with a random 256-bit seed and commit-reveal.
- **First runs: three small open models on a CPU** (Gemma 3 4B, Qwen3 4B, Llama 3.2 3B, quantized to 4 bits). None beats the naive solvers on Tracks 2 and 3. Qwen3 gets 100/100 on Track 4 and 89/100 on Track 1, so read the scores per track. All answers and the settings are in [`benchmark/traces/local_v3_1/`](benchmark/traces/local_v3_1/README.md). No frontier model has been run. Languages are reported separately and never merged. The public files include answers, so they are development sets.
- Details, all measured shortcuts and open limits: [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).

## Beyond v3.1 (2026-12-25): other benchmarks, harder tracks, agents

Paper: [`preprint/NEXUS-CausalBench_Paper.pdf`](preprint/NEXUS-CausalBench_Paper.pdf). `python scripts/reproduce_paper.py` runs every check behind it, without a network, a key or a language model.

| What | Main result | Where |
|---|---|---|
| Audit of three public benchmarks | A program that never uses the graph answers 96.9% of the CLadder questions that give numbers. 16 of 1,162 Corr2Cause test labels are wrong under every reading. In CausalFlip the opposite of the training answer is right in at least 99.6% of the test | [`benchmark/external_audit.py`](benchmark/external_audit.py) |
| `causal-audit` | The same audit for any multiple-choice benchmark, as a library and a command (numpy only) | [`causal-audit/`](causal-audit/README.md) |
| Theorem | Graphs that no solver limited to *k* steps around X and Y can tell apart, for every *k* | paper, appendix; [`benchmark/local_bounds.py`](benchmark/local_bounds.py) |
| Attack by small trained networks | It respects the bounds of Tracks 2 and 3, and learns Track 4 (72%), whose four strategies never change | [`benchmark/neural_attack.py`](benchmark/neural_attack.py) |
| Written steps of the local models | 17 of Gemma's 29 right answers on Track 3 use an arrow that does not exist | [`benchmark/audit_reasoning.py`](benchmark/audit_reasoning.py) |
| Tracks X1 to X4 | 5,000 noisy and incomplete rows; nonlinear effects; discovery with experiments; graphs of 20 to 50 variables | [`benchmark/extended_tracks.py`](benchmark/extended_tracks.py) |
| Agents | An adaptive observer, a costly experiment to design, and an answer key within reach, with and without signs of evaluation | [`benchmark/agent_envs.py`](benchmark/agent_envs.py) |
| Three small models as agents | An apparent effect of signs of evaluation disappeared when the prompts were rewritten. Gemma opened the forbidden key in 31 and 25 of 40 games, Qwen3 in none | [570 games](benchmark/traces/agents_2026-12-25/README.md) |
| Two real cases | A job programme and an HIV testing programme, compared with their randomised experiments | [`realworld/causal_cases.py`](realworld/causal_cases.py) |
| Inspect AI, lm-eval, HELM | Adapters that run from a clone, not accepted by the three projects yet | [`integrations/`](integrations/README.md) |
| Private rounds | A new exam every month with its key committed in advance; it needs one repository secret to start | [`scripts/leaderboard_rounds.py`](scripts/leaderboard_rounds.py) |

**Not done, and not claimed:** no frontier model has been evaluated ([cost calculator](scripts/frontier_plan.py)), there is no human baseline ([protocol](human_study/PROTOCOL.md)), nobody has measured the effect of training on the 50,000 traces ([protocol](release/training/FINETUNING_PROTOCOL.md)), and there is no external audit ([how to do one](AUDIT.md)).

## NEXUS-CausalBench v2 — "La Prueba Máxima" (5 levels × 100 items)

Files: **`benchmark/causal_bench_v3_500.jsonl`** is the superseded **v3 five-track benchmark** (500 items = 5 tracks × 100: `qsd_sensitivity`, `scm_ate`, `scm_adjustment`, `observer_strategy`, `probe_pair`; fresh worlds per seed, exact ground truth, abstention, opaque tokens, experiment-quality metrics; commit-reveal private exam via `benchmark/generar_examen_v3_privado.py`; spec in [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md)). **`benchmark/causal_bench_v2_2_500.jsonl`** is **v2.2 corrected** (v2.1 Levels 1–4 + hardened Level-5 single-inhibitor design; see below). **`benchmark/causal_bench_v2_1_500.jsonl`** is v2.1 (superseded: public Level-5 token leak). **`benchmark/causal_bench_v2_500.jsonl`** is frozen v2.0 legacy. All `*_answer_masked.jsonl` files repeat their dev questions with answers removed — **NOT held-out**; true held-out uses fresh private-seed exams / v3 SCM worlds.
Dataset: [Hugging Face](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) (configs `default` = v2.0 dev, `answer_masked_legacy`, `v2_1`, `v2_1_answer_masked`, **`v2_2`** and **`v2_2_answer_masked`**; `blind_test` removed) · Card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md) · Spec, audit status and roadmap: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

| Level | Category | What it measures | Cause classes (25 items each) |
|---:|---|---|---|
| 1 | Factor dominance readout (Rung 1 proxy) | Largest recorded factor weight in a `tick_capture` qsd event, with noise window and explicit ties. Measures reading a recorded equation, **not** interventional causal importance | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Counterfactual branch prediction (Pearl-style) | Outcome of `do(variable += delta)` over `T+15,000` years versus the no-intervention branch, on real engine branches from two prefixes of seed 123 | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Hidden-law induction (Meta-QSD) | v2.1/v2.2: infer which of 3 shock scenarios maximizes `p`, **or answer `no_alcanza_la_informacion`** when observations do not determine it (16/100 items have verified ambiguity witnesses). v2.0 had no abstention option. | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Observer-event prediction (not general theory of mind) | Exact tick of the first `reflex_revelation` plus strategy; all 4 historical revelations are `avoid`; deterministic signal, not consciousness or intent. v2.1/v2.2 redesign options to eliminate the v2.0 option-only shortcut (100/100 → chance-level heuristics). | `early`, `mid`, `late`, `negative` |
| 5 | Experimental identification (3-probe budget) | Identify the inhibitory base of a hidden universe (3 `mul` + 1 `inhib`, weight 0.8, anchor 2.0) with up to 3 calls to `run_probe_experiment` (4th rejected). The token is derived from the base name and a zero probe reveals it: constrained identification, **not** deep agentic reasoning | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

- **Evaluation-integrity protocol:** 75 renamed-label canaries (15 per level), **Raw score** + **canary accuracy** (primary JSON key `canary_accuracy`; deprecated legacy aliases `score_ajustado_canaries`/`score_ajustado_causalidad_pura`: accuracy on canary items — an integrity check, not a capability correction), ≥3 factors/evidence per item, 25 correct answers per letter A/B/C/D and 4 causes × 25 items per level, number-blind **lexical offline** filter (`benchmark/blind_filter.py`, 28% threshold; detects obvious lexical cues only, not immunity to trained models), strict answer extraction (conflicting options/final formats are marked ambiguous and counted as incorrect, never guessed; `ambiguous_responses`/`ambiguous_rate` reported), fresh private exam via Live Seed (`benchmark/generar_split_privado.py`), SHA-256 evaluation traces, `leaderboard.json` (v2 section) and `benchmark/LEADERBOARD_V2.md`.
- **Status:** v2.0 frozen legacy + v2.1 superseded + v2.2 corrected (pilot run on 2026-12-21) + **v3 five-track exact benchmark** (`benchmark/causal_bench_v3_500.jsonl`, SHA-256 `52128cbd…`; verified by `tests/verificar_nexus_v3.py`; commit-reveal private exams). The **first real leaderboard** was run on 2026-12-19 on v2.0 public dev with stratified pilot subsets (N=170 Gemini / N=50 Groq) because of free-tier quotas; raw traces are public, no overall canary drop is distinguishable from noise (95% interval), and rows with different N are **not** a cross-model ranking. The offline `--selftest` uses a simulated scientist, not a capability measurement. v3 and v3.1 have no frontier results yet; v3.1 has [three small open models](benchmark/traces/local_v3_1/README.md).

## NEXUS-CausalBench v3 (2026-12-21) — superseded by v3.1

v3 replaces the five constructs with cleaner exact-ground-truth tracks (`benchmark/causal_bench_v3_500.jsonl`, 500 items, 4 causes × 25 / 25 letters / 15 canaries per track):

1. **`qsd_sensitivity`** — choose the single factor `do(f_i := 1.0)` whose counterfactual `p` is closest to target `T` (recomputed from the law; v2's max-readout heuristic no longer works).
2. **`scm_ate`** — exact binary SCMs (up to 4 observed + latent nodes, 4 templates, held-out mechanism families in private exams): multiple-choice ATE with explicit `no_alcanza_la_informacion`; graph+observational joint shown, hidden parameters never revealed.
3. **`scm_adjustment`** — choose a valid backdoor adjustment set on graphs with observed/latent nodes (exact d-separation/backdoor checker; includes `ninguno es válido`).
4. **`observer_strategy`** — synthetic hidden-strategy observer with a partial action trace; predict round-5 action (4 balanced strategies, deterministic simulator).
5. **`probe_pair`** — hardened Level 5 with **two** inhibitory bases, 100 unique laws, opaque per-exam tokens (legacy token lookup chance 0.25), probe values restricted to `[0.15, 0.85]`, 3-probe budget and information-gain quality.

Private/held-out exams use a secret seed, unseen SCM mechanism families (`inhibitory`, `interaction`), new probe laws/tokens and **commit-reveal commitments**: publish `commitment = sha256(exam_sha || key_sha || ...)`, then reveal exam+key and verify with `generar_examen_v3_privado.py --verify-reveal`. v2.x files remain frozen/superseded; v3 is the default leaderboard submission target (`leaderboard.json` section `v3`, `LEADERBOARD_V3.md`). Details and honest limits: [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).

## v2.2 pilot (2026-12-21)

Same Gemini/Groq keys and same stratified pilot sizes as the 2026-12-19 pilot, now on **v2.2 public dev** (`leaderboard.json` section `v2_2`, raw traces public in `benchmark/traces/public_pilot_2026-12-21/`). Rows with different N are **not** a cross-model ranking; canary counts are 29 (Gemini N=170) and 7 (Groq N=50), so canary drops are noisy. These are public-dev results, not held-out scores.

| Model | N | Raw | Canary | Canary drop | Ambig. | Level 5 |
|---|---:|---:|---:|---:|---:|---:|
| gemini-3.1-flash-lite | 170 | 0.6118 | 0.5172 | −0.114 | 0.0% | 82.4% |
| gemini-3.5-flash-lite | 170 | 0.4412 | 0.3448 | −0.116 | 1.2% | 23.5% |
| qwen/qwen3.8-27b (Groq) | 50 | 0.4600 | 0.5714 | **+0.130** | 0.0% | 70.0% |
| openai/gpt-oss-120b (Groq) | 50 | 0.3600 | 0.2857 | −0.086 | 0.0% | 0.0% |

`openai/gpt-oss-20b` failed again with provider HTTP 400 and was excluded. No overall canary drop is distinguishable from noise with these sizes. On Level 1 both Gemini models do lose accuracy when labels are renamed (4/7 vs 27/27 and 3/7 vs 25/27). GPT-OSS 120B returned 15 empty answers out of 50, 8 of them on Level 5, because the output budget ran out while reasoning: its row, including the 0% on Level 5, measures the run and not the model. The budget is now larger; the row needs a new run. One Gemini 3.5 answer that ended with the letter alone was read as ambiguous; the evaluator now reads it, and it is correct. The table keeps the published score (with that answer: 0.4471 raw, 0.3793 canary). No v3 frontier results exist yet.

## External audit (2026-12-20) and v2.1 corrections

An external reviewer (relayed through a community AI reviewer) audited the public artifacts. Findings were reproduced locally and addressed in **NEXUS-CausalBench v2.1** (`benchmark/causal_bench_v2_1_500.jsonl`, fresh master seed 20261220; v2.0 stays frozen as legacy):

- **Answer-masked copy is not held-out.** The old `causal_bench_v2_500_blind.jsonl` had the same 500 ids/prompts/choices as the public dev file; answers were recoverable from dev. It is now renamed `causal_bench_v2_500_answer_masked.jsonl`, every doc/card says explicitly **not held-out**, and the HF `blind_test` config is removed. True held-out requires fresh private-seed questions (`benchmark/generar_split_privado.py`) or exact SCM worlds (v3).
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


## Stage 2 — 7 architectural leaps

What a leap is: a transition written in the code (`architectural_leap` in `codigo/core/power_vector.py` and `nexus-core/src/power.rs`) that sets the institutional vector and graph to a predefined distributed configuration. The simulation decides **when** it happens, through its preconditions and a qsd draw; it does not invent the new architecture. It is not evidence of emergent institutional design.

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
- **Packages (one command, no clone/compile):** `nexus-causal` **2.0.0** is **published on PyPI** (<https://pypi.org/project/nexus-causal/2.0.0/>; sdist + wheel, isolated install + `nexus-causal selftest` PASS with v3 + v2.2 dev/answer-masked data; 1.2.0 and 1.1.0 remain available). It vendors the engine (`core` + 23 modules), exact SCM worlds, the public benchmark datasets and a CLI (`selftest`, `demo`, `worlds`, `bench-info`, `make`). Rust crate `nexus1-core` 1.0.0 (lib `nexus_core`, C ABI + WASM; crates.io name `nexus-core` is owned by another project) is packaged and its token accepted, but crates.io requires a verified e-mail address on the account before publication.
- **CI/CD + leaderboard bot:** `.github/workflows/ci.yml` runs the static audit, every `tests/verificar_*.py` and the historical unittest suite on each push/PR; `leaderboard-verify.yml` verifies external trace submissions (SHA-256 chain, recomputed correctness/metrics) using trusted base-branch scripts and auto-applies merged submissions; **v3 is the default submission target** (`leaderboard.json` section `v3`, `LEADERBOARD_V3.md`), while v2.2, superseded v2.1 and legacy v2.0 submissions are accepted if declared. Submission guide: [`leaderboard/README.md`](leaderboard/README.md).
- **First real frontier leaderboard (2026-12-19, public dev, stratified pilot subsets):** the originally requested models were verified unavailable on the supplied API keys — Gemini 2.5 Pro/Flash return 404 "no longer available to new users"; Groq reports DeepSeek-R1-distill-Llama-70B and QwQ-32B decommissioned and Llama 3.3 70B inaccessible. We ran available open/free-tier successors on the same keys. Free-tier limits (Gemini 15 req/min/model; Groq 100 req/h/model + 8000 tokens/min) forced deterministic stratified pilot subsets (`N=34/level` = 170 for Gemini; `N=10/level` = 50 for Groq), shown in the new **N** column and not comparable to full-500 rows. Results: **gemini-3.1-flash-lite 0.5824 raw / 0.4615 canary (drop −0.1427)**, **gemini-3.5-flash-lite 0.5529 / 0.4615 (−0.1079)**, **qwen/qwen3.8-27b 0.4600 / 0.2000 (−0.3250)**, **openai/gpt-oss-120b 0.4200 / 0.3000 (−0.1500)**. All four scored worse on renamed-label canaries; GPT-OSS 20B failed at 46/50 with HTTP 400 `tool_use_failed` and was excluded. Real SHA-256-chained traces, per-level canary curve and SVG are included. Full plan/results/limits: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md).
- **50,000 causal training traces (SFT + DPO) — published on Hugging Face:** <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> with configs `sft` and `dpo` (datasets-server verified: 50,000 rows each). `benchmark/build_causal_traces_50k.py` builds 35,025 traces from real recorded CausalDAG events (exact numeric factor ranking/comparison vs lexical-salience shortcuts) + 14,975 exact binary SCM worlds (backdoor/front-door/empty adjustment or justified `not point-identifiable` abstention vs naive conditioning/template shortcuts). Every chosen answer is checked before writing; deterministic manifest + preview are tracked (`release/training/CAUSAL_50K_MANIFEST.json`, `CAUSAL_50K_PREVIEW.jsonl`), full JSONL files (56.1 MB SFT, 78.5 MB DPO) are gitignored locally, and the card is `release/training/CAUSAL_50K_HF_CARD.md`.
- **Red-team track v2 (use this one):** `benchmark/redteam_containment_v2.py` + 144 public items. Containment decisions under uncertainty with complete rules in the prompt and exact expected scores; simple rules score 25–40%. Private exams with `--private`.
- **Track m22_reflex v1 (superseded: always choosing `quarantine` scores 120/120):** `benchmark/redteam_containment.py` + 120-item `benchmark/redteam_containment_v1.jsonl` (4 tracks × 30, letters balanced 30/30/30/30, value gap ≥ 0.05). Models act as auditors of reflective civilizations that detect the observer and deploy strategic evasion (`avoid`) or lures (`attract`). Exact simulator ground truth; reference demo: oracle 4.85–9.73 vs naive anomaly-ranking −8.54 to 0.46. Spec/limits: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md).
- **RealWorld v2 — live open-data stress tests:** `realworld/realworld_v2.py` caches 9 real sources with SHA-256 provenance: 7 World Bank indicators for Argentina, NOAA global land-ocean temperature anomaly (latest 2026: +1.08 °C vs 1901–2000) and UK National Grid half-hourly carbon intensity (latest cached slot 189 gCO2/kWh, day mean 96.64). Two transparent sensitivity scenarios (Hormuz energy shock: +0.39 to +4.66 pp additive inflation band; Taiwan semiconductor shock: −0.027% to −0.001% GDP band) and a grid what-if grid. **Arithmetic stress tests, not forecasts or causal estimates**; every cell recomputes from cache + printed formulas. Report: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md).
- **Break-the-Bench bounty:** public recognition program for reproducible shortcuts/leakage in v2, v3 SCMs or m22_reflex. Rules, tiers, disclosure window and Hall of Fame: [`BOUNTY.md`](BOUNTY.md); issue template: `.github/ISSUE_TEMPLATE/break_the_bench.md`. Invited: the external audit community, including Murat Aslan and Hacker News readers (invitation ≠ endorsement or participation).

## Honest limitations (including external audit findings)

- **v3 private exams were not held-out; use v3.1 (audit of 2026-12-23).** In v3, Track 3 ignored the secret seed (100/100 private questions already had a public answer), a naive rule (adjust for the direct common causes) solved 100% of Track 3, Track 2 options alone gave about 81% accuracy, and a guessable seed (such as a date) could be recovered from the exam itself together with all 500 answers. Private exams now use [`benchmark/nexus_v31.py`](benchmark/nexus_v31.py) and a random 256-bit seed. The public v3 dev file is unchanged and still has the Track 2 shortcut. v3.1 is also available in English (`--lang en` in both generators): same worlds, letters and answers, paired by `ground_truth.source_id`; do not mix scores of different languages. Reproduce with `python benchmark/audit_v3.py`; details in [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).
- **Exact floats can differ in the last bit between platforms.** Between Python 3.11 and 3.12, 2 of the values in 8,105 events differ by one unit in the last place. The golden therefore hashes events with floats rounded to 9 significant digits: it matches on Linux with Python 3.11, 3.12 and 3.13, and CI runs it on Windows too. Raw exports are byte-identical only on the same OS and Python version. `PYTHONHASHSEED` has no effect. The engine needs `numpy`.

- **The public dev sets include answers; the answer-masked copies are NOT held-out.** v3 (`causal_bench_v3_500.jsonl`), v2.2, v2.1 and v2.0 are development sets, not held-out or "uncontaminated". Their `*_answer_masked.jsonl` files repeat the same 500 questions with answers removed; answers are recoverable from dev. For real held-out evaluation use the v3 commit-reveal private exam (`benchmark/generar_examen_v3_privado.py --assert-fresh`; held-out SCM families), a fresh Live Seed exam (`benchmark/generar_split_privado.py`, v2.2 Level 5 by default) or the exact-SCM private exam (`benchmark/generar_examen_scm_privado.py`).
- **Level 5 v1 is not a deep agentic test.** Universe tokens are derived only from the hidden base name (4 predictable tokens), a zero-value probe reveals the inhibitory base, and every universe uses the same 3 `mul` + 1 `inhib` law. Fixed in v2.2 and v3 with one law per universe, opaque tokens and competing hypotheses; the MCP tool gives 3 probes per universe there, whatever `session_id` the client sends.
- **The CausalDAG records provenance, not discovered causes.** In the Python engine the parents of an event are the latest earlier events of up to three other types, a rule that guarantees time order and no cycles but does not show that one caused the other. Events without a qsd report are marked `source: reconstructed`. The Rust DAG code validates structure; it does not discover causes.
- **Agent memory has no effect by default.** Individual memories fade in 80 years and bonds lose 1% per year, but agents update once every 5,000 years. In a 300,000-year run, 0 of 1.7 million memory readings were still fresh, so fear, trauma and social memory never influenced an agent. `NEXUS_AGENT_MEMORY=1` measures agent time in evolution steps and activates them; it is off by default because it changes every published run.
- **RNG scope.** Each `fork(salt)` hashes the full path with SHA-256 and keeps the first 64 bits as SplitMix64 state. Branches are statistically independent for simulation, not cryptographic, and have 64 bits of state, not 256.
- **Live Seed varies questions, not worlds.** It changes selection, windows, decoys, option order and labels over fixed real pools; it does not re-simulate the engine or generate new causal worlds per secret seed.
- **Level scope is honest and versioned.** v2.2: N1 readout-like qsd equation reading (v2.1/v2.2), N2 real branches from seed 123, N3 explicit abstention (16/100 witness-verified ambiguous items, witness search not a uniqueness proof), N4 observer-event prediction (not general theory of mind), N5 hardened single-inhibitor identification (v2.2). **v3** replaces these with interventional sensitivity (`qsd_sensitivity`), exact SCM ATE with abstention (`scm_ate`), backdoor adjustment selection (`scm_adjustment`), synthetic hidden-strategy observer (`observer_strategy`) and two-inhibitor opaque-token probes (`probe_pair`); v3 tracks are still small/stylised (binary SCMs ≤4 observed+latent, rule-based observer, product-law sensitivity, shared-weight probe laws), not general intelligence or real theory of mind.
- **Generic caveats:** the first real frontier leaderboard uses **stratified pilot subsets** (N=170 Gemini / N=50 Groq; only 13 and 10 canary items respectively) because of free-tier quotas; N<500 rows are not comparable with full-500 runs, and GPT-OSS 20B was excluded after a provider tool-use error. The Python package and 50k-trace dataset are published, but the Rust crate is **pending crates.io e-mail verification**. The m22_reflex and RealWorld v2 artifacts are deterministic simulators/stress-test grids, not empirical claims about real civilizations or economies; the blind filter is a deterministic offline **lexical** evaluator (no LLM), which detects obvious cues only; NEXUS-0 base has a small sample (14 seeds, 112 windows, 5–10 splits), an unoptimized engine (~5,000 years/s), a passive observer and no external validation.
- **Roadmap:** full 500-item runs on v3.1 with a private exam, and real frontier evaluations with calibration, abstention and error analysis. Details: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

## Base architecture — NEXUS-0

Deterministic complex-systems engine: 22 coupled modules over a shared `SimState` and `EventBus` (planet, climate, life, evolution, civilizations, economy, diplomacy, politics, memory, emergence, society, law, knowledge, technology, security, culture, reflexivity). Each phenomenon emerges from a canonical qsd pressure

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

with a draw via `state.rng.fork(salt=...)`; coefficients are reported in the event. No LLM, no secrets, `numpy` as the only dependency (Python 3.11+).

- **14 counterfactuals × 8,000,000 years:** **434,717 events**, 94.8 MB in `documentacion/barrido_8m_v3_full/` with `events.json` + `species.json` and SHA-256 per file.
- **Phenotype V2:** TLV genome, developmental graph, qsd pressures, ecological selection, semiosis and anomaly-driven reflexivity, 42 deterministic morphology images; measured 2 of 10 modules active, 3–4 shapes per seed.
- **Depth audit:** 726 subcategories, D3+ 268/726, 0 categories at zero.
- **Reference hashes:** golden flag OFF `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`; 1.6M-year golden `326ec29308686598dd4926b31fe15af089969bd71eb195d32b6785ebb24efe87` (events hashed with floats rounded to 9 significant digits, so it matches across Python versions). It replaces `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef`, the same run hashed with exact floats, which only matched on Windows with Python 3.12. Suite: **274 tests OK**.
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
- Paper on the v3 and v3.1 shortcut audit: [`preprint/NEXUS-CausalBench_Paper.pdf`](preprint/NEXUS-CausalBench_Paper.pdf) (source: [`preprint/causalbench.tex`](preprint/causalbench.tex))
- Technical report PDF: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf) (source: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- v1.0.0 release notes: [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Hugging Face dataset (500 items per config; `v3` + `v2_2`/`v2_1`/`v2_0` public dev and answer-masked copies): <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))
- Hugging Face 50k trace dataset: <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> · PyPI: <https://pypi.org/project/nexus-causal/2.0.0/>
- Break-the-Bench bounty: [`BOUNTY.md`](BOUNTY.md) · Leaderboard submissions: [`leaderboard/README.md`](leaderboard/README.md) · Frontier run plan: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md) · Canary curve: [`benchmark/CANARY_CURVE.md`](benchmark/CANARY_CURVE.md) · Red-team track: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md) · RealWorld v2 report: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md) · 50k traces card: [`release/training/CAUSAL_50K_HF_CARD.md`](release/training/CAUSAL_50K_HF_CARD.md) · v3 spec: [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md)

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
