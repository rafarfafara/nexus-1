# Does training on nexus-causal-traces-50k help? Protocol

Status: **not run**. It needs a GPU, which this project does not have. No effect of the data set is claimed.

## Question
Does a small open model answer causal questions better after supervised training on the 50,000 published traces,
including questions that do not look like them?

## Runs
| Arm | Training data |
|---|---|
| A | none (the base model) |
| B | the 50,000 traces |
| C | the same rows with the reasoning replaced by the final answer only |
| D | the same number of tokens of a general instruction data set |

C separates "learned the answers' format" from "learned from the reasoning", and D separates the effect of these data from the
effect of any training. One model of 3 to 8 billion parameters, LoRA with rank 16, learning rate 1e-4, two epochs, three training
seeds per arm. Any standard trainer works, for example `trl sft` with `--use_peft`. The settings are not tuned on the tests below.

## Tests
1. NEXUS v3.1, a new private exam per seed, by track. Never the public file.
2. Transfer: Track X4 (`benchmark/extended_tracks.py`), CLadder and Corr2Cause with the corrected labels.
3. Damage: a general test, for example MMLU, before and after.
4. Written reasoning: `benchmark/audit_reasoning.py` on the answers.

## Reading the result, fixed in advance
- The main comparison is B against D on test 1, with an exact test on discordant items and Holm's correction over the tracks.
- A gain on test 1 without a gain on test 2 is reported as learning the format of this benchmark, not causal reasoning.
- Track 4 of v3.1 uses the same four strategies in every exam, and a small network learns them
  (`benchmark/neural_attack_report.json`). A gain there is not evidence of reasoning.
- All the arms are published, also if nothing improves.
