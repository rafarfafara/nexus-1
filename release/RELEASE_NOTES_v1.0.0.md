# NEXUS-1 v1.0.0: Rust Core (133M draws/s) + CausalDAG + NEXUS-CausalBench v2 (500 items)

Primera release pública de NEXUS-1: motor determinista de mundos contrafactuales
en Rust + Python, validación causal auditable y benchmark de razonamiento causal
de 500 ítems. Licencia Apache 2.0.

## Métricas reales de esta release

- **40+ commits**, **740 archivos rastreados**, **274 tests OK** en la suite
  histórica + 20 verificadores `tests/verificar_*.py` (incluye
  `tests/verificar_bench_v2.py`).
- **Rust core:** primitiva RNG a **65.5M draws/s** en un hilo (271.6x vs Python)
  y batch paralelo multi-semilla bit-exacto (hasta **133M draws/s** agregados);
  hash dorado con flags off `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`.
- **CausalDAG:** validador Rust con DFS iterativo de 3 colores; seed 7
  (5.845 eventos, 17.529 aristas) en ~1.6 ms, 0 ciclos, 0 violaciones temporales.
- **Meta-QSD:** genomas TLV de leyes sociales con operadores `punto`,
  `duplicacion`, `delecion` y `recombinacion`.
- **Stage 2 (4 semillas, 5,8 M años):** **7 saltos arquitectónicos naturales**
  (`institutional_novelty_emerged`, `salto_arquitectonico`), 1.022 mutaciones
  Meta-QSD, 424 mutaciones de vector institucional; hashes nuevos distintos de
  los 4 baselines legacy.
- **NEXUS-CausalBench v1:** 311 ítems (4 tareas), 100% tick-captured, máximo 25%
  por opción, `item_sha256` por fila.
- **NEXUS-CausalBench v2, "La Prueba Máxima":** **500 ítems** (5 niveles x 100),
  4 opciones por ítem, **75 canaries** con etiquetas renombradas, Raw score +
  canary accuracy, >=3 factores/evidencias, 25 respuestas correctas por letra
  A/B/C/D y 4 causas x 25 por nivel, filtro ciego léxico offline
  (`benchmark/blind_filter.py`, umbral 28%) y Live Seed
  (`generar_split_privado.py --secret-seed N`).
  **Splits:** `benchmark/causal_bench_v2_500.jsonl` es el set de **desarrollo
  público** (incluye respuestas; no es held-out ni "sin contaminar");
  `benchmark/causal_bench_v2_500_blind.jsonl` es el **test ciego** sin respuestas
  (clave privada generada con `benchmark/export_splits.py` en `benchmark/private/`).
  Niveles: lectura de dominancia de factores (qsd registrado), predicción de rama
  contrafactual estilo Pearl (ramas reales a T+15.000), inducción de ley oculta
  Meta-QSD (identificabilidad no garantizada), predicción de eventos del
  observador (`reflex_revelation` + estrategia) e identificación experimental con
  presupuesto de 3 sondas (`run_probe_experiment` MCP, sesiones aisladas por
  `session_id`).
- **Paper:** `preprint/nexus1.tex` + `preprint/NEXUS-1_Preprint.pdf` compilado
  (4 páginas).

## Enlaces

- Repositorio: <https://github.com/rafarfafara/nexus-1>
- Demo interactiva (GitHub Pages): <https://rafarfafara.github.io/nexus-1/>
- Dataset (Hugging Face): <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>

## Límites honestos

- No se ejecutaron modelos externos (Gemini, Groq, OpenRouter, Llama, DeepSeek,
  Qwen): `leaderboard.json` sección `v2` tiene `modelos: []` y
  `LEADERBOARD_V2.md` es un placeholder; el `--selftest` offline usa un
  científico simulado para validar el pipeline, no mide capacidad.
- El blind baseline ejecutado en generación es el evaluador léxico offline; la
  corrida con un LLM real requiere keys y aprobación.
- Nivel 4: las 4 revelaciones históricas de 16 M son `avoid`; `attract` se usa
  como señuelo. `reflex_revelation` es una señal determinista del módulo
  reflexivo, no se afirma conciencia ni intención.
- Auditoría externa (2026): el set público dev incluye respuestas (no es test
  held-out); el Nivel 5 v1 deriva el token del nombre de la base y una sonda a
  0.0 revela la base inhibitoria; Live Seed varía preguntas sobre pools fijos, no
  crea mundos causales nuevos. Detalle y hoja de ruta en
  `benchmark/PRUEBA_MAXIMA_V2.md`.
- DOI de Zenodo: <https://doi.org/10.5281/zenodo.25423451> (concepto, todas las
  versiones: <https://doi.org/10.5281/zenodo.25423450>).

## Reproducir

```bash
python benchmark/run_evals.py --selftest
python benchmark/generar_split_privado.py --secret-seed 20260101 --assert-fresh
python scripts/pre_release_check.py
```
