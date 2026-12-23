---
license: apache-2.0
language:
- en
tags:
- causal-reasoning
- sft
- dpo
- reasoning-traces
- nexus
pretty_name: NEXUS Causal Traces 50K (SFT + DPO)
size_categories:
- 10K<n<100K
configs:
- config_name: sft
  data_files:
  - split: train
    path: sft.jsonl
- config_name: dpo
  data_files:
  - split: train
    path: dpo.jsonl
---

# NEXUS Causal Traces 50K (SFT + DPO)

**50,000 exact-answer causal reasoning traces** for supervised fine-tuning (SFT) and direct preference optimization (DPO), generated deterministically by NEXUS-1 (`benchmark/build_causal_traces_50k.py`, v1.0.0).

Every preference pair contrasts a **chosen** step-by-step exact deduction with a **rejected** shortcut. No answer is guessed: each chosen answer is validated before writing against recorded numeric weights or exact enumeration ground truth.

## Files

| Config | File | Rows | Format |
|---|---|---:|---|
| `sft` | `sft.jsonl` | 50,000 | `{id, messages:[user, assistant], source}` |
| `dpo` | `dpo.jsonl` | 50,000 | `{id, prompt, chosen, rejected, metadata}` |

The manifest (`manifest.json`) records counts, source provenance, SHA-256 of each file and the exact schema notes.

## Composition

| Source | Rows | What the model learns |
|---|---:|---|
| `causal_dag_event` | 35,025 | Read the numeric factor weights of a real recorded NEXUS CausalDAG event and deduce the dominant factor (7,220), a pairwise comparison (21,129) or the full ranking (6,676). Rejected = lexical salience shortcut (pick the factor that "sounds" causal from the description). |
| `scm_v3_exact` | 14,975 | Solve exact binary structural causal models (templates: confounder, front-door, mediator, latent confounder; families: linear, threshold, inhibitory, interaction). Chosen = backdoor / front-door / empty adjustment or mathematically justified abstention (`not point-identifiable`); rejected = naive conditioning or template pattern-match shortcut. |

SCM training worlds come from a dedicated training seed (`880123`, split `train`) and do not overlap with the public benchmark dev split or the blind test split of NEXUS-CausalBench v2.

## Known problems (audit of 2026-12-23)

- **Identifiers as causes.** In 6,275 of the 7,220 "dominant factor" rows the chosen answer is a numeric identifier (`agent_id`, `civ_id`), because it is the largest recorded number. 11,743 of the 21,129 comparisons and 6,275 of the 6,676 rankings have the same problem. These rows teach number comparison, not causality.
- **Shared events with the benchmark.** 75 of the 100 Level 1 events of NEXUS-CausalBench v2.2 also appear in `causal_dag_event`. Do not report v2.x Level 1 scores of a model trained on this data.
- **Rejected answers give themselves away.** About 94% say that they skip the comparison or match a pattern, so a preference model can learn the wording instead of the reasoning.

The `scm_v3_exact` rows are not affected by the first two problems.

## Intended use and limits

- **Use:** research on causal reasoning, SFT/DPO data mixtures, calibration and abstention training.
- **Not claimed:** these traces are not human-written explanations; they are deterministic derivations from exact finite models and recorded event weights. They teach the arithmetic of identification and the discipline of reading weights, not open-world causal discovery.
- Real-event prompts contain engine field names such as `agent_id` or `year` as numeric factors; this reflects the recorded CausalDAG schema.
- The SCM traces cover binary variables and small graphs (at most 5 nodes); continuous variables and hidden-structure discovery are future work.
- License: Apache-2.0. No personal data is included.

## Reproduce

```bash
python benchmark/build_causal_traces_50k.py          # rebuilds the exact 50,000 traces
python tests/verificar_traces_50k.py                  # validates answers and hashes
```

## Citation

If you use these traces, cite NEXUS-1 v1.0.0 (DOI `10.5281/zenodo.25423451`) and link this dataset.
