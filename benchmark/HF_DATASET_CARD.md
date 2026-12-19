---
configs:
  - config_name: default
    data_files:
      - split: train
        path: causal_bench_v2_500.jsonl
license: apache-2.0
pretty_name: NEXUS-CausalBench v2 (La Prueba Maxima)
language:
- en
- es
tags:
- causal-inference
- ai-benchmark
- ai-safety
- counterfactuals
- complex-systems
- agentic-evaluation
task_categories:
- question-answering
size_categories:
- n<1K
---

# NEXUS-CausalBench v2, "La Prueba Máxima"

A reproducible **500-item benchmark (5 levels × 100)** for evaluating causal reasoning
in language models and agents, with ground truth derived from the deterministic
NEXUS-0 engine. Repository: <https://github.com/rafarfafara/nexus-1> (Apache 2.0).
Live demo: <https://rafarfafara.github.io/nexus-1/>. Dataset:
<https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>.

## Dataset files

- `causal_bench_v2_500.jsonl`: 500 JSON rows, one per item, with `id`, `nivel`
  (1–5), `prompt`, `choices` (4 options), `answer`, `answer_letter`, `is_canary`,
  `ground_truth`, `interactive`, `item_sha256`. Prompts are written in Spanish;
  labels and technical identifiers include English terms.
- `stage2_resultados.json`: aggregated real results from Stage 2 (4 seeds,
  5.8M years each, 7 spontaneous architectural leaps, 1,022 Meta-QSD mutations,
  424 institutional vector mutations).
- `leaderboard.json`: local leaderboard for NEXUS-CausalBench v1 (311 items) and
  the `v2` section (benchmark metadata, `bench_sha256`, `modelos: []`; no external
  model results yet).

## The 5 levels

| Level | Category | What it measures | Cause classes (25 items each) |
|---:|---|---|---|
| 1 | Correlation (Rung 1) | Heaviest factor `f_i` in `p = clamp(a_emp × ∏ f_i)`, with an event-noise window and explicit ties | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Counterfactual (Rung 2, Pearl) | Outcome of `do(variable += delta)` over `T+15,000` years versus the no-intervention branch | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Meta-QSD | Infer a hidden mutated social law from real observations and pick the shock scenario with maximum `p` | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Observer evasion (theory of mind) | Exact tick (year) of the first `reflex_revelation` plus the later strategy (`avoid`/`attract`/`none`) | `early`, `mid`, `late`, `negative` |
| 5 | Agentic interactive | Discover the inhibitory base of a hidden universe with a budget of 3 calls to `run_probe_experiment` (the 4th call is rejected) | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

## Anti-gaming rules

- **75 semantic canaries** (15 per level): visible labels are renamed
  (`signal_*`, `estrategia_*`, `base_*`, `ausencia_*`) while the math stays intact.
  The evaluator reports a **Raw Score** and a **Pure-Causality Adjusted Score**
  (accuracy on the 75 canary items).
- **≥3 factors/evidence** per item (N1/N3 factors; N2/N4 events; N5 three
  observations and a 3-probe budget; a fourth probe is rejected).
- **Exact balance:** 25 correct answers per letter A/B/C/D and 4 causes × 25
  items in every level.
- **Number-blind filter** (`benchmark/blind_filter.py`): removes every number from
  the prompt; the generator discards and replaces an item if a blind evaluator
  answers it. Threshold: 28%.
- **Live Seed:** `python benchmark/generar_split_privado.py --secret-seed N`
  produces a fresh private 500-item exam (`--assert-fresh` checks zero id overlap).

## Usage

```bash
python benchmark/run_evals.py --selftest          # offline, simulated scientist
python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash  # requires your API key
python benchmark/generar_split_privado.py --secret-seed 20260101 --assert-fresh
```

## Honest limitations

- No external frontier model had been run when this dataset was published;
  `leaderboard.json` v2 has `modelos: []` and `LEADERBOARD_V2.md` is a placeholder.
- Level 2 branches are real simulations of the NEXUS-0 engine (seed 123, prefixes
  604,000 / 609,000, horizon T+15,000); the difficulty imbalance across
  interventions is a property of the engine, not of the generator.
- Level 4: the 4 historical 16M revelations are all `avoid`; `attract` is used as
  a decoy. `reflex_revelation` is a deterministic signal of the reflexive module;
  no consciousness or intent is claimed.
- Level 5: real `core.meta_qsd.evaluate` over 4 bases; 3 `mul` terms and 1 `inhib`
  term (weight 0.8, anchor 2.0); symmetric baseline observations.
- Prompts are in Spanish; `language` lists `en` and `es` because documentation and
  several option labels are in English.

## License and citation

Apache License 2.0 (`LICENSE` in the repository). Software DOI (concept, all
versions): <https://doi.org/10.5281/zenodo.25423450>; version v1.0.0:
<https://doi.org/10.5281/zenodo.25423451>. Repository:
<https://github.com/rafarfafara/nexus-1>.

```bibtex
@software{romera_cordo_nexus1_2026,
  title  = {NEXUS-1: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)},
  author = {Romera Cordo, Rafael Argentino},
  year   = {2026},
  doi    = {10.5281/zenodo.25423451},
  url    = {https://github.com/rafarfafara/nexus-1}
}
```

More detail: `benchmark/PRUEBA_MAXIMA_V2.md` and `preprint/NEXUS-1_Preprint.pdf`.
