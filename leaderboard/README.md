# NEXUS-CausalBench v2.2 / v2.1 / v2.0 — Leaderboard submissions

External researchers can submit verified trace files by Pull Request. The bot **never trusts claimed scores**: it audits every trace's SHA-256 chain, recomputes correctness and metrics from the 500 public dev answers, and only then updates `benchmark/leaderboard.json`, the corresponding Markdown leaderboard and the canary curve.

## Scope (important)

- Automated PR verification covers the **public dev set only** (500 items with answers). The default is the corrected **v2.2** file `benchmark/causal_bench_v2_2_500.jsonl` (section `v2_2` in `leaderboard.json`, rendered in `benchmark/LEADERBOARD_V2_2.md`). Superseded **v2.1** (`causal_bench_v2_1_500.jsonl`, section `v2_1`, `benchmark/LEADERBOARD_V2_1.md`; Level-5 token leak) and frozen legacy **v2.0** (`causal_bench_v2_500.jsonl`, section `v2`, `benchmark/LEADERBOARD_V2.md`; Level-4 option shortcut) are still accepted if a submission declares them, clearly labelled as legacy/superseded.
- Scores on public dev are **not** held-out claims and may reflect contamination.
- The **answer-masked copies** (`*_answer_masked.jsonl` + private key) repeat the same 500 public dev questions with answers removed and are **NOT held-out**; **Live Seed** / fresh private-seed exams and the v3 exact-SCM private exam are organizer-run only; do not submit them as PR trace files.
- The 75 renamed-label canary items are an **integrity diagnostic** (reported as "canary accuracy" / primary JSON key `canary_accuracy`, deprecated legacy alias `score_ajustado_causalidad_pura`), not a scientific capability correction. Ambiguous responses (conflicting options/final formats) are marked incorrect and counted in `ambiguous_responses`/`ambiguous_rate`.

## Submit a model

1. Run the evaluator on the public dev benchmark and save traces:

```bash
# corrected v2.2 (default for new submissions)
python benchmark/run_evals.py --run --provider <provider> --model <model> \
  --bench benchmark/causal_bench_v2_2_500.jsonl \
  --traces-out leaderboard/submissions/<slug>/traces.jsonl

# superseded v2.1 or legacy v2.0 only (declare it explicitly in submission.json)
python benchmark/run_evals.py --run --provider <provider> --model <model> \
  --bench benchmark/causal_bench_v2_1_500.jsonl \
  --traces-out leaderboard/submissions/<slug>/traces.jsonl
```

`--run` requires the provider's API key in your environment (`GEMINI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY`). Never commit keys, prompts with secrets, or raw credentials.

2. Create `leaderboard/submissions/<slug>/submission.json`:

```json
{
  "schema_version": 1,
  "model": "<model-id>",
  "provider": "<gemini|groq|openrouter>",
  "benchmark": "causal_bench_v2_2_500.jsonl",
  "bench_sha256": "<v2_2.bench_sha256 from benchmark/leaderboard.json>",
  "traces_file": "traces.jsonl",
  "submitted_by": "Name or handle (optional)",
  "claimed": {"raw_score": 0.0, "canary_accuracy": 0.0}
}
```

`claimed` is optional; if present it must match the recomputed values. A template is in `leaderboard/template/submission.json`. For v2.1 or v2.0 use the corresponding `"benchmark"` file and `"bench_sha256"` from its section in `benchmark/leaderboard.json`.

3. Open a Pull Request touching `leaderboard/submissions/**`.

- The `Leaderboard verification` workflow runs `scripts/verify_leaderboard_submission.py --all` on the base branch scripts (never on PR-modified code). `--all` auto-selects v2.2, v2.1 or legacy v2.0 from each submission's declared `benchmark`.
- It checks: 500 unique ids matching the declared benchmark, item/prompt/response/trace SHA-256 fields, provider/model consistency, recomputed correctness, recomputed raw score and canary accuracy, and that `bench_sha256` matches the leaderboard section.
- On success the bot comments the verified metrics (same-repository PRs) and writes them to the Actions step summary (forks).
- After merge to `main`, the workflow applies each submission to its section, regenerates the leaderboard Markdown, canary curve and explorer page, and commits the result automatically.

## Local verification

```bash
# v2.2 single submission (default)
python scripts/verify_leaderboard_submission.py --submission-dir leaderboard/submissions/<slug>
# v2.1 / v2.0 single submission (explicit)
python scripts/verify_leaderboard_submission.py --submission-dir leaderboard/submissions/<slug> \
  --bench benchmark/causal_bench_v2_1_500.jsonl
# apply all locally (maintainers; auto-detects v2.2/v2.1/v2.0 per submission)
python scripts/verify_leaderboard_submission.py --all --apply --update-curve
python benchmark/canary_curve.py --write   # auto-selects v2_2, then v2_1, else legacy v2
```

## Honest limitations

- A PR trace file proves "these are the traces whose hashes are in this file", not that a specific model produced them; reviewers should check `submitted_by`, provider/model naming and reproducibility. Organizers can re-run any submission at their discretion.
- Public dev scores are not held-out and can reflect contamination. Use fresh private-seed exams (`benchmark/generar_split_privado.py --secret-seed <private>`, v2.2 Level 5 by default), the fresh private SCM exam (`benchmark/generar_examen_scm_privado.py --secret-seed <private> --assert-fresh`) or v3 exact SCM worlds for held-out evaluation.
- The bot is deterministic and offline: it makes no LLM calls and spends no API credits.
