# Workshop submission cover letter (draft) — causality / multi-agent systems

**Status: DRAFT, NOT SUBMITTED.** Target venue and deadlines must be checked against the live ICML/NeurIPS workshop CFP for the next cycle; no deadline or acceptance is assumed here. Submitting is an external action requiring the author's approval.

## Suggested target

An ICML or NeurIPS workshop on causal representation/reasoning or on multi-agent systems and AI safety. Choose the workshop whose CFP explicitly welcomes **benchmark, dataset and position/artefact papers**, since the current paper reports a protocol + artifact and explicitly has no frontier LLM results yet. If the first real frontier leaderboard is run before the deadline, update the paper first (see `preprint/arxiv/ARXIV_SUBMISSION.md`).

## Cover letter template

Dear Workshop Organizers,

We submit *NEXUS-1: Bit-Exact Deterministic Counterfactual Worlds, an Exact Causal Benchmark, and a Living Evaluation Protocol* for consideration at [WORKSHOP NAME].

**What it contributes.** NEXUS-1 is a deterministic complex-systems engine (22 modules, Rust + Python, byte-identical golden runs) coupled to causal evaluation artifacts: NEXUS-CausalBench v2 (500 items across five competence levels, 75 renamed-label canaries, a blind split and a Live Seed private-exam path), an exact binary SCM Generalization Challenge with held-out mechanism families and justified abstention, the m22_reflex containment/red-teaming track, and 50,000 verified causal reasoning traces for SFT/DPO. We also release a browser WebAssembly bifurcation lab, a trace-auditing leaderboard PR bot and RealWorld v2 stress-test grids over cached World Bank, NOAA and UK grid data.

**Fit to the workshop.** The work speaks directly to [choose: reliable causal reasoning / evaluation integrity / multi-agent containment and observer effects / agentic safety]. It contributes (i) an exact, contamination-resistant evaluation design, (ii) reproducible artifacts with SHA-256 provenance, and (iii) an explicit negative/honest reporting of what is not yet established.

**Limitations we state up front.** No frontier LLM evaluation is reported yet (the run plan is blocked on API keys); the benchmark's public split is a development set, not held-out; the narrow scope of each level is documented; the 50k-trace dataset and PyPI/crates.io packages are verified locally but not yet uploaded; m22_reflex and RealWorld v2 are simulator/stress-test constructions, not empirical claims.

**Artifacts.** Code and data: https://github.com/rafarfafara/nexus-1 (Apache-2.0); DOI: https://doi.org/10.5281/zenodo.25423451; dataset: https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2. The paper is [6 pages], with a Break-the-Bench external-audit bounty described in `BOUNTY.md`.

Thank you for your consideration.

Sincerely,
Rafael Argentino Romera Cordo
