# Evidencia de cierre de Piezas 1 a 10

Fecha: 19/12/2026. Repo: copia aislada de trabajo. Originales sin tocar. Nada publicado.

## Pieza 1, motor paralelo multi semilla (nexus-core/src/batch.rs)

- `BatchSeedResult` con campos exactos y `#[repr(C)]` (40 bytes, verificado contra `ctypes`).
- `std::thread::scope`, chunks por `available_parallelism`, cero crates externos.
- Paridad exacta batch vs secuencial para `[7, 123, 999]` con 5000 pasos:
  - `seed=7 final_hash=e65e13ce66268080`
  - `seed=123 final_hash=34c34f4b4b15de1f`
  - `seed=999 final_hash=368887acc81c13c9`
  - mismo resultado al correr una sola semilla, en orden invertido y semilla repetida.
- Throughput medido en esta máquina (2 CPUs lógicas, con la simulacion de stage1 compartiendo CPU):
  - secuencial: `1426515 steps/s`, `11415614 draws/s`
  - paralelo: `2173224 steps/s`, `17391118 draws/s`
  - speedup: **1.52x** (máximo físico en 2 CPUs = 2.0x)
- **Criterio 3 a 4x sobre 65.5M draws/s single-thread: NO cumplido en este hardware.**
  El cuello es físico (2 CPUs lógicas y ademas stage1 usa un nucleo) y las metricas no son comparables:
  65.5M draws/s es la primitiva RNG pura; cada paso del batch incluye presion qsd, actualizacion de vectores, Meta-QSD y hash de trayectoria.
  No se inflan cifras. El test verifica la parte de paridad y ejecucion paralela real.

## Pieza 2, validador topologico CausalDAG (nexus-core/src/dag.rs)

- `tests/verificar_rust_dag.py` sobre seed 7: 5845 eventos, 17529 aristas.
- `rc=0`, tiempo mediana **1.6059 ms** (min 1.5206 ms) con la DLL; salida identica a la referencia Python en out-degree, longest path y centralidad.
- Pruebas sinteticas: ciclo devuelve `-1` con nodo ciclico; violacion temporal devuelve `-2`; grafo simple devuelve scores exactos.
- **Hallazgo honesto sobre centralidad:** el maximo global con `out_degree + max_depth` es `disease_outbreak_local` (20000, score 4232: outdeg 491, depth 3741),
  no un disparador del colapso. Los tres padres directos del colapso (tech_discovered, kardashev_advanced, agent_memory, anio 2652000)
  son el maximo local de su vecindad pero rank 2708 a 2712 de 5845.
  Motivo: `parent_event_ids` del DAG v1 usa el fallback de ultimos eventos de tipos distintos y los tipos raros tempranos acumulan cientos de hijos reconstruidos.
  No se cambio la metrica para forzar el resultado.
- **Verificacion adicional del sesgo (cono causal del colapso):** se restringio el grafo a los 2710 ancestros del colapso mas el colapso.
  El top de centralidad del cono sigue siendo `disease_outbreak_local` (score 2963, 257 hijos, profundidad 2706); sus hijos reconstruidos
  van del anio 20000 al 295000 y son los tipos agent_learned, disability_emerged y genome_mutation, es decir el fallback lo engancha como
  padre de todo el comienzo de la historia. Los tres padres del colapso tienen out-degree 3 y score 2, 4 y 6 dentro del cono.
  Conclusion: el sesgo es estructural del DAG v1 reconstruido, no del analizador Rust; para que la centralidad global coincida con los
  disparadores haria falta un DAG v2 con padres causales reales (hoy solo existe reconstruccion determinista). Se deja como limitacion
  explicita y no se altero la metrica ni el fixture.

## Pieza 3, tareas 2, 3 y 4 y build_full_bench.py

- `benchmark/tarea1_balanceado.jsonl`: 242 items, tick_capture, >=3 factores.
- `benchmark/tarea2.jsonl`: 5 items Pearl desde seed 123, T_crit=619000, prefijo 604000, 20000 anios por rama, 5 intervenciones; resultados: 4 `colapsa_en_ambas`, 1 `evita_colapso` (stability +0.1).
- `benchmark/tarea3.jsonl`: 40 items, 10 por cada rango `[0–3]`, `[4–6]`, `[7–8]`, `[9–10]`, ventanas de 15 eventos publicos de 14 semillas v3, sin metadatos ocultos.
- `benchmark/tarea4.jsonl`: 24 items (4 positivos `sí; avoid` de seed 999 y 8080; 20 negativos `no; none` de seed 2025).
- `benchmark/causal_bench_v1.jsonl`: **311 items** (242, 5, 40, 24), todos con `item_sha256`; maxima clase global `alfabetizacion` 50/311 = 16.1% (<=25%).
- `tests/verificar_bench_completo.py`: PASS. `tests/verificar_split_tarea1.py`: PASS.

## Pieza 4, adaptadores oficiales

- `benchmark/inspect_nexus.py`: `@task nexus_causal_bench(task_filter=...)`; stubs compatibles si no esta `inspect_ai`.
- `benchmark/lm_eval_nexus.yaml`: YAML valido con dataset json, multiple_choice, doc_to_text/target/choice, metricas acc y acc_norm.
- `tests/verificar_adaptadores.py`: PASS (311 filas cargadas, filtros por tarea y extraccion de prompt/respuesta sin errores).

## Pieza 5, servidor MCP stdlib

- `mcp/nexus_mcp_server.py`: JSON-RPC 2.0 stdin/stdout; tools `nexus_batch_simulate`, `nexus_validate_causal_dag`, `nexus_mutate_social_law`, `nexus_query_realworld`.
- `tests/verificar_mcp.py`: PASS; handshake, tools/list, batch, DAG, mutacion Meta-QSD y consulta de las **72 observaciones** reales.

## Pieza 6, evaluador multi API, canaries y SVG

- `benchmark/run_evals.py`: extraccion estricta `\boxed{}` o JSON, canary 10% con permutacion de nombres, ThreadPoolExecutor(max_workers=2), backoff 1/2/4/8 ante 429, temperatura 0.0. No llama APIs sin aprobacion y keys; `--selftest` offline.
- `tests/verificar_run_evals.py`: PASS (14 canaries, 14 heuristic_bias_flag en mock heuristico, 0 en mock numerico, extraccion OK).
- `benchmark/render_svg_charts.py`: genera `docs/assets/speedup_rust_vs_python.svg` (3178 B) y `docs/assets/causal_leaderboard.svg` (2345 B), XML valido.

## Pieza 7, explorador web autocontenido

- `docs/index.html`: 108153 bytes, sin frameworks externos; 3 tabs; JSON embebido con 12 preguntas reales (3 por tarea), leaderboard, 4 mutaciones Meta-QSD de seed 123, senales avoid de seed 8080 y los dos SVG.
- `tests/verificar_explorer.py`: PASS. `node --check` sobre el script principal: rc=0.

## Pieza 8, trazas SFT y DPO

- `benchmark/export_training_traces.py`: 762 eventos unicos `tick_capture` -> 762 SFT y 742 DPO en `release/training/`.
- `tests/verificar_training_traces.py`: PASS.

## Pieza 9, auditoria forense pre-release

- `scripts/pre_release_check.py`: escaneo de secretos y rutas personales sobre `git ls-files`, control de 5MB y binarios/cache/target, verificacion cruzada de cifras y ejecucion de toda la suite.
- Datos pesados y artefactos (`__pycache__`, `nexus-core/target`, archivos >5MB, pkl, log, dll) quedaron fuera de git via `.gitignore`; las copias de trabajo locales siguen en disco.
- Los archivos rastreados con rutas personales fueron sanitizados (el escaneo estatico no encuentra hallazgos).
- Compuerta estatica (`--no-suite`): PASS sobre 723 archivos rastreados (725 al cierre
  final con el analizador y los resultados de Stage 2; auditoria estatica repetida PASS).
- Compuerta completa (`python scripts/pre_release_check.py`): **PASS | archivos rastreados: 723**.
  Los 19 `tests/verificar_*.py` dieron `ok` (suite completa ~2 min) y el bloque
  `unittest discover -s tests -q` desde `codigo/` dio `rc=0` en 1381.8 s (270 tests,
  incluido `test_memory_integration`, que corre dos simulaciones de 1.6 M años y es el
  tramo lento). Salida registrada en `pre_release_final.log` durante la ejecucion.

## Pieza 10, preprint y launch kit

- `preprint/nexus1.tex`: nuevas subsecciones de Rust C ABI y batch (271.6x), Causal DAG y Meta-QSD, NEXUS-CausalBench (4 tareas, 311 items, canary) y tabla placeholder de leaderboard.
- `release/LAUNCH_KIT.md`: post Show HN, primer comentario tecnico, hilo de 6 tweets con rutas de SVG, correo de endorsement arXiv y texto de postulacion a Vals AI.

## Actualizacion posterior, resultados de Stage 2 (19/12/2026)

- Stage 2 completo (4 semillas x 5,8 M anios, 5 flags incluidos los dos bridges Rust):
  107.392 eventos, 9.440 `tick_capture`, 1.022 mutaciones Meta-QSD, 424 mutaciones de
  vector institucional, 263 hashes institucionales distintos y 7 eventos
  `institutional_novelty_emerged` con `op=salto_arquitectonico`, `leap=true` y
  `novel=true` (1 a 3 por semilla, anios 3,22 M a 4,84 M). En Stage 1 las mismas 4
  semillas con solo el flag DAG llegaron a K maximo 5,4 a 6,0 y no produjeron `leap`.
- Analisis reproducible: `benchmark/analizar_stage2.py`; datos:
  `benchmark/stage2_resultados.json`; detalle en `benchmark/RESULTADO_TAREA1.md`.
- Archivos rastreados al cierre final: 725.
