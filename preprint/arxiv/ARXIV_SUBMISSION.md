# arXiv submission checklist — NEXUS-1 v1.1

**Status: READY_LOCAL_NOT_SUBMITTED.** No arXiv account login, endorsement request or email was sent; these steps require the author. The PDF now includes the **first real leaderboard** (2026-12-19) on available successors of the requested legacy models, with deterministic stratified pilot subsets (N=170 Gemini, N=50 Groq) and the free-tier quota limits explained; the original legacy models were verified retired/unavailable. It also records that `nexus-causal` 1.1.0 and the 50k-trace dataset are published on PyPI and Hugging Face, while the `nexus1-core` crate is pending crates.io e-mail verification. If the full N=500 battery is completed before submission, update the results table/abstract first (see below). No mock or fabricated scores may be inserted.

## Target

- Primary category: **cs.AI**
- Cross-list: **cs.MA**
- Note: v2.1 (`causal_bench_v2_1_500.jsonl`) is the corrected benchmark after the 2026-12-20 external audit; v2.0 is frozen legacy. Answer-masked files are NOT held-out. `nexus-causal` 1.1.0 is published on PyPI.
- Title: *NEXUS-1: Bit-Exact Deterministic Counterfactual Worlds, an Exact Causal Benchmark, and a Living Evaluation Protocol*
- Author: Rafael Argentino Romera Cordo
- License recommendation: arXiv perpetual, non-exclusive license (author's choice)
- Files: `nexus1.tex` (source), `NEXUS-1_Preprint.pdf` (compiled, 7 pages), `abstract.txt`, `metadata.json`

## Steps (author)

1. **Endorsement.** If arXiv asks for an endorsement for cs.AI, send the draft in [`release/outreach/ENDORSEMENT_DIEGO_FERNANDEZ_SLEZAK.md`](../../release/outreach/ENDORSEMENT_DIEGO_FERNANDEZ_SLEZAK.md) from your own email to Diego Fernandez Slezak (confirm his current address from his institutional page; no address was guessed or scraped here). Endorsement is at his discretion and is not guaranteed.
2. **arXiv account / submit page.** Log in at <https://arxiv.org/submit>, choose cs.AI, cross-list cs.MA, paste the title/abstract from `abstract.txt`, add the comment from `metadata.json`, upload the tar.gz produced by `python scripts/build_arxiv_bundle.py`.
3. **Order of versions (important).** If you prefer to submit with the first real frontier leaderboard:
   - supply `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` (approval + budget),
   - run `python benchmark/run_leaderboard.py --run && python benchmark/canary_curve.py --write`,
   - update the leaderboard/canary paragraph in `preprint/nexus1.tex`, rebuild `NEXUS-1_Preprint.pdf` with Tectonic, re-run `python tests/verificar_arxiv_bundle.py`,
   - then upload. **Never fill the leaderboard with simulated/mock values.**
4. **Workshop submission.** Prepare the cover letter from [`release/outreach/WORKSHOP_COVER_LETTER.md`](../../release/outreach/WORKSHOP_COVER_LETTER.md); check the current CFP of an ICML/NeurIPS workshop on causality or multi-agent systems (deadlines and tracks change every cycle). Submitting is an external action and requires the author's explicit go-ahead.

## Pre-submission local verification

```bash
python tests/verificar_arxiv_bundle.py
python scripts/pre_release_check.py --no-suite
```

The verifier checks: metadata fields, abstract length, PDF first page contains DOI/code/dataset, all required repository numbers (`274`, `88a6519a`, `17c2d030`, `271.6`, `65.5`, `311`), no unresolved placeholders, and an arXiv-style tar.gz source bundle that compiles from a clean temporary directory.

## Honest content checks (already reflected in the PDF)

- Public dev benchmark is labelled a development set; answer-masked copies are explicitly NOT held-out and fresh private-seed exam limits are stated; v2.0 is frozen legacy after the 2026-12-20 audit and v2.1 fixes the Level-4 option shortcut and Level-3 abstention.
- The real leaderboard is explicitly a public-dev pilot (N=170/50, not full 500) on available successors, with the retirement evidence for Gemini 2.5 Pro/Flash, DeepSeek-R1, QwQ-32B and Llama 3.3 70B and the failed GPT-OSS 20B run documented.
- 50k traces and the `nexus-causal` PyPI package are published; the Rust crate package is built/verified, its token accepted, but crates.io publication is pending account e-mail verification.
- m22_reflex and RealWorld v2 are labelled simulator/stress-test artifacts, not empirical claims.
- Break-the-Bench invitation names Murat Aslan and Hacker News readers only as invited, not as participants or endorsers.
