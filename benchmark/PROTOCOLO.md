# Hito 17, NEXUS Causal Reasoning Benchmark (protocolo; actualizado 2026-12-19)

**Modelo responsable:** `architect` (GLM 5.3) + `decision` (Gemini 4 Argon)

## Métrica primaria

Dado un mundo generado con semilla **secreta** y una intervención `do(X=x)`:
1. El modelo predice el tipo del siguiente evento y el valor de la variable intervenida.
2. Se compara contra `ground_truth()` del entorno (Causal DAG v1).
3. `accuracy = aciertos / intervenciones`, con intervalo de confianza por bootstrap.

## Baselines locales (del paper, NO del leaderboard)

| Modelo | Métrica | Valor |
|---|---|---:|
| marginal | accuracy top 1 | 0,3570 |
| Markov 1 | accuracy top 1 | 0,5821 |
| Markov 2 (λ=0,4) | accuracy top 1 | 0,6046 |
| random | clasificador de semillas | 0,1667 |

## Anti contaminación

- Las semillas del benchmark **nunca** se publican; se publica solo el generador.
- El release del hito 16 usa semillas distintas y públicas.
- Se registra hash del generador y versión del motor con cada envío.

## Estado

**Publicado como set de desarrollo** (repo: <https://github.com/rafarfafara/nexus-1>;
dataset: <https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2>; DOI
v1.0.0: <https://doi.org/10.5281/zenodo.25423451>). El archivo público
`causal_bench_v2_500.jsonl` incluye respuestas: **es un set de desarrollo, no un test
held-out ni "sin contaminar"**. `leaderboard.json` es una plantilla local con los
baselines; no hay resultados de modelos frontera todavía.

## Splits v2: dev, copia answer-masked y Live Seed

- **Dev público:** `benchmark/causal_bench_v2_500.jsonl` (respuestas incluidas; dev/training).
- **Copia answer-masked (NO held-out):** `benchmark/causal_bench_v2_500_answer_masked.jsonl` (mismas 500 preguntas que el dev, sin respuestas ni ground truth; las respuestas se recuperan del dev;
  clave privada en `benchmark/private/v2_answer_key.json`, ignorado por git) generado con
  `python benchmark/export_splits.py`. Evaluar con
  `run_evals.py --bench ..._answer_masked.jsonl --answer-key benchmark/private/v2_answer_key.json --run ...` (copia de conveniencia; NO held-out).
- **v2.2 corregido:** `benchmark/causal_bench_v2_2_500.jsonl` (v2.1 N1–N4 + Nivel 5 endurecido; copia answer-masked y clave privada v22). v2.1 queda superado por la fuga de token de Nivel 5.
- **Live Seed:** examen privado fresco de 500 ítems (5 niveles) sin reutilizar ids del
  split público:

```bash
python benchmark/generar_split_privado.py --secret-seed <N> --assert-fresh
```

El archivo queda en `benchmark/private/` (ignorado por git). Live Seed cambia selección,
ventanas, señuelos, orden de opciones y etiquetas sobre los pools reales fijos; **no**
genera cinco mundos causales nuevos. La especificación completa, los límites y el estado
de la auditoría externa están en `benchmark/PRUEBA_MAXIMA_V2.md`.
