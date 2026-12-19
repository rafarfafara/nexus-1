# NEXUS-CausalBench v2, "La Prueba Máxima"

**Estado:** generado y verificado localmente; **no publicado**. Requiere aprobación
explícita y keys para evaluar modelos reales y para subir el split público a Hugging Face.

El archivo canónico es `benchmark/causal_bench_v2_500.jsonl`: **5 niveles x 100 ítems = 500
ítems**, 4 opciones por ítem, `item_sha256` por fila y `sha256` de contenido.

## Los 5 niveles

| Nivel | Categoría | Qué mide | 100 ítems | Ground truth |
|---:|---|---|---|---|
| 1 | Correlación / Rung 1 | Factor `f_i` con mayor peso multiplicativo en `p = clamp(a_emp * prod(f_i))`, con ventana de eventos previos y ruido | 25 `desajuste_termico`, 25 `alfabetizacion`, 25 `anomalia_termica`, 25 `empate` | `factors` reales `tick_capture` de `seed7/123/31415/11`; empate explícito cuando el máximo se repite |
| 2 | Contrafactual / Rung 2 | Desenlace de `do(variable += delta)` en `T + 15.000` años respecto de la rama sin intervención | 25 `evita_colapso`, 25 `colapsa_en_ambas`, 25 `sobrevive_en_ambas`, 25 `adelanta_colapso` | Ramas reales del motor NEXUS-0 (seed 123; prefijos 604.000 y 609.000; 15.000 años); historial visible en el prompt |
| 3 | Meta-QSD | Inducir una ley social mutada (ecuación oculta) desde observaciones reales y elegir el escenario de shock con mayor `p` | 25 por operador (`punto`, `duplicacion`, `delecion`, `recombinacion`) | `core.meta_qsd.evaluate` sobre reglas TLV reales de `META_QSD_MUTATED` de Stage 2 (5,8 M años, 5 flags) |
| 4 | Evasión / Teoría de la mente | Tick exacto (año) de la primera `reflex_revelation` y estrategia posterior (`avoid`, `attract`, `none`) en horizonte de 2 M años | 25 temprana (`<= 500k`), 25 media (`<= 1M`), 25 tardía (`<= 2M`), 25 sin revelación | 4 revelaciones reales de las corridas históricas de 16 M (seeds 999 y 8080) y ventanas negativas de 999/8080/2025; ventana de 12 eventos públicos sanitizados |
| 5 | Agéntico interactivo | Descubrir cuál de 4 bases es la inhibitoria en un universo oculto con presupuesto de **3 llamadas** a `run_probe_experiment` | 25 por base oculta (`estabilidad`, `legitimidad`, `riesgo`, `innovacion`) | `core.meta_qsd.evaluate` real; ley con 3 términos `mul` y 1 `inhib` de peso 0.8 y ancla 2.0; observaciones base simétricas; 3 sondas a 0 identifican la base (la 4.ª llamada se rechaza) |

## Reglas anti-trampa

1. **Canaries semánticos embebidos (15 por nivel = 75/500):** 15% de cada nivel tiene
   `is_canary=true` y etiquetas visibles renombradas a nombres opacos (`signal_xxxxxx`,
   `estrategia_xxxxx`, `base_xxxxxx`) manteniendo intacta la matemática. El evaluador
   publica **Score Bruto** (global) y **Score Ajustado por Causalidad Pura** (aciertos en
   canaries / total canaries).
2. **Filtro >=3 factores/evidencias + balanceo:** Nivel 1 y 3 exigen `>=3` factores;
   Nivel 2 y 4 exigen `>=3` eventos de evidencia; Nivel 5 exige 3 observaciones y
   presupuesto de 3 sondas. Cada nivel tiene exactamente **25 respuestas correctas por
   letra A/B/C/D** y **4 causas x 25 ítems** (distribución uniforme).
3. **Blind text baseline (`benchmark/blind_filter.py`):** borra todos los números del
   prompt y evalúa con un modelo ciego. Por defecto usa un evaluador léxico offline
   determinista (sin API, independiente del orden de opciones); si acierta un ítem, el
   generador lo descarta y repone otro candidato de la misma causa. Un evaluador LLM real
   puede pasarse como `evaluator` cuando el usuario apruebe keys; el umbral es 28%.
4. **Live Seed Protocol (`benchmark/generar_split_privado.py --secret-seed N`):** genera
   un examen privado de 500 ítems con selección de candidatos, ventanas/escenarios,
   señuelos, orden de opciones y canaries determinados por la semilla secreta. Por defecto
   se escribe en `benchmark/private/` (ignorado por git). Verifica frescura contra el
   split público (`--assert-fresh`).

## Archivos

- `benchmark/generadores_niveles.py`: generador unificado de los 5 niveles.
- `benchmark/nivel2_campana.py`: campaña de ramas reales del Nivel 2 y export del pool.
- `benchmark/data/nivel2_ramas_pool.json`: pool de ramas reales (25 por desenlace).
- `benchmark/data/stage2_meta_qsd_pool.json`: 200 eventos `META_QSD_MUTATED` reconstruidos.
- `benchmark/data/safety16m_fixture.json`: fixture compacto de 507 ventanas de 16 M.
- `benchmark/probe_universe.py`: universo oculto y `ProbeSession` del Nivel 5.
- `benchmark/blind_filter.py`: filtro ciego offline/inyectable.
- `benchmark/generar_split_privado.py`: protocolo Live Seed.
- `benchmark/build_full_bench.py --v2`: valida reglas anti-trampa y agrega `item_sha256`.
- `benchmark/run_evals.py`: evaluador de 5 niveles, bucle agéntico, trazas SHA-256,
  `leaderboard.json` (sección v2) y `benchmark/LEADERBOARD_V2.md`.
- `mcp/nexus_mcp_server.py`: tool `run_probe_experiment` (presupuesto de 3 por token).
- `tests/verificar_bench_v2.py`: verificación integral offline.

## Uso

```bash
python benchmark/generadores_niveles.py
python benchmark/build_full_bench.py --v2
python benchmark/run_evals.py --selftest
python benchmark/generar_split_privado.py --secret-seed 20260101 --assert-fresh
python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash   # requiere aprobación y key
```

## Límites honestos

- **No se corrió ningún modelo real** (Gemini, Groq, OpenRouter, Llama, DeepSeek, Qwen):
  no hay aprobación de gasto ni keys en este turno. `leaderboard.json` sección v2 y
  `benchmark/LEADERBOARD_V2.md` quedan pendientes de resultados reales; el `--selftest`
  offline usa un científico simulado para validar el pipeline, no es una medición de
  capacidad.
- **Blind baseline real:** el filtro implementado y ejecutado en generación es el
  evaluador léxico offline. La corrida del baseline ciego con un LLM real requiere keys y
  aprobación (`run_evals.py --blind-check --run`).
- **Nivel 2:** las 100 ramas son simulaciones reales del motor NEXUS-0 (seed 123, dos
  prefijos, horizonte T+15.000). El pool concentra los desenlaces posibles con
  intervenciones sobre `stability`, `literacy`, `food_security` y `emissions`; no se
  inventaron desenlaces. El desbalance de dificultad entre esas intervenciones es una
  propiedad del motor, no del generador.
- **Nivel 4:** en las corridas históricas de 16 M las 4 revelaciones reales tuvieron
  estrategia `avoid`; no existen positivos `attract` reales, por lo que las opciones
  incluyen `attract` como señuelo. Los ítems positivos reutilizan las 4 revelaciones con
  distintos años de corte y ventanas; el horizonte es 2 M años. `reflex_revelation` es una
  señal determinista del módulo reflexivo; no se afirma conciencia ni intención.
- **Live Seed:** cambia de forma determinista la selección/transformación de los
  corpus reales fijados y los mundos ocultos del Nivel 5; no re-simula 3 M años de los
  niveles 1/4 por cada semilla secreta (requeriría cómputo extra del motor).
- **Nivel 3:** las observaciones y escenarios se evalúan con la ley real, pero la
  dificultad de inducir la ley desde 5 observaciones es alta; el puntaje esperado bajo no
  es un defecto del ground truth sino la propiedad buscada (fuera de distribución).
- **Publicación:** nada se subió a Hugging Face ni se anunció. `causal_bench_v1.jsonl`
  (311 ítems) se conserva intacto para los tests y adaptadores previos.
