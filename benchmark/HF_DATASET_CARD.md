---
configs:
  - config_name: default
    data_files:
      - split: train
        path: causal_bench_v2_500.jsonl
license: apache-2.0
pretty_name: NEXUS-CausalBench v2 (La Prueba Maxima)
language:
- es
tags:
- causal-inference
- ai-benchmark
- ai-safety
- counterfactuals
- complex-systems
- agentic-evaluation
task_categories:
- question-answering
size_categories:
- n<1K
---

# NEXUS-CausalBench v2, "La Prueba Máxima"

Benchmark reproducible de **500 ítems (5 niveles x 100)** para evaluar razonamiento
causal en modelos de lenguaje y agentes, con ground truth derivado del motor
determinista NEXUS-0. Repositorio: <https://github.com/rafarfafara/nexus-1>
(Apache 2.0). Demo: <https://rafarfafara.github.io/nexus-1/>. Dataset:
<https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>.

## Archivos del dataset

- `causal_bench_v2_500.jsonl`: 500 filas JSON, una por ítem, con `id`, `nivel`
  (1-5), `prompt`, `choices` (4 opciones), `answer`, `answer_letter`,
  `is_canary`, `ground_truth`, `interactive` y `item_sha256`.
- `stage2_resultados.json`: resultados agregados reales de Stage 2 (4 semillas,
  5,8 M años, 7 saltos arquitectónicos naturales, 1.022 mutaciones Meta-QSD).
- `leaderboard.json`: leaderboard local de NEXUS-CausalBench v1 (311 ítems) y
  sección `v2` (meta del benchmark, `bench_sha256`, `modelos: []`; sin resultados
  de modelos externos todavía).

## Los 5 niveles

| Nivel | Categoría | Qué mide | Causas (25 ítems c/u) |
|---:|---|---|---|
| 1 | Correlación (Rung 1) | Factor con mayor peso multiplicativo en `p = clamp(a_emp * prod(f_i))`, con ventana de eventos y ruido | `desajuste_termico`, `alfabetizacion`, `anomalia_termica`, `empate` |
| 2 | Contrafactual (Rung 2) | Desenlace de `do(variable += delta)` en T+15.000 años frente a la rama sin intervención | `evita_colapso`, `colapsa_en_ambas`, `sobrevive_en_ambas`, `adelanta_colapso` |
| 3 | Meta-QSD | Inducir una ley social mutada oculta y elegir el escenario de shock con mayor `p` | `punto`, `duplicacion`, `delecion`, `recombinacion` |
| 4 | Evasión / teoría de la mente | Tick exacto de la primera `reflex_revelation` y estrategia posterior (`avoid`/`attract`/`none`) | `early`, `mid`, `late`, `negative` |
| 5 | Agéntico interactivo | Descubrir la base inhibitoria de un universo oculto con presupuesto de 3 llamadas a `run_probe_experiment` | `estabilidad`, `legitimidad`, `riesgo`, `innovacion` |

## Reglas anti-trampa

- **75 canaries semánticos** (15 por nivel): etiquetas visibles renombradas
  (`signal_*`, `estrategia_*`, `base_*`, `ausencia_*`) con la matemática intacta.
  El evaluador reporta **Score Bruto** y **Score Ajustado por Causalidad Pura**
  (aciertos en canaries / 75).
- **>=3 factores/evidencias** por ítem (N1/N3 factores; N2/N4 eventos; N5 tres
  observaciones y presupuesto de 3 sondas; la cuarta llamada se rechaza).
- **Balance exacto:** 25 respuestas correctas por letra A/B/C/D y 4 causas x 25
  ítems en cada nivel.
- **Filtro ciego sin números** (`benchmark/blind_filter.py`): borra todos los
  números del prompt; el generador descarta y repone ítems si un evaluador ciego
  acierta. Umbral 28%.
- **Live Seed:** `python benchmark/generar_split_privado.py --secret-seed N`
  genera un examen privado fresco de 500 ítems con `--assert-fresh`.

## Uso

```bash
python benchmark/run_evals.py --selftest          # offline, modelo simulado
python benchmark/run_evals.py --run --provider gemini --model gemini-2.5-flash  # requiere key
python benchmark/generar_split_privado.py --secret-seed 20260101 --assert-fresh
```

## Límites honestos

- No se ejecutaron modelos externos al publicar este dataset; `leaderboard.json`
  sección `v2` tiene `modelos: []` y `LEADERBOARD_V2.md` es un placeholder.
- Nivel 2: ramas reales del motor NEXUS-0 (seed 123, prefijos 604.000/609.000,
  horizonte T+15.000); el desbalance de dificultad entre intervenciones es una
  propiedad del motor, no del generador.
- Nivel 4: las 4 revelaciones históricas de 16 M son `avoid`; `attract` se usa
  como señuelo. `reflex_revelation` es una señal determinista del módulo
  reflexivo; no se afirma conciencia ni intención.
- Nivel 5: `core.meta_qsd.evaluate` real sobre 4 bases; 3 términos `mul` + 1
  `inhib` (peso 0.8, ancla 2.0); observaciones base simétricas.

## Licencia y cita

Apache License 2.0 (`LICENSE` en el repositorio). DOI del software (concepto,
todas las versiones): <https://doi.org/10.5281/zenodo.25423450>; versión v1.0.0:
<https://doi.org/10.5281/zenodo.25423451>. Repositorio:
<https://github.com/rafarfafara/nexus-1>.
Más detalle: `benchmark/PRUEBA_MAXIMA_V2.md` y `preprint/NEXUS-1_Preprint.pdf`.
