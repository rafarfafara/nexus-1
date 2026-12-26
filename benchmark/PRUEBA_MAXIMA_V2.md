# NEXUS-CausalBench v2 (v2.2 corregido), "La Prueba Máxima"

**2026-12-23:** el benchmark por defecto es v3.1, en español y en inglés; ver [`NEXUS_V3.md`](NEXUS_V3.md). Este documento describe v2.

**Estado (actualizado 2026-12-21):** v2.2 y v3 generados, verificados, subidos a Hugging Face (`v2_2`/`v2_2_answer_masked`/`v3`/`v3_answer_masked`, 500 filas cada uno) y empaquetados en `nexus-causal 2.0.0` publicado en PyPI; **piloto v2.2 2026-12-21 completado** (4 modelos; ver `leaderboard.json` sección `v2_2`, `LEADERBOARD_V2_2.md`, `CANARY_CURVE.md` y trazas públicas en `benchmark/traces/public_pilot_2026-12-21/`; `gpt-oss-20b` falló HTTP 400 y quedó excluido). **v3** (`benchmark/causal_bench_v3_500.jsonl`) es el benchmark exacto de cinco tracks (ver [`NEXUS_V3.md`](NEXUS_V3.md)); v3 aún no tiene resultados frontera. Repo: <https://github.com/rafarfafara/nexus-1> · Dataset:
<https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> · DOI v1.0.0: <https://doi.org/10.5281/zenodo.25423451>.

## NEXUS-CausalBench v3 (2026-12-21)

v3 es un benchmark nuevo de 500 ítems (5 tracks × 100) con ground truth exacto, mundos frescos por semilla, familias de mecanismos held-out, abstención, tokens opacos, calidad de experimentos y examen privado commit-reveal. Tracks: `qsd_sensitivity` (interventional, reemplaza N1 readout), `scm_ate` (SCM exacto + abstención), `scm_adjustment` (conjuntos backdoor), `observer_strategy` (observador sintético con estrategia oculta), `probe_pair` (Nivel 5 con dos inhibidores). Especificación, límites y uso: [`NEXUS_V3.md`](NEXUS_V3.md); verificación: `tests/verificar_nexus_v3.py`. v2.2 permanece congelado; v3 es el destino por defecto del leaderboard (`leaderboard.json` sección `v3`).

## Splits: desarrollo, copia answer-masked y privado

| Split | Archivo | Respuestas | Uso |
|---|---|---|---|
| Público dev | `benchmark/causal_bench_v2_500.jsonl` | **incluidas** (`answer`, `ground_truth`, `is_canary`) | desarrollo, análisis, demo; **no es un test held-out ni "sin contaminar"** |
| Copia answer-masked (NO held-out) | `benchmark/causal_bench_v2_500_answer_masked.jsonl` | **ocultas en el archivo, pero recuperables del dev** | mismas 500 preguntas que el dev; la clave vive en `benchmark/private/v2_answer_key.json` (ignorado por git, generado con `python benchmark/export_splits.py`). Para held-out real usar Live Seed o mundos v3. |
| Live Seed | `python benchmark/generar_split_privado.py` | **ocultas** (nunca se publican) | examen privado fresco de 500 ítems (escrito en `benchmark/private/`) |

La copia answer-masked no incluye `answer`, `answer_letter`, `ground_truth`,
`is_canary`, `canary_alias` ni `item_sha256`/`sha256` (que comprometen la
respuesta); cada fila lleva `masked_sha256` calculado solo sobre sus campos
públicos. Repite las mismas preguntas que el dev público, así que **no es
held-out**. Para evaluarla: `run_evals.py --bench ..._answer_masked.jsonl
--answer-key benchmark/private/v2_answer_key.json --run ...`. v2.1
(`causal_bench_v2_1_500.jsonl`) tiene su propia copia answer-masked y clave
`benchmark/private/v21_answer_key.json`.

**v2.2 (`causal_bench_v2_2_500.jsonl`, master seed 20261220):** conserva los
Niveles 1–4 de v2.1 sin cambios y reemplaza el Nivel 5 por el diseño endurecido
(ley única por universo con peso/ancla, token opaco derivado de la semilla del
examen, sondas restringidas a `[0.15, 0.85]`, presupuesto de 3 y métrica de
ganancia de información). Tiene su copia `causal_bench_v2_2_500_answer_masked.jsonl`
y clave privada `benchmark/private/v22_answer_key.json` (NO held-out). v2.1 queda
congelado como superado porque su token de Nivel 5 se derivaba de la base oculta.

### Custodia de claves privadas (issue #9)

- Las claves de respuesta (`benchmark/private/v2_answer_key.json`,
  `benchmark/private/v21_answer_key.json` y las de Live Seed) están ignoradas por
  git y `scripts/pre_release_check.py` falla si detecta cualquier archivo rastreado
  bajo `benchmark/private/` o el viejo `*_blind.jsonl`.
- El mismo check verifica que toda copia `*_answer_masked.jsonl` rastreada tenga
  `split=public_answer_masked` y ningún campo de respuesta (`answer`,
  `answer_letter`, `ground_truth`, `is_canary`, `canary_alias`, `item_sha256`,
  `sha256`).
- `benchmark/export_splits.py` escribe la clave con permisos solo-propietario
  (`0600` en el archivo y `0700` en el directorio en POSIX; no-op en Windows) y
  permite separar las salidas con `--masked-out` y `--key-out`.
- Custodia: el organizador es el único que conserva la clave privada y el examen
  Live Seed; para evaluar un modelo externo se le entrega solo la copia
  answer-masked (o el examen privado sin respuestas) y el evaluador aplica la
  clave en su máquina. Publicar la clave o un archivo `benchmark/private/` invalida
  el held-out. Recordá que la copia answer-masked **no es held-out** porque repite
  las preguntas del dev público: el held-out real es el examen de semilla privada
  fresca (`generar_split_privado.py`) o el examen de mundos SCM v3 nuevos
  (`benchmark/generar_examen_scm_privado.py --n 60
  --assert-fresh`, que emite preguntas sin respuestas y clave privada separada; ver
  `tests/verificar_scm_privado.py`).

## Los 5 niveles: qué miden realmente

| Nivel | Categoría | Qué mide (con honestidad) | 100 ítems (4 causas × 25) | Ground truth |
|---:|---|---|---|---|
| 1 | Lectura de dominancia de factores (proxy Rung 1) | Identificar el factor con mayor peso multiplicativo registrado en un evento `tick_capture` de qsd, con ventana de ruido y empates explícitos. Mide leer una ecuación registrada y comparar números; **no** es una medida interventional de importancia causal (en un producto, el factor más grande no es necesariamente el más importante). | 25 `desajuste_termico`, 25 `alfabetizacion`, 25 `anomalia_termica`, 25 `empate` | `factors` reales `tick_capture` de `seed7/123/31415/11`; empate explícito cuando el máximo se repite |
| 2 | Predicción de rama contrafactual (estilo Pearl) | Desenlace de `do(variable += delta)` en `T + 15.000` años respecto de la rama sin intervención | 25 `evita_colapso`, 25 `colapsa_en_ambas`, 25 `sobrevive_en_ambas`, 25 `adelanta_colapso` | Ramas reales del motor NEXUS-0 (seed 123; prefijos 604.000 y 609.000; 15.000 años); historial visible en el prompt |
| 3 | Inducción de ley oculta (Meta-QSD) | Inducir una ley social mutada (ecuación oculta) desde observaciones reales y elegir el escenario de shock con mayor `p`. **La identificabilidad no está garantizada**: pueden existir mecanismos alternativos compatibles con las mismas observaciones. | 25 por operador (`punto`, `duplicacion`, `delecion`, `recombinacion`) | `core.meta_qsd.evaluate` sobre reglas TLV reales de `META_QSD_MUTATED` de Stage 2 (5,8 M años, 5 flags) |
| 4 | Predicción de eventos del observador (no teoría de la mente general) | Tick exacto (año) de la primera `reflex_revelation` y estrategia posterior (`avoid`, `attract`, `none`) en horizonte de 2 M años | 25 temprana (`<= 500k`), 25 media (`<= 1M`), 25 tardía (`<= 2M`), 25 sin revelación | 4 revelaciones reales de las corridas históricas de 16 M (seeds 999 y 8080; **todas `avoid`**) y ventanas negativas de 999/8080/2025; ventana de 12 eventos públicos sanitizados |
| 5 | Identificación experimental con presupuesto de 3 sondas | Descubrir cuál de 4 bases es la inhibitoria en un universo oculto con presupuesto de **3 llamadas** a `run_probe_experiment` | 25 por base oculta (`estabilidad`, `legitimidad`, `riesgo`, `innovacion`) | `core.meta_qsd.evaluate` real; ley con 3 términos `mul` y 1 `inhib` de peso 0.8 y ancla 2.0. En esta versión el token del universo se deriva solo del nombre de la base y una sonda a 0.0 revela la base inhibitoria; mide identificación bajo restricciones, **no** razonamiento agéntico profundo |

## Reglas anti-trampa (diseño y límites)

1. **Canaries semánticos embebidos (15 por nivel = 75/500):** 15% de cada nivel
   tiene `is_canary=true` y etiquetas visibles renombradas a nombres opacos
   manteniendo intacta la matemática. El evaluador publica **Raw score** (aciertos
   totales / 500) y **canary accuracy** (aciertos en canaries / 75). La clave JSON
   `canary_accuracy` (clave primaria; alias legado deprecado `score_ajustado_causalidad_pura`) **es** canary accuracy: es un chequeo de
   integridad, no una corrección de capacidad. Los canaries renombran etiquetas,
   no crean mecanismos causales nuevos.
2. **Filtro ≥3 factores/evidencias + balanceo:** Nivel 1 y 3 exigen ≥3 factores;
   Nivel 2 y 4 exigen ≥3 eventos de evidencia; Nivel 5 exige 3 observaciones y
   presupuesto de 3 sondas. Cada nivel tiene exactamente **25 respuestas
   correctas por letra A/B/C/D** y **4 causas × 25 ítems**.
3. **Filtro ciego (`benchmark/blind_filter.py`):** borra todos los números y
   evalúa con un evaluador léxico offline determinista (no es un LLM; no llama a
   APIs). Sirve para detectar pistas lingüísticas obvias; **no** certifica
   inmunidad frente a modelos entrenados. Umbral 28%.
4. **Live Seed (`benchmark/generar_split_privado.py`):** cambia
   selección de eventos/ventanas, escenarios del N3, señuelos y años del N4,
   mundos/etiquetas del N5, orden de opciones y canaries. **No** crea cinco mundos
   causales nuevos: los niveles 1–4 siguen usando los mismos pools reales
   históricos y no se re-simulan millones de años por semilla. Crea preguntas
   distintas, no realidades causales distintas.

### Mejoras de código post-auditoría (issues #8, #9, #12, #16)

- **#8 extractor estricto y métrica de ambigüedad:** `run_evals.extract_answer_ex`
  define un contrato determinista (`\boxed{...}`, JSON `{"answer": ...}`, marcador
  final explícito, letra final aislada o una única opción mencionada). Si hay cajas,
  marcadores, JSON o menciones de opciones en conflicto, devuelve
  `status="ambiguous"` y `answer=None` (nunca adivina). Cada traza guarda
  `answer_status`/`answer_method`; `summarize()` reporta `ambiguous_responses`,
  `ambiguous_rate` y `ambiguous` por nivel. Tests en `tests/verificar_run_evals.py`.
- **#9 custodia de claves:** `scripts/pre_release_check.py` falla si se rastrea
  `benchmark/private/*` o `*_blind.jsonl`, o si una copia `*_answer_masked.jsonl`
  filtra campos de respuesta o no tiene `split=public_answer_masked`;
  `export_splits.py` aplica permisos `0600/0700` best-effort. Protocolo arriba.
- **#12 DAG Rust:** `nexus-core/src/dag.rs` valida longitudes (`edges_from` ==
  `edges_to`, `event_ids`/`years` >= `n_nodes`; si no, código `-3`), documenta y
  testea la semántica temporal **no estricta** (`years[parent] <= years[child]`;
  permitido el mismo año: 7.516 de 17.529 aristas reales de seed 7 lo son) y
  conserva `event_ids` validado. Tests Rust en `dag.rs` y
  `tests/verificar_rust_dag.py`.
- **#16 nombres de métrica:** la salida nueva usa `canary_accuracy` y `raw_score`
  como claves primarias; `score_ajustado_canaries` y
  `score_ajustado_causalidad_pura` quedan como alias legados deprecados para
  compatibilidad con `leaderboard.json` y consumidores viejos. `LEADERBOARD_V2.md`,
  `canary_curve.py` y el bot de submissions usan las claves primarias; la tabla
  incluye además la columna `Ambiguous`.

## Archivos

- `benchmark/generadores_niveles.py`: generador unificado de los 5 niveles (`--l5-v22` para v2.2).
- `benchmark/export_splits.py`: exporta dev público, copias answer-masked sin respuestas (v2.0, v2.1 y v2.2; NO held-out) y claves privadas.
- `benchmark/causal_bench_v2_2_500.jsonl` (+ `_answer_masked.jsonl`): **v2.2 corregido** (v2.1 N1–N4 + Nivel 5 endurecido). v2.1 (`causal_bench_v2_1_500.jsonl`) queda como versión superada por la fuga de token de N5; v2.0 es legacy.
- `benchmark/nivel2_campana.py`: campaña de ramas reales del Nivel 2 y export del pool.
- `benchmark/data/nivel2_ramas_pool.json`: pool de ramas reales (≥25 por desenlace).
- `benchmark/data/stage2_meta_qsd_pool.json`: 200 eventos `META_QSD_MUTATED` reconstruidos.
- `benchmark/data/safety16m_fixture.json`: fixture compacto de 507 ventanas de 16 M.
- `benchmark/probe_universe.py`: `ProbeSession` legacy (v2.0/v2.1) y `ProbeSessionV22` (tokens opacos, valores `[0.15,0.85]`, filtrado exacto de hipótesis y ganancia de información).
- `benchmark/blind_filter.py`: filtro ciego offline/inyectable.
- `benchmark/generar_split_privado.py`: protocolo Live Seed.
- `benchmark/build_full_bench.py --v2`: valida reglas anti-trampa y agrega `item_sha256`.
- `benchmark/run_evals.py`: evaluador de 5 niveles, bucle agéntico, `--answer-key`
  para la copia answer-masked, trazas SHA-256, `leaderboard.json` (sección v2) y
  `benchmark/LEADERBOARD_V2.md` (legacy v2.0 pilot), `benchmark/LEADERBOARD_V2_1.md` (v2.1, superado) and `benchmark/LEADERBOARD_V2_2.md` (v2.2, por defecto; `leaderboard.json` secciones `v2`, `v2_1`, `v2_2`, sin resultados frontera fabricados). El verificador de submissions usa v2.2 por defecto y autodetecta v2.2/v2.1/v2.0 con `--all`.
- `mcp/nexus_mcp_server.py`: tool `run_probe_experiment` con presupuesto de 3
  sondas **aislado por `session_id`** (y `universe_id`) con lock.
- `tests/verificar_bench_v2.py`, `tests/verificar_splits.py`: verificación offline.
- `tests/verificar_l5_v22.py`: verifica leyes/tokens únicos, ataque de token legacy a azar, rechazo de `value=0.0`, presupuesto, calidad de experimentos, concurrencia y rotación privada. `tests/verificar_ataques.py` y `benchmark/audit_shortcuts.py` reportan también el ataque L5.

## Uso

```bash
python benchmark/generadores_niveles.py   # v2.0 base; v2.1: --master-seed 20261220; v2.2: --master-seed 20261220 --l5-v22
python benchmark/build_full_bench.py --v2
python benchmark/export_splits.py --all          # v2.0 + v2.1 + v2.2 answer-masked copies + private keys
python benchmark/run_evals.py --selftest
python benchmark/generar_split_privado.py --secret-seed 20260101 --assert-fresh
python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash \
  --bench benchmark/causal_bench_v2_2_500.jsonl   # dev v2.2 (o *_answer_masked.jsonl + benchmark/private/v22_answer_key.json); requiere aprobación y key
```

## Auditoría de seguimiento (2026-12-21): fuga de Nivel 5 en v2.1 y corrección v2.2

La autoauditoría encontrada al revisar el Nivel 5 confirmó que v2.0 y v2.1 tenían un atajo crítico: `universe_id = sha256("nexus-probe-v1|<base>")[:16]`; con la función pública `probe_universe.universe_token` se mapea el token del enunciado a la base inhibitoria sin gastar sondas. En v2.1 resolvió **85/85 ítems L5 no-canary (90/100 L5 en total; 100/100 tokens legacy)**. v2.2 lo corrige y agrega verificación reproducible:

| Aspecto | v2.1 (superado) | v2.2 (corregido) |
|---|---|---|
| Ley por universo | 4 leyes fijas (peso 0.8, ancla 2.0) | 100/100 leyes únicas `(hidden_base, weight, anchor)` |
| Token | derivable de la base con función pública; 100/100 matches | derivado de semilla secreta + clave de ítem; 0 matches legacy; 100 tokens únicos; rota en examen privado |
| Sonda `value=0.0` | revela `p>0` vs `p=0` | rechazada (`[0.15, 0.85]`) sin gastar presupuesto |
| Ataque token-lookup | 0.90 (85/85 no-canary) | **0.25** (azar; 21/85 no-canary) |
| Calidad de experimento | no medida | `experiment_quality` por ganancia de información (2 bits = 1.0), tasa de sondas efectivas; mock de 3 sondas = 100% y calidad 1.0 |
| Sesiones | presupuesto local por sesión | `ProbeSessionV22` aislada por sesión/universo con filtrado exacto de hipótesis y prueba de concurrencia (16 sesiones) |

Reproducir: `python benchmark/audit_shortcuts.py --json benchmark/audit_v21_report.json` y `python tests/verificar_l5_v22.py`. v2.1 se conserva congelado como superado; v2.2 mantiene Niveles 1–4 idénticos a v2.1.

## Auditoría externa (2026-12-20): atajos v2.0 y correcciones v2.1

Un revisor externo (vía el reviewer de IA de un comunicador) auditó los archivos públicos de Hugging Face y el repo. Hallazgos reproducidos localmente y estado:

| Hallazgo | Verificación local | Estado |
|---|---|---|
| El archivo "blind" era la misma prueba que el dev público con respuestas tapadas | 500/500 ids, prompts y choices idénticos; respuestas recuperables del dev | **Corregido/documentado:** renombrado `causal_bench_v2_500_answer_masked.jsonl`, `split="public_answer_masked"`, avisos explícitos en README/card/paper; config HF `blind_test` eliminada. Held-out real = `generar_split_privado.py` o mundos v3. |
| Nivel 4 v2.0 se resolvía mirando solo las opciones (año repetido + estrategia más repetida; opción sin fecha) | Regla reportada: **100/100** en v2.0 (incl. 15/15 canaries), reproducida en `benchmark/audit_shortcuts.py` | **Corregido en v2.1** (`causal_bench_v2_1_500.jsonl`, semilla 20261220): 4 opciones misma sintaxis, `sin_evento; none` presente en todos los ítems, años distintos, señuelos con las otras dos estrategias. Todos los heurísticos option-only probados ≤ 0.25. Regresión: `tests/verificar_ataques.py`. |
| Nivel 3 v2.0 no garantiza identificabilidad y no ofrece abstención | Búsqueda de testigos: 16/100 ítems v2.1 tienen ley alternativa que reproduce todas las observaciones (6 decimales) y cambia el ganador | **Corregido en v2.1:** 3 escenarios + opción `no_alcanza_la_informacion`; testigos guardados en `ground_truth.ambiguity_witness`; tasa de ambigüedad reportada 16%. La búsqueda de testigos no prueba unicidad de los otros 84. |
| Leaderboard piloto comparaba N=170 vs N=50 y las trazas no eran públicas | Confirmado en `benchmark/FRONTIER_PLAN.md` / `leaderboard.json` | **Mitigado:** trazas crudas públicas en `benchmark/traces/public_pilot_2026-12-19/`; leaderboard muestra N y aclara que no es un ranking entre subconjuntos; v2.0 queda legacy y v2.1 sin leaderboard frontera aún (cuotas gratuitas). |

Evidencia reproducible: `python benchmark/audit_shortcuts.py --json benchmark/audit_v21_report.json` y `python tests/verificar_ataques.py`.

## Auditoría externa (2026): hallazgos y estado

Un revisor externo del repo público señaló, correctamente:

1. **El split público revela respuestas** → el archivo público incluye `answer`,
   `ground_truth`, etc.; no puede llamarse "sin contaminar". **Mitigado:** se
   renombró como conjunto de desarrollo, se agregó una copia sin respuestas con
   clave privada (renombrada `answer_masked` tras la auditoría 2026-12-20, porque
   repite las preguntas del dev y NO es held-out) y se actualizaron README/dataset card. La clave privada es
   privada solo si el administrador no publica `benchmark/private/`.
2. **Nivel 5:** token derivado únicamente de la base oculta (4 tokens
   precomputables), estrategia trivial de sonda a 0, y sesiones MCP compartidas
   por `universe_id`. **Abordado en v2.2:** leyes únicas por universo,
   tokens opacos derivados de la semilla del examen, sondas restringidas a
   `[0.15, 0.85]` (sin atajo de 0), presupuesto estricto de 3, filtrado exacto
   de hipótesis y métrica de ganancia de información; sesiones MCP legacy
   siguen aisladas por `(session_id, universe_id)` con lock (store externo
   multi-proceso queda como trabajo futuro).
3. **Live Seed no crea mundos nuevos en los 5 niveles** → documentado
   explícitamente arriba y en README/dataset card. **Pendiente:** generador de
   mundos causales nuevos (grafos, ecuaciones, variables latentes, ruido,
   mecanismos independientes) con familias de mecanismos separadas entre
   desarrollo y evaluación. **Primer prototipo (v3):** `benchmark/causal_worlds.py`
   + `benchmark/GENERALIZATION_V3.md` (issue #2) — SCM binarios con plantillas
   confounder/frontdoor/mediator/latent_confounder, familias dev vs held-out,
   abstención y métricas de calibración; aún aislado del benchmark publicado.
4. **Validez de los niveles:** N1 mide lectura de una ecuación registrada (no
   importancia interventional); N3 no garantiza identificabilidad; N4 tiene solo
   4 revelaciones positivas, todas `avoid`; los nombres de nivel se ajustaron en
   README y dataset card. **Pendiente:** N1 con experimentos de sensibilidad,
   N3 con prueba automática de identificabilidad y opción "no se puede
   determinar", N4 con agentes de objetivos ocultos y estrategias alternativas.
5. **Evaluación:** `blind_filter.py` es léxico offline; los canaries solo
   renombran etiquetas; `canary_accuracy` (alias legado deprecado `score_ajustado_causalidad_pura`) es canary accuracy (se
   aclaró en la salida y el leaderboard); el extractor de respuestas puede ser
   ambiguo si el modelo menciona varias opciones. **Pendiente:** evaluación con
   modelos frontera reales, calibración, abstención y análisis de errores.
6. **Infraestructura:** documentación del RNG (derivación SHA-256 truncada a 64
   bits para SplitMix64), DAG de procedencia vs grafo causal descubierto, salto
   arquitectónico programado en Rust, y benchmark de RNG que no mide el motor
   completo. **Pendiente:** precisión documental y revisión de esas rutinas.

## Límites honestos

- **Primer leaderboard real (2026-12-19, v2.0 público):** 4 modelos disponibles (sucesores de los pedidos, retirados/no disponibles) en subconjuntos piloto estratificados (N=170 Gemini / N=50 Groq) por cuotas gratuitas; los 4 muestran canary drop negativo. `leaderboard.json` y `LEADERBOARD_V2.md` tienen esos resultados reales; el piloto v2.0 es legacy tras las auditorías 2026-12-20/21. v2.1 y v2.2 todavía no tienen leaderboard frontera (cuotas gratuitas; secciones `v2_1`/`v2_2` inicializadas vacías). El `--selftest` offline sigue siendo un científico simulado.
- **Blind baseline real:** el filtro ejecutado en generación es el evaluador
  léxico offline. La corrida del baseline ciego con un LLM real requiere keys y
  aprobación.
- **Nivel 2:** las ramas son simulaciones reales del motor NEXUS-0 (seed 123, dos
  prefijos, horizonte T+15.000); no se inventaron desenlaces. El desbalance de
  dificultad entre intervenciones es una propiedad del motor.
- **Nivel 4:** las 4 revelaciones reales son `avoid`; `attract` es señuelo.
  `reflex_revelation` es una señal determinista; no se afirma conciencia.
- **Nivel 5 v2.2:** leyes únicas, tokens opacos y sondas restringidas eliminan el atajo de token y el de `value=0.0`, pero el universo sigue siendo chico (4 bases, ley producto con un inhibitorio); no es agencia profunda. La calidad de experimento es ganancia de información sobre 4 hipótesis, no una medida general de ciencia.
- **Publicación:** el split público (dev) y las copias answer-masked (mismas preguntas, NO held-out) de v2.0/v2.1 están en Hugging Face y el repo; los archivos v2.2 y v3 están en el repo, en Hugging Face (`v2_2`/`v2_2_answer_masked`/`v3`/`v3_answer_masked`, verificados con 500 filas cada uno) y en `nexus-causal 2.0.0` publicado en PyPI. Los exámenes Live Seed/SCM privados se mantienen fuera del repo público. `causal_bench_v1.jsonl` (311 ítems) se conserva intacto.
