# NEXUS-1, Launch Kit listo para copiar y pegar (NO publicado)

> Estado: borradores locales. Nada de esto se envió, publicó ni anunció. Requiere aprobación explícita del usuario antes de publicar en HN, X, arXiv o Vals AI.

## 1. Show HN (Hacker News)

**Título:** Show HN: NEXUS, a deterministic counterfactual world simulator with an auditable causal DAG

**Post:**

I built NEXUS-0, a Python simulation engine (22 coupled modules, no LLM at runtime) where every emergent event is produced by a qsd pressure `p = clamp(a_emp * prod f_i, 0, 1)`. Every draw is isolated with `rng.fork(salt)` so runs are byte-reproducible (golden hash unchanged under `PYTHONHASHSEED=0` and `1`).

What is new in NEXUS-1:

- **Rust core + C ABI**: RNG, qsd pressure, TLV power vectors, Meta-QSD rule genomes and a causal DAG analyzer load as `nexus_core.dll`. A pure RNG benchmark measures **271.6x** over the Python oracle (65.5M draws/s vs 241k draws/s).
- **Parallel multi-seed batch engine** (`std::thread::scope`, zero external crates): seeds are independent, deterministic per seed, and match sequential runs exactly.
- **Causal DAG**: each event gets `event_id`, `parent_event_ids`, equation, weights, factors and RNG branch. A Rust validator checks acyclicity (iterative 3-colour DFS) and temporal precedence in ~1.6 ms for 5,845 events / 17,529 edges.
- **Meta-QSD**: social laws are TLV genomes whose weights can be recombined, duplicated, deleted or point-mutated by extreme events or high reflexive K.
- **NEXUS-CausalBench**: four tasks (direct causal attribution, Pearl-style counterfactual intervention, hidden-variable inference, AI-safety observer evasion) plus a local canary protocol.
- **AI safety**: no stable observer contact in 16M-year historical runs; `reflex_revelation` / `nexus_signals` are logged with explicit intents (`avoid` / `attract`).

Repo has 274 unit tests, no external dependencies in the engine, and local-only reproducible artifacts. I did not publish model leaderboard results because running frontier models needs credits/approval; the benchmark ships with generators and local baselines only.

**First technical comment (from author):**

The design rule is that the engine never calls an LLM. Narrative translation lives in an external `narrative/translator.py` that reads `institutions.json` (vectors + graphs) and produces a prompt or local template text. The ground truth for attribution tasks is captured at the tick (`weights.source == "tick_capture"`), never reconstructed from archived JSON. The DAG v1 parents use a deterministic last-events-of-distinct-type fallback; that makes early hub nodes dominate global degree centrality, which we report as a known limitation instead of hiding it.

## 2. Hilo de 6 tweets para X

Adjuntar:
- `docs/assets/speedup_rust_vs_python.svg` (o PNG exportado)
- `docs/assets/causal_leaderboard.svg`
- captura de `docs/index.html` (tabs Interactive Causal Playground y Meta-QSD Lab)

**Tweet 1/6**
Construí NEXUS-1: un mundo determinista con grafo causal auditable. No hay LLM dentro del motor. Cada evento guarda `event_id`, padres, ecuación `p = clamp(a*∏f_i)`, pesos y rama RNG.
Adjunto: `docs/assets/speedup_rust_vs_python.svg`

**Tweet 2/6**
El núcleo en Rust expone RNG, presión qsd, vectores TLV de poder y Meta-QSD por C ABI (`nexus_core.dll`). Medido: 65.5M draws/s Rust vs 241k Python = **271.6x** en la primitiva RNG. Sin crates externos.
`benchmark/bench_rng_rust_vs_py.py`

**Tweet 3/6**
Motor paralelo multi-semilla (`std::thread::scope`): los mismos seeds dan exactamente el mismo `final_hash` en batch y secuencial. 0 dependencias externas.
`nexus-core/src/batch.rs`

**Tweet 4/6**
Validador CausalDAG en Rust: 5.845 eventos y 17.529 aristas en **1.6 ms**, 0 ciclos, 0 violaciones temporales, con out-degree + profundidad de cascada.
`tests/verificar_rust_dag.py`

**Tweet 5/6**
Meta-QSD: las reglas sociales son genomas TLV. Un evento extremo o K_reflexivo alto cambia pesos, duplica o borra términos. En seed 123 la ley mutó 4 veces (500k → 620k) y agregó `f_memoria` y `f_escasez`.

**Tweet 6/6**
NEXUS-CausalBench tiene 4 tareas: atribución causal, intervención Pearl, variables ocultas y AI Safety. Ground truth capturado en el tick, filtro ≥3 factores y canary anti-heurística. Repo local con 274 tests; publicación pendiente de aprobación.
Adjunto: `docs/assets/causal_leaderboard.svg`

## 3. Correo de endorsement para arXiv (cs.MA / cs.AI)

Asunto: Endorsement request for arXiv submission (cs.MA / cs.AI) — NEXUS-1: deterministic counterfactual worlds with auditable causal provenance

Dear [Name],

I am requesting an arXiv endorsement for a submission to cs.MA (cross-list cs.AI). The paper describes NEXUS-1, a deterministic multi-module simulator with bit-reproducible runs, an auditable per-event causal DAG, a Rust C ABI with a parallel multi-seed batch engine, Meta-QSD rule genomes, and NEXUS-CausalBench, a four-task benchmark with tick-captured ground truth and a canary protocol. All results are measured locally; no frontier-model evaluation results are claimed without approved credits. The code is Apache-2.0 and ships with reproduction scripts, 274 unit tests, a golden hash check, and documented limitations.

I would be grateful if you could endorse the submission or point me to the right endorsement route. I can share the PDF, the frozen release manifest, and the reproducible commands.

Thank you for your time.
[Name / affiliation / arXiv account]

## 4. Postulación a Vals AI Community Benchmarks

**Title:** NEXUS-CausalBench: deterministic counterfactual causal reasoning from generated worlds

**Summary:** NEXUS-CausalBench evaluates whether models can attribute causes, predict Pearl-style interventions (`do(X += delta)`), infer hidden state (`K_reflexivo`, power-vector primitive), and anticipate observer-evasion behaviour in unseen deterministic worlds. Ground truth is captured at the tick from the simulator's exact qsd reports and branching RNG; each item carries an `item_sha256` and the generator is public while live seeds stay private. A 10% canary set permutes variable names against numeric weights to flag linguistic heuristics.

**Data format:** JSONL with `id`, `tarea`, `seed`, `year`, `prompt`, `choices`, `answer`, `ground_truth`, `item_sha256`. Four tasks, strict ≥3-factor filter and ≤25% max class share in the unified split.

**Honest status:** local artifacts ready; leaderboard and frontier model runs pending explicit approval and credits. No fabricated results.
