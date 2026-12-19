# Estado consolidado de los 20 hitos, NEXUS 1

**Fecha:** 19/12/2026 · **Repo aislado:** `<repo>` · **Commits:** 36

Leyenda: ✅ verificado · ◐ parcial/preparado · ⛔ bloqueado por decisión, credenciales o toolchain.

| # | Hito | Estado | Evidencia / bloqueo | Modelo responsable |
|---:|---|---|---|---|
| 1 | Licencia Apache 2.0 | ◐ | `LICENSE` en la copia; original intacto (sin tocar) | `volume` |
| 2 | Git + commit baseline | ✅ | `2774f99`, `git status` limpio; 24 commits acumulados | `volume` |
| 3 | Preprint arXiv | ◐ | `preprint/nexus1.tex` balanceado; sin pdflatex, no enviado | `architect` |
| 4 | Dataset con DOI | ◐ | 71 hashes en `MANIFEST_SHA256.csv`; `PUBLISH.sh` no ejecutado | `volume` |
| 5 | Instalación reproducible | ◐ | smoke EXIT=0; determinismo byte idéntico verificado | `implementer` |
| 6 | Esquema Causal DAG | ✅ | 434.717 eventos validados, 0 errores; v2 falla bien | `architect` |
| 7 | Core Rust | ◐ | compila con GNU; `nexus_core.dll` cargada y ejecutada vía `ctypes`; `.exe` de tests bloqueado por política | `architect` |
| 8 | Bindings PyO3 | ◐ | **C ABI + `ctypes` funcional y verificado** (diferencial PASS); PyO3 pendiente por linker/disco | `architect` |
| 9 | Arrow/Parquet | ⛔ | no hay `pyarrow`; spec escrita, sin round trip | `implementer` |
| 10 | Benchmark de velocidad | ◐ | **2.522,1 años/s** motor Python; primitiva RNG Rust **65,5 M draws/s vs 241.319 Python → 271,6×** | `volume` |
| 11 | Coeficientes 100 % | ✅ | flag ON: 0 eventos sin campos; flag OFF conserva hash | `implementer` |
| 12 | `parent_event_ids` | ✅ | validador v2 PASS, padres anteriores y acíclicos | `implementer` |
| 13 | Gramática abierta | ◐ | prototipo con flag; no reemplaza listas del motor | `decision`+`implementer` |
| 14 | Métrica de novedad | ✅/⚠ | operativa; tasa cae a 0,387 → **no prueba open endedness** | `decision` |
| 15 | `pip install nexus-causal` | ◐ | ejemplo 5 líneas ejecutado; no publicado en PyPI | `architect` |
| 16 | Datasets públicos | ◐ | release local preparado; sin subida externa | `volume` |
| 17 | Leaderboard HF | ◐ | **137 preguntas reales Tarea 1, 100 % `tick_capture`** (3 con 5 factores, 134 sesgadas); leaderboard HF sin publicar | `architect`+`decision` |
| 18 | Evaluar modelos frontera | ⛔ | arnés escrito; **no ejecutado** (créditos/aprobación) | `architect` |
| 19 | Modo Mundo Real | ◐ | **piloto real: 72 obs, 11 variables, 4 fuentes CC BY 4.0 con SHA 256**; sin calibrar | `decision`+`implementer` |
| 20 | AI Safety `m22_reflex` | ✅ | 16 M: avoid 29/459/0, 0 contactos, 0 falsos contactos | `decision`+`auditor` |

## Verificación global

- Suite 274 tests: `SUITE_EXIT=0` con flag OFF (recuento no capturado en el tail).
- Golden con flag OFF: `88a6519a…` idéntico al baseline.
- Originales del proyecto: **no modificados**. Todo trabajo en copia aislada.
- Ninguna acción externa: sin push, sin PyPI, sin HF, sin X, sin Zenodo.

## Lo que solo el usuario puede desbloquear

1. **DOI / Zenodo** (hito 4): aprobación de subida y token.
2. **PyPI** (hito 15): aprobación de publicación y vendorizado del motor.
3. **Hugging Face + X** (hitos 16 a 17): credenciales y aprobación.
4. **Créditos para modelos frontera** (hito 18): aprobación explícita de gasto.
5. **Fuentes de datos macro con licencia** (hito 19): provisión o aprobación de descarga.
6. **Linker MSVC / más disco** (hitos 7 a 9): para compilar Rust y instalar `pyarrow`.

## Correcciones honestas durante la ejecución

- Mi primer test de determinismo estaba mal: el config tiene `save_dir` fijo y la segunda corrida
  sobrescribía la primera. Se corrigió con dos configs separados.
- `ground_truth()` del wrapper trataba objetos `Event` como diccionarios: bug real, corregido.
- El analizador de Safety buscaba `kind` cuando el campo real es `intent`: corregido; el informe
  pasó de «evasión no detectada» a `avoid` 29 y 459.
- Instalé Rust y lo reparé; quedó `rustc 1.100.1`, pero sin linker MSVC y con 0,3 GB libres.

## Actualización 2 (misma sesión)

- **Toolchain GNU instalado** (sugerencia del usuario) tras liberar 710 MB de caché uv.
  `cargo test --all-targets` **compila** con GNU: los 4 objetivos se construyen en 39,95 s.
  Pero el `.exe` no se ejecuta: `Acceso denegado (os error 5)` incluso copiándolo a `%USERPROFILE%`.
  Política del sistema, no del código. Los tests unitarios SIGUEN sin ejecutarse.
- **Hito 8:** C ABI (`src/ffi.rs`) + wrapper `ctypes` (`nexus_causal/ffi.py`);
  `cargo check --all-targets` EXIT=0.
- **Hito 9:** prototipo columnar CSV con round trip exacto verificado sobre 3 eventos DAG
  y 19.153 eventos reales (`verificar_columnar.py` EXIT=0). **No es Parquet**: sin pyarrow.
  Corregí un bug real: los eventos legacy no tienen campos DAG y el reconstructor los agregaba
  vacíos; añadí columna `has_dag`.
- **Suite 274 tests:** relanzada con flag OFF; `SUITE_EXIT=0`. No quedó el recuento impreso
  en el archivo de salida (solo el tail), pero el exit code es 0.
- **Hito 17:** spec completa de NEXUS CausalBench (4 tareas, esquema JSON/Parquet,
  anti contaminación, Inspect AI / lm eval harness). Generador de Tarea 1 ejecutado:
  **0 preguntas** porque los JSON exportados no contienen coeficientes legibles por máquina
  (verificado: 0 coincidencias de `a_emp`/`qsd`/`factors` en dos archivos reales).
  El ground truth debe capturarse en el tick, no derivarse del JSON archivado.
- **Hito 19:** OWID (CC BY) respondió con datos reales de emisiones per cápita; World Bank
  devolvió 502. El esquema con procedencia ya existe; el piloto con fuentes verificadas
  sigue pendiente de consolidar.
- **Hito 7 (Rust):** compila, no ejecuta. No se declara completo.

## Desbloqueos aplicados (tercera actualización)

- **Bloqueo A (Rust exe):** repo movido a `<repo>` y rutas actualizadas.
  El exe sigue bloqueado, pero se compiló `nexus_core.dll` (1.275.227 bytes) con
  `crate-type = ["rlib","cdylib"]` y se cargó con `ctypes`. `tests/verificar_dll.py`:
  draws[0] 0,19725698408945957 idéntico al oráculo, error máximo 0,0;
  `qsd_and` 0,504 idéntico, error 0,0 → **DIFERENCIAL RUST PYTHON: PASS**.
- **Bloqueo C (fuentes macro):** descargados OWID inflación (288.189 B) y CO₂ (823.234 B).
  `realworld/cargar_piloto.py` construyó un `WorldState` real con 14 observaciones
  (7 inflación + 7 CO₂, Argentina 2018 a 2024), cada una con fecha, fuente, licencia CC BY 4.0
  y SHA 256 en `realworld/data/procedencia.json`. FRED devolvió 403/502 y GDELT 429:
  quedan como fuentes pendientes, no se inventaron datos.
- **Bloqueo B:** instrumentado el colapso en `m5_civilization.py` con `report_dict()` real
  derivado del `SimState`; **verificado** en la corrida de 3 M años (ver Actualización 4).

## Actualización 4, cierre del bloqueo B (Tarea 1)

- **Corrida seed 7 (3 M años, DAG ON):** 5.845 eventos, 1 colapso en el año 2.652.000 con
  coeficientes reales del `SimState` (`a=0,8`, `p=0,7956`, 5 factores semánticos).
  Validador DAG v2: **0 errores**. Gate flag OFF: hash baseline
  `88a6519a…` **idéntico**.
- **Corrida seed 123 (700 k años, DAG ON):** 1.753 eventos, 161 con `qsd_reports`/`qsd`.
  Validador v2: 0 errores.
- **`benchmark/generar_tarea1.py`:** acepta varios `events.json` y deduplica por `event_id`;
  corregido el mapeo de `deficit_alimentario` (faltaba la raíz «aliment»). Resultado:
  **137 preguntas, 137 `tick_capture`**, ids únicos.
- **Honestidad sobre la calidad:** 3 preguntas (colapsos) tienen 5 factores semánticos y
  respuesta `alfabetizacion`; 134 tienen 2 factores semánticos y respuesta
  `deficit_alimentario`. El split está sesgado; ver `benchmark/RESULTADO_TAREA1.md`.
- **`tests/verificar_captura_qsd.py`: PASS** (captura en `pressure()` + etiqueta `tick_capture`).
- **Espejos GitHub de OWID:** `owid/co2-data` y `owid/owid-datasets` descargados sin rate limit;
  FRED sigue inaccesible (`curl 56`).

## Actualización 5, A/B/C: primitivas de poder, Meta QSD y traductor externo

- **A.** `codigo/core/power_vector.py`: vectores continuos de política/economía/IA +
  grafo de roles en TLV (16 nodos, matriz 16×16), hash estructural sin etiquetas,
  registro de novedad y `salto_arquitectonico` habilitado por AIEntity + K_reflexivo +
  memoria digital. `tests/verificar_poder_meta_narrativa.py`: PASS
  (`leap_hash=457b166bd9916566`, `novel=True`, `enabling={'ai_entity':1.0,'k_reflexivo':1.0,'memoria_digital':1.0}`).
- **B.** `codigo/core/meta_qsd.py`: leyes sociales en genoma TLV; punto/duplicación/
  deleción/recombinación; K≥8 o evento extremo; `META_QSD_MUTATED`.
- **C.** `narrative/translator.py`: brief para LLM externo + plantilla local; el motor
  no importa narrativa ni LLM (verificado en test); `translate_with_llm` exige callable.
- **Integración:** `modules/m23_institutions.py` + `engine.py` (módulo condicional y
  export `institutions.json`); `tests/verificar_integracion_poder_meta.py`: PASS
  (Engine real → export 8.686 B → traductor; 1 novelty + 2 meta mutaciones).
- **Corrida real 700k (seed 123, flags ON):** 1.758 eventos; 4 `meta_qsd_mutated`
  (incluye `duplicacion` que agrega `f_memoria` y `f_escasez`, y `punto` disparado por
  `war_declared` en 600k); 1 `institutional_vector_mutated`; `institutions.json` 21.052 B;
  CLI del traductor `--mode template` y `--mode brief` OK (`BRIEF_EXIT=0`, 7.010 B).
- **Reemplazo real de etiquetas con flag ON:** `m5_civilization._update_government`
  no cambia etiqueta por población; `m9_politics._maybe_revolution` reconfigura el
  vector/grafo (probado: `from/to` = hashes, `government` no cambia). La evaluación `p`
  de la ley Meta QSD sesga `evolution_step(extra_p=p)` (acoplamiento A↔B).
- **Compuerta flag OFF:** `tests/verificar_dag_v2.py` PASS, hash `88a6519a…` idéntico.
- **Port Rust (`nexus-core`):** `tlv.rs`, `power.rs`, `meta.rs` + C ABI en `ffi.rs`;
  puente `codigo/core/rust_bridge.py`. `tests/verificar_rust_power_meta.py` **PASS**:
  paridad exacta hash/TLV/decodificación, salto `457b166bd9916566`, Meta QSD default
  TLV/ecuación/p en 3 juegos de factores y 4 operaciones + cadena de 3 mutaciones
  (`hash_final=82954641f39087cb`). DLL recompilada con `cargo build --release --lib`.
- **Salto por camino Rust en Engine:** con `NEXUS_POWER_VECTOR=1 NEXUS_META_QSD=1
  NEXUS_POWER_RUST=1 NEXUS_META_QSD_RUST=101`
  **PASS**: `institutional_novelty_emerged` hash `457b166bd9916566`, contadores
  `rust_calls={'hash':7,'tlv':2,'leap':1,'meta':2}`.
- **Detalle honesto:** el salto arquitectónico está probado de forma determinista con
  condiciones altas; en la corrida natural de 700k no se alcanzó K≥8, no se observó
  novedad `leap` espontánea (sí mutaciones de vector y de reglas). Ver
  `spec/NEXUS1_PODER_META_NARRATIVA.md`.

## Pendientes que necesitan usuario o más cómputo

- **Publicaciones externas** (DOI/Zenodo, PyPI, HF, X): necesitan aprobación explícita.
- **Evaluación de modelos frontera** (hito 18): necesita créditos aprobados.
- **`.exe` de tests Rust**: bloqueado por política local; la DLL + `ctypes` ya valida la C ABI.
- **Hito 9 (Parquet)**: falta `pyarrow`/espacio.
- **Tarea 1 (split público de 250)**: necesita más corridas con colapsos o filtro
  `len(semantic) >= 3`; el piloto actual tiene 137 preguntas sesgadas.

## Actualización 6, cierre NEXUS-1 (Piezas 1 a 10) y semillas nuevas

- **Piezas 1 a 10 implementadas y commiteadas** (commits `34c588d`, `c2bce94`, `e0e4741`):
  batch paralelo Rust, CausalDAG Rust, Tareas 2 a 4 y `causal_bench_v1.jsonl` con 311
  preguntas (242 T1, 5 T2, 40 T3, 24 T4), adaptadores Inspect AI y lm-eval, servidor MCP
  stdlib, evaluador con canaries y SVG, explorador `docs/index.html`, trazas SFT/DPO,
  auditoria pre-release, preprint y launch kit. Evidencia completa en
  `spec/PIEZAS_1_10_EVIDENCIA.md`.
- **Limites honestos de las Piezas 1 y 2:** el batch mide 1,2 a 1,5x de speedup en esta
  maquina de 2 CPUs logicas (techo fisico 2x), lejos del criterio 3 a 4x sobre 65,5 M
  draws/s, que corresponde a la primitiva RNG pura y no al paso completo del motor.
  En el DAG, la centralidad global maxima es `disease_outbreak_local` por las aristas de
  fallback del DAG v1; los padres del colapso son solo maximos locales de su vecindad.
  No se alteraron metricas ni fixtures para forzar el resultado.
- **Stage 1 terminado** (10 semillas, 3 M anos, `NEXUS_CAUSAL_DAG=1`): 10/10 completas,
  0 errores, 82.141 eventos totales. Semillas con colapso: 184729, 8391726405,
  14725836921 y 92837461508 (1 cada una). Mayor `reflex_level_advanced`: 6.0 en
  173829461057 y 194827365. Sin salto arquitectonico natural en Stage 1 (solo corria
  el flag DAG).
- **Ranking y Stage 2:** seleccionadas 173829461057 (17.6), 194827365 (10.5),
  7391842 (9.2) y 14725836921 (6.65), archivado en `stage2/seleccion.json`. Stage 2
  corrio del 19/12 04:03:07 al 06:19:52 con 5,8 M anos y los 5 flags (DAG, power vector,
  Meta-QSD y sus dos bridges Rust).
- **Stage 2 terminado:** 4/4 semillas, 0 errores, **107.392 eventos**, 9.440
  `tick_capture`, 0 colapsos. Nivel reflexivo maximo 9.0, 9.0, 8.0 y 8.0; eventos AI:
  9 `ai_consciousness_emerged`, 9 `ai_rogue` y 37 `ai_alignment_shift`. **1.022
  mutaciones Meta-QSD** (269 duplicacion, 255 recombinacion, 250 delecion, 248 punto;
  977 por tick y 45 por eventos extremos: 27 revoluciones, 13 guerras civiles y 5
  declaraciones de guerra) y **424 mutaciones de vector institucional** (108 punto,
  108 duplicacion, 108 delecion, 100 recombinacion), con 263 hashes institucionales
  distintos en total.
- **Salto arquitectonico natural observado:** 7 eventos `institutional_novelty_emerged`
  con `op=salto_arquitectonico`, `leap=true` y `novel=true`, al menos uno por semilla:
  - 173829461057: 3 (anios 3.22 M, 3.76 M y 4.10 M; hashes `b2a1ada19cdeea71`,
    `1524f6714b5b61c2`, `2a5772049f5e9a4e`).
  - 194827365: 2 (3.68 M y 3.80 M; `1065fa08a53bbc57`, `dd2012964d2e33bd`).
  - 7391842: 1 (4.32 M; `bcbf64cd05a87fb2`).
  - 14725836921: 1 (4.84 M; `c578fb255ff18c46`).
  En los 7 habilitadores: `ai_entity=1.0`, `memoria_digital` 0.875 a 1.0 y
  `k_reflexivo` 0.8 a 0.925; todos los TLV decodifican al vector de 3 dominios y los
  hashes nuevos no colisionan con los 4 baselines legados.
- **Contraste con Stage 1:** las mismas 4 semillas sin los flags de poder/Meta-QSD
  (3 M anos) sumaron 45.608 eventos y K maximo de 5.4 a 6.0, sin novedad `leap`.
  Stage 2 es la primera emergencia natural observada del salto arquitectonico en una
  corrida larga; sigue siendo novedad estructural contra el registro de la corrida y
  4 perfiles legados, no originalidad historica empirica.
- **Evidencia de Stage 2:** `benchmark/analizar_stage2.py` (reejecutable) y
  `benchmark/stage2_resultados.json`; tablas y detalle en
  `benchmark/RESULTADO_TAREA1.md`.
- **Compuerta pre-release:** auditoria estatica `--no-suite` PASS sobre 723 archivos
  rastreados al cierre de Piezas 1 a 10 (724 con el analizador y 725 con los resultados
  de Stage 2; la auditoria estatica se repitio PASS). La corrida completa
  `python scripts/pre_release_check.py` dio **PASS | archivos rastreados: 723**: los 19
  `verificar_*.py` ok y el bloque `unittest` de `codigo/tests` (270 tests, incluida la
  integracion lenta de memoria) con `rc=0` en 1381.8 s.
