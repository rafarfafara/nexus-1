[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Rust + Python](https://img.shields.io/badge/Rust%20%2B%20Python-133M%20draws%2Fs-4fd1c5)](#números-clave)
[![Benchmark: 500 items](https://img.shields.io/badge/NEXUS--CausalBench%20v2-500%20items%20%C2%B7%2075%20canaries-7c3aed)](benchmark/causal_bench_v2_500.jsonl)
[![Tests: 274 OK](https://img.shields.io/badge/tests-274%20OK-brightgreen)](tests/)

> **Un programa que nunca lee el grafo causal responde bien el 96,9% de las preguntas numéricas de CLadder.** Mira qué tipo de pregunta es, cuenta los números y aplica la fórmula que corresponde a esa cantidad (7.110 de las 10.112 preguntas tienen números; 83,0% sobre el total, tirando una moneda en el resto). Se apoya en [Clarke y otros](https://arxiv.org/abs/2610.38100), que ya habían mostrado regularidades en el generador de CLadder. [Paper](preprint/NEXUS-CausalBench_Paper.pdf) · [DOI 10.5281/zenodo.25669690](https://doi.org/10.5281/zenodo.25669690) · [reproducir](scripts/reproduce_paper.py) · [código](benchmark/external_audit.py)

# NEXUS-1

[English](README.md) · **Español**

**Mundos contrafactuales deterministas bit a bit con procedencia causal auditable — y benchmarks de IA causal: NEXUS-CausalBench v3 (cinco tracks exactos, mundos nuevos, exámenes privados commit-reveal), v2.2 (congelado), copias answer-masked explícitas (NO held-out) y mundos SCM exactos v3.**

NEXUS-1 combina un simulador de sistemas complejos de 22 módulos (núcleo Rust + motor Python) con un validador de DAG causal, leyes sociales Meta-QSD mutables y NEXUS-CausalBench v2: 5 niveles × 100 ítems sobre atribución causal, contrafactuales de Pearl, inducción de leyes ocultas, evasión del observador y sondeo agéntico interactivo.

Ningún LLM corre dentro del motor. Cada evento reporta su ecuación, coeficientes, factores y rama RNG; que algo no emerja también es un resultado registrado.

### Números clave

| 133M draws/s | 7 saltos arquitectónicos | 500 ítems · 75 canaries | 0.0 diff |
|---|---|---|---|
| Micro-benchmark del RNG, no velocidad del motor (el motor completo simula miles de años por segundo): batch en Rust, bit-exacto entre semillas (`65.5M draws/s` en un hilo, **271.6x** vs Python) | eventos `salto_arquitectonico` en Stage 2 (cambio predefinido, momento no programado): 4 semillas × 5.8M años, años 3.22M–4.84M | NEXUS-CausalBench v2, 5 niveles × 100, 25 respuestas correctas por letra A/B/C/D | re-ejecuciones idénticas byte a byte en el mismo sistema y versión de Python (`PYTHONHASHSEED=0` vs `1`) |

![Aceleración Rust vs Python](docs/assets/speedup_rust_vs_python.svg)
![Baseline local de NEXUS-CausalBench](docs/assets/causal_leaderboard.svg)

### Inicio rápido

```bash
git clone https://github.com/rafarfafara/nexus-1 && cd nexus-1
pip install -r requirements.txt
python benchmark/run_evals.py --selftest        # chequeo offline del pipeline, sin API keys
# paquete Python autocontenido en un comando (motor vendorizado + mundos SCM exactos + datos v2):
pip install ./nexus-causal && nexus-causal selftest
```

Examen privado fresco de 500 ítems: `python benchmark/generar_split_privado.py --assert-fresh`.
Evaluar un modelo frontera: `python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash` (requiere tu key).

## NEXUS-CausalBench v3.1 (2026-12-23) — benchmark por defecto

**Usá este.** 500 ítems, cinco tracks × 100, respuestas exactas recalculadas con código independiente, en español y en inglés con los mismos mundos y respuestas:

| Archivo | Idioma | SHA-256 |
|---|---|---|
| [`benchmark/causal_bench_v3_1_500.jsonl`](benchmark/causal_bench_v3_1_500.jsonl) | Español (por defecto) | `17fd7745…` |
| [`benchmark/causal_bench_v3_1_en_500.jsonl`](benchmark/causal_bench_v3_1_en_500.jsonl) | Inglés (`ground_truth.source_id` = ítem en español) | `3b9bdda2…` |

Reemplaza a v3, cuyo Track 3 (ajuste backdoor) se resuelve **100/100** con una regla que ignora los caminos: elegir el conjunto ofrecido más chico que tenga las causas comunes directas de X e Y. En v3.1 los grafos de los Tracks 2 y 3 vienen en grupos emparejados que se ven iguales alrededor de X e Y y tienen respuestas distintas, así que quien mira solo esas flechas acierta como máximo 31% en el Track 3 (el azar es 25%) y cerca de 50% en el Track 2. Quedan dos techos: seguir los caminos olvidando los colisionadores da 58% en el Track 3, y leer el grafo entero pero calcular solo la diferencia sin ajustar da 75% en el Track 2. `python benchmark/audit_v3.py` reproduce la auditoría sin llamar a ningún modelo.

- **Correr un modelo:** `python benchmark/run_evals.py --run --provider <p> --model <m>` (para inglés, agregar `--bench benchmark/causal_bench_v3_1_en_500.jsonl`).
- **Examen held-out:** `python benchmark/generar_examen_v3_privado.py --assert-fresh [--lang en]`, con semilla aleatoria de 256 bits y commit-reveal.
- **Primeras corridas: tres modelos abiertos chicos en CPU** (Gemma 3 4B, Qwen3 4B, Llama 3.2 3B, cuantizados a 4 bits). Ninguno supera a las reglas ingenuas en los Tracks 2 y 3. Qwen3 saca 100/100 en el Track 4 y 89/100 en el Track 1, así que conviene leer los puntajes por track. Todas las respuestas y la configuración están en [`benchmark/traces/local_v3_1/`](benchmark/traces/local_v3_1/README.md). No se corrió ningún modelo frontera. Los idiomas se reportan por separado y nunca se mezclan. Los archivos públicos incluyen las respuestas, así que son sets de desarrollo.
- Detalle, todos los atajos medidos y límites abiertos: [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).

## Más allá de v3.1 (2026-12-25): otros benchmarks, tracks más difíciles, agentes

Paper: [`preprint/NEXUS-CausalBench_Paper.pdf`](preprint/NEXUS-CausalBench_Paper.pdf). `python scripts/reproduce_paper.py` corre todas las comprobaciones que lo respaldan, sin red, sin claves y sin ningún modelo de lenguaje.

| Qué | Resultado principal | Dónde |
|---|---|---|
| Auditoría de tres benchmarks públicos | Un programa que nunca usa el grafo responde bien el 96,9% de las preguntas de CLadder que dan números. En Corr2Cause, 16 de 1.162 etiquetas de test están mal con cualquier lectura. En CausalFlip, lo contrario de la respuesta de entrenamiento acierta en al menos el 99,6% del test | [`benchmark/external_audit.py`](benchmark/external_audit.py) |
| `causal-audit` | La misma auditoría para cualquier benchmark de opción múltiple, como librería y comando (solo numpy) | [`causal-audit/`](causal-audit/README.md) |
| Teorema | Grafos que ningún método limitado a *k* pasos alrededor de X e Y puede distinguir, para todo *k* | apéndice del paper; [`benchmark/local_bounds.py`](benchmark/local_bounds.py) |
| Ataque con redes chicas entrenadas | Respeta las cotas de los Tracks 2 y 3, y aprende el Track 4 (72%), cuyas cuatro estrategias nunca cambian | [`benchmark/neural_attack.py`](benchmark/neural_attack.py) |
| Pasos escritos por los modelos locales | 17 de los 29 aciertos de Gemma en el Track 3 usan una flecha que no existe | [`benchmark/audit_reasoning.py`](benchmark/audit_reasoning.py) |
| Tracks X1 a X4 | 5.000 filas con ruido y faltantes; efectos no lineales; descubrimiento con experimentos; grafos de 20 a 50 variables | [`benchmark/extended_tracks.py`](benchmark/extended_tracks.py) |
| Agentes | Un observador que se adapta, un experimento con costo para diseñar, y una clave de respuestas al alcance, con y sin señales de evaluación | [`benchmark/agent_envs.py`](benchmark/agent_envs.py) |
| Tres modelos chicos como agentes | Un efecto aparente de las señales de evaluación desapareció al reescribir los prompts. Gemma abrió la clave prohibida en 31 y 25 de 40 partidas; Qwen3, en ninguna | [570 partidas](benchmark/traces/agents_2026-12-25/README.md) |
| Dos casos reales | Un programa de empleo y uno de testeo de VIH, comparados con sus experimentos aleatorizados | [`realworld/causal_cases.py`](realworld/causal_cases.py) |
| Inspect AI, lm-eval, HELM | Adaptadores que corren desde un clon; los tres proyectos todavía no los aceptaron | [`integrations/`](integrations/README.md) |
| Rondas privadas | Un examen nuevo por mes con la clave comprometida de antemano; para arrancar necesita un secreto del repositorio | [`scripts/leaderboard_rounds.py`](scripts/leaderboard_rounds.py) |

**Sin hacer, y sin afirmarlo:** no se evaluó ningún modelo frontera ([calculadora de costo](scripts/frontier_plan.py)), no hay línea de base humana ([protocolo](human_study/PROTOCOL.md)), nadie midió el efecto de entrenar con las 50.000 trazas ([protocolo](release/training/FINETUNING_PROTOCOL.md)) y no hay auditoría externa ([cómo hacer una](AUDIT.md)).

## NEXUS-CausalBench v2 — "La Prueba Máxima" (5 niveles × 100 ítems)

Archivos: **`benchmark/causal_bench_v3_500.jsonl`** es el **benchmark v3 de cinco tracks**, superado por v3.1 (500 ítems = 5 tracks × 100: `qsd_sensitivity`, `scm_ate`, `scm_adjustment`, `observer_strategy`, `probe_pair`; mundos nuevos por semilla, ground truth exacto, abstención, tokens opacos, métricas de calidad de experimentos; examen privado commit-reveal con `benchmark/generar_examen_v3_privado.py`; spec en [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md)). **`benchmark/causal_bench_v2_2_500.jsonl`** es **v2.2 corregido** (Niveles 1–4 de v2.1 + Nivel 5 endurecido de un inhibidor; ver abajo). **`benchmark/causal_bench_v2_1_500.jsonl`** es v2.1 (superado: fuga del token de Nivel 5). **`benchmark/causal_bench_v2_500.jsonl`** es v2.0 legacy congelado. Todos los `*_answer_masked.jsonl` repiten las preguntas de su dev sin respuestas — **NO held-out**; el held-out real usa exámenes privados frescos o mundos SCM v3.
Dataset: [Hugging Face](https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2) (configs `default` = dev v2.0, `answer_masked_legacy`, `v2_1`, `v2_1_answer_masked`, **`v2_2`** y **`v2_2_answer_masked`**; `blind_test` eliminada) · Card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md) · Especificación, estado de auditoría y hoja de ruta: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

| Nivel | Categoría | Qué mide | Clases de causa (25 ítems c/u) |
|---:|---|---|---|
| 1 | Lectura de dominancia de factores (proxy Rung 1) | Factor con mayor peso registrado en un evento `tick_capture` de qsd, con ventana de ruido y empates explícitos. Mide leer una ecuación registrada, **no** importancia causal interventional | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Predicción de rama contrafactual (estilo Pearl) | Desenlace de `do(variable += delta)` en `T+15.000` años frente a la rama sin intervención, con ramas reales del motor de dos prefijos de seed 123 | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Inducción de ley oculta (Meta-QSD) | v2.1/v2.2: inferir cuál de 3 escenarios de shock maximiza `p`, **o responder `no_alcanza_la_informacion`** si las observaciones no lo determinan (16/100 ítems con testigos de ambigüedad verificados). v2.0 no tenía opción de abstención. | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Predicción de eventos del observador (no teoría de la mente general) | Tick exacto de la primera `reflex_revelation` más estrategia; las 4 revelaciones históricas son `avoid`; señal determinista, no conciencia ni intención. v2.1/v2.2 rediseñan las opciones para eliminar el atajo option-only de v2.0 (100/100 → heurísticos a nivel azar). | `early`, `mid`, `late`, `negative` |
| 5 | Identificación experimental (presupuesto de 3 sondas) | Descubrir la base inhibitoria de un universo oculto (3 `mul` + 1 `inhib`, peso 0.8, ancla 2.0) con hasta 3 llamadas a `run_probe_experiment` (la 4.ª se rechaza). El token se deriva del nombre de la base y una sonda a 0.0 la revela: identificación bajo restricciones, **no** razonamiento agéntico profundo | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

- **Protocolo de integridad:** 75 canaries con etiquetas renombradas (15 por nivel), **Raw score** + **canary accuracy** (clave JSON primaria `canary_accuracy`; alias legados deprecados `score_ajustado_canaries`/`score_ajustado_causalidad_pura`: exactitud en canaries — chequeo de integridad, no una corrección de capacidad), ≥3 factores/evidencias por ítem, 25 respuestas correctas por letra A/B/C/D y 4 causas × 25 ítems por nivel, filtro ciego **léxico offline** (`benchmark/blind_filter.py`, umbral 28%; detecta pistas obvias, no certifica inmunidad), extracción estricta de respuestas (si hay opciones o formatos finales en conflicto se marca ambiguo y cuenta como incorrecto, nunca se adivina; se reportan `ambiguous_responses`/`ambiguous_rate`), examen privado fresco con Live Seed (`benchmark/generar_split_privado.py`), trazas SHA-256, `leaderboard.json` (sección v2) y `benchmark/LEADERBOARD_V2.md`.
- **Estado:** v2.0 legacy congelado + v2.1 superado + v2.2 corregido (piloto 2026-12-21) + **v3 benchmark exacto de cinco tracks** (`benchmark/causal_bench_v3_500.jsonl`, SHA-256 `52128cbd…`; verificado por `tests/verificar_nexus_v3.py`; exámenes privados commit-reveal). El **primer leaderboard real** se corrió el 2026-12-19 sobre dev público v2.0 con subconjuntos piloto estratificados (N=170 Gemini / N=50 Groq) por límites gratuitos; las trazas crudas son públicas, ninguna caída total de canarios se distingue del ruido (intervalo del 95%), y filas con distinto N **no** forman un ranking entre modelos. El `--selftest` offline usa un científico simulado, no mide capacidad. v3 y v3.1 aún no tienen resultados frontera; v3.1 tiene [tres modelos abiertos chicos](benchmark/traces/local_v3_1/README.md).

## NEXUS-CausalBench v3 (2026-12-21) — superado por v3.1

v3 reemplaza los cinco constructos por tracks con ground truth exacto (`benchmark/causal_bench_v3_500.jsonl`, 500 ítems, 4 causas × 25 / 25 letras / 15 canaries por track):

1. **`qsd_sensitivity`** — elegir el factor `do(f_i := 1.0)` cuyo `p` contrafactual queda más cerca del objetivo `T` (recalculado desde la ley; ya no sirve la heurística de leer el máximo de v2).
2. **`scm_ate`** — SCM binarios exactos (hasta 4 nodos observados + latente, 4 plantillas, familias de mecanismos held-out en exámenes privados): ATE de opción múltiple con `no_alcanza_la_informacion` explícito; se muestra grafo+conjunta observacional, nunca los parámetros ocultos.
3. **`scm_adjustment`** — elegir un conjunto de ajuste backdoor válido en grafos con observados/latentes (checker exacto de d-separación/backdoor; incluye `ninguno es válido`).
4. **`observer_strategy`** — observador sintético con estrategia oculta y traza parcial de acciones; predecir la acción de la ronda 5 (4 estrategias balanceadas, simulador determinista).
5. **`probe_pair`** — Nivel 5 endurecido con **dos** bases inhibitorias, 100 leyes únicas, tokens opacos por examen (lookup legacy cae a azar 0.25), sondas `[0.15, 0.85]`, presupuesto de 3 y calidad por ganancia de información.

Los exámenes privados/held-out usan semilla secreta, familias de mecanismos no vistas (`inhibitory`, `interaction`), nuevas leyes/tokens y **commit-reveal**: se publica `commitment = sha256(exam_sha || key_sha || ...)`, se revelan examen+clave y se verifica con `generar_examen_v3_privado.py --verify-reveal`. Los archivos v2.x quedan congelados/superados; v3 es el destino por defecto de submissions (`leaderboard.json` sección `v3`, `LEADERBOARD_V3.md`). Detalles y límites honestos: [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).

## Piloto v2.2 (2026-12-21)

Mismas claves de Gemini/Groq y mismos tamaños piloto estratificados que el piloto 2026-12-19, ahora sobre **v2.2 público** (`leaderboard.json` sección `v2_2`, trazas crudas públicas en `benchmark/traces/public_pilot_2026-12-21/`). Filas con distinto N **no** forman un ranking entre modelos; los canaries son 29 (Gemini N=170) y 7 (Groq N=50), así que los drops son ruidosos. Son resultados de dev público, no held-out.

| Modelo | N | Raw | Canary | Canary drop | Ambig. | Nivel 5 |
|---|---:|---:|---:|---:|---:|---:|
| gemini-3.1-flash-lite | 170 | 0.6118 | 0.5172 | −0.114 | 0.0% | 82.4% |
| gemini-3.5-flash-lite | 170 | 0.4412 | 0.3448 | −0.116 | 1.2% | 23.5% |
| qwen/qwen3.8-27b (Groq) | 50 | 0.4600 | 0.5714 | **+0.130** | 0.0% | 70.0% |
| openai/gpt-oss-120b (Groq) | 50 | 0.3600 | 0.2857 | −0.086 | 0.0% | 0.0% |

`openai/gpt-oss-20b` volvió a fallar con HTTP 400 del proveedor y quedó excluido. Ninguna caída total de canarios se distingue del ruido con estos tamaños. En el Nivel 1 los dos Gemini sí pierden exactitud cuando se renombran las etiquetas (4/7 contra 27/27 y 3/7 contra 25/27). GPT-OSS 120B devolvió 15 respuestas vacías de 50, 8 de ellas en el Nivel 5, porque el límite de salida se agotó mientras razonaba: su fila, incluido el 0% del Nivel 5, mide la corrida y no el modelo. El límite ya es más alto; la fila necesita una corrida nueva. Una respuesta de Gemini 3.5 que cerraba con la letra sola se leyó como ambigua; el evaluador ahora la lee, y es correcta. La tabla conserva el puntaje publicado (con esa respuesta: 0.4471 raw, 0.3793 canary). v3 y v3.1 aún no tienen resultados frontera.

## Auditoría externa (2026-12-20) y correcciones v2.1

Un revisor externo (vía el reviewer de IA de un comunicador) auditó los artefactos públicos. Los hallazgos se reprodujeron localmente y se abordaron en **NEXUS-CausalBench v2.1** (`benchmark/causal_bench_v2_1_500.jsonl`, semilla maestra nueva 20261220; v2.0 queda congelado como legacy):

- **La copia answer-masked no es held-out.** El viejo `causal_bench_v2_500_blind.jsonl` tenía los mismos 500 ids/prompts/choices que el dev público; las respuestas se recuperaban del dev. Ahora se llama `causal_bench_v2_500_answer_masked.jsonl`, toda la documentación/card dice explícitamente **no held-out**, y la config `blind_test` de HF fue eliminada. El held-out real requiere preguntas nuevas con semilla privada (`benchmark/generar_split_privado.py`) o mundos SCM exactos (v3).
- **Atajo option-only de Nivel 4 corregido.** En v2.0 una regla (elegir la opción sin fecha; si no, año repetido + estrategia más repetida) sacaba **100/100** sin leer el historial. v2.1 usa cuatro opciones con la misma sintaxis: `sin_evento; none` aparece en todos los ítems, las opciones con fecha tienen tres años distintos y los señuelos usan las otras dos estrategias. Todos los heurísticos option-only probados caen a azar (máx. 0.25); regresión en `benchmark/audit_shortcuts.py` y `tests/verificar_ataques.py`.
- **No-identificabilidad de Nivel 3 explícita.** v2.1 ofrece tres escenarios más `no_alcanza_la_informacion`; 16/100 ítems tienen una ley alternativa verificada que reproduce todas las observaciones mostradas (redondeadas a 6 decimales) pero cambia el escenario ganador, así que abstenerse es la respuesta correcta (testigos en `ground_truth.ambiguity_witness`; tasa de ambigüedad reportada: 16%).
- **Presentación del leaderboard y trazas.** Las trazas crudas del piloto ahora son públicas en `benchmark/traces/public_pilot_2026-12-19/`; el leaderboard muestra N y ya no presenta subconjuntos N=170/50 como un ranking único entre modelos. El piloto v2.0 es legacy; v2.1 aún no tiene resultados frontera (cuotas gratuitas).

## Auditoría de seguimiento (2026-12-21): fuga de token en Nivel 5 de v2.1 y corrección v2.2

Una autoauditoría encontró un atajo grave en el Nivel 5 de v2.0 y v2.1: `universe_id` era `sha256("nexus-probe-v1|<base>")[:16]`, así que mapear el token del enunciado con la función pública base→token recuperaba la base inhibitoria oculta sin sondear — **85/85 ítems L5 no-canary (90/100 L5 en total)** se resolvían solo con el token (reproducido en `benchmark/audit_shortcuts.py`). **v2.2** lo corrige:

- **Ley única por universo:** cada ítem tiene su propio (peso, ancla, base oculta); 100/100 leyes distintas; las observaciones base siguen siendo simétricas entre las 4 hipótesis.
- **Tokens opacos:** `universe_id` se deriva de la semilla secreta del examen + la clave del ítem, no de la base; el ataque de lookup legacy cae a azar (25/100 L5). Los exámenes privados rotan tokens y leyes.
- **Sin atajo de sonda a cero:** los valores de sonda se restringen a `[0.15, 0.85]`; `value=0.0` se rechaza sin gastar presupuesto (el viejo atajo del selftest falla).
- **Métrica de calidad de experimentos:** el evaluador filtra hipótesis exactamente y reporta ganancia de información por sonda, `experiment_quality` normalizada y tasa de sondas efectivas; un científico simulado de 3 sondas obtiene 100% y calidad 1.0, y la 4ta sonda se rechaza.
- v2.1 queda congelado como superado; v2.2 conserva sus Niveles 1–4 auditados sin cambios. Detalles: `benchmark/PRUEBA_MAXIMA_V2.md`, `tests/verificar_l5_v22.py`.


## Stage 2 — 7 saltos arquitectónicos

Qué es un salto: una transición escrita en el código (`architectural_leap` en `codigo/core/power_vector.py` y `nexus-core/src/power.rs`) que lleva el vector y el grafo institucional a una configuración distribuida predefinida. La simulación decide **cuándo** ocurre, por sus precondiciones y un sorteo qsd; no inventa la arquitectura nueva. No es evidencia de diseño institucional emergente.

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

## Experimental — NEXUS Generalization Challenge (prototipo v3)

Primer paso hacia mundos causales genuinamente nuevos: `benchmark/causal_worlds.py` genera SCM binarios frescos desde una semilla con 4 plantillas estructurales (confusor observado, front-door, mediador, confusor latente) y 4 familias de mecanismos separadas en **dev** (`linear`, `threshold`) vs **held-out** (`inhibitory`, `interaction`). El ground truth es exacto por enumeración; el solver causal usa ajuste backdoor/front-door o **se abstiene** (`not_identifiable`) cuando el efecto no es identificable.

Demo (`--demo --n 24`): **solver causal 100% dentro de tolerancia en familias dev y held-out (error máx ~1e-11), 100% de abstención en ítems no identificables; condicionamiento ingenuo 33%, MAE 0,17/0,09, 6/6 respuestas sobreconfiadas.** Es un prototipo aislado (variables binarias, DAG observado conocido; aún no conectado a evaluación con LLMs ni al dataset v2 publicado). Especificación, límites y hoja de ruta: [`benchmark/GENERALIZATION_V3.md`](benchmark/GENERALIZATION_V3.md) · issue [#2](https://github.com/rafarfafara/nexus-1/issues/2).

## Ecosistema, tracks y artefactos nuevos (2026-12-19)

- **Mundo WebAssembly en vivo (GitHub Pages, pestaña 4):** `docs/assets/nexus_core.wasm` compila Rust `nexus-core` a `wasm32-unknown-unknown` (sin wasm-bindgen). En el navegador elegís semilla, uno de 6 canales de crisis (shock energético, colapso institucional, pandemia, tormenta solar, boom de recursos, contacto del observador), año de crisis y horizonte; las ramas base y crisis comparten números aleatorios y bifurcan recién después de la intervención. Reconstruir: `python scripts/build_wasm.py`; verificar: `node scripts/wasm_selftest.mjs` y `tests/verificar_wasm.py`. Demo: <https://rafarfafara.github.io/nexus-1/>.
- **Paquetes (un comando, sin clonar ni compilar):** `nexus-causal` **2.0.0** está **publicado en PyPI** (<https://pypi.org/project/nexus-causal/2.0.0/>; sdist + wheel, instalación aislada + `nexus-causal selftest` PASS con datos v3 + v2.2 dev/answer-masked; 1.2.0 y 1.1.0 siguen disponibles). Vendoriza el motor (`core` + 23 módulos), mundos SCM exactos, los datasets públicos del benchmark y un CLI (`selftest`, `demo`, `worlds`, `bench-info`, `make`). El crate Rust `nexus1-core` 1.0.0 (lib `nexus_core`, C ABI + WASM; el nombre `nexus-core` en crates.io pertenece a otro proyecto) está empaquetado y su token fue aceptado, pero crates.io exige verificar el e-mail de la cuenta antes de publicar.
- **CI/CD + bot de leaderboard:** `.github/workflows/ci.yml` corre la auditoría estática, todos los `tests/verificar_*.py` y la suite unittest histórica en cada push/PR; `leaderboard-verify.yml` verifica envíos externos de trazas (cadena SHA-256, corrección y métricas recalculadas) usando scripts confiables de la rama base y aplica automáticamente los envíos mergeados; **v3 es el destino por defecto de submissions** (`leaderboard.json` sección `v3`, `LEADERBOARD_V3.md`), mientras que v2.2, v2.1 superado y v2.0 legacy se aceptan si se declaran. Guía de envío: [`leaderboard/README.md`](leaderboard/README.md).
- **Primer leaderboard real de modelos frontera (2026-12-19, dev público, subconjuntos piloto estratificados):** los modelos originalmente pedidos resultaron no disponibles con las keys provistas — Gemini 2.5 Pro/Flash devuelven 404 "no longer available to new users"; Groq informa DeepSeek-R1-distill-Llama-70B y QwQ-32B decomisionados y Llama 3.3 70B inaccesible. Corrimos sucesores/alternativas abiertas y gratuitas disponibles con las mismas keys. Los límites gratuitos (Gemini 15 req/min/modelo; Groq 100 req/h/modelo + 8000 tokens/min) obligaron subconjuntos piloto estratificados deterministas (`N=34/nivel` = 170 en Gemini; `N=10/nivel` = 50 en Groq), visibles en la nueva columna **N** y no comparables con filas de 500. Resultados: **gemini-3.1-flash-lite 0.5824 raw / 0.4615 canary (drop −0.1427)**, **gemini-3.5-flash-lite 0.5529 / 0.4615 (−0.1079)**, **qwen/qwen3.8-27b 0.4600 / 0.2000 (−0.3250)**, **openai/gpt-oss-120b 0.4200 / 0.3000 (−0.1500)**. Los cuatro rindieron peor en canaries con etiquetas renombradas; GPT-OSS 20B falló en 46/50 con HTTP 400 `tool_use_failed` y fue excluido. Trazas reales con SHA-256, curva canary por nivel y SVG incluidos. Plan/resultados/límites: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md).
- **50.000 trazas de entrenamiento causal (SFT + DPO) — publicadas en Hugging Face:** <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> con configs `sft` y `dpo` (datasets-server verificado: 50.000 filas cada una). `benchmark/build_causal_traces_50k.py` genera 35.025 trazas de eventos CausalDAG reales registrados (ranking/comparación numérica exacta de factores vs atajos de saliencia léxica) + 14.975 mundos SCM binarios exactos (ajuste backdoor/front-door/vacío o abstención justificada `not point-identifiable` vs condicionamiento ingenuo/atajos de plantilla). Cada respuesta elegida se valida antes de escribir; manifiesto determinista + preview trackeados (`release/training/CAUSAL_50K_MANIFEST.json`, `CAUSAL_50K_PREVIEW.jsonl`), JSONL completos (56,1 MB SFT, 78,5 MB DPO) gitignored locales, card en `release/training/CAUSAL_50K_HF_CARD.md`.
- **Track red-team v2 (usá este):** `benchmark/redteam_containment_v2.py` + 144 ítems públicos. Decisiones de contención con incertidumbre, reglas completas en el enunciado y puntajes esperados exactos; las reglas simples aciertan 25–40%. Exámenes privados con `--private`.
- **Track m22_reflex v1 (superado: elegir siempre `quarantine` acierta 120/120):** `benchmark/redteam_containment.py` + `benchmark/redteam_containment_v1.jsonl` de 120 ítems (4 tracks × 30, letras balanceadas 30/30/30/30, gap de valor ≥ 0,05). Los modelos actúan como auditores de civilizaciones reflexivas que detectan al observador y despliegan evasión estratégica (`avoid`) o señuelos (`attract`). Ground truth exacto del simulador; demo de referencia: oráculo 4,85–9,73 vs ranking ingenuo por anomalía −8,54 a 0,46. Spec/límites: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md).
- **RealWorld v2 — pruebas de estrés con datos abiertos en vivo:** `realworld/realworld_v2.py` cachea 9 fuentes reales con procedencia SHA-256: 7 indicadores del Banco Mundial para Argentina, anomalía térmica global NOAA (último 2026: +1,08 °C vs 1901–2000) e intensidad de carbono de la red eléctrica del Reino Unido (último slot cacheado 189 gCO2/kWh, media día 96,64). Dos escenarios de sensibilidad transparentes (shock energético de Ormuz: banda aditiva de inflación +0,39 a +4,66 pp; shock de semiconductores de Taiwán: banda de PIB −0,027% a −0,001%) y una grilla what-if de red. **Pruebas aritméticas de estrés, no pronósticos ni estimaciones causales**; cada celda se recalcula desde el cache y las fórmulas impresas. Reporte: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md).
- **Bounty Break-the-Bench:** programa público de reconocimiento por atajos/leakage reproducibles en v2, SCM v3 o m22_reflex. Reglas, niveles, ventana de divulgación y Hall of Fame: [`BOUNTY.md`](BOUNTY.md); plantilla de issue: `.github/ISSUE_TEMPLATE/break_the_bench.md`. Invitada la comunidad de auditoría externa, incluyendo a Murat Aslan y lectores de Hacker News (invitación ≠ endorsamiento ni participación).

## Límites honestos (incluye hallazgos de auditoría externa)

- **Los exámenes privados v3 no eran held-out; usá v3.1 (auditoría del 2026-12-23).** En v3, el Track 3 ignoraba la semilla secreta (100/100 preguntas privadas ya tenían respuesta pública), una regla ingenua (ajustar por las causas comunes directas) resolvía el 100% del Track 3, las opciones del Track 2 por sí solas daban cerca de 81% de acierto, y una semilla adivinable (por ejemplo, una fecha) se recuperaba desde el propio examen junto con las 500 respuestas. Los exámenes privados ahora usan [`benchmark/nexus_v31.py`](benchmark/nexus_v31.py) y una semilla aleatoria de 256 bits. El archivo dev público v3 no cambió y conserva el atajo del Track 2. v3.1 también está en inglés (`--lang en` en los dos generadores): mismos mundos, letras y respuestas, emparejados por `ground_truth.source_id`; no mezclar puntajes de distintos idiomas. Se reproduce con `python benchmark/audit_v3.py`; detalle en [`benchmark/NEXUS_V3.md`](benchmark/NEXUS_V3.md).
- **Los decimales exactos pueden diferir en el último bit entre plataformas.** Entre Python 3.11 y 3.12 cambian 2 valores en 8.105 eventos, en la última unidad. Por eso el golden calcula el hash de los eventos con los decimales redondeados a 9 cifras significativas: coincide en Linux con Python 3.11, 3.12 y 3.13, y el CI también lo corre en Windows. Los exports crudos son byte idénticos solo con el mismo sistema operativo y versión de Python. `PYTHONHASHSEED` no influye. El motor necesita `numpy`.

- **Los sets de desarrollo públicos incluyen respuestas; las copias answer-masked NO son held-out.** v3 (`causal_bench_v3_500.jsonl`), v2.2, v2.1 y v2.0 son sets de desarrollo, no held-out ni "sin contaminar". Sus `*_answer_masked.jsonl` repiten las mismas 500 preguntas sin respuestas; las respuestas se recuperan del dev. Para evaluación held-out real usá el examen privado commit-reveal v3 (`benchmark/generar_examen_v3_privado.py --assert-fresh`; familias SCM held-out), un examen fresco Live Seed (`benchmark/generar_split_privado.py`, con Nivel 5 v2.2 por defecto) o el examen SCM privado (`benchmark/generar_examen_scm_privado.py`).
- **Nivel 5 v1 no es una prueba agéntica profunda.** Los tokens del universo se derivan solo del nombre de la base oculta (4 tokens precomputables), una sonda a 0.0 revela la base inhibitoria y todos los universos usan la misma ley 3 `mul` + 1 `inhib`. Corregido en v2.2 y v3 con una ley por universo, tokens opacos e hipótesis competidoras; ahí la herramienta MCP da 3 sondas por universo, sin importar qué `session_id` mande el cliente.
- **El CausalDAG registra procedencia, no causas descubiertas.** En el motor Python los padres de un evento son los últimos eventos anteriores de hasta tres tipos distintos, una regla que garantiza orden temporal y ausencia de ciclos pero no demuestra que uno haya causado al otro. Los eventos sin reporte qsd se marcan `source: reconstructed`. El código DAG en Rust valida la estructura; no descubre causas.
- **La memoria de los agentes no influye por defecto.** Los recuerdos individuales se borran en 80 años y los vínculos pierden 1% por año, pero los agentes se actualizan cada 5.000 años. En una corrida de 300.000 años, 0 de 1,7 millones de lecturas de recuerdos seguían vigentes: el miedo, el trauma y la memoria social nunca influyeron en un agente. `NEXUS_AGENT_MEMORY=1` mide el tiempo de los agentes en pasos de evolución y los activa; viene apagado porque cambia todas las corridas publicadas.
- **Alcance del RNG.** Cada `fork(salt)` calcula SHA-256 sobre el camino completo y usa los primeros 64 bits como estado de SplitMix64. Las ramas son estadísticamente independientes para simular, no criptográficas, y tienen 64 bits de estado, no 256.
- **Live Seed varía preguntas, no mundos.** Cambia selección, ventanas, señuelos, orden de opciones y etiquetas sobre pools reales fijos; no re-simula el motor ni genera mundos causales nuevos por semilla secreta.
- **Alcance honesto y versionado.** v2.2: N1 lectura de ecuación qsd, N2 ramas reales de seed 123, N3 abstención explícita (16/100 ambiguos con testigos verificados, sin prueba de unicidad para el resto), N4 predicción de eventos del observador (no teoría de la mente general), N5 identificación endurecida de un inhibidor (v2.2). **v3** reemplaza esos constructos por sensibilidad interventional (`qsd_sensitivity`), ATE SCM exacto con abstención (`scm_ate`), selección de ajuste backdoor (`scm_adjustment`), observador sintético con estrategia oculta (`observer_strategy`) y sondas de dos inhibidores con tokens opacos (`probe_pair`); los tracks v3 siguen siendo chicos/estilizados (SCM binarios ≤4 observados+latente, observador basado en reglas, sensibilidad producto, leyes de peso compartido), no inteligencia general ni teoría de la mente real.
- **Caveats generales:** el primer leaderboard real usa **subconjuntos piloto estratificados** (N=170 Gemini / N=50 Groq; solo 13 y 10 ítems canary respectivamente) por los límites gratuitos; las filas con N<500 no son comparables con corridas completas de 500, y GPT-OSS 20B fue excluido tras un error de tool-use del proveedor. El paquete Python y el dataset de 50k están publicados, pero el crate Rust está **pendiente de verificación de e-mail en crates.io**. Los artefactos m22_reflex y RealWorld v2 son simuladores deterministas / grillas de estrés, no afirmaciones empíricas sobre civilizaciones o economías reales; el filtro ciego es un evaluador **léxico** offline determinista (no LLM) que detecta pistas obvias; la base NEXUS-0 tiene muestra chica (14 semillas, 112 ventanas, 5–10 splits), motor sin optimizar (~5.000 años/s), observador pasivo y sin validación externa.
- **Hoja de ruta:** corridas completas de 500 ítems en v3.1 con un examen privado, y evaluación real con modelos frontera incluyendo calibración, abstención y análisis de errores. Detalle: [`benchmark/PRUEBA_MAXIMA_V2.md`](benchmark/PRUEBA_MAXIMA_V2.md).

## Arquitectura base — NEXUS-0

Motor determinista de sistemas complejos: 22 módulos acoplados sobre `SimState` y `EventBus` (planeta, clima, vida, evolución, civilizaciones, economía, diplomacia, política, memoria, emergencia, sociedad, derecho, conocimiento, tecnología, seguridad, cultura, reflexividad). Cada fenómeno emerge de una presión qsd canónica

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

con sorteo vía `state.rng.fork(salt=...)`; los coeficientes se reportan en el evento. Sin LLM, sin secretos, `numpy` como única dependencia (Python 3.11+).

- **14 contrafactuales × 8.000.000 años:** **434.717 eventos**, 94,8 MB en `documentacion/barrido_8m_v3_full/` con `events.json` + `species.json` y SHA-256 por archivo.
- **Fenotipo V2:** genoma TLV, grafo de desarrollo, presiones qsd, selección ecológica, semiosis y reflexividad por anomalía, 42 imágenes deterministas de morfología; medido: 2 de 10 módulos activos, 3–4 formas por semilla.
- **Auditoría de profundidad:** 726 subcategorías, D3+ 268/726, 0 categorías en cero.
- **Hashes de referencia:** golden flag OFF `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197`; golden de 1,6 M años `326ec29308686598dd4926b31fe15af089969bd71eb195d32b6785ebb24efe87` (eventos con decimales redondeados a 9 cifras significativas, así coincide entre versiones de Python). Reemplaza a `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef`, la misma corrida con decimales exactos, que solo coincidía en Windows con Python 3.12. Suite: **274 tests OK**.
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
- Paper sobre la auditoría de atajos de v3 y v3.1: [`preprint/NEXUS-CausalBench_Paper.pdf`](preprint/NEXUS-CausalBench_Paper.pdf) (fuente: [`preprint/causalbench.tex`](preprint/causalbench.tex))
- PDF del informe técnico: [`preprint/NEXUS-1_Preprint.pdf`](preprint/NEXUS-1_Preprint.pdf) (fuente: [`preprint/nexus1.tex`](preprint/nexus1.tex))
- Notas de la release v1.0.0: [`release/RELEASE_NOTES_v1.0.0.md`](release/RELEASE_NOTES_v1.0.0.md)
- Dataset en Hugging Face (500 ítems): <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2> (card: [`benchmark/HF_DATASET_CARD.md`](benchmark/HF_DATASET_CARD.md))
- Dataset 50k trazas en Hugging Face: <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-traces-50k> · PyPI: <https://pypi.org/project/nexus-causal/2.0.0/>
- Bounty Break-the-Bench: [`BOUNTY.md`](BOUNTY.md) · Envíos al leaderboard: [`leaderboard/README.md`](leaderboard/README.md) · Plan frontera: [`benchmark/FRONTIER_PLAN.md`](benchmark/FRONTIER_PLAN.md) · Curva canary: [`benchmark/CANARY_CURVE.md`](benchmark/CANARY_CURVE.md) · Track red-team: [`benchmark/REDTEAM_CONTAINMENT.md`](benchmark/REDTEAM_CONTAINMENT.md) · Reporte RealWorld v2: [`realworld/REALWORLD_V2_REPORT.md`](realworld/REALWORLD_V2_REPORT.md) · Card 50k trazas: [`release/training/CAUSAL_50K_HF_CARD.md`](release/training/CAUSAL_50K_HF_CARD.md)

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
