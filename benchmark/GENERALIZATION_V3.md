> **Actualización 2026-12-21:** este prototipo evolucionó al benchmark completo **NEXUS-CausalBench v3** (5 tracks × 100 ítems, SCM exactos, atenuación/abstención, ajuste backdoor, observador sintético, probe de dos inhibidores, examen privado commit-reveal). Ver [`NEXUS_V3.md`](NEXUS_V3.md) y `benchmark/nexus_v3.py`; este documento conserva la descripción del prototipo original y sus tests siguen pasando.

# NEXUS Generalization Challenge — prototipo v3

**Estado:** prototipo offline y experimental (no reemplaza a NEXUS-CausalBench v2 ni
está conectado a la evaluación con LLMs). Implementación:
`benchmark/causal_worlds.py`; verificación: `tests/verificar_generalization.py`;
seguimiento: issue [#2](https://github.com/rafarfafara/nexus-1/issues/2).

## Por qué

La auditoría externa (2026) recomendó que el corazón del proyecto sea un **generador
de mundos causales nuevos**, con familias de mecanismos separadas entre desarrollo
y evaluación, y métricas de **abstención/calibración** además de exactitud. Este
prototipo es el primer paso concreto en esa dirección.

## Qué genera

- **Variables binarias** en un SCM pequeño (máximo 5 nodos: 32 estados) con
  probabilidades exactas por **enumeración** (sin muestreo).
- **4 plantillas estructurales:**
  | Plantilla | Nodos (latentes) | Aristas | ¿Identificable? | Método del solver |
  |---|---|---|---|---|
  | `confounder` | Z, X, Y | Z→X, Z→Y, X→Y | sí | backdoor sobre Z |
  | `frontdoor` | X, M, Y (U latente) | U→X, U→Y, X→M, M→Y | sí | front-door sobre M |
  | `mediator` | X, M, Y | X→M, X→Y, M→Y | sí | ajuste vacío |
  | `latent_confounder` | X, Y (U latente) | U→X, U→Y, X→Y | **no** | abstención (`not_identifiable`) |
- **4 familias de mecanismos** para `P(v=1 | padres)`:
  - **Dev:** `linear` (probabilidad lineal con clipping) y `threshold` (salto por umbral).
  - **Held-out (eval):** `inhibitory` (producto de factores inhibidores suaves) e
    `interaction` (lineal + términos de interacción por pares).
- Cada ítem incluye: `id`, `split`, `template`, `family`, `observed_nodes`,
  `observed_dag`, `latent_nodes`, `identifiable`, la **distribución observacional
  exacta** `obs_joint` (marginalizando latentes), la consulta ATE
  `E[Y|do(X=1)] − E[Y|do(X=0)]` y el ground truth (`e_do0_true`, `e_do1_true`,
  `ate_true`).

## Evaluación

- `solver_causal(item)`: backdoor / front-door / ajuste vacío / abstención según la
  plantilla (conoce el criterio gráfico; no usa parámetros ocultos).
- `solver_naive(item)`: baseline `E[Y|X=1] − E[Y|X=0]` (condicionamiento, sesgado
  por confusión).
- `evaluate(items, solver, tol=0.02)`: `accuracy_tol`, `mae_do`, `max_abs_err`,
  `bias`, `abstention_rate_unidentifiable`, `overconfident_unidentifiable`,
  `abstained_identifiable`.

### Resultado de la demo (`--demo --n 24`)

| Solver | Split (familias) | accuracy_tol | MAE | bias | abstención en no-identificables | sobreconfianza |
|---|---|---:|---:|---:|---:|---:|
| `causal_auto` | dev (linear, threshold) | **1.000** | 0.0000 | +0.0000 | **1.00** | 0 |
| `causal_auto` | held-out (inhibitory, interaction) | **1.000** | 0.0000 | +0.0000 | **1.00** | 0 |
| `naive_conditioning` | dev (linear, threshold) | 0.333 | 0.1746 | +0.1746 | 0.00 | 6 |
| `naive_conditioning` | held-out (inhibitory, interaction) | 0.333 | 0.0915 | +0.0915 | 0.00 | 6 |

(Error máximo del solver causal: ~1.3e-11; el baseline ingenuo falla en confounder y
frontdoor y responde con sobreconfianza en los 6 ítems no identificables.)

## Uso

```bash
python benchmark/causal_worlds.py --selftest
python benchmark/causal_worlds.py --demo --n 24 --out /tmp/generalization_demo.json
python tests/verificar_generalization.py
python benchmark/generar_examen_scm_privado.py --secret-seed <privada> --n 60 --assert-fresh
python tests/verificar_scm_privado.py

```

## Límites honestos

- Variables **binarias** y mundos de hasta 5 nodos; no hay variables continuas ni
  ruido muestral (la conjunta observacional es exacta).
- El **DAG observado se entrega** en el ítem: todavía no hay descubrimiento de
  estructura.
- Las familias held-out son mecanismos no vistos, pero el solver causal usa el
  criterio gráfico y fórmulas de ajuste conocidas; no es un agente que aprenda la
  familia desde cero. Un baseline aprendido de familia queda como trabajo futuro.
- El ground truth está en el ítem (para evaluación ciega con LLMs habría que separar
  pregunta y clave, como en la copia answer-masked de v2, que NO es held-out; el held-out real usa semilla privada o mundos v3).
- No está integrado a `run_evals.py` ni al benchmark v2 publicado, pero sí tiene un
  generador privado propio de examen held-out con mundos SCM nuevos
  (`benchmark/generar_examen_scm_privado.py --secret-seed <privada> --assert-fresh`;
  ver `tests/verificar_scm_privado.py`). El Live Seed v2 sigue variando preguntas
  sobre pools fijos; este examen SCM v3 es la ruta de mundos nuevos.

## Próximos pasos (issue #2)

1. Variables continuas / discretas con ruido muestral y familias adicionales.
2. Tareas de descubrimiento de estructura (sin DAG dado) y de selección de
   intervenciones.
3. Baselines aprendidos (familia sesgada vs flexible) y evaluación de transferencia
   entre familias con calibración y abstención.
4. Split ciego propio + evaluación con LLMs reales (requiere aprobación y keys).
5. Integración con el playground y documentación de resultados.
