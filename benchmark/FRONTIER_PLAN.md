# First real NEXUS-CausalBench v2 leaderboard — run plan (item 7)

**Status: BLOCKED on API keys.** No LLM was called and no model score was invented. This environment has no `GEMINI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY`; the runner emits an explicit `blocked_no_keys` plan until a key is provided.

## Target models (open / free tiers where available)

| Preset | Label | Primary option | Fallbacks |
|---|---|---|---|
| `gemini-2.5-pro` | Gemini 2.5 Pro | `gemini` / `gemini-2.5-pro` (`GEMINI_API_KEY`) | — |
| `gemini-2.5-flash` | Gemini 2.5 Flash | `gemini` / `gemini-2.5-flash` (`GEMINI_API_KEY`) | — |
| `deepseek-r1` | DeepSeek-R1 | `openrouter` / `deepseek/deepseek-r1:free` (`OPENROUTER_API_KEY`) | `deepseek/deepseek-r1`, Groq `deepseek-r1-distill-llama-70b` |
| `qwen-qwq-32b` | Qwen QwQ-32B | `openrouter` / `qwen/qwq-32b:free` (`OPENROUTER_API_KEY`) | `qwen/qwq-32b`, Groq `qwen-qwq-32b` |
| `llama-3.3-70b` | Llama 3.3 70B | `openrouter` / `meta-llama/llama-3.3-70b-instruct:free` (`OPENROUTER_API_KEY`) | paid instruct, Groq `llama-3.3-70b-versatile` |

Provider model ids may change; edit `benchmark/frontier_models.json` if a live endpoint returns 404. Free-tier rate limits may require spacing runs (the evaluator retries 429 with exponential backoff).

## What the run does

1. `benchmark/run_evals.py --run --provider ... --model ...` evaluates all **500 public dev items** (5 levels × 100, 75 renamed-label canaries), temperature 0, strict answer extraction, SHA-256 chained traces.
2. `benchmark/canary_curve.py --write` recomputes the **canary integrity curve**: canary accuracy vs non-canary accuracy and the drop, overall and per level, plus `docs/assets/canary_curve.svg`, `benchmark/CANARY_CURVE.md`, `benchmark/canary_curve.json`.
3. `benchmark/leaderboard.json` v2 `modelos` and `benchmark/LEADERBOARD_V2.md` are updated by the evaluator.

**Scope honesty:** this is the **public dev set** (answers visible). It is the first real curve, not a held-out claim. The blind split (`causal_bench_v2_500_blind.jsonl` + private key) and Live Seed exams are the held-out path and require organizer execution. Canary accuracy is an integrity check, not a scientific correction.

## Commands

```bash
# 1) inspect presets and missing keys (no network)
python benchmark/run_leaderboard.py --list
python benchmark/run_leaderboard.py --dry-run

# 2) with keys in the environment (explicit approval + budget):
export GEMINI_API_KEY=...        # and/or GROQ_API_KEY, OPENROUTER_API_KEY
python benchmark/run_leaderboard.py --run
python benchmark/canary_curve.py --write

# 3) subset example
python benchmark/run_leaderboard.py --run --only gemini-2.5-flash,deepseek-r1
```

`--plan-out` writes `benchmark/frontier_run_plan.json` (currently `status: blocked_no_keys`, with per-preset missing keys and exact command). Failed provider attempts are recorded; nothing is silently retried into a fake result. Keys are read only from environment variables and never written to disk.

## What the curve will show

For each preset: raw score, canary accuracy, non-canary accuracy, and `canary_drop = canary_accuracy − non_canary_accuracy`. A negative drop means the model did worse when factor labels were permuted, exposing a lexical/positional shortcut rather than number reading. Per-level rows are added when trace files are present (they are written by every run).

## Estimate

500 items × 5 levels with `temperature=0`: a few hundred thousand input tokens per model plus output tokens; Flash/free tiers are cheap, reasoning models (DeepSeek-R1, QwQ) produce longer outputs and may hit free-tier rate limits. No cost was incurred here.
