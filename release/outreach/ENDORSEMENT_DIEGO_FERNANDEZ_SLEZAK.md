# Endorsement request draft — Diego Fernández Slezak (cs.AI / arXiv)

**Status: DRAFT, NOT SENT.** No email address was guessed. Send from your own email; confirm his current institutional address from his official page. Endorsement is discretionary and not guaranteed. Do not send until you have reviewed the exact text.

## Email — Spanish (recommended)

**Asunto:** Solicitud de endorsement arXiv (cs.AI) — NEXUS-1, benchmark causal determinista

Hola Diego,

¿Cómo estás? Te escribo para pedirte, si te parece razonable, un endorsement para subir un preprint a arXiv en cs.AI (con cross-list a cs.MA).

El trabajo se llama *NEXUS-1: Bit-Exact Deterministic Counterfactual Worlds, an Exact Causal Benchmark, and a Living Evaluation Protocol*. Es un motor determinista de sistemas complejos (22 módulos, Rust + Python, hashes golden reproducibles) y, sobre todo, un artefacto de evaluación causal para IA:

- NEXUS-CausalBench v2.1: 500 ítems en 5 niveles, 75 canaries con etiquetas renombradas, copias answer-masked explícitamente NO held-out y exámenes privados con semilla fresca; el set público es explícitamente de desarrollo, no held-out.
- Un prototipo de mundos SCM binarios exactos por enumeración con familias de mecanismos held-out, abstención obligatoria en efectos no identificables y baseline ingenuo.
- Un track de red-teaming y contención (m22_reflex, 120 ítems), 50.000 trazas SFT/DPO verificadas, WebAssembly en el navegador y un bot de auditoría de trazas por SHA-256.
- RealWorld v2 con datos abiertos del Banco Mundial, NOAA y red eléctrica del Reino Unido, presentado como stress test aritmético auditable, no como pronóstico.

Ya corrimos el primer leaderboard real (2026-12-19) sobre sucesores disponibles de los modelos pedidos (los originales estaban retirados/no disponibles en las keys) con subconjuntos piloto estratificados (N=170 Gemini / N=50 Groq) por los limites gratuitos; los cuatro modelos muestran canary drop negativo. El dataset de 50k ya esta en Hugging Face y el paquete nexus-causal 1.1.0 en PyPI; el crate nexus1-core esta pendiente de verificacion de e-mail en crates.io. Somos explicitos con todas las limitaciones y la auditoria externa previa nos obligo a corregir varios overclaims.

Está todo público en https://github.com/rafarfafara/nexus-1, con DOI de Zenodo (10.5281/zenodo.25423451) y el preprint en `preprint/NEXUS-1_Preprint.pdf`. El resumen está en `preprint/arxiv/abstract.txt`.

Si podés darme el endorsement para cs.AI, te paso el código que arXiv genera (o el link de endorsement). Si no es posible o no es tu área, lo entiendo perfectamente.

Muchas gracias,
Rafael

## Email — English (shorter)

**Subject:** arXiv endorsement request (cs.AI) — NEXUS-1 deterministic causal benchmark

Hi Diego,

I'm writing to ask whether you would be willing to endorse an arXiv submission in cs.AI (cross-list cs.MA) titled *NEXUS-1: Bit-Exact Deterministic Counterfactual Worlds, an Exact Causal Benchmark, and a Living Evaluation Protocol*.

It is a deterministic complex-systems engine plus an AI evaluation artifact: NEXUS-CausalBench v2.1 (500 items, 5 levels, 75 renamed-label canaries, explicit answer-masked copies NOT held-out, fresh private-seed exams), exact binary SCM worlds with held-out mechanism families and justified abstention, the m22_reflex containment track, 50k verified SFT/DPO traces (published on Hugging Face), a browser WASM lab and a SHA-256 trace-auditing leaderboard bot. The first real leaderboard (2026-12-19) evaluates available successors of the originally requested (retired/unavailable) models on stratified pilot subsets (N=170 Gemini / N=50 Groq, due to free-tier quotas); all four models show a negative canary drop. The nexus-causal 1.1.0 package is on PyPI; the nexus1-core crate is pending crates.io e-mail verification.

Everything is public at https://github.com/rafarfafara/nexus-1 (DOI 10.5281/zenodo.25423451; PDF in `preprint/`, abstract in `preprint/arxiv/abstract.txt`). If you are able to endorse cs.AI, I will send arXiv's endorsement code/link. If not, no problem at all.

Many thanks,
Rafael
