# Workshop submission cover letter (draft) — causality / multi-agent systems

**Status: DRAFT, NOT SUBMITTED.** Target venue and deadlines must be checked against the live ICML/NeurIPS workshop CFP for the next cycle; no deadline or acceptance is assumed here. Submitting is an external action requiring the author's approval.

## Suggested target

An ICML or NeurIPS workshop on causal representation/reasoning or on multi-agent systems and AI safety. Choose the workshop whose CFP explicitly welcomes **benchmark, dataset and position/artefact papers**, since the paper reports a protocol + artifact and now includes a first real leaderboard (2026-12-19) on available successors of the retired/unavailable legacy models, with stratified pilot subsets (N=170 Gemini / N=50 Groq) due to free-tier quotas. If the full N=500 battery is completed before the deadline, update the paper first (see `preprint/arxiv/ARXIV_SUBMISSION.md`).

## Cover letter template

Dear Workshop Organizers,

We submit *NEXUS-1: Bit-Exact Deterministic Counterfactual Worlds, an Exact Causal Benchmark, and a Living Evaluation Protocol* for consideration at [WORKSHOP NAME].

**What it contributes.** NEXUS-1 is a deterministic complex-systems engine (22 modules, Rust + Python, byte-identical golden runs) coupled to causal evaluation artifacts: NEXUS-CausalBench v2.1 (500 items across five competence levels, 75 renamed-label canaries, explicit answer-masked copies that are NOT held-out, and a fresh private-seed held-out path; v2.0 is frozen legacy after a public audit), an exact binary SCM Generalization Challenge with held-out mechanism families and justified abstention, the m22_reflex containment/red-teaming track, and 50,000 verified causal reasoning traces for SFT/DPO. We also release a browser WebAssembly bifurcation lab, a trace-auditing leaderboard PR bot and RealWorld v2 stress-test grids over cached World Bank, NOAA and UK grid data.

**Fit to the workshop.** The work speaks directly to [choose: reliable causal reasoning / evaluation integrity / multi-agent containment and observer effects / agentic safety]. It contributes (i) an exact, contamination-resistant evaluation design, (ii) reproducible artifacts with SHA-256 provenance, and (iii) an explicit negative/honest reporting of what is not yet established.

**Limitations we state up front.** The first real leaderboard (2026-12-19) evaluates available successors of the originally requested legacy models (retired/unavailable on the supplied keys) on stratified pilot subsets (N=170 Gemini / N=50 Groq) because of free-tier quotas; the public split is a development set, not held-out; v2.0 had a Level-4 option shortcut and Level-3 non-identifiability, fixed in v2.1 (option heuristics at chance, explicit abstention with 16/100 verified ambiguity witnesses) and documented publicly; the narrow scope of each level is documented; the 50k-trace dataset (Hugging Face) and nexus-causal 1.1.0 (PyPI) are published, while the nexus1-core crate is pending crates.io e-mail verification; m22_reflex and RealWorld v2 are simulator/stress-test constructions, not empirical claims.

**Artifacts.** Code and data: https://github.com/rafarfafara/nexus-1 (Apache-2.0); DOI: https://doi.org/10.5281/zenodo.25423451; dataset: https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2. The paper is [6 pages], with a Break-the-Bench external-audit bounty described in `BOUNTY.md`.

Thank you for your consideration.

Sincerely,
Rafael Argentino Romera Cordo
