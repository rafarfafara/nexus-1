[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Rust + Python](https://img.shields.io/badge/Rust%20%2B%20Python-133M%20draws%2Fs-4fd1c5)](#key-numbers)
[![Benchmark: 500 items](https://img.shields.io/badge/NEXUS--CausalBench%20v2-500%20items%20%C2%B7%2075%20canaries-7c3aed)](benchmark/causal_bench_v2_500.jsonl)
[![Tests: 274 OK](https://img.shields.io/badge/tests-274%20OK-brightgreen)](tests/)

# NEXUS-1

**English** · [Leer en Español](README_ES.md)

**Bit-exact deterministic counterfactual worlds with auditable causal provenance — and an uncontaminated 500-item Causal AI benchmark.**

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
```

Fresh 500-item private exam: `python benchmark/generar_split_privado.py --secret-seed <N> --assert-fresh`.
Evaluate a frontier model: `python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash` (needs your key).

## NEXUS-CausalBench v2 — "La Prueba Máxima" (5 levels × 100 items)

Canonical file: **`benchmark/causal_bench_v2_500.jsonl`** — 500 items, 4 options each, `item_sha256` per row.
Dataset: [Hugging Face](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) · Card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md) · Spec and limits: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

| Level | Category | What it measures | Cause classes (25 items each) |
|---:|---|---|---|
| 1 | Correlation (Rung 1) | Heaviest factor `f_i` in `p = clamp(a_emp × ∏ f_i)`, with an event-noise window and explicit ties | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Counterfactual (Rung 2, Pearl) | Outcome of `do(variable += delta)` over `T+15,000` years versus the no-intervention branch, on real engine branches | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Meta-QSD | Infer a hidden mutated social law from real observations and pick the shock scenario with maximum `p` | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Observer evasion (theory of mind) | Exact tick (year) of the first `reflex_revelation` plus the strategy that follows | `early`, `mid`, `late`, `negative` |
| 5 | Agentic interactive | Discover the inhibitory base of a hidden universe with a budget of 3 calls to `run_probe_experiment` (4th rejected) | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

- **Anti-gaming protocol:** 75 embedded canaries (15 per level, visible labels renamed while the math stays intact), **Raw Score** + **Pure-Causality Adjusted Score**, ≥3 factors/evidence per item, 25 correct answers per letter A/B/C/D and 4 causes × 25 items per level, number-blind filter (`benchmark/blind_filter.py`, 28% threshold), fresh private exam via Live Seed (`benchmark/generar_split_privado.py --secret-seed N`), SHA-256 evaluation traces, `leaderboard.json` (v2 section) and `benchmark/LEADERBOARD_V2.md`.
- **Status:** generated and verified offline (`tests/verificar_bench_v2.py`). No frontier model has been run yet (requires approval and keys); `leaderboard.json` v2 has `modelos: []` and the offline `--selftest` uses a simulated scientist, not a capability measurement.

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

## Honest limitations

- **No frontier model results yet:** the leaderboard shows the deterministic majority baseline only; frontier models require explicit approval and API keys (`run_evals.py --run`).
- **Blind baseline:** the filter executed at generation time is a deterministic offline lexical evaluator; running it with a real LLM requires keys.
- **Level 4:** the 4 historical 16M revelations are all `avoid`; `attract` is a decoy. `reflex_revelation` is a deterministic signal of the reflexive module — no claim of consciousness or intent.
- **NEXUS-0 base:** small sample (14 seeds, 112 windows, 5–10 splits), unoptimized engine (~5,000 years/s; one 40M run hit the disk budget), passive observer (evasion observed, contact never established), no external validation.
- **Live Seed** transforms selection/ordering of the fixed real corpora and Level 5 worlds; it does not re-simulate the 3M-year engine runs per secret seed.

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
