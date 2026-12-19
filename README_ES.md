[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423450.svg)](https://doi.org/10.5281/zenodo.25423450)

# NEXUS-0 / NEXUS-1

[English](README.md) · **Español**

**NEXUS-1** es un motor contrafactual determinista bit a bit: un simulador de
sistemas complejos en Rust + Python con procedencia causal auditable, más un
benchmark de razonamiento causal de 500 ítems sin contaminar.

- [Demo interactiva en vivo](https://rafarfafara.github.io/nexus-1/) ·
  [Dataset (Hugging Face)](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) ·
  [PDF del preprint](preprint/NEXUS-1_Preprint.pdf) ·
  [DOI v1.0.0](https://doi.org/10.5281/zenodo.25423451)

## NEXUS-0

Motor de simulación determinista de sistemas complejos. 22 módulos acoplados
sobre `SimState` y `EventBus`: planeta, clima, vida, evolución, civilizaciones,
economía, diplomacia, política, memoria, emergencia, sociedad, derecho,
conocimiento, tecnología, seguridad, cultura y reflexividad.

Cada fenómeno emerge de una presión qsd canónica

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

con sorteo con `state.rng.fork(salt=...)`, coeficientes reportados en el evento
y **ausencia válida** (no emerger también es un resultado).

**Sin LLM, sin secretos, sin dependencias externas** en el motor. Python 3.11+
(stdlib). Los modelos diagnósticos son scripts externos en Python puro.

### Resultado principal

- 14 contrafactuales de 8.000.000 años: **434.717 eventos**, 94,8 MB en
  `documentacion/barrido_8m_v3_full/`, con `events.json` + `species.json` y
  SHA-256 por archivo.
- Fenotipo V2 integrado: genoma TLV, desarrollo como grafo, presiones qsd,
  selección ecológica, semiosis y reflexividad por anomalía, con 42 imágenes
  deterministas de morfología real en `documentacion/morfologia_real/`. Resultado
  medido: 2 de 10 módulos activos y 3 a 4 formas por semilla.
- Corridas largas de 16 M y 40 M: **históricas** (motor anterior), no mezcladas
  con el dataset final. En dos de tres largas apareció la evasión al observador,
  sin contacto establecido.
- Auditoría de profundidad: 726 subcategorías, D3+ 268/726, 0 categorías en cero.
- Golden `17c2d030…` byte idéntico con doble corrida (`PYTHONHASHSEED=0` y `1`).
- Suite: **274 tests OK**.

Paper técnico: **[`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md)**.
Demo interactiva autocontenida: [`docs/index.html`](docs/index.html)
(en vivo: <https://rafarfafara.github.io/nexus-1/>).

### Reproducir una corrida

```bash
PYTHONHASHSEED=0 python codigo/scripts/sim_runner.py codigo/tests/config_sweep_v3sp_999.toml \
  --checkpoint <temp>/sweep_v3sp_999.pkl --budget 1800 --stop-at 8000000
```

`Config.load` falla con `FileNotFoundError` si la config no existe: no cae a
defaults (eso causó dos corridas inválidas con seed 42, ya documentadas).

Verificación de profundidad y determinismo:

```bash
python documentacion/verificar_profundidad.py   # 102 headers / 726 filas / 0 inconsistencias
python documentacion/verificar_paper.py         # tablas, totales, golden
python codigo/scripts/determinism_check.py out.json --stop-at 1600000
cd codigo && python -m unittest discover -s tests -q   # 274 tests
```

### Estructura del motor

```
codigo/
├── core/        # config, engine, state, RNG, eventos, tipos, módulos de cálculo
├── modules/     # m1…m22, uno por subsistema, setup()/tick()
├── scripts/     # sim_runner, determinism_check, operator_agent, laboratorios
├── tests/       # tests unitarios, incluidos golden y tests de mutación
└── run_mega.py
```

La documentación vive en `documentacion/`:

| Archivo | Contenido |
|---|---|
| [`documentacion/PAPER_NEXUS0.md`](documentacion/PAPER_NEXUS0.md) | Paper técnico con todas las cifras vigentes |
| [`documentacion/ESTADO.md`](documentacion/ESTADO.md) | Estado autoritativo del proyecto |
| [`documentacion/PROFUNDIDAD.md`](documentacion/PROFUNDIDAD.md) | Auditoría D0 a D4 de 726 subcategorías |
| [`documentacion/DETERMINISMO_FIX.md`](documentacion/DETERMINISMO_FIX.md) | Bug de `PYTHONHASHSEED`, fix y prueba cruzada |
| [`documentacion/BARRIDO_SEMILLAS_8M.md`](documentacion/BARRIDO_SEMILLAS_8M.md) | Barrido de semillas (histórico) |
| [`documentacion/MODELO_EVENTOS.md`](documentacion/MODELO_EVENTOS.md), [`documentacion/VALIDACION_TRANSFER.md`](documentacion/VALIDACION_TRANSFER.md) | Modelos diagnósticos (v1 históricos) |
| [`documentacion/BACKLOG_PROFUNDIDAD.md`](documentacion/BACKLOG_PROFUNDIDAD.md) | Inventario priorizado de trabajo pendiente |
| [`documentacion/MUESTRA_CONTRAFACTUALES.md`](documentacion/MUESTRA_CONTRAFACTUALES.md) | Muestra showable de contrafactuales |
| [`docs/index.html`](docs/index.html) | Explorador + laboratorio causal interactivo (datos reales embebidos) |

### Límites honestos

- Sin validación externa: ningún modelo ajeno se entrenó con estos datos.
- Muestra pequeña: 14 semillas, 112 ventanas, 5 a 10 splits.
- Motor no optimizado: ~5.000 años/s; una corrida de 40 M murió por disco.
- El observador es pasivo: hay evasión, pero nunca hubo contacto establecido.
- `barrido_8m/` y `modelo_final.json` son v1 y **no se usan en ninguna cifra**.

Licencia: **Apache License 2.0** (`LICENSE`).

## NEXUS-1, extensiones verificadas (Rust, Causal DAG, Meta-QSD, CausalBench)

- **Rust C ABI + motor paralelo:** `nexus-core/src/batch.rs` corre semillas en
  paralelo con `std::thread::scope` sin crates externos; paridad exacta batch vs
  secuencial. Medición de la primitiva RNG: **65.5M draws/s** en Rust (DLL,
  1 hilo) vs 241k draws/s en Python, **271.6x**.
- **Causal DAG:** `nexus-core/src/dag.rs` valida aciclicidad con DFS iterativo de
  3 colores y anterioridad temporal; 5.845 eventos y 17.529 aristas de seed 7 en
  ~1.6 ms, 0 errores.
- **Meta-QSD:** leyes sociales como genomas TLV mutables por eventos extremos o K
  reflexivo alto; 4 mutaciones registradas en seed 123 (500k a 620k).
- **NEXUS-CausalBench v1:** **311 preguntas** en `benchmark/causal_bench_v1.jsonl`
  (Tarea 1: 242, Tarea 2: 5, Tarea 3: 40, Tarea 4: 24), con filtro de >=3
  factores en Tarea 1, ground truth `tick_capture`, `item_sha256` y balanceo
  estricto (máximo 25% por opción).
- **Hashes de referencia:** golden flag OFF
  `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`;
  golden histórico v3 `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef`.
- **Suite:** 274 tests OK. Adaptadores Inspect AI + lm-eval, servidor MCP
  stdlib, evaluador con canaries, gráficas SVG y trazas SFT/DPO incluidos en el
  repo local.

### NEXUS-CausalBench v2, "La Prueba Máxima" (5 niveles, 500 ítems)

- **`benchmark/causal_bench_v2_500.jsonl`**: 5 niveles x 100 ítems, 4 opciones
  por ítem. Nivel 1 atribución causal directa; Nivel 2 intervención contrafactual
  Pearl con ramas reales del motor (T+15.000); Nivel 3 inducción de leyes
  Meta-QSD mutadas; Nivel 4 tick exacto de `reflex_revelation` + estrategia
  (`avoid`/`attract`/`none`); Nivel 5 laboratorio agéntico interactivo con
  presupuesto de 3 sondas (`run_probe_experiment`).
- **Anti-trampa:** 75 canaries embebidos (15 por nivel, etiquetas renombradas),
  Score Bruto + Score Ajustado por Causalidad Pura, >=3 factores/evidencias,
  25 respuestas correctas por letra A/B/C/D y 4 causas x 25 ítems por nivel,
  filtro ciego sin números (`benchmark/blind_filter.py`), split privado fresco
  con `python benchmark/generar_split_privado.py --secret-seed N`, y evaluación
  v2 con trazas SHA-256, `leaderboard.json` (sección v2) y
  `benchmark/LEADERBOARD_V2.md`.
- **Estado:** generado y verificado offline (`tests/verificar_bench_v2.py`).
  Dataset público en Hugging Face:
  <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (visor:
  500 filas, split `train`). No se corrieron modelos reales (requiere aprobación
  y keys). Especificación y límites en `benchmark/PRUEBA_MAXIMA_V2.md`.

## Enlaces

- Repositorio: <https://github.com/rafarfafara/nexus-1> (Apache 2.0)
- DOI (concepto, todas las versiones): <https://doi.org/10.5281/zenodo.25423450> —
  v1.0.0: <https://doi.org/10.5281/zenodo.25423451>
- Demo interactiva (GitHub Pages): <https://rafarfafara.github.io/nexus-1/>
- Preprint PDF: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf)
  (fuente: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- Notas de la release v1.0.0:
  [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Dataset en Hugging Face:
  <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>
  (dataset card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))

## Cita

```bibtex
@software{nexus1_2026,
  title  = {NEXUS-1: Bit-exact deterministic counterfactual engine + NEXUS-CausalBench v2 (500 items)},
  author = {rafarfafara},
  year   = {2026},
  doi    = {10.5281/zenodo.25423450},
  url    = {https://github.com/rafarfafara/nexus-1}
}
```
