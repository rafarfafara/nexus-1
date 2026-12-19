[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423450.svg)](https://doi.org/10.5281/zenodo.25423450)

# NEXUS-0 / NEXUS-1

**English** · [Español](README_ES.md)

**NEXUS-1** is a bit-exact deterministic counterfactual engine: a complex-systems
simulator in Rust + Python with auditable causal provenance, plus an
uncontaminated 500-item Causal AI benchmark.

- [Live interactive demo](https://rafarfafara.github.io/nexus-1/) ·
  [Dataset (Hugging Face)](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) ·
  [Preprint PDF](preprint/NEXUS-1_Preprint.pdf) ·
  [DOI v1.0.0](https://doi.org/10.5281/zenodo.25423451)

## NEXUS-0

Deterministic simulation engine of complex systems. 22 coupled modules over a
shared `SimState` and `EventBus`: planet, climate, life, evolution,
civilizations, economy, diplomacy, politics, memory, emergence, society, law,
knowledge, technology, security, culture and reflexivity.

Each phenomenon emerges from a canonical qsd pressure

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

with a draw via `state.rng.fork(salt=...)`, coefficients reported in the event
and **valid absence** (not emerging is also a result).

**No LLM, no secrets, no external dependencies** in the engine. Python 3.11+
(stdlib). Diagnostic models are external pure-Python scripts.

### Main result

- 14 counterfactuals of 8,000,000 years: **434,717 events**, 94.8 MB in
  `documentacion/barrido_8m_v3_full/`, with `events.json` + `species.json` and
  SHA-256 per file.
- Phenotype V2: TLV genome, developmental graph, qsd pressures, ecological
  selection, semiosis and anomaly-driven reflexivity, with 42 deterministic
  real-morphology images in `documentacion/morfologia_real/`. Measured result:
  2 of 10 modules active and 3 to 4 shapes per seed.
- Long runs (16M and 40M years) are **historical** (earlier engine), not mixed
  with the final dataset. Observer evasion appeared in two of three long runs,
  with no established contact.
- Depth audit: 726 subcategories, D3+ 268/726, 0 categories at zero.
- Golden `17c2d030…` byte-identical across two runs (`PYTHONHASHSEED=0` and `1`).
- Test suite: **274 tests OK**.

Technical paper: **[`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md)**.
Self-contained interactive demo: [`docs/index.html`](docs/index.html)
(live: <https://rafarfafara.github.io/nexus-1/>).

### Reproduce a run

```bash
PYTHONHASHSEED=0 python codigo/scripts/sim_runner.py codigo/tests/config_sweep_v3sp_999.toml \
  --checkpoint <temp>/sweep_v3sp_999.pkl --budget 1800 --stop-at 8000000
```

`Config.load` raises `FileNotFoundError` if the config does not exist: it does
not fall back to defaults (that caused two invalid runs with seed 42, already
documented).

Depth and determinism verification:

```bash
python documentacion/verificar_profundidad.py   # 102 headers / 726 rows / 0 inconsistencies
python documentacion/verificar_paper.py         # tables, totals, golden checks
python codigo/scripts/determinism_check.py out.json --stop-at 1600000
cd codigo && python -m unittest discover -s tests -q   # 274 tests
```

### Engine layout

```
codigo/
├── core/        # config, engine, state, RNG, events, types, computation modules
├── modules/     # m1…m22, one per subsystem, setup()/tick()
├── scripts/     # sim_runner, determinism_check, operator_agent, labs
├── tests/       # unit tests, including golden and mutation tests
└── run_mega.py
```

Documentation lives in `documentacion/`:

| File | Content |
|---|---|
| [`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md) | Technical paper with all current figures |
| [`documentacion/ESTADO.md`](documentacion/ESTADO.md) | Authoritative project status |
| [`documentacion/PROFUNDIDAD.md`](documentacion/PROFUNDIDAD.md) | D0–D4 audit of 726 subcategories |
| [`documentacion/DETERMINISMO_FIX.md`](documentacion/DETERMINISMO_FIX.md) | `PYTHONHASHSEED` bug, fix and cross-check |
| [`documentacion/BARRIDO_SEMILLAS_8M.md`](documentacion/BARRIDO_SEMILLAS_8M.md) | Seed sweep (historical) |
| [`documentacion/MODELO_EVENTOS.md`](documentacion/MODELO_EVENTOS.md), [`documentacion/VALIDACION_TRANSFER.md`](documentacion/VALIDACION_TRANSFER.md) | Diagnostic models (historical v1) |
| [`documentacion/BACKLOG_PROFUNDIDAD.md`](documentacion/BACKLOG_PROFUNDIDAD.md) | Prioritized backlog |
| [`documentacion/MUESTRA_CONTRAFACTUALES.md`](documentacion/MUESTRA_CONTRAFACTUALES.md) | Showable counterfactual sample |
| [`docs/index.html`](docs/index.html) | Explorer + interactive causal playground (embedded real data) |

### Honest limitations

- No external validation: no foreign model was trained on these data.
- Small sample: 14 seeds, 112 windows, 5 to 10 splits.
- Unoptimized engine: ~5,000 years/s; one 40M run died on disk budget.
- The observer is passive: there is evasion, but contact was never established.
- `barrido_8m/` and `modelo_final.json` are v1 and are **not used in any figure**.

License: **Apache License 2.0** (`LICENSE`).

## NEXUS-1 verified extensions (Rust, Causal DAG, Meta-QSD, CausalBench)

- **Rust C ABI + parallel engine:** `nexus-core/src/batch.rs` runs seeds in
  parallel with `std::thread::scope`, zero external crates; exact
  batch-vs-sequential parity. RNG primitive benchmark: **65.5M draws/s** in Rust
  (DLL, 1 thread) vs 241k draws/s in Python, **271.6x**.
- **Causal DAG:** `nexus-core/src/dag.rs` validates acyclicity with an iterative
  three-colour DFS and temporal precedence; 5,845 events and 17,529 edges from
  seed 7 in ~1.6 ms, 0 errors.
- **Meta-QSD:** social laws as TLV genomes, mutable by extreme events or high
  reflexive K; 4 mutations recorded in seed 123 (500k to 620k).
- **NEXUS-CausalBench v1:** **311 questions** in `benchmark/causal_bench_v1.jsonl`
  (Task 1: 242, Task 2: 5, Task 3: 40, Task 4: 24), with a >=3-factor filter on
  Task 1, `tick_capture` ground truth, `item_sha256` and strict balancing (max
  25% per option).
- **Reference hashes:** golden flag OFF
  `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`;
  historical v3 golden `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef`.
- **Suite:** 274 tests OK. Inspect AI + lm-eval adapters, stdlib MCP server,
  canary-aware evaluator, SVG charts and SFT/DPO traces included in the local repo.

### NEXUS-CausalBench v2, "La Prueba Máxima" (5 levels, 500 items)

- **`benchmark/causal_bench_v2_500.jsonl`**: 5 levels x 100 items, 4 options per
  item. Level 1 direct causal attribution; Level 2 Pearl counterfactual
  intervention over real engine branches (T+15,000); Level 3 mutated Meta-QSD law
  induction; Level 4 exact tick of `reflex_revelation` + strategy
  (`avoid`/`attract`/`none`); Level 5 interactive agentic lab with a 3-probe
  budget (`run_probe_experiment`).
- **Anti-gaming:** 75 embedded canaries (15 per level, renamed labels), Raw Score
  + Pure-Causality Adjusted Score, >=3 factors/evidence, 25 correct answers per
  letter A/B/C/D and 4 causes x 25 items per level, number-blind filter
  (`benchmark/blind_filter.py`), fresh private split via
  `python benchmark/generar_split_privado.py --secret-seed N`, and v2 evaluation
  with SHA-256 traces, `leaderboard.json` (v2 section) and
  `benchmark/LEADERBOARD_V2.md`.
- **Status:** generated and verified offline (`tests/verificar_bench_v2.py`).
  Public dataset on Hugging Face:
  <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (dataset
  viewer: 500 rows, `train` split). No real models have been run yet (requires
  approval and keys). Spec and limits: `benchmark/PRUEBA_MAXIMA_V2.md`.

## Links

- Repository: <https://github.com/rafarfafara/nexus-1> (Apache 2.0)
- DOI (concept, all versions): <https://doi.org/10.5281/zenodo.25423450> — v1.0.0:
  <https://doi.org/10.5281/zenodo.25423451>
- Live demo (GitHub Pages): <https://rafarfafara.github.io/nexus-1/>
- Preprint PDF: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf)
  (source: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- v1.0.0 release notes: [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Hugging Face dataset:
  <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>
  (card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))

## Citation

```bibtex
@software{nexus1_2026,
  title  = {NEXUS-1: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)},
  author = {rafarfafara},
  year   = {2026},
  doi    = {10.5281/zenodo.25423450},
  url    = {https://github.com/rafarfafara/nexus-1}
}
```
