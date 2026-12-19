# Zenodo record 25423451 — metadata update (English)

Metadata applied to the published v1.0.0 record on 2026-12-19 via the Zenodo
REST API (edit draft + publish): <https://zenodo.org/records/25423451>.
Verified on the public API: author `Romera Cordo, Rafael Argentino`, English
description, related Hugging Face dataset identifier (`isSupplementedBy`) and
clean title. Kept here as the source of the record text.

## Fields

- **Title:** `NEXUS-1 v1.0.0: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)`
- **Creators (author):** `Romera Cordo, Rafael Argentino`
- **Version:** `v1.0.0`
- **License:** Apache 2.0
- **Keywords:** `NEXUS-1`, `causal inference`, `AI benchmark`, `counterfactuals`, `AI safety`, `complex systems`, `deterministic simulation`, `Rust`
- **Related identifiers (add):**
  - `https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2` — relation: *is supplemented by* — resource type: *dataset*
  - keep `https://github.com/rafarfafara/nexus-1/tree/v1.0.0` — *is supplement to* — *software*

## Description (paste into the description field)

First public release of NEXUS-1: a bit-exact deterministic counterfactual engine (Rust core + Python engine) with auditable causal provenance, plus NEXUS-CausalBench v2, a 500-item Causal AI benchmark with a public development set, a blind test split (answers withheld) and Live Seed private exams. Apache 2.0 license.

**Highlights**

- **Rust core:** RNG primitive at 65.5M draws/s single-thread (271.6x vs Python) and bit-exact parallel batch up to 133M draws/s; CausalDAG validator (seed 7: 5,845 events, 17,529 edges in ~1.6 ms, 0 errors); mutable Meta-QSD social-law genomes.
- **Stage 2 (4 seeds × 5.8M years):** 7 spontaneous architectural leaps (`institutional_novelty_emerged`, `op=salto_arquitectonico`) between years 3.22M and 4.84M, 1,022 Meta-QSD mutations, 424 institutional vector mutations; 107,392 events.
- **NEXUS-CausalBench v2:** 500 items, 5 levels × 100 — factor-dominance readout of a recorded qsd equation (Rung 1 proxy), Pearl-style counterfactual branch prediction on real engine branches at T+15,000, hidden Meta-QSD law induction (identifiability not guaranteed), exact-tick observer-event prediction (not general theory of mind), and experimental identification under a 3-probe budget (not deep agentic reasoning). 75 renamed-label canaries, Raw score + canary accuracy, 25 correct answers per letter A/B/C/D, 4 causes × 25 items per level, lexical offline blind filter and Live Seed private exams. The public 500-row file is a **development set with answers** (not a held-out test); `causal_bench_v2_500_blind.jsonl` is the blind split without answers (config `blind_test`).
- **Verification:** 274 tests OK + 20 `verificar_*.py` checks; deterministic golden hashes `88a6519a…` (flags off) and `17c2d030…` (historical v3).

**Links**

- Code: https://github.com/rafarfafara/nexus-1
- Live demo: https://rafarfafara.github.io/nexus-1/
- Dataset (Hugging Face, 500 rows): https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2
- Preprint PDF: https://github.com/rafarfafara/nexus-1/blob/main/preprint/NEXUS-1_Preprint.pdf
- Version DOI: https://doi.org/10.5281/zenodo.25423451 · Concept DOI: https://doi.org/10.5281/zenodo.25423450

**Honest scope**

No frontier model results are reported yet (`leaderboard.json` v2 has `modelos: []`; API keys required). The blind filter executed at generation is a deterministic offline lexical evaluator (no LLM). Level 4 historical revelations are all `avoid`; `reflex_revelation` is a deterministic signal, not a claim of consciousness. Level 5 v1 universe tokens are derived from the base name only; per-universe hidden laws and session-opaque tokens are future work. Live Seed varies questions over fixed real pools, not new causal worlds. Full audit status: `benchmark/PRUEBA_MAXIMA_V2.md`.
