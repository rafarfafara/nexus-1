# NEXUS-CausalBench v2 — Leaderboard submissions

External researchers can submit verified trace files by Pull Request. The bot **never trusts claimed scores**: it audits every trace's SHA-256 chain, recomputes correctness and metrics from the 500 public dev answers, and only then updates `benchmark/leaderboard.json`, `benchmark/LEADERBOARD_V2.md` and the canary curve.

## Scope (important)

- Automated PR verification covers the **public dev set** `benchmark/causal_bench_v2_500.jsonl` (500 items with answers). It is a development set: scores on it are **not** held-out claims.
- The **answer-masked copies** (`*_answer_masked.jsonl` + private key) repeat the same 500 public dev questions with answers removed and are **NOT held-out**; **Live Seed** / fresh private-seed exams are organizer-run only; do not submit them as PR trace files.
- The 75 renamed-label canary items are an **integrity diagnostic** (reported as "canary accuracy" / primary JSON key `canary_accuracy`, deprecated legacy alias `score_ajustado_causalidad_pura`), not a scientific capability correction.

## Submit a model

1. Run the evaluator on the public dev benchmark and save traces:

```bash
python benchmark/run_evals.py --run --provider <provider> --model <model> \
  --traces-out leaderboard/submissions/<slug>/traces.jsonl
```

`--run` requires the provider's API key in your environment (`GEMINI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY`). Never commit keys, prompts with secrets, or raw credentials.

2. Create `leaderboard/submissions/<slug>/submission.json`:

```json
{
  "schema_version": 1,
  "model": "gemini-2.5-flash",
  "provider": "gemini",
  "benchmark": "causal_bench_v2_500.jsonl",
  "bench_sha256": "<v2.bench_sha256 from benchmark/leaderboard.json>",
  "traces_file": "traces.jsonl",
  "submitted_by": "Name or handle (optional)",
  "claimed": {"raw_score": 0.0, "canary_accuracy": 0.0}
}
```

`claimed` is optional; if present it must match the recomputed values. A template is in `leaderboard/template/submission.json`.

3. Open a Pull Request touching `leaderboard/submissions/**`.

- The `Leaderboard verification` workflow runs `scripts/verify_leaderboard_submission.py --all` on the base branch scripts (never on PR-modified code).
- It checks: 500 unique ids matching the benchmark, item/prompt/response/trace SHA-256 fields, provider/model consistency, recomputed correctness, recomputed raw score and canary accuracy.
- On success the bot comments the verified metrics (same-repository PRs) and writes them to the Actions step summary (forks).
- After merge to `main`, the workflow applies the submission, regenerates the leaderboard, canary curve and explorer page, and commits the result automatically.

## Local verification

```bash
python scripts/verify_leaderboard_submission.py --submission-dir leaderboard/submissions/<slug>
# apply locally (maintainers):
python scripts/verify_leaderboard_submission.py --all --apply --update-curve
python benchmark/canary_curve.py --write
```

## Honest limitations

- A PR trace file proves "these are the traces whose hashes are in this file", not that a specific model produced them; reviewers should check `submitted_by`, provider/model naming and reproducibility. Organizers can re-run any submission at their discretion.
- Public dev scores are not held-out and can reflect contamination. Use fresh private-seed exams (`benchmark/generar_split_privado.py --secret-seed <private>`) or v3 exact SCM worlds for held-out evaluation.
- The bot is deterministic and offline: it makes no LLM calls and spends no API credits.
