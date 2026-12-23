# NEXUS-CausalBench v3.1

500 items, five tracks × 100, chance = 25%. Generator: `benchmark/nexus_v31.py`. Data: `benchmark/causal_bench_v3_1_500.jsonl`.

## Why v3 was replaced

We attacked v3 with rules that do no causal reasoning:

| Problem in v3 | Evidence |
|---|---|
| Track 2 (`scm_ate`): compute the plain association, pick the nearest option, abstain if only two variables are observed | 75/100 |
| Track 3 (`scm_adjustment`): the options alone reveal the template, and so the answer | 85/85 non-canary items |
| Private exams reused canary aliases found in public files | In tracks 3, 4 and 5, every reused alias set we checked had the same answer |
| Some secret seeds produced a repeated track-4 item and the generator failed | 4 of 200 seeds |

## What changed

- **Track 2** uses random DAGs with 4 or 5 observed variables and up to 2 latent ones, not four templates. The complete Tian–Shpitser algorithm decides whether the effect is identifiable. The 25 × 4 causes are: no latents; latents with a valid backdoor set; latents where only another strategy works (such as front-door); and not identifiable. The plain association is always one of the options.
- **Track 3** uses random DAGs with 6 or 7 observed variables and up to 2 latent ones. Every item offers `{}`, one single variable, one pair and "none", so the options look alike whatever the answer is.
- **Tracks 1, 4 and 5** keep the v3 task with new items. Track 4 no longer repeats questions.
- **Canary aliases** depend on the exam seed.

## Shortcut scores

| Attack | v3 | v3.1 public | v3.1 private, mean of 40 exams (max) |
|---|---:|---:|---:|
| Track 2: plain association | 50% | 8% | 8% (8%) |
| Track 2: association, abstain if two observed variables | 75% | 8% | 8% (8%) |
| Track 2: association, abstain if any latent | 64% | 33% | 33% (33%) |
| Track 2: adjust for every observed variable | 51% | 34% | 40% (48%) |
| Track 2: discard association, take nearest number | 27% | 40% | 43% (49%) |
| Track 2: discard association and adjust-for-everything numbers | 14% | 39% | 41% (47%) |
| Track 3: options only | 100% | 24% | 21% (33%) |
| Track 3: drop descendants of X, take largest set | 72% | 25% | 25% (25%) |
| Track 3: "none" if any latent, else the rule above | 97% | 25% | 25% (25%) |

"Options only" excludes canaries and answers each item from the other items that offer the same sets or, if there are none, sets of the same shape.

## How answers are checked

`tests/verificar_nexus_v31.py` checks one public and three private exams:

- Every identifiable effect is recomputed from the graph and the observed table, and must match full enumeration.
- On the public file, identifiability is also checked without the algorithm: in a random model with six-valued latents, can the effect move while the observed distribution stays fixed? Both methods agree on all 75 graphs with latents.
- No attack may exceed 52% on track 2 or 40% on track 3.

## Limits

- **Track 2 is not at chance under attack.** Discarding wrong numbers narrows the options, so read scores below about 50% as no evidence of causal reasoning.
- We only tested the attacks listed here. Others may exist.
- Tracks 1, 4 and 5 were not redesigned. Track 1 is mostly arithmetic and track 4 is matching a rule table.
- Variables are binary, graphs are small and prompts are in Spanish.
- A model with a code tool could solve tracks 2 and 3 by writing the algorithm. Report whether tools were allowed.
- No language model has been evaluated on v3.1 yet.

## Use

```bash
python benchmark/nexus_v31.py --attack                                   # shortcut scores, v3 vs v3.1
python benchmark/run_evals.py --run --provider gemini --model <model>    # needs GEMINI_API_KEY
python benchmark/generar_examen_v3_privado.py --secret-seed <N> --assert-fresh
```
