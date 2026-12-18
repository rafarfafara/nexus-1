# Evidencia multicorrida — qué cambia entre semillas, dificultades y horizontes

Complemento empírico de `PROFUNDIDAD.md` y `CORRIDA_AUDITORIA_8M.md`. Campaña de 7 corridas, **3 h 41 min** de cómputo, Sin tocar el motor, los tests ni el golden.

## Diseño de la campaña

| Corrida | Dificultad | Seed | Horizonte | Minutos | ¿Exportó? |
|---|---|---:|---:|---:|---|
| seed7 | qsd | 7 | 4,8 M | 18,5 | sí |
| seed123 | qsd | 123 | 4,8 M | 6,5 | sí |
| seed2026 | qsd | 2026 | 4,8 M | 20,3 | sí (**0 civilizaciones**) |
| easy | easy | 42 | 5 M | 13,4 | sí |
| realistic | realistic | 42 | 5 M | 8,0 | sí |
| hard | hard | 42 | 5 M | 4,3 | sí |
| long50m | qsd | 42 | 50 M | ~150 (en curso) | ver sección final |
| audit_8m (anterior) | qsd | 42 | 8,345.100 | 28,3 | sí |

Todas con `config.toml` del proyecto; el único cambio fue `stop_at`, `seed` o `difficulty`, más `save_dir` aislado.

## Hallazgo 1 — la emergencia civilizacional no es un año, es una distribución

| Corrida | 1.ª civilización | Hito K 0.5 | Hito K 12.0 | Ventana de todos los hitos | K compuesto final | K energía | Tier final |
|---|---:|---:|---:|---:|---:|---:|---:|
| seed7 | 1,50 M | 1,532 M | 1,592 M | 60.000 años | 2,990 | 12,4 | 50,1 |
| seed123 | 1,00 M | 1,026 M | 1,094 M | 68.000 años | 2,958 | 12,4 | 21,9 |
| seed2026 | **nunca** | — | — | — | 0,000 | 0 | 0 |
| easy | 1,50 M | 1,544 M | 1,569 M | 25.000 años | 2,955 | 12,4 | 12,4 |
| realistic | 3,50 M | 3,529 M | 3,576 M | 47.000 años | 2,945 | 12,4 | 12,4 |
| hard | 4,50 M | — | — | — | 0,144 | 0 | 0,2 |
| audit_8m | 4,50 M | 4,538 M | 4,570 M | 32.000 años | 2,990 | 12,4 | 49,2 |

- Con la misma dificultad `qsd`, la primera civilización aparece entre **1,0 M y 4,5 M**, y con el seed 2026 **no aparece en 4,8 M** pese a tener 1 especie y ~11.000 agentes con aprendizaje activo (7.295 `agent_learned`).
- La dificultad desplaza el año: `easy` 1,5 M · `realistic` 3,5 M · `hard` 4,5 M (y en `hard` la civ nace y colapsa de inmediato, con solo 2 tecnologías).
- Mi estimación anterior de "4,5 M es lo normal" era **una observación de un seed**, no una propiedad del modelo. La frase correcta es: *con seed 42/qsd ocurre a 4,5 M; con otros seeds puede ocurrir a 1 M o no ocurrir*.

## Hallazgo 2 — el salto a Kardashev 12.4 es universal y degenerado

En **todas** las corridas donde la civilización sobrevive:

- `kardashev_energy` llega a **12.4** ("Nexus absoluto").
- Los 14 hitos (0.5 → 12.0, incluidos "Detección de NEXUS-0" y "Contacto con el Creador") se emiten en una ventana de **25.000 a 68.000 años**.
- El **compuesto queda entre 2,945 y 2,990** sin importar si el tier final es 12,4 o 50,1.

Esto descarta dos hipótesis: (a) que el salto fuera artefacto del config acelerado del laboratorio, y (b) que más tiempo o más tecnología hicieran subir el compuesto. Es un techo estructural de `energy_to_kardashev` (devuelve 12.4 si `power_w > 1e50`) combinado con dimensiones `log10(x)/10` en `m6._update_kardashev`.

## Hallazgo 3 — la riqueza de eventos depende del seed, no del horizonte

| Evento | seed42 @8,3 M | seed123 @4,8 M | realistic @5 M | seed2026 @4,8 M |
|---|---:|---:|---:|---:|
| guerras civiles | 4 | 9 | 0 | 0 |
| revoluciones | 2 | 6 | 0 | 0 |
| cisma religioso | 12 | 36 | 1 | 0 |
| nueva religión | 105 | 167 | 11 | 0 |
| ciberataques | 16 | 40 | 0 | 0 |
| derechos expandidos | 6 | 26 | 0 | 0 |
| `language_diverged` | 0 | **2** | 0 | 0 |
| `war_crime_tribunal` | 0 | 0 | **1** | 0 |
| `open_commons_formed` | 0 | 0 | **1** | 0 |
| `economic_crisis` | 0 | 0 | **1** | 0 |
| `fundamentalism_rose` | 0 | **1** | 0 | 0 |

Corolario importante: la lista de "no emergencia" de `CORRIDA_AUDITORIA_8M.md` **no es estructural**. Esos eventos sí ocurren con otra semilla o dificultad. Lo que sí es estructural es que **ningún evento de MODA, DEPORTE, OCIO, ESTÉTICA ni FILOSOFÍA cambia el estado**: los campos de `m21` se emiten en todas las corridas con civilización y siguen sin lector.

## Hallazgo 4 — los niveles D no cambian

Ninguna corrida agregó un lector nuevo a un campo. Por lo tanto:

- `PROFUNDIDAD.md` mantiene sus 726 filas. La distribución original era D0 249 / D1 161 / D2 133 / D3 99 / D4 84; tras las fases A–D del rediseño de Kardashev pasó a D0 249 / D1 142 / D2 129 / D3 120 / D4 86 (D3+ 206/726), y tras los lectores de campos emergentes y `transport_engine` a D0 247 / D1 133 / D2 127 / D3 133 / D4 86 (D3+ 219/726).
- Lo que cambia es la **confianza observacional**: un mismo nivel D3 puede estar confirmado en 5 corridas (difusión de creencias) o solo en 1 (tribunal de crímenes de guerra, commons abiertos).
- Propuesta: anotar en futuras revisiones `D3[c=5/6]` donde `c` = corridas con civilización donde el evento se observó. Nunca convertir `c` en un porcentaje de profundidad.

## Lo que esto le cuesta al proyecto

| Pregunta | Respuesta con 1 corrida | Respuesta con 6 corridas |
|---|---|---|
| ¿A qué año emerge la civilización? | 4,5 M | 1,0–4,5 M; a veces nunca |
| ¿Se alcanza Kardashev 12? | sí, a 4,57 M | sí, siempre, en 25–68 mil años |
| ¿Sube el compuesto? | no | no, en ningún seed/tier/dificultad |
| ¿Aparece crisis/tribunal/commons? | no | sí, bajo `realistic` |
| ¿Es fiable un "no ocurrió"? | parecía estructural | depende de seed y config |

**Conclusión operativa:** para afirmar no-emergencia hace falta al menos una barrido de 3 semillas; una sola corrida solo describe esa historia. El backlog (`BACKLOG_PROFUNDIDAD.md`) no cambia: el trabajo sigue siendo cablear lectores, no correr más años.

## Nota sobre el horizonte largo (transparencia operativa)

La reanudación hacia 50 M se interrumpió por un timeout externo del tool a los 7.200 s, cuando la simulación iba en **49,5 M años** (log: 54 civs totales, agentes estables en ~11.100).Como `sim_runner.py` solo escribe el checkpoint al terminar la tanda, el estado recuperable sigue siendo el de 35,445 M; los 2 h de reloj invertidos no produjeron export.

Decisión: no reintentar 50 M (costaría otras 2 h y excedería el presupuesto). Se reanuda desde 35,445 M hasta **40 M** para exportar y analizar la ventana 8,3 M → 40 M, que responde la pregunta de fondo con 5× el horizonte original.

**Lo que el log parcial ya muestra sin export:** el número de civilizaciones crece de 3 (a 8,3 M) a 29 (a 35,4 M) y 54 (a 49,5 M), mientras los agentes vivos se mantienen en ~11.100. Es decir, el motor sigue generando civilizaciones nuevas a escalas de decenas de millones de años; lo que no sabemos aún es si aparecen **tipos de evento nuevos** o si el compuesto de Kardashev se mueve. Eso lo cierra el export a 40 M.

## Cierre: la ventana 8,3 M → 40 M (export real)

La corrida larga se exportó finalmente a **40 M años** (reanudada desde 35,445 M; 1.887 s; 43 civs totales, 17 vivas). El análisis completo está en `VENTANA_40M.md`.

| Métrica | 8,3 M | 40 M |
|---|---:|---:|
| Eventos | 27.761 | 400.877 |
| Civilizaciones | 3 | 43 |
| Especies totales / vivas / extintas | 16 / 7 / 7 | 21.788 / 550 / 21.236 |
| Eras clasificadas | 8 | 39 |
| K energía / compuesto | 12,4 / 2,9903 | 12,4 / 3,0460 |
| Tier tecnológico | 49,2 | 402,7 |

**Aparecen 11 tipos de evento nuevos después de 8,3 M:** `disarmament` (12,82 M), `fundamentalism_rose` (8,44 M), `open_commons_formed` (8,62 M), `language_diverged` (13,64 M), `territory_claimed` (25,5 M), `natural_disaster` (25,72 M), `war_crime_tribunal` (27,14 M), `peace_culture_milestone` (28,65 M), `technology_transfer` (29,52 M), `economic_crisis` (30,14 M), `religious_conversion` (37,02 M).

Esto corrige dos afirmaciones mías anteriores:

1. ~~"Con 8,3 M está todo lo observable"~~ → falso. Cuatro mecanismos que la auditoría había evaluado solo por código (desarme, tribunal, commons, divergencia lingüística) recién se observan entre 8 M y 27 M.
2. ~~"No hace falta ir más allá de 8 M"~~ → falso para ecología: la especiación/extinción masiva recién arranca a largo plazo (21.236 extinciones a 40 M contra 7 a 8 M).

Lo que **sí** se mantiene: el compuesto de Kardashev no escala (2,9903 → 3,0460 en 31,7 M años aunque el tier pase de 49 a 402). Es un techo de la fórmula.

**Regla de muestreo resultante:** para declarar no-emergencia hace falta (a) ≥3 semillas, (b) ≥3 dificultades y (c) horizonte ≥30 M. Una sola corrida a 8 M describe una historia, no el espacio de posibilidades.

**Los niveles D no cambian.** Ninguna corrida agregó lectores: los campos de `m21` siguen emitiéndose sin consecuencia (805 `worldview_articulated`, 600 `ethos_codified`, 448 `future_imaginary_formed`, 1.159 `game_practice_emerged`, 1.465 `citizen_science_emerged`, 203 `behavioral_bias_acted` a 40 M). El trabajo pendiente sigue siendo el del `BACKLOG_PROFUNDIDAD.md`.
