# Muestra de contrafactuales, NEXUS 0

Esto no es un dataset de texto. Son **historias contrafactuales reproducibles** de un
sistema complejo: cada evento lleva el contexto que lo produjo (ancla empírica y
coeficientes de presión), y la misma semilla regenera exactamente el mismo mundo.

La pregunta que responde: *¿qué pasó, por qué pasó, y qué habría pasado con otra semilla, *

## Un evento real

Extraído sin editar de `barrido_8m_v2/events_seed_2026.json`:

```json
{
  "type": "cultural_field_formed",
  "year": 1000000,
  "description": "civ-1: cultural_field_formed",
  "data": {
    "civ_id": 1,
    "field": "leisure_patterns",
    "coeffs": {
      "a": 0.15,
      "f_ocio": 0.3,
      "f_terciario": 0.58,
      "f_pop": 1.1
    }
  }
}
```

Los coeficientes no son decorativos: `a=0.15` es `climate_migration_chance` de
`difficulty.py:125`, y los `f_*` son los factores de la presión. El sorteo usa
`state.rng.fork(salt=f"culture:{field}:{civ_id}:{year}")`, reproducible desde
la semilla. Ningún RNG global, ninguna salida opaca.

## Distribución entre contrafactuales

Catorce semillas, 8.000.000 años cada una, misma configuración:

| semilla | eventos | campos nuevos | cultural_field | eventos con coeffs | K_reflex máx |
|---:|---:|---:|---:|---:|---:|
| 11 | 31194 | 40 | 21 | 360 | 7.4 |
| 123 | 46584 | 39 | 21 | 673 | 10.4 |
| 13 | 28821 | 26 | 14 | 313 | 9.0 |
| 1618 | 25471 | 16 | 8 | 192 | 9.4 |
| 2024 | 35696 | 26 | 14 | 390 | 10.0 |
| 2025 | 17294 | 23 | 12 | 107 | 4.4 |
| 2026 | 45722 | 39 | 21 | 653 | 10.4 |
| 2718 | 46496 | 39 | 21 | 621 | 9.4 |
| 31415 | 51702 | 52 | 28 | 709 | 9.4 |
| 314159 | 47704 | 39 | 21 | 641 | 9.4 |
| 7 | 33398 | 26 | 14 | 350 | 7.4 |
| 777 | 29924 | 26 | 14 | 321 | 8.4 |
| 8080 | 54125 | 90 | 48 | 860 | 9.0 |
| 999 | 18660 | 15 | 8 | 120 | 6.0 |

El patrón importa más que los totales: cada aparato (justicia, política, educación,
información, género, experiencia) se articula **una vez por civilización**, y los
campos culturales aparecen a razón de ~7 por civilización. No es ruido de logging:
es estado con inercia y sorteo propio. La semilla 999 es el contrafactual degenerado
(1 civilización viva, 2 colapsos, K_reflex 6.0), prueba de que *no emerger* es un
resultado real, no un fallo.

## Cómo se reproduce

```
python scripts/sim_runner.py tests/config_sweep_999.toml \
  --checkpoint <temp>/sweep_v2_999.pkl --budget 2400 --stop-at 8000000
```

Misma semilla → mismos eventos, verificado con golden de doble corrida byte idéntica.

## Lo que NO es (importante)

- No compite en volumen: 17k a 54k eventos por corrida, 111,7 MB para las catorce.
- No es texto generado ni un modelo de lenguaje; el motor no usa LLM.
- No cubre todo: quedan subcategorías D0 deliberadas (género no modela identidad,
  experiencia no modela diseño). Está documentado en `PROFUNDIDAD.md`.
- El eje observador bilateral existe pero no se activó en estas catorce corridas.

## Límite técnico conocido

Una corrida de 40 M con seed 42 alcanzó 19,6 M en 11.030 s y murió al escribir el
checkpoint por disco lleno. La velocidad cayó de 1.777 a ~180 años/s al crecer a 107
civilizaciones: el motor se degrada sobrelinealmente. Hoy se pueden producir
contrafactuales de 8 M; los de 40 M necesitan resolver ese techo primero.

Detalle completo: `BARRIDO_SEMILLAS_8M.md`. Archivos: `barrido_8m_v2/`.
