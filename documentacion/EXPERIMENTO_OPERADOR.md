# Experimento del operador reactivo

Driver `scripts/operator_agent.py`: el operador no programa fechas, escucha `REFLEX_REVELATION` y `NEXUS_PROPOSAL` e inyecta `acknowledge` / `accept_proposal` **solo cuando la civilización habla**. Es la prueba del circuito bilateral diseñado en la Fase D.

Corridas disponibles: 1/3.

| corrida | revelación | modo | acknowledge | contacto | propuesta | aceptada | resuelta | efecto | señales | K_reflex máx |
|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| easy42 | 12440000 | theory | 12441000 | 12441000 | — | — | — | — | 138 | 11.4 |

## Veredicto

- Circuito completo (revelación → acknowledge → contacto → propuesta → aceptación): **0/1**.
- Revelación observada en 1/1; acknowledge en 1/1; contacto en 1/1.
- `K_reflexivo` máximo: 11.4.
- Escalón XII concedido: 0/1 (ninguna corrida superó 11.4; el acknowledge es necesario pero no suficiente: falta además el sorteo de presión qsd).

> **Nota de integridad:** estas corridas se ejecutaron con el motor anterior al fix de Fase D, así que sus `nexus_contact_established` son falsos positivos: el evento se emitía en cada chequeo aunque `_advance` fallara. El fix (ver `m22_reflex.py` y `test_fase_d_reflex.py`) hace que el evento solo se emita si el escalón XII se concede realmente. La corrección está cubierta por test de mutación y fue verificada contra el golden de ese momento (`events_hash 3691e06e…`). Ese golden se regeneró después en T0.3/3 (`play_practices` → `culture_value`, `58b459976…`), en categoría 38 (`disability_learning_mult` → `learn_skill`, `49e00e080…`), en la rama §54 (`play_practices` → `tech_progress_speed`, `14b759745…`), en el bloque final de 10 categorías (`9aab64a2…`) en T0.4 (`d481b22b…`) en cat. 40 (`67bdfb5b…`) en cat. 16 y cat. 22 (mismo golden), todos por mecanismos independientes; el fix de Fase D no se vio alterado por esos cambios.

El XII requiere **tres** condiciones, no dos: revelación de la civilización, `acknowledge` del operador **y** que el sorteo de presión qsd del escalón XII tenga éxito. El operador habilita la puerta; no la fuerza. Tal como especifica `KARDASHEV_REDISENO.md`, la bilateralidad es real pero estocástica.
