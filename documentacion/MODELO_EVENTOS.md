# Mini modelo sobre los contrafactuales, 24/11/2026

> **Documento histórico (dataset v1).** Todas las cifras de abajo se generaron antes
> del fix de determinismo (`DETERMINISMO_FIX.md`) y quedaron invalidadas. Los números
> vigentes, recalculados sobre `barrido_8m_v2/`, están en `PAPER_NEXUS0.md` §§3.3 a 3.5:
> Markov 1 0,6317, Markov 2 interpolado λ=0,4 0,6558, entropía 2,0449→1,0398,
> clasificador 0,6265 ± 0,0921 (crudo 0,4265), 112 ventanas. Este archivo se conserva
> como registro del proceso, no como evidencia.

Experimento diagnóstico: entrenar un modelo chico sobre los `events.json` del barrido
para ver si la secuencia de eventos tiene estructura aprendible o es ruido.

**No es un producto ni un LLM.** Es un modelo de lenguaje n gram sobre el alfabeto de
79 tipos de evento, escrito en Python puro (no hay numpy/torch en el entorno).

## Datos y split

- 6 corridas de 8 M años (semillas 123, 2024, 2026, 31415, 7, 999), 232.273 eventos.
- Split **por semilla**, nunca por evento: no hay fuga entre train y test.
- Alfabeto: 79 tipos de evento. Baseline: distribución marginal.

## Resultados

**Train 4 semillas → test 2 (7 y 999), 52.344 eventos:**

| modelo | acc top 1 | acc top 3 | logloss |
|---|---:|---:|---:|
| marginal (baseline) | 0.3183 | 0.7201 | 2.1415 |
| Markov 1 | **0.5810** | **0.8860** | **1.2519** |
| Markov 2 + backoff | 0.5791 | 0.8770 | 1.2985 |

**Leave one seed out (6 pliegues):**

| semilla test | acc Markov 1 | acc marginal | logloss |
|---:|---:|---:|---:|
| 123 | 0.6740 | 0.4660 | 1.0436 |
| 2024 | 0.6082 | 0.4134 | 1.1691 |
| 2026 | 0.6642 | 0.4510 | 1.1125 |
| 31415 | 0.6994 | 0.4629 | 1.0089 |
| 7 | 0.5975 | 0.3825 | 1.1898 |
| 999 | 0.5513 | 0.2025 | 1.3388 |
| **media** | **0.6324** | **0.3964** | **1.1438** |

Entropía sobre train: marginal 2,0617 → condicional 1,0434 (**caída del 49,4 %**).
Saber el evento anterior reduce a la mitad la incertidumbre sobre el siguiente.

## Lo que aprendió el modelo (transiciones reales)

Sin conocer una sola línea del motor, el modelo descubrió relaciones mecánicas:

| evento previo | siguiente más probable | frecuencia |
|---|---|---:|
| `world_generated` | `climate_settled` | 100 % |
| `war_declared` | `agent_memory` | 100 % |
| `reflex_level_advanced` | `kardashev_advanced` | 84,1 % |
| `tech_discovered` | `tech_discovered` | 73,2 % |
| `kardashev_milestone` | `kardashev_milestone` | 44,4 % |
| `cultural_field_formed` | `social_movement_emerged` | 15,2 % |

La de `reflex_level_advanced → kardashev_advanced` es exactamente el efecto real del
rediseño de Kardashev: el nivel reflexivo alimenta la escala física. El modelo lo
reconstruyó solo a partir de las secuencias.

## Hallazgos

1. **La secuencia tiene estructura, no es ruido.** 63 % vs 40 % en leave one seed out
   y una reducción del 49 % en entropía es una señal fuerte. Los contrafactuales no son
   texto aleatorio.
2. **Cada semilla tiene firma propia.** Seed 999 (degenerada: 1 civ, 2 colapsos,
   K_reflex 6.0) es la más difícil de predecir (55 %, logloss 1,34); 31415 la más
   típica (70 %). Esto es lo que "trillones de combinaciones" debería significar en
   la conversación de producto: no son reetiquetados de la misma historia.
3. **El contexto de un evento basta.** Markov 2 sobreajusta y las variantes con eras
   o clases latentes no superan al Markov global (64,6 %). Solo la interpolación
   débil con Markov 2 aporta +0,4 puntos.

## Segundo modelo: detector de mundos

Clasificador softmax (regresión logística multinomial, descenso de gradiente puro)
sobre **ventanas de 2.000 eventos consecutivos**. 114 ventanas, 6 clases (semillas),
azar = 16,7 %.

### Corrección importante sobre el número anterior

El informe previo reportaba **62,9 %** con un único split 70/30. Al repetir con
**10 splits distintos**, ese modelo (frecuencias crudas, 45 features) da
**42,3 % ± 13,0 %** (min 20 %, max 60 %): el 62,9 % era un split afortunado, no una
medida confiable. Con solo 35 ventanas de test, un solo split no sirve.

### Modelo mejorado (final)

| variante | media 10 splits | std | min | max |
|---|---:|---:|---:|---:|
| frecuencia cruda, V=45 (anterior) | 42,3 % | 13,0 % | 20,0 % | 60,0 % |
| **log1p(f·1000), V=60 (final)** | **70,6 %** | **4,3 %** | 62,9 % | 80,0 % |
| sqrt(f), V=60 | 68,0 % | 4,6 % | 62,9 % | 77,1 % |
| log1p, V=60 + ensamble kNN | 68,9 % | 5,3 % | 57,1 % | 77,1 % |

- Ganancia real: **+28,3 puntos** sobre la media honesta del modelo anterior.
- La varianza cae de 13 % a 4,3 %: el modelo es estable, no depende del split.
- 4,2× el azar (16,7 %).
- Pesos, vocabulario y configuración exportados en `modelo_final.json`.

### Qué funcionó y qué no

- **Sí:** comprimir frecuencias con `log1p` y ampliar el vocabulario a 60 tipos.
  Las frecuencias crudas están dominadas por `tech_discovered` (45 % de eventos);
  el log equlibra los tipos raros que justamente discriminan entre mundos.
- **No:** bigramas de transición + posición temporal (62,5 %, sin ganancia).
- **No:** kNN (68,6 % con 5 splits, peor que logreg con 10).
- **No:** Naive Bayes (35 a 43 %, muy mal con features continuos).
- **No:** condicionar el predictor n gram por era (63,9 % vs 64,6 % global).
- **Marginal:** Markov 2 interpolado 65,0 % vs 64,6 % global (+0,4 pts).
- **Bug de fuga corregido:** un primer v2 daba 91,7 % porque guardaba la posición
  temporal en la ranura de la clase verdadera. Detectado, corregido y reportado.

La conclusión de producto se mantiene y se fortalece: los contrafactuales son
distinguibles. Un modelo simple llega al 70 % reconociendo el mundo de una ventana,
con 4× el azar y baja varianza.

## Límites (no disfrazar)

- Solo usa el **tipo** de evento. Ignora `coeffs`, años, civs y campos emergentes.
- 6 corridas es una muestra chica (114 ventanas para el clasificador): los números por
  semilla son indicativos, no robustos.
- No se probaron modelos profundos (no hay torch/sklearn instalados). Esto es un
  diagnóstico de estructura, no un benchmark de modelado.
- **No valida demanda.** Demuestra que los datos tienen señal; no que alguien los quiera.

Los scripts de experimento están en `%TEMP%/opencode/`: `mini_modelo.py`,
`leave_one_out.py`, `exp_clf5.py`, `exp_final.py`, `modelo_final.py`.
Modelo final exportado: `modelo_final.json`. Datos: `barrido_8m/`.
