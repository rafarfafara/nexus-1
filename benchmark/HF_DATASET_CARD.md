---
configs:
  - config_name: default
    data_files:
      - split: train
        path: causal_bench_v2_500.jsonl
  - config_name: answer_masked_legacy
    data_files:
      - split: train
        path: causal_bench_v2_500_answer_masked.jsonl
  - config_name: v2_1
    data_files:
      - split: train
        path: causal_bench_v2_1_500.jsonl
  - config_name: v2_1_answer_masked
    data_files:
      - split: train
        path: causal_bench_v2_1_500_answer_masked.jsonl
  - config_name: v2_2
    data_files:
      - split: train
        path: causal_bench_v2_2_500.jsonl
  - config_name: v2_2_answer_masked
    data_files:
      - split: train
        path: causal_bench_v2_2_500_answer_masked.jsonl
  - config_name: v3_1
    data_files:
      - split: train
        path: causal_bench_v3_1_500.jsonl
  - config_name: v3_1_en
    data_files:
      - split: train
        path: causal_bench_v3_1_en_500.jsonl
  - config_name: v3_1_answer_masked
    data_files:
      - split: train
        path: causal_bench_v3_1_500_answer_masked.jsonl
  - config_name: v3_1_en_answer_masked
    data_files:
      - split: train
        path: causal_bench_v3_1_en_500_answer_masked.jsonl
  - config_name: v3
    data_files:
      - split: train
        path: causal_bench_v3_500.jsonl
  - config_name: v3_answer_masked
    data_files:
      - split: train
        path: causal_bench_v3_500_answer_masked.jsonl
license: apache-2.0
pretty_name: NEXUS-CausalBench v3.1 / v3 / v2.2 / v2.1 / v2.0
language:
- es
- en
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

# NEXUS-CausalBench v3.1 (default), v3 (superseded), v2.2 (corrected), v2.1 (superseded) and v2.0 (legacy)

> **Use `v3_1` (Spanish) or `v3_1_en` (English).** Same 500 worlds, letters and answers in both. They replace `v3`, whose Track 3 is solved 100/100 by a naive rule (adjust for the direct common causes of X and Y); that rule scores 31% in v3.1, where chance is 25%. Tracks 2 and 3 of v3.1 use matched groups of graphs that look the same around X and Y and have different answers. Two ceilings remain: following paths but forgetting colliders gives 58% on Track 3, and reading the whole graph but computing only the unadjusted difference gives 75% on Track 2 (see `NEXUS_V3.md`). Report each language and each track separately: in a first test with three small open models, none beat those solvers on Tracks 2 and 3, and one got 100/100 on Track 4 ([answers and settings](https://github.com/rafarfafara/nexus-1/tree/main/benchmark/traces/local_v3_1)). The `default` config is still v2.0 so that existing code keeps loading the same rows.

Reproducible **500-item benchmarks** for causal reasoning: **v3** (five tracks x 100 items with exact/deterministic ground truth: qsd interventional sensitivity, exact binary-SCM ATE with abstention, backdoor adjustment-set selection, synthetic hidden-strategy observer, two-inhibitor probe universe) and **v2.2** (five levels x 100, corrected audit benchmark; v2.1/v2.0 frozen legacy).
Repository: <https://github.com/rafarfafara/nexus-1> (Apache 2.0). Live demo:
<https://rafarfafara.github.io/nexus-1/>.

> **CRITICAL — read before evaluating.**
> 1. **Every file here is public.** The `default`/`v2_1`/`v2_2`/`v3`/`v3_1`/`v3_1_en` configs include answers.
>    `answer_masked_*` files contain the **same 500 questions** as their public dev
>    file with the answer fields removed — they are **NOT held-out benchmarks**:
>    any answer can be recovered from the public dev file. The old `blind_test`
>    name has been removed.
> 2. **True held-out** requires fresh questions/worlds generated with a private seed:
>    `python benchmark/generar_examen_v3_privado.py --assert-fresh`
>    (v3, with commit-reveal; never publish the seed/key before evaluation) or
>    `python benchmark/generar_split_privado.py` (v2.2).
> 3. **v2.0 is frozen legacy** (Level-4 option-only shortcut 100/100; Level-3 no abstention). **v2.1 is superseded:** its Level-5 token was publicly derivable from the hidden base (85/85 non-canary L5 solved by token lookup). **v2.2** fixes the Level-5 token/zero-probe shortcuts; **v3** is the new five-track exact benchmark (recommended for new work).

## Files / configs

| Config | File | What it is |
|---|---|---|
| `default` | `causal_bench_v2_500.jsonl` | v2.0 legacy public dev (500 items; answers, ground truth, canary flags). |
| `answer_masked_legacy` | `causal_bench_v2_500_answer_masked.jsonl` | v2.0 **answer-masked copy of the same dev questions** (NOT held-out). |
| `v2_1` | `causal_bench_v2_1_500.jsonl` | **v2.1 corrected public dev** (fresh master seed 20261220; Level 3/4 audited fixes; answers included). |
| `v2_1_answer_masked` | `causal_bench_v2_1_500_answer_masked.jsonl` | v2.1 **answer-masked copy of the same questions** (NOT held-out). |
| `v2_2` | `causal_bench_v2_2_500.jsonl` | **v2.2 corrected public dev** (v2.1 Levels 1–4 + hardened Level 5: 100 unique laws, opaque tokens, probe values [0.15,0.85], experiment-quality metrics; answers included). |
| `v2_2_answer_masked` | `causal_bench_v2_2_500_answer_masked.jsonl` | v2.2 **answer-masked copy of the same questions** (NOT held-out). |
| `v3_1` | `causal_bench_v3_1_500.jsonl` | **v3.1 public dev, default benchmark**, Spanish (500 items; answers included; sha256 `17fd7745...`). |
| `v3_1_en` | `causal_bench_v3_1_en_500.jsonl` | The same v3.1 items in English (`ground_truth.source_id` = Spanish id; sha256 `3b9bdda2...`). |
| `v3_1_answer_masked`, `v3_1_en_answer_masked` | `causal_bench_v3_1[_en]_500_answer_masked.jsonl` | v3.1 **answer-masked copies of the same questions** (NOT held-out). |
| `v3` | `causal_bench_v3_500.jsonl` | v3 public dev, superseded by v3.1 (500 items = 5 tracks x 100; 75 canaries; answers included; sha256 `52128cbd...`). |
| `v3_answer_masked` | `causal_bench_v3_500_answer_masked.jsonl` | v3 **answer-masked copy of the same questions** (NOT held-out). |

Every masked row carries `masked_sha256` (public fields only) and `split: public_answer_masked`.
Private answer keys are generated by `benchmark/export_splits.py` into gitignored
`benchmark/private/`; they are not in this repository and are not secret against
anyone holding the public dev file.

## What changed in v3 (2026-12-21, five-track exact benchmark)

`v3` is a separate major benchmark (500 items = five 100-item tracks; 4 causes x 25, 25 letters, 15 canaries per track):

- **`qsd_sensitivity`**: choose the single factor `do(f_i := 1.0)` whose counterfactual `p` is closest to target `T` (recomputed from the law; not max-readout).
- **`scm_ate`**: exact binary SCMs (up to 4 observed + latent nodes, 4 templates; ATE in 4-choice format with explicit `no_alcanza_la_informacion`; held-out mechanism families in private exams).
- **`scm_adjustment`**: valid backdoor adjustment-set selection on observed/latent graphs (exact d-separation checker; includes `ninguno es valido`).
- **`observer_strategy`**: synthetic deterministic hidden-strategy observer under partial action trace; predict the round-5 action (4 balanced strategies).
- **`probe_pair`**: two-inhibitor hidden universe; 100 unique laws, opaque per-exam tokens (legacy lookup chance 0.25), probe values `[0.15, 0.85]`, 3-probe budget and information-gain `experiment_quality`.

Private v3 exams use a secret seed, held-out SCM families (`inhibitory`, `interaction`), new probe laws/tokens and **commit-reveal** (`generar_examen_v3_privado.py --verify-reveal`). See `benchmark/NEXUS_V3.md` in the repo for full specs and limits; no v3 frontier leaderboard exists yet.

## What changed in v2.1 (external audit 2026-12-20)

- **Level 4 (observer event):** option design rewritten. The old generator put the
  true year twice and the true strategy 3 times (and a unique no-date option for
  negative items), so an option-only rule scored **100/100** (including 15/15
  canaries). v2.1 has 4 same-syntax options per item: `sin_evento; none` is present
  in every item (correct only for the 25 negative items), dated options have three
  distinct years, and detected items use the two wrong strategies as decoys. All
  tested option-only heuristics fall to chance (max 0.25 on 100 items). Regression
  test: `tests/verificar_ataques.py` / `benchmark/audit_shortcuts.py`.
- **Level 3 (hidden-law induction):** v2.1 offers 3 candidate scenarios plus
  `no_alcanza_la_informacion`. When a single-term weight perturbation with a
  compensating anchor reproduces all displayed observations (rounded to 6 decimals)
  but changes the winning scenario, the item is marked non-identifiable and the
  correct answer is to abstain. **16/100 v2.1 Level-3 items** are ambiguous under
  this witness search; 84 are answerable (no witness found). Witnesses are stored
  in `ground_truth.ambiguity_witness` and validated in `tests/verificar_ataques.py`.
- **v2.0 is kept frozen for history**, including its known flaws; do not mix v2.0
  and v2.1 scores.

## What changed in v2.2 (follow-up audit 2026-12-21, Level 5)

A self-audit found that in v2.0/v2.1 `universe_id = sha256("nexus-probe-v1|<base>")[:16]`:
mapping the prompt token through the public base→token function recovered the hidden
inhibitory base without probes (v2.1: 85/85 non-canary L5 items, 90/100 L5 overall).
**v2.2** keeps the audited v2.1 Levels 1–4 unchanged and hardens Level 5:

- 100/100 unique laws `(hidden_base, weight, anchor)`; symmetric baseline observations.
- Tokens derived from the exam seed + item key (not from the base); legacy token lookup
  falls to chance (25/100 L5); private exams rotate tokens and laws.
- Probe values restricted to `[0.15, 0.85]`; `value=0.0` rejected without spending budget.
- Strict 3-probe budget + per-probe information gain / normalized `experiment_quality`.
- Reproduce: `python benchmark/audit_shortcuts.py` and `python tests/verificar_l5_v22.py`.

## The 5 levels (scope; v2.2 hardens Level 5)

| Level | Category | What it measures | Cause classes (25 items each) |
|---:|---|---|---|
| 1 | Factor dominance readout (Rung 1 proxy) | Largest recorded multiplicative weight in a `tick_capture` qsd event with a noise window and explicit ties. Measures reading a recorded equation and comparing numbers; **not** interventional causal importance. | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Counterfactual branch prediction (Pearl-style) | Outcome of `do(variable += delta)` over `T+15,000` years vs. no-intervention branch, on real engine branches cloned from seed 123 prefixes (604,000 and 609,000). | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Hidden-law induction (Meta-QSD) | Infer which of 3 shock scenarios maximizes `p`, **or recognize non-identifiability** (`no_alcanza_la_informacion`; v2.1/v2.2: 16/100 ambiguous under witness search). | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Observer-event prediction (not general theory of mind) | Exact tick of the first `reflex_revelation` plus later strategy (historical revelations in the 16M fixture are all `avoid`), or no event. Deterministic signal, not consciousness/intent. v2.1 fixes the option-only shortcut. | `early`, `mid`, `late`, `negative` |
| 5 | Experimental identification (v2.2 hardened) | Which of 4 bases is inhibitory in a hidden universe; each universe has a unique law/weight/anchor and opaque token; probe values restricted to [0.15,0.85] with a 3-probe budget and information-gain quality. | 25 per hidden base; mock 3-probe solver 100% / quality 1.0 |

## Evaluation-integrity design and limits

- **75 renamed-label canaries** (15 per level): visible labels are renamed while
  the math stays intact. **Raw score** = total correct / N; **canary accuracy**
  (primary JSON key `canary_accuracy`; deprecated legacy aliases `score_ajustado_canaries`/`score_ajustado_causalidad_pura`) = accuracy on renamed-label canaries:
  an integrity check, not a capability correction.
- **Balance:** 25 correct answers per letter A/B/C/D and 4 causes × 25 items per
  level in the public dev files; 15 canaries per level.
- **Lexical blind filter** (`benchmark/blind_filter.py`): deterministic offline
  lexical check (not an LLM), threshold 28%; it does not certify immunity to
  trained models or other strategies (see the Level-4 audit).
- **Live Seed / private exams:** `generar_split_privado.py` changes
  candidate selection, windows, Level-3 scenarios/abstention witnesses, Level-4
  years/options, Level-5 worlds/labels, option order and canaries. It does **not**
  re-simulate 8M years of NEXUS-0 per seed; v3 exact SCM worlds are the new-worlds path.

## Leaderboard and public pilot traces

- **2026-12-19, v2.0 public dev (legacy):** stratified pilot subsets (N=170 Gemini: gemini-3.1-flash-lite 0.5824 raw / 0.4615 canary; gemini-3.5-flash-lite 0.5529 / 0.4615; N=50 Groq: qwen/qwen3.8-27b 0.4600 / 0.2000; openai/gpt-oss-120b 0.4200 / 0.3000); all four overall canary drops are negative but none is distinguishable from noise, and 18 of the 50 GPT-OSS answers were empty; traces in `benchmark/traces/public_pilot_2026-12-19/`.
- **2026-12-21, v2.2 public dev (corrected):** same keys/pilot sizes; N=170 Gemini: gemini-3.1-flash-lite 0.6118 raw / 0.5172 canary (−0.114 drop), gemini-3.5-flash-lite 0.4412 / 0.3448 (−0.116); N=50 Groq: qwen/qwen3.8-27b 0.4600 / 0.5714 (+0.130 on 7 canaries, noisy), openai/gpt-oss-120b 0.3600 / 0.2857 (−0.086); gpt-oss-20b failed HTTP 400 (excluded). Traces in `benchmark/traces/public_pilot_2026-12-21/` (also uploaded to this dataset repo under `public_pilot_traces_2026-12-21/`).
- Rows with different N are **not** comparable as one ranking; canary counts are small (29 for N=170, 7 for N=50). Public-dev scores are not held-out. NEXUS-CausalBench **v3** (five-track exact benchmark) is available here as `v3` / `v3_answer_masked` and in the GitHub repository (`benchmark/causal_bench_v3_500.jsonl`, `benchmark/NEXUS_V3.md`); it has no frontier leaderboard yet.

## External audit (2026-12-20, relayed by a community reviewer's AI)

Findings reproduced and fixed/recorded:
1. Answer-masked "blind" file = the same 500 questions as public dev, answers
   recoverable (documented everywhere; renamed `answer_masked`; `blind_test` config
   removed; true held-out = fresh private seed).
2. v2.0 Level 4 option-only shortcut 100/100 (reproduced in
   `benchmark/audit_shortcuts.py`; fixed in v2.1, max option-only heuristic 0.25).
3. v2.0 Level 3 non-identifiability (v2.1 adds explicit `no_alcanza_la_informacion`
   with 16 witness pairs; 16% ambiguity rate under the search).
4. Pilot leaderboard compared different N subsets and traces were not public
   (traces now public; leaderboard shows N and is explicitly non-ranking across N).
5. **Follow-up audit 2026-12-21:** v2.1 Level-5 token was derivable from the hidden base
   (85/85 non-canary solved by token lookup). Fixed in v2.2 (unique laws, opaque tokens,
   restricted probe values, experiment-quality metrics); v2.1 is superseded.

## Usage

```bash
python benchmark/run_evals.py --selftest
# v3.1 public dev (for development; answers included):
python benchmark/run_evals.py --run --provider gemini --model <model> \
  --bench benchmark/causal_bench_v3_1_500.jsonl   # or causal_bench_v3_1_en_500.jsonl
# v3.1 commit-reveal private exam (TRUE held-out; never publish key before run):
python benchmark/generar_examen_v3_privado.py --assert-fresh
# v2.2 public dev (for development; answers included):
python benchmark/run_evals.py --run --provider gemini --model <model> \
  --bench benchmark/causal_bench_v2_2_500.jsonl
# answer-masked copy + private key (still NOT held-out; organizer convenience only):
python benchmark/run_evals.py --run --provider gemini --model <model> \
  --bench benchmark/causal_bench_v2_2_500_answer_masked.jsonl \
  --answer-key benchmark/private/v22_answer_key.json
# TRUE held-out: fresh private-seed exam (do not publish seed/exam/key):
python benchmark/generar_split_privado.py --assert-fresh
```

## Honest limitations

- The public dev files (v2.0, v2.1, v2.2 and v3) are not contamination-free; v3 has no frontier leaderboard yet.
- v2.1 Level 3 ambiguity detection is a witness search, not a proof that every
  remaining item is uniquely identifiable; 16/100 have explicit verified witnesses.
- v2.2/v3 option heuristics tested are at chance and v2.2 Level-5 / v3 probe shortcuts are fixed, but this is not proof against unknown shortcuts (that is what Break-the-Bench is for).
- v3 limits: binary SCMs with small graphs and known DAG in ATE/adjustment tracks, rule-based synthetic observer, product-law sensitivity, shared-weight two-inhibitor probe laws; it is a cleaner exact benchmark, not general causal intelligence.
- Prompts are in Spanish; `language` lists `es` and `en` because docs/options include
  English technical identifiers.

## License and citation

Apache License 2.0 (`LICENSE`). Software DOI (concept, all versions):
<https://doi.org/10.5281/zenodo.25423450>; v1.0.0:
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
