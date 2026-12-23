# NEXUS-1

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**English** · [Español](README_ES.md)

**NEXUS-CausalBench tests whether a language model reasons about causes or takes shortcuts.** It generates new causal worlds from a secret seed, computes the exact answer for each one, and measures how well rules without causal reasoning score on the same questions.

## What it measures

Version 3.1 has 500 multiple-choice questions, 100 per track. Guessing scores 25%.

| Track | The model must |
|---|---|
| 1 `qsd_sensitivity` | Choose which factor to change to bring a probability closest to a target |
| 2 `scm_ate` | Compute a causal effect from a graph and a table, or say that it cannot be known |
| 3 `scm_adjustment` | Choose the variables to adjust for, if any offered set works |
| 4 `observer_strategy` | Infer an agent's rule from partial behavior and predict its next action |
| 5 `probe_pair` | Find two hidden inhibitors with at most three experiments |

## Why trust a score

- **Exact answers.** Track 2 and 3 answers are recomputed from the graph by independent tests.
- **Known shortcut scores.** In 40 private exams, the strongest rule we tried averaged 43% on track 2 and 25% on track 3. The same kind of rules scored 75% and 100% on v3.
- **Private exams.** Each secret seed creates new questions, and a hash published beforehand proves the exam was not changed afterwards.

**No model has been evaluated on v3.1 yet.** Limits and full attack table: [v3.1 spec](benchmark/NEXUS_V3_1.md).

## Quickstart

```bash
git clone https://github.com/rafarfafara/nexus-1 && cd nexus-1
pip install -r requirements.txt
python benchmark/nexus_v31.py --attack                  # shortcut scores, no API key
python benchmark/run_evals.py --run --provider gemini --model <model>   # needs GEMINI_API_KEY
python benchmark/generar_examen_v3_privado.py --secret-seed <N> --assert-fresh
```

The public questions include their answers, so use them for development. Use a private exam for any score you want to report.

## More

- **Break it:** [bounty rules](BOUNTY.md) · **Submit a model:** [leaderboard guide](leaderboard/README.md)
- **Earlier versions:** [v3](benchmark/NEXUS_V3.md) and [v2.x](benchmark/PRUEBA_MAXIMA_V2.md) stay frozen, including the [v2.2 pilot results](benchmark/LEADERBOARD_V2_2.md). The PyPI package and Hugging Face dataset do not include v3.1 yet.
- **The simulator:** this repository also holds the NEXUS civilization simulator (Rust and Python), a red-teaming track, training traces and a web demo. See the [full technical README](documentacion/README_COMPLETO_EN.md), the [demo](https://rafarfafara.github.io/nexus-1/) and the [preprint](preprint/NEXUS-1_Preprint.pdf).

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
