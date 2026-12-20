# NEXUS-1 reviewer one-pager (English)

**Ask:** 10–20 minutes of scientific critique, not endorsement. Three questions at the end.

## What it is

NEXUS-1 is an open (Apache-2.0) deterministic complex-systems engine (22 modules, Rust + Python, byte-identical golden runs) paired with causal evaluation artifacts for AI:

- **NEXUS-CausalBench v2.1** (`benchmark/causal_bench_v2_1_500.jsonl`, 500 items, 5 levels × 100, 75 renamed-label canaries, 4 options, balanced letters/causes). v2.0 is frozen legacy after an external audit.
- **True held-out:** fresh questions generated with a private seed (`benchmark/generar_split_privado.py --secret-seed <private>`) or exact binary-SCM worlds v3 (`benchmark/causal_worlds.py`, enumeration-exact ground truth, held-out mechanism families, forced abstention on unidentifiable worlds).
- **m22_reflex** containment/red-teaming track (120 items), **50,000** exact-answer SFT/DPO traces on Hugging Face, browser WASM bifurcation lab, PyPI package `nexus-causal 1.1.0`, CI and trace-auditing leaderboard bot, RealWorld v2 stress-test grids (World Bank/NOAA/UK grid).

## What is measured (and what is not)

| Level | Task | Honest scope |
|---:|---|---|
| 1 | Largest recorded factor weight in a `tick_capture` event | Reading a recorded equation; **not** interventional importance |
| 2 | Outcome of a real engine counterfactual branch (`T+15,000`) | Real branches from two prefixes of seed 123 |
| 3 | Pick max-`p` scenario among 3, or abstain (`no_alcanza_la_informacion`) | v2.1: 16/100 items have a verified alternative law matching observations but changing the winner; witness search is not a uniqueness proof for the other 84 |
| 4 | First observer-revelation tick + strategy, or no event | Event prediction, not general theory of mind; v2.1 removes the v2.0 option-only shortcut |
| 5 | Identify the inhibitory base with 3 probes | Constrained identification; token derived from base name and zero probe reveals it; not deep agency |

## First real leaderboard (public dev, pilot subsets)

Run on **v2.0 public dev** on 2026-12-19 with the user's keys. The originally requested legacy models were retired/unavailable; available open/free-tier successors were tested. Free-tier quotas (Gemini 15 req/min/model; Groq 100 req/h/model + 8000 tokens/min) forced stratified pilot subsets (N=170 Gemini / N=50 Groq) — **not comparable across N, not a single ranking, and not v2.1 scores**:

| Model | N | Raw | Canary | Canary drop |
|---|---:|---:|---:|---:|
| gemini-3.1-flash-lite | 170 | 0.5824 | 0.4615 | −0.1427 |
| gemini-3.5-flash-lite | 170 | 0.5529 | 0.4615 | −0.1079 |
| qwen/qwen3.8-27b (Groq) | 50 | 0.4600 | 0.2000 | −0.3250 |
| openai/gpt-oss-120b (Groq) | 50 | 0.4200 | 0.3000 | −0.1500 |

All four scored worse on renamed-label canaries. Raw traces are public in `benchmark/traces/public_pilot_2026-12-19/` (and on Hugging Face). GPT-OSS 20B failed at 46/50 with provider `tool_use_failed` and was excluded.

## External audit (2026-12-20) — what was found and fixed

An external reviewer's AI audit found, correctly:
1. The old "blind" file repeated the same 500 public dev questions (answers recoverable). **Fixed:** renamed `answer_masked`, explicitly NOT held-out; HF `blind_test` removed; true held-out = fresh private seed.
2. v2.0 Level 4 had an option-only shortcut scoring **100/100** (incl. 15/15 canaries) without reading the world history. **Fixed in v2.1:** all tested option-only heuristics at chance (max 0.25), regression tested.
3. v2.0 Level 3 was underdetermined and had no abstention option. **Fixed in v2.1:** explicit `no_alcanza_la_informacion`; 16/100 verified ambiguity witnesses.
4. Pilot leaderboard mixed N=170/50 and traces were not public. **Fixed:** traces public, N shown, no cross-N ranking.

Reproduce: `python benchmark/audit_shortcuts.py --json benchmark/audit_v21_report.json` and `python tests/verificar_ataques.py`.

## What is not done yet (stated up front)

- **No v2.1 frontier leaderboard** yet (free-tier quotas blocked a re-run after the audit).
- No blind/Live-Seed frontier results; public dev includes answers and is not contamination-free.
- v2.1 Level-3 ambiguity detection is a witness search, not a uniqueness proof; v2.1 Level-4 has no known option-only shortcut but this is not a proof against unknown shortcuts.
- v3 SCM prototype is binary, small (≤5 nodes), and has a known observed DAG; not wired to LLM evaluation yet.
- `nexus1-core` Rust crate is packaged and token accepted, but crates.io publication waits for account e-mail verification. arXiv/workshop submission is manual.

## Three specific questions

1. **Claim scope:** are the claims and limitations above stated fairly, or is anything still overstated?
2. **Related work:** which causal/evaluation benchmarks should we compare against or cite (e.g., CLadder/Corr2Cause/CRASS/CausalBench; LiveBench/ARC-AGI; calibration/abstention benchmarks)?
3. **Participation:** would you be open to a 20-minute call, reviewing the v2.1 design, or running one model on the fresh private-seed exam?

## Links

- Repository: https://github.com/rafarfafara/nexus-1
- Live demo (WASM world + leaderboard curves): https://rafarfafara.github.io/nexus-1/
- Preprint PDF (7 pages): https://github.com/rafarfafara/nexus-1/blob/main/preprint/NEXUS-1_Preprint.pdf
- Benchmark dataset: https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2
- 50k traces dataset: https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k
- PyPI: https://pypi.org/project/nexus-causal/1.1.0/
- Audit report / bounty: `benchmark/AUDIT` evidence in `benchmark/audit_v21_report.json`, `BOUNTY.md` (issue #18)
- DOI: https://doi.org/10.5281/zenodo.25423451

**Contact:** Rafael Argentino Romera Cordo — [add your preferred email / X / LinkedIn / GitHub handle before sending].
