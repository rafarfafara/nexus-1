# First real NEXUS-CausalBench v2 leaderboard — run report

**Status: RAN on 2026-12-19 on v2.0 (real model calls, public development set, stratified pilot subsets). v2.0 pilot is legacy/superseded by v2.2 (2026-12-20/21 audit fixes; v2.1 was superseded by the Level-5 token leak).** All calls were made with the user's keys under explicit approval. No score was fabricated; raw traces are in `benchmark/traces/`, with SHA-256 roots in `benchmark/leaderboard.json`.

## Important scope notes

- **The originally requested legacy models were unavailable on the supplied keys (verified 2026-12-19):**
  - `gemini-2.5-pro` and `gemini-2.5-flash` → HTTP 404 "no longer available to new users" (the API points to newer models).
  - Groq `deepseek-r1-distill-llama-70b` and `qwen-qwq-32b` → HTTP 400 "decommissioned".
  - Groq `llama-3.3-70b-versatile` → HTTP 404 "does not exist or no access".
  Available open/free-tier successors on the same keys were run instead and are labelled as such.
- **Pilot subsets, not full 500:** free-tier quotas observed were Gemini **15 requests/minute/model** (HTTP 429 with retry delay) and Groq **100 requests/hour/model + 8000 tokens/minute**. With pacing, retries and resumable checkpoints, this run used deterministic stratified subsets (sampled evenly inside each level): **N=170 (34/level) for Gemini**, **N=50 (10/level) for Groq**. The leaderboard now shows an **N** column; N=170/50 rows must not be compared as full-500 results. The evaluator supports `--resume` and checkpoints so the full 500 can be completed later with higher quotas or across hourly windows.
- **Public dev only:** answers are included in the public file; this is a development measurement, not a blind/held-out claim. Canary accuracy is an integrity check, not a capability correction.

## Results (real runs)

| Model | Provider | N | Raw score | Canary acc. | Non-canary acc. | Canary drop | Level 1 | Level 2 | Level 3 | Level 4 | Level 5 | Trace SHA-256 root |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| gemini-3.1-flash-lite | gemini | 170 | **0.5824** | 0.4615 | 0.6042 | **−0.1427** | 85.3% | 50.0% | 58.8% | 29.4% | 67.7% | `d67c96ca64bc6e50…` |
| gemini-3.5-flash-lite | gemini | 170 | **0.5529** | 0.4615 | 0.5694 | **−0.1079** | 85.3% | 52.9% | 52.9% | 44.1% | 41.2% | `beaff34cf4b5639c…` |
| qwen/qwen3.8-27b | groq | 50 | **0.4600** | 0.2000 | 0.5250 | **−0.3250** | 80.0% | 50.0% | 0.0% | 40.0% | 60.0% | `c85209e3cc5b8bcc…` |
| openai/gpt-oss-120b | groq | 50 | **0.4200** | 0.3000 | 0.4500 | **−0.1500** | 100.0% | 50.0% | 10.0% | 50.0% | 0.0% | `b9b1ca847b44e13c…` |

**Headline:** the four models scored lower on renamed-label canary items (−10.8 to −32.5 percentage points), but **every 95% interval for the overall drop contains zero**, so the pilot does not show a drop. The strongest pilot model, Gemini 3.1 Flash Lite, reaches 58.2% raw accuracy on 170 public-dev items, with 1 of 3 Level-1 canary items right (vs 28 of 31 non-canary Level-1 items) and 46.2% canary accuracy overall. GPT-OSS 120B returned 18 empty answers out of 50 because the output budget ran out, so its row measures the run and not the model. With N=50 pilots and 10 canary items for the Groq models these numbers are noisy; they are a first real curve, not a final ranking.

**Failed / excluded:** `openai/gpt-oss-20b` (Groq) completed 46/50 pilot items and hit HTTP 400 `tool_use_failed` ("Tool choice is none, but model called a tool": `repo_browser.open_file`). It was excluded from the leaderboard rather than patched or reported partially.

## Artifacts

- `benchmark/leaderboard.json` (`v2` section = this legacy v2.0 pilot with 4 models; `v2_1` section initialized empty for superseded v2.1, SHA-256 `da2f12b15cd662e2…`; `v2_2` section initialized empty for corrected v2.2, SHA-256 `1995865676e9f02f…`), `benchmark/LEADERBOARD_V2.md` (legacy pilot), `benchmark/LEADERBOARD_V2_1.md` (v2.1, pending) and `benchmark/LEADERBOARD_V2_2.md` (v2.2, pending real runs)
- `benchmark/canary_curve.json`, `benchmark/CANARY_CURVE.md`, `docs/assets/canary_curve.svg` (overall + per-level canary/non-canary table)
- `benchmark/traces/public_pilot_2026-12-19/eval_traces_<provider>_<slug>.jsonl` (real traces with SHA-256 chains; now **public and tracked** so anyone can recompute scores)
- `benchmark/frontier_run_plan.json` (run metadata, quota notes, retirement evidence)
- `benchmark/frontier_models.json` (presets; next runs target v2.2 `causal_bench_v2_2_500.jsonl`; v2.1 and legacy v2.0 hashes retained for reproducibility)

## How to reproduce / extend

```bash
# dry-run plan (no network)
python benchmark/run_leaderboard.py --dry-run

# with keys in the environment:
export GEMINI_API_KEY=...
export GROQ_API_KEY=...
python benchmark/run_leaderboard.py --run
python benchmark/canary_curve.py --write
```

The evaluator paces requests (`gemini` 4.4 s, `groq` 5.2 s per model), honours HTTP 429 retry delays, retries transient errors, and writes resumable `.progress` checkpoints. To attempt the full N=500 for a model with adequate quota, run `benchmark/run_evals.py --run --provider ... --model ... --bench benchmark/causal_bench_v2_500.jsonl --resume` without `--per-level`; the canary curve automatically picks up the full trace file.

## Honest limitations

- Small pilot N and canary counts (especially Groq N=50, 10 canaries) → wide uncertainty; not a scientific ranking.
- Original target models could not be measured; successors/alternatives are not the same models.
- Public dev set includes answers; contamination cannot be excluded. The old `blind` file was an answer-masked copy of the same dev questions (NOT held-out); true held-out requires fresh private-seed exams (`generar_split_privado.py`) or v3 exact SCM worlds. This v2.0 pilot is **legacy**: 2026-12-20 audit found a v2.0 Level-4 option-only shortcut and Level-3 non-identifiability; fixed in v2.1 (`causal_bench_v2_1_500.jsonl`), which has no frontier results yet.
- `gpt-oss-20b` failure and a few 429 retries are provider/API behavior; traces are exact, no results were invented.

## Post-run audit note (2026-12-20)

An external reviewer's audit (relayed via a community reviewer) reproduced a v2.0 Level-4 option-only shortcut (100/100) and Level-3 non-identifiability; v2.1 fixes both (Level-4 heuristic max 0.25; Level-3 explicit abstention with 16/100 witnesses). The four pilot rows above are **not** comparable across N=170 vs N=50 and are not a single ranking; raw traces are now public in `benchmark/traces/public_pilot_2026-12-19/`. Because free-tier quotas blocked a re-run, **v2.1/v2.2 have no frontier leaderboard yet**; do not present these v2.0 numbers as v2.1/v2.2 scores. A 2026-12-21 self-audit found the v2.1 Level-5 token leak (85/85 non-canary L5 solved by token lookup); v2.2 fixes it (unique laws, opaque tokens, restricted probe values, experiment-quality metrics) and `frontier_models.json` now targets `causal_bench_v2_2_500.jsonl`.

## 2026-12-21 v2.2 pilot (completed)

Same Gemini/Groq keys and pilot sizes (N=170/50) were run on **v2.2** via `run_leaderboard.py --run`; `benchmark/frontier_run_plan_v22.json` records the run and `leaderboard.json` section `v2_2` holds the results. Raw traces are public in `benchmark/traces/public_pilot_2026-12-21/`. Results: gemini-3.1-flash-lite 0.6118 raw / 0.5172 canary; gemini-3.5-flash-lite 0.4412 / 0.3448; qwen/qwen3.8-27b 0.4600 / 0.5714 (positive canary drop on 7 canaries); openai/gpt-oss-120b 0.3600 / 0.2857; openai/gpt-oss-20b failed HTTP 400 and was excluded. Rows with different N are not a cross-model ranking and these are public-dev results. `frontier_models.json` now targets **v3** (`causal_bench_v3_500.jsonl`), which has no frontier results yet.
