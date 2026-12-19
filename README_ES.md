[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Rust + Python](https://img.shields.io/badge/Rust%20%2B%20Python-133M%20draws%2Fs-4fd1c5)](#números-clave)
[![Benchmark: 500 items](https://img.shields.io/badge/NEXUS--CausalBench%20v2-500%20items%20%C2%B7%2075%20canaries-7c3aed)](benchmark/causal_bench_v2_500.jsonl)
[![Tests: 274 OK](https://img.shields.io/badge/tests-274%20OK-brightgreen)](tests/)

# NEXUS-1

[English](README.md) · **Español**

**Mundos contrafactuales deterministas bit a bit con procedencia causal auditable — y un benchmark de razonamiento causal de 500 ítems sin contaminar.**

NEXUS-1 combina un simulador de sistemas complejos de 22 módulos (núcleo Rust + motor Python) con un validador de DAG causal, leyes sociales Meta-QSD mutables y NEXUS-CausalBench v2: 5 niveles × 100 ítems sobre atribución causal, contrafactuales de Pearl, inducción de leyes ocultas, evasión del observador y sondeo agéntico interactivo.

Ningún LLM corre dentro del motor. Cada evento reporta su ecuación, coeficientes, factores y rama RNG; que algo no emerja también es un resultado registrado.

### Números clave

| 133M draws/s | 7 saltos espontáneos | 500 ítems · 75 canaries | 0.0 diff |
|---|---|---|---|
| RNG batch en Rust, bit-exacto entre semillas (`65.5M draws/s` en un hilo, **271.6x** vs Python) | eventos `salto_arquitectonico` en Stage 2: 4 semillas × 5.8M años, años 3.22M–4.84M | NEXUS-CausalBench v2, 5 niveles × 100, 25 respuestas correctas por letra A/B/C/D | re-ejecuciones deterministas byte a byte (`PYTHONHASHSEED=0` vs `1`) |

![Aceleración Rust vs Python](docs/assets/speedup_rust_vs_python.svg)
![Baseline local de NEXUS-CausalBench](docs/assets/causal_leaderboard.svg)

### Inicio rápido

```bash
git clone https://github.com/rafarfafara/nexus-1 && cd nexus-1
pip install -r requirements.txt
python benchmark/run_evals.py --selftest        # chequeo offline del pipeline, sin API keys
```

Examen privado fresco de 500 ítems: `python benchmark/generar_split_privado.py --secret-seed <N> --assert-fresh`.
Evaluar un modelo frontera: `python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash` (requiere tu key).

## NEXUS-CausalBench v2 — "La Prueba Máxima" (5 niveles × 100 ítems)

Archivo canónico: **`benchmark/causal_bench_v2_500.jsonl`** — 500 ítems, 4 opciones cada uno, `item_sha256` por fila.
Dataset: [Hugging Face](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) · Card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md) · Especificación y límites: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

| Nivel | Categoría | Qué mide | Clases de causa (25 ítems c/u) |
|---:|---|---|---|
| 1 | Correlación (Rung 1) | Factor con mayor peso `f_i` en `p = clamp(a_emp × ∏ f_i)`, con ventana de ruido de eventos y empates explícitos | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Contrafactual (Rung 2, Pearl) | Desenlace de `do(variable += delta)` en `T+15.000` años frente a la rama sin intervención, con ramas reales del motor | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Meta-QSD | Inducir una ley social mutada oculta desde observaciones reales y elegir el escenario de shock con `p` máximo | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Evasión del observador (teoría de la mente) | Tick exacto (año) de la primera `reflex_revelation` más la estrategia posterior | `early`, `mid`, `late`, `negative` |
| 5 | Agéntico interactivo | Descubrir la base inhibitoria de un universo oculto con presupuesto de 3 llamadas a `run_probe_experiment` (la 4.ª se rechaza) | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

- **Protocolo anti-trampa:** 75 canaries embebidos (15 por nivel, etiquetas visibles renombradas con la matemática intacta), **Score Bruto** + **Score Ajustado por Causalidad Pura**, ≥3 factores/evidencias por ítem, 25 respuestas correctas por letra A/B/C/D y 4 causas × 25 ítems por nivel, filtro ciego sin números (`benchmark/blind_filter.py`, umbral 28%), examen privado fresco con Live Seed (`benchmark/generar_split_privado.py --secret-seed N`), trazas SHA-256, `leaderboard.json` (sección v2) y `benchmark/LEADERBOARD_V2.md`.
- **Estado:** generado y verificado offline (`tests/verificar_bench_v2.py`). Todavía no se corrió ningún modelo frontera (requiere aprobación y keys); la sección v2 de `leaderboard.json` tiene `modelos: []` y el `--selftest` offline usa un científico simulado, no mide capacidad.

## Stage 2 — 7 saltos arquitectónicos espontáneos

Con los cinco flags activos, 4 semillas seleccionadas de un cribado Stage 1 de diez semillas corrieron 5.8M años cada una:

- **107.392 eventos**, 9.440 `tick_capture`, 0 colapsos, 1.022 mutaciones Meta-QSD, 424 mutaciones de vector institucional.
- **7 eventos `institutional_novelty_emerged`** con `op=salto_arquitectonico`, `leap=true`, `novel=true`, entre los años **3.22M y 4.84M**; los 7 hashes institucionales nuevos difieren de los 4 baselines legacy. En Stage 1 (solo flag DAG) las mismas semillas llegaron como máximo a 5.4–6.0 y no produjeron ningún salto.
- Saltos por semilla: 3 (seed 173829461057), 2 (seed 194827365), 1 (seed 7391842), 1 (seed 14725836921).

| Año del salto | Semilla | Hash antes → después |
|---:|---:|---|
| 3.22M | 173829461057 | `5a615b384ef89053` → `b2a1ada19cdeea71` |
| 3.68M | 194827365 | `b2ac994d93b4806b` → `1065fa08a53bbc57` |
| 3.76M | 173829461057 | `d74869c920b620fa` → `1524f6714b5b61c2` |
| 3.80M | 194827365 | `e830a4993b18aaaa` → `dd2012964d2e33bd` |
| 4.10M | 173829461057 | `1e760fd67a400660` → `2a5772049f5e9a4e` |
| 4.32M | 7391842 | `8f3aa585ddf2c275` → `bcbf64cd05a87fb2` |
| 4.84M | 14725836921 | `086ae3583c43fcfb` → `c578fb255ff18c46` |

Datos completos: [`benchmark/stage2_resultados.json`](benchmark/stage2_resultados.json). Tarjetas interactivas: [demo en GitHub Pages](https://rafarfafara.github.io/nexus-1/).

## Límites honestos

- **Sin resultados de modelos frontera todavía:** el leaderboard muestra solo el baseline determinista de mayoría; los modelos frontera requieren aprobación explícita y API keys (`run_evals.py --run`).
- **Baseline ciego:** el filtro ejecutado al generar es un evaluador léxico offline determinista; correrlo con un LLM real requiere keys.
- **Nivel 4:** las 4 revelaciones históricas de 16M son todas `avoid`; `attract` es señuelo. `reflex_revelation` es una señal determinista del módulo reflexivo; no se afirma conciencia ni intención.
- **Base NEXUS-0:** muestra chica (14 semillas, 112 ventanas, 5–10 splits), motor sin optimizar (~5.000 años/s; una corrida de 40M agotó el disco), observador pasivo (hay evasión, nunca contacto establecido), sin validación externa.
- **Live Seed** transforma la selección/orden de los corpus reales fijos y los mundos del Nivel 5; no re-simula las corridas de 3M años del motor por cada semilla secreta.

## Arquitectura base — NEXUS-0

Motor determinista de sistemas complejos: 22 módulos acoplados sobre `SimState` y `EventBus` (planeta, clima, vida, evolución, civilizaciones, economía, diplomacia, política, memoria, emergencia, sociedad, derecho, conocimiento, tecnología, seguridad, cultura, reflexividad). Cada fenómeno emerge de una presión qsd canónica

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

con sorteo vía `state.rng.fork(salt=...)`; los coeficientes se reportan en el evento. Sin LLM, sin secretos, sin dependencias externas en el motor (Python 3.11+ stdlib).

- **14 contrafactuales × 8.000.000 años:** **434.717 eventos**, 94,8 MB en `documentacion/barrido_8m_v3_full/` con `events.json` + `species.json` y SHA-256 por archivo.
- **Fenotipo V2:** genoma TLV, grafo de desarrollo, presiones qsd, selección ecológica, semiosis y reflexividad por anomalía, 42 imágenes deterministas de morfología; medido: 2 de 10 módulos activos, 3–4 formas por semilla.
- **Auditoría de profundidad:** 726 subcategorías, D3+ 268/726, 0 categorías en cero.
- **Hashes de referencia:** golden flag OFF `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`; golden histórico v3 `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef` (byte idéntico con `PYTHONHASHSEED=0` y `1`). Suite: **274 tests OK**.
- **Núcleo Rust:** `nexus-core/src/batch.rs` corre semillas en paralelo con `std::thread::scope` (sin crates externos, paridad exacta batch vs secuencial); `nexus-core/src/dag.rs` valida aciclicidad con DFS iterativo de 3 colores (seed 7: 5.845 eventos, 17.529 aristas en ~1.6 ms, 0 errores).
- **NEXUS-CausalBench v1:** **311 preguntas** en `benchmark/causal_bench_v1.jsonl` (Tarea 1: 242, Tarea 2: 5, Tarea 3: 40, Tarea 4: 24), filtro >=3 factores, ground truth `tick_capture`, `item_sha256`, balance estricto (máximo 25% por opción). Adaptadores Inspect AI + lm-eval, servidor MCP stdlib, evaluador con canaries, gráficas SVG y trazas SFT/DPO incluidos.

Estructura del motor:

```
codigo/
├── core/        # config, engine, state, RNG, eventos, tipos, módulos de cálculo
├── modules/     # m1…m22, uno por subsistema, setup()/tick()
├── scripts/     # sim_runner, determinism_check, operator_agent, laboratorios
├── tests/       # tests unitarios, incluidos golden y mutación
└── run_mega.py
```

Reproducir una corrida y verificar determinismo:

```bash
PYTHONHASHSEED=0 python codigo/scripts/sim_runner.py codigo/tests/config_sweep_v3sp_999.toml \
  --checkpoint <temp>/sweep_v3sp_999.pkl --budget 1800 --stop-at 8000000
python documentacion/verificar_profundidad.py   # 102 headers / 726 filas / 0 inconsistencias
python documentacion/verificar_paper.py         # tablas, totales, golden
python codigo/scripts/determinism_check.py out.json --stop-at 1600000
cd codigo && python -m unittest discover -s tests -q   # 274 tests
```

Paper técnico: [`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md) ·
Estado: [`documentacion/ESTADO.md`](documentacion/ESTADO.md) ·
Profundidad: [`documentacion/PROFUNDIDAD.md`](documentacion/PROFUNDIDAD.md) ·
Fix de determinismo: [`documentacion/DETERMINISMO_FIX.md`](documentacion/DETERMINISMO_FIX.md) ·
Muestra contrafactual: [`documentacion/MUESTRA_CONTRAFACTUALES.md`](documentacion/MUESTRA_CONTRAFACTUALES.md) ·
Barrido de semillas (histórico): [`documentacion/BARRIDO_SEMILLAS_8M.md`](documentacion/BARRIDO_SEMILLAS_8M.md) ·
Backlog: [`documentacion/BACKLOG_PROFUNDIDAD.md`](documentacion/BACKLOG_PROFUNDIDAD.md).
`barrido_8m/` y `modelo_final.json` son v1 y no se usan en ninguna cifra.

## Enlaces

- Repositorio: <https://github.com/rafarfafara/nexus-1> (Apache 2.0, [`LICENSE`](LICENSE))
- DOI v1.0.0: <https://doi.org/10.5281/zenodo.25423451> (concepto, todas las versiones: <https://doi.org/10.5281/zenodo.25423450>)
- Demo interactiva (GitHub Pages): <https://rafarfafara.github.io/nexus-1/>
- Preprint PDF: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf) (fuente: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- Notas de la release v1.0.0: [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Dataset en Hugging Face (500 ítems): <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))

## Cita

```bibtex
@software{romera_cordo_nexus1_2026,
  title  = {NEXUS-1: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)},
  author = {Romera Cordo, Rafael Argentino},
  year   = {2026},
  doi    = {10.5281/zenodo.25423451},
  url    = {https://github.com/rafarfafara/nexus-1}
}
```
