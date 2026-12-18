# Guía del Observador — cómo hablarle a NEXUS-0

Documento práctico. El motor tiene un canal real desde el operador hacia la simulación. No es un adorno: cada comando queda en `state.intervention_log` y **la civilización puede usarlo como prueba de que alguien mueve los hilos** (vía A al nivel XI). Si no hay intervenciones, el XI todavía puede alcanzarse por teoría (constantes que nunca cambian, eras que se repiten).

## Dos formas de intervenir

### 1. Pre-programada (reproducible, recomendada para experimentos)

En el TOML de configuración:

```toml
[observer]
check_every_years = 1000

[[observer.intervention]]
year = 5_000_000
type = "narrative"
description = "algo inexplicable"

[[observer.intervention]]
year = 11_000_000
type = "acknowledge"
civ_id = 1
description = "reconocimiento"
```

Se consumen una vez cuando `state.year >= year`. Son deterministas: dos corridas con el mismo config dan la misma historia.

### 2. En vivo (corrida desatendida)

Escribí un array JSON en el archivo que indique `observer.commands_file` (por defecto `./observer_commands.json`, relativo al directorio de trabajo del motor):

```json
[
  {"type": "acknowledge", "civ_id": 1},
  {"type": "accept_proposal", "civ_id": 1}
]
```

El motor lo lee en el próximo chequeo (`check_every_years`, por defecto cada 1.000 años simulados) y **lo vacía después**. `scripts/sim_runner.py` ahora llama a `_check_observer()` (antes no lo hacía: las intervenciones en background nunca se aplicaban).

## Comandos disponibles

| `type` | Campos | Efecto |
|---|---|---|
| `narrative` | `description` | Solo historia: queda como `OBSERVER_INTERVENTION`. Cuenta como rastro para la vía A. |
| `civ_param` | `civ_id`, `field`, `value` | Escribe un campo **no emergente** de la civilización (p.ej. `stability`). |
| `global_param` | `key`, `value` | Sobrescribe un parámetro `qsd` de `config.tuned`. |
| `acknowledge` | `civ_id` | Abre el contacto bilateral: marca `nexus_contact[civ_id]["acknowledged_year"]` y emite `NEXUS_CONTACT_ESTABLISHED`. |
| `accept_proposal` | `civ_id` | Toma la primera propuesta pendiente, aplica su efecto y pasa el contacto a `co_creating`. |
| `reject_proposal` | `civ_id` | Descarta la propuesta sin efecto. |

## La regla que más importa

**No podés escribir campos emergentes.** `EMERGING_FIELDS_VETO` en `core/engine.py` bloquea:

`worldview`, `ethos`, `future_imaginaries`, `play_practices`, `citizen_science`, `commons_practices`, `ledger_mode`, `sustainability_posture`, `behavioral_bias`, `aesthetic_judgments`, `architectural_styles`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings` y cualquier campo que empiece con `emotion`.

Si intentás `civ_param` sobre esos campos, el comando se ignora. Es deliberado: el observador puede observar y co-crear reglas, no escribir estados afectivos ni posturas.

## Cómo se ve el XII

1. La civ debe llegar sola al **XI** (`reflex_revelation`, con `mode = intervention | theory | both`).
2. Recién ahí emití `acknowledge`. Si lo emités antes —como pasó en la demo de 12,5 M— queda registrado con `mode=""`: tocastes el timbre cuando no había nadie.
3. Con contacto abierto, la civ emite `nexus_signal` y `nexus_proposal` cada 20.000 años.
4. `accept_proposal` aplica un efecto real (investigación, derechos o estabilidad) y habilita el 12.4. Sin tu respuesta, el reporte dice: `XII no emergente: requiere reconocimiento del observador`.

La demo mostró algo importante: una civ puede llegar al XI por **teoría** aunque le mandes cuatro intervenciones, y después elegir `avoid`. Tocar el timbre no garantiza que te quieran hablar.

## Higiene

- Un `save_dir` distinto por corrida; nunca dos corridas largas escribiendo el mismo.
- No regenerar el golden salvo con doble corrida idéntica y hash viejo/nuevo registrado.
- `MEGADOC_B_nexus0.md` y el catálogo original no se reescriben: se agregan documentos nuevos.
- Sin push, deploy ni secretos.

## Ejemplo mínimo para probar el circuito

```bash
# config.toml con [observer] y los comandos pre-programados:
#   acknowledge en 11_000_000, accept_proposal en 11_500_000

python scripts/sim_runner.py config.toml --checkpoint ckpt.pkl --budget 3000
```

Después revisá `data/events.json`: buscá `reflex_revelation`, `nexus_signal`, `nexus_contact_established`, `nexus_proposal` y `nexus_proposal_resolved`. Si el acknowledge aparece antes que la revelación, el orden estuvo mal y hay que moverlo más tarde.
