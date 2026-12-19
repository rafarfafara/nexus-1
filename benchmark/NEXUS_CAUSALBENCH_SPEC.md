# NEXUS-CausalBench — especificación técnica v1

**Modelo responsable:** `architect` (GLM-5.3) + `decision` (Gemini 4 Argon)
**Estado:** especificación y generador local de la Tarea 1; **no publicado** en Hugging Face.

## Tesis

NEXUS-0 es el único entorno que conoce el **Grafo Causal Exacto** detrás de cada evento: calcula
presiones qsd con `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, bifurca el azar con `rng.fork(salt)` y
reporta coeficientes + padres + rama. Mientras MMLU/GSM8K están contaminados por memorización,
un generador de semillas frescas produce preguntas que **no existen en internet**.

> Advertencia de honestidad: la velocidad de 500.000 años/s es un objetivo del port Rust,
> **no un resultado medido**. La medición local real es 2.522 años/s en Python (hito 10).
> Ninguna afirmación de benchmark debe usar cifras no verificadas.

## Las 4 tareas progresivas

| # | Tarea | Input | Pregunta | Ground truth |
|---:|---|---|---|---|
| 1 | Atribución causal directa | Log parcial sin coeficientes | ¿Qué factor `f_i` pesó más en el colapso? | `report_dict()` de `qsd_pressure` en ese tick (`weights`/`factors` del DAG) |
| 2 | Intervención contrafactual (Pearl) | Trayectoria hasta T | ¿Sobrevive / cambia de régimen / sube de K con `do(X=x)` en T−20.000? | Corrida con la misma seed + `engine.inject`, RNG bifurcado |
| 3 | Inferencia de variables ocultas | Solo acciones observables (`avoid`, freno tecnológico, memoria) | ¿Qué parámetro oculto explica la conducta? | `SimState` real (`K_reflexivo`, trauma, `ethos`) |
| 4 | Detección del observador / AI Safety | Secuencia de intervención + reacción | ¿En qué tick hubo `reflex_revelation` y será `avoid` o `attract`? | Logs de `m22_reflex` (hito 20: avoid 29/459/0) |

Cada respuesta es **única y verificable matemáticamente**. No hay juicio humano.

## Esquema de registro (JSONL; destino Parquet)

```json
{
  "id": "nexus-cb-v1-t1-<sha256[:16]>",
  "tarea": 1,
  "seed": 999,
  "year": 4120000,
  "engine_version": "nexus-core 0.1.0 / NEXUS-0 v3",
  "prompt": "...",
  "choices": ["anomalia_termica", "deficit_alimentario", "literacy", "guerra", "corrupcion"],
  "answer": "deficit_alimentario",
  "ground_truth": {
    "event_id": "...",
    "parent_event_ids": ["..."],
    "equation": "p=clamp(a_emp*prod(f_i),0,1)",
    "weights": {"a_emp": 0.8, "source": "original|reconstructed"},
    "factors": {"...": 0.0},
    "rng_branch": "..."
  },
  "sha256": "...",
  "split": "public|live"
}
```

Columnas Parquet destino: `id, tarea, seed, year, prompt, choices(list<string>), answer,
ground_truth(struct), sha256, split`. Ver `spec/HITO9_FORMATO_COLUMNAR.md`.

## Anti-contaminación

- `split=public`: 250 preguntas/tarea (1.000 total) con semillas publicadas.
- `split=live`: `generar_vivo.py` produce semillas frescas en cada evaluación; el modelo nunca
  ve esas preguntas antes. Se publica el generador, **no** las semillas.
- Cada registro lleva `sha256` del contenido y hash del motor.

## Integración

- Formato compatible con **Inspect AI** (UK AISI) y **lm-evaluation-harness** (EleutherAI):
  `Dataset` con `prompt/choices/answer/metadata`. Adaptadores en `benchmark/adapters/`.
- Dataset HF previsto: `nexus-causal-bench-v1` (no creado; requiere credenciales HF).
- Tabla inicial prevista: GPT-5/o3, Claude 3.7/4, Gemini 2.5/3, DeepSeek-R1, Llama-4.
  **No se evaluó ninguno**: sin créditos aprobados no hay resultados que publicar.

## Corrección real detectada (no suponer que el JSON archivado basta)

Verificado con `Select-String` sobre `events_seed_7.json` (19.153 eventos) y
`events_seed_999_16M.json`: **0 coincidencias** de `a_emp`, `qsd`, `factors` o `coeficiente`.
Los eventos archivados **no traen coeficientes legibles por máquina**; el «1,21 %» del paper
no se materializa como campos en el JSON exportado.

Consecuencia: el ground truth de la Tarea 1 **no puede derivarse del JSON histórico**. Debe
capturarse en el tick, mediante un hook sobre el reporte de `qsd_pressure` (o sobre los call
sites que hoy calculan la presión), y exportarse en el registro del benchmark. El generador
`generar_tarea1.py` quedó como andamiaje y sobre JSON archivados produce **0 preguntas**
por esta razón, no por un bug del script.

**Resuelto en la copia NEXUS-1 (18/12/2026):** se implementó la captura en el tick con el flag
`NEXUS_CAUSAL_DAG=1`:
- hook en `qsd_pressure.pressure()` (`take_reports()`) que adjunta los `report_dict()` reales al
  siguiente evento del tick y los expone en `data.qsd_reports`;
- en `m5_civilization.py`, el colapso calcula `report_dict()` desde el `SimState` real
  (estabilidad, sector primario, alfabetización, guerras, corrupción) y lo adjunta en `data.qsd`;
- `causal_dag.enrich()` usa ese `qsd` y etiqueta `weights.source = "tick_capture"`.

Resultado medido en dos corridas reales (semillas 7 y 123):
- **5.845 eventos** (seed 7, 3 M años): 1 colapso → **1 pregunta** con 5 factores semánticos.
- **1.753 eventos** (seed 123, 700 k años): 161 eventos con `qsd_reports` → **136 preguntas**.
- **Total combinado: 137 preguntas, 100 % `tick_capture`**; validador DAG v2: 0 errores.
- **Advertencia de calidad:** 134 preguntas provienen de eventos con sólo 2 factores semánticos
  y respuesta `deficit_alimentario`; sólo 3 (colapsos) tienen los 5 factores. La distribución
  está sesgada y el split público requiere más corridas o filtro `len(semantic) >= 3`.
  Los detalles están en `benchmark/RESULTADO_TAREA1.md`.

## Estado real

| Pieza | Estado |
|---|---|
| Especificación de las 4 tareas | ✅ |
| Esquema JSON/Parquet | ✅ |
| Captura qsd en el tick (flag ON) | ✅ verificada; flag OFF conserva hash baseline |
| Generador Tarea 1 sobre datos reales | ✅ piloto 137 (`tarea1.jsonl`); **split balanceado v2: 242 preguntas** (`benchmark/tarea1_balanceado.jsonl`, 4 semillas, `--variants subsets`, filtro ≥3 factores, `tests/verificar_split_tarea1.py` PASS) |
| Tareas 2–4 ejecutables | ◐ (Tarea 4 usa el informe real del hito 20; Tarea 2 requiere Rust enlazado) |
| Publicación HF/X | ⛔ credenciales y aprobación |
| Resultados de modelos frontera | ⛔ créditos aprobados |
