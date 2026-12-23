# NEXUS-1

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25423451.svg)](https://doi.org/10.5281/zenodo.25423451)
[![Licencia: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

[English](README.md) · **Español**

**NEXUS-CausalBench mide si un modelo de lenguaje razona sobre causas o toma atajos.** Genera mundos causales nuevos a partir de una semilla secreta, calcula la respuesta exacta de cada uno y mide cuánto sacan, en las mismas preguntas, reglas que no razonan causalmente.

## Qué mide

La versión 3.1 tiene 500 preguntas de opción múltiple, 100 por track. Responder al azar da 25%.

| Track | El modelo tiene que |
|---|---|
| 1 `qsd_sensitivity` | Elegir qué factor cambiar para acercar una probabilidad a un objetivo |
| 2 `scm_ate` | Calcular un efecto causal a partir de un grafo y una tabla, o decir que no se puede saber |
| 3 `scm_adjustment` | Elegir por qué variables ajustar, si alguno de los conjuntos ofrecidos sirve |
| 4 `observer_strategy` | Inferir la regla de un agente a partir de su conducta parcial y predecir su próxima acción |
| 5 `probe_pair` | Encontrar dos inhibidores ocultos con tres experimentos como máximo |

## Por qué confiar en un puntaje

- **Respuestas exactas.** Tests independientes recalculan desde el grafo las respuestas de los tracks 2 y 3.
- **Puntaje de los atajos conocido.** En 40 exámenes privados, la mejor regla que probamos promedió 43% en el track 2 y 25% en el track 3. En v3, reglas del mismo tipo sacaban 75% y 100%.
- **Exámenes privados.** Cada semilla secreta crea preguntas nuevas, y un hash publicado antes demuestra que el examen no se cambió después.

**Todavía no se evaluó ningún modelo en v3.1.** Límites y tabla completa de ataques: [especificación de v3.1](benchmark/NEXUS_V3_1.md) (en inglés).

## Inicio rápido

```bash
git clone https://github.com/rafarfafara/nexus-1 && cd nexus-1
pip install -r requirements.txt
python benchmark/nexus_v31.py --attack                  # puntaje de los atajos, sin API key
python benchmark/run_evals.py --run --provider gemini --model <modelo>   # requiere GEMINI_API_KEY
python benchmark/generar_examen_v3_privado.py --secret-seed <N> --assert-fresh
```

Las preguntas públicas incluyen las respuestas: usalas para desarrollo. Para cualquier puntaje que quieras informar, usá un examen privado.

## Más

- **Rompelo:** [reglas del bounty](BOUNTY.md) · **Enviá un modelo:** [guía del leaderboard](leaderboard/README.md)
- **Versiones anteriores:** [v3](benchmark/NEXUS_V3.md) y [v2.x](benchmark/PRUEBA_MAXIMA_V2.md) quedan congeladas, con los [resultados del piloto v2.2](benchmark/LEADERBOARD_V2_2.md). El paquete de PyPI y el dataset de Hugging Face todavía no incluyen v3.1.
- **El simulador:** este repositorio también contiene el simulador de civilizaciones NEXUS (Rust y Python), un track de red-teaming, trazas de entrenamiento y una demo web. Ver el [README técnico completo](documentacion/README_COMPLETO_ES.md), la [demo](https://rafarfafara.github.io/nexus-1/) y el [preprint](preprint/NEXUS-1_Preprint.pdf).

## Cita

Ver el bloque BibTeX en el [README en inglés](README.md#citation).
