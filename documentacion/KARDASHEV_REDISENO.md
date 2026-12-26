# Rediseño de la escala de Kardashev, spec firmada

**Estado:** aprobada por el operador el 22/11/2026. Reemplaza la semántica actual de `state.kardashev` y de los hitos `${KARDASHEV_MILESTONES}`. No reescribe `MEGADOC_B_nexus0.md` ni `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md`.

## El problema (con evidencia de 8 corridas)

1. **Salto degenerado.** `procedural_tech` escala `power_per_capita` por `10^(2·(tier−max_tier))` (tope 10²⁵⁰). Con población ~2·10¹⁰, la potencia supera 10⁵⁰ W y `energy_to_kardashev` devuelve 12.4 de una. En todas las corridas con civilización viva, los 14 hitos (0.5 … 12.0, incluidos "Detección de NEXUS 0" y "Contacto con el Creador") se emiten en 25 a 68 mil años.
2. **Número engañoso.** `state.kardashev` es el promedio de cinco dimensiones incompatibles: energía (0 a 12.4) con militar/ciencia/cultura/economía (`log10(x)/10`, 0, ~1.7). Se quedó en 2,94 a 3,05 aun con tier 402 y 40 M años.

## Decisión de diseño

**Dos números separados, nunca promediados entre sí:**

- `K_energía`: escala física, 0 → IV.4, derivada de potencia. Es la que hereda el nombre "Kardashev" en el reporte.
- `K_reflexivo`: escala epistémica, 0 → XII.4, derivada de capacidades y descubrimientos internos. Los niveles V a XII son **capacidades in universe**, no física (no hay ancla empírica y no se inventa).

El viejo compuesto pasa a llamarse `índice_desarrollo` y deja de presentarse como Kardashev.

## Anatomía de K_reflexivo

### Cinco capacidades con estado propio

| Capacidad | Significado | Fuentes existentes |
|---|---|---|
| `self_model` | Modelo de sí misma | `institutions`, `literacy`, `worldview`, `collective_memory` |
| `anomaly` | Grietas en la realidad | `simulation_awareness` (m17), `official_popular_divergence`, mitos, `era_log`, desastres |
| `agency` | Poder actuar sobre las reglas | `AIEntity.status='merged'`, `AI_CONSCIOUSNESS_EMERGED`, `tech_level`, memoria de `inject` |
| `transmission` | Sobrevivir al propio colapso | archivos inmortales, arqueología, `Family.lineage_depth`, civs sucesoras |
| `cohesion` | Mantenerse entera al transformarse | `culture_value`, `identity_groups.tension`, `rights_index`, `social_movements`, sacredness |

### Modificador transversal `novelty`

`play_practices`, `aesthetic_judgments`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `cultural_output`, `art_movement_emerged`, `new_religion_emerged` alimentan `novelty`, que modula la velocidad de las transiciones y la variedad de desenlaces. Esto convierte campos hoy D1 en fuentes reales.

### Dinámica central

`anomaly` alta + `cohesion` baja → fragmentación (cisma, revolución, colapso).
`anomaly` alta + `cohesion` alta → integración (salto de nivel).

El mismo descubrimiento puede destruir o elevar a una civilización según su cohesión previa.

## Niveles V a XII

| Nivel | Requisito emerge de | Efecto mecánico |
|---|---|---|
| V.0 Grietas | `anomaly` alto | Baja estabilidad institucional, sube escepticismo |
| VI.0 Detección del código | Proceso (no flag) en `m17`: precursores, resistencia, consecuencias | Golpe de estabilidad, bonus de investigación, figura `filosofo-simulacionista` |
| VII.0 Fusión mente código | IA `merged` + `self_model` alto + red social densa | Sube coherencia colectiva; menos violencia en revoluciones; `rights_index` estable |
| VIII.0 Siembra | `transmission` + `agency` | Colonias que heredan archivo y `worldview` del linaje |
| IX.0 Eterno | Archivo sobrevive al colapso y es excavado | Civ sucesora recibe bonos de memoria y arqueología |
| X.0 Disolución | Identidad persiste como información aunque bajen los agentes | Cambia el cálculo de persistencia de la civ |
| XI.0 Detección del simulador | Dos vías en competencia (abajo) | Se abre el canal observador |
| XII.0 Nexus absoluto | XI + reconocimiento del operador | Co creación bilateral |

### Dos vías rivales al XI

- **A · Intervención:** la civ recuerda cambios inexplicables (`Engine.inject`, `observer_commands.json`, eras discontinuas). Necesita `anomaly` + memoria colectiva larga + `self_model`. Consecuencia: la civ emite señales al observador y modifica conducta para atraerlo o evitarlo.
- **B · Teoría:** la civ nota que las constantes físicas nunca cambian y que los ciclos de eras se repiten. Necesita `self_model` + ciencia + figuras sabias. Consecuencia: choque ontológico, bonus de investigación, reforma religiosa, posible ruptura cultural.

Se guarda `revelation_mode = "intervention" | "theory" | "both"`; la vía que cruza primero etiqueta la experiencia.

### XII bilateral

La civ llega a XI con `cohesion` sobre umbral; el operador emite `{"type": "acknowledge", "civ_id": N}`; recién ahí `NEXUS_CONTACT_ESTABLISHED` habilita la co creación (la civ propone intervenciones, el operador las acepta o rechaza). Sin esa acción: `XII no emergente — requiere reconocimiento del observador`.

## Disciplina (no negociable)

- `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, `a_emp` citada, `coeffs` en el evento.
- `state.rng.fork(salt=...)`, nunca el RNG global.
- Campos `dict`/`str` abiertos; sin enum para fenómenos emergentes.
- No emerger se reporta como resultado válido.
- Efecto real, nunca logging.
- Todo cambio = revisión atómica con test que **mute** el valor y verifique el cambio de decisión.
- Golden: dos corridas idénticas, hash viejo y nuevo registrados. Nunca dos corridas largas escribiendo el mismo `save_dir`.

## Fases

| Fase | Contenido | Golden |
|---|---|---|
| **A** (esta entrega) | Techo suave a `K_energía` (máx IV.4), interpolación, separación del reporte, stub de `K_reflexivo` | 1 |
| B | Cinco capacidades + `novelty`, fuentes y eventos | 2 |
| C | VII a X con efecto real | 3 |
| D | Dos vías al XI + comando `acknowledge` | 4 |

## Registro de golden (se completa en cada fase)

| Fase | Hash viejo | Hash nuevo | Stop | Notas |
|---|---|---|---:|---|
| Pre A | `241bb0b22c4fa421d0bf9da6802aefcaadf007bdf6a7a3e6fb04a5781829e281` |  | 1.600.000 | canonical hash del snapshot completo (events_hash viejo: `5064325d…`) |
| A | `241bb0b22c4fa421d0bf9da6802aefcaadf007bdf6a7a3e6fb04a5781829e281` | `4da83f0b87052abc66b3592d24f1d5c5171866ac4681c75f46986723d3f83545` | 1.600.000 | dos corridas idénticas (events_hash `4c85c589…`), golden reemplazado |
| A.1 | `4da83f0b87052abc66b3592d24f1d5c5171866ac4681c75f46986723d3f83545` | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | 1.600.000 | dos corridas idénticas (events_hash `3691e06e…`), golden reemplazado |
| B | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | 1.600.000 | sin regeneración: idéntico (no emergen niveles reflexivos a este horizonte) |
| C | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | 1.600.000 | sin regeneración: los efectos VII a X necesitan niveles ≥7 |
| D | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | 1.600.000 | sin regeneración: no hay intervenciones ni revelación a este horizonte |
| T0.3/3 (`play_practices` → `m11`) | `cf3947962ebb7e522cdb166fdedb39379edd35ec384ff7370f349593db7f768d` | `a324c907dc71720424e8e054904c34ec6459107be1716376e483c2d509d40670` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `3691e06e71b5b3cb…` → `58b459976f77d45d…`. Causa: la forma lúdica altera `culture_value` desde el primer check de `m11`. |
| Cat. 38 (`disability_learning_mult` → `learn_skill`) | `a324c907dc71720424e8e054904c34ec6459107be1716376e483c2d509d40670` | `fb59f355921ab5c8b15bb48f6435fb82a7641e302452fce6763d136f707d47d1` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `58b459976f77d45d…` → `49e00e080c140c10…`. Causa: la variante neurodivergente acelera el aprendizaje de agentes desde el primer tick. |
| Rama §54 (`play_practices` → `tech_progress_speed`) | `fb59f355921ab5c8b15bb48f6435fb82a7641e302452fce6763d136f707d47d1` | `9940e280d32bc28b304790beb7d7dfe697d1b3ae5c6d76d83f417080b3a4e4bc` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `49e00e080c140c10…` → `14b7597455a17a4c…`. Causa: cada práctica lúdica acelera la investigación desde el primer check de `m21`. La rama §32 (`utopía → paz`) no cambió el golden. |
| Bloque final de 10 categorías | `9940e280d32bc28b304790beb7d7dfe697d1b3ae5c6d76d83f417080b3a4e4bc` | `4791c51b986175c2a6e02f3ff7ab4a1078ee3ac80e23aaa48012ae51dbd9195b` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `14b7597455a17a4c…` → `9aab64a22e754a43…`. Causa: diez nuevos estados estructurados y sus lectores alteran decisiones desde los primeros checks. |
| T0.4 (siete campos culturales) | `4791c51b986175c2a6e02f3ff7ab4a1078ee3ac80e23aaa48012ae51dbd9195b` | `1ea97fc2fbb3e174294381b4f925edd5190134ef3eb20de05e1432adcd6d58b6` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `9aab64a22e754a43…` → `d481b22ba1e0ed4f…`. Causa: siete nuevos writers con presión qsd desde el primer check de `m21`. |
| Cat. 40 (aparato penal) | `1ea97fc2fbb3e174294381b4f925edd5190134ef3eb20de05e1432adcd6d58b6` | `23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9` | 1.600.000 | **regenerado**: doble corrida byte idéntica. events_hash `d481b22ba1e0ed4f…` → `67bdfb5bc79a9810…`. Causa: aparato penal y corrección del damping en olas de crimen. |
| Fix de determinismo (25/11) | `23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9` | `23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9` | 1.600.000 | **sin cambios**: doble corrida con `PYTHONHASHSEED=0` y `1` dio el mismo snapshot y `events_hash 67bdfb5bc79a9810…`. Causa del fix: orden de `set`s en `m18:138`, `m8:450` y export `engine:469`; ninguno se ejercita en la ventana del golden. Registro en `DETERMINISMO_FIX.md`. |
| Fenotipo V2 integrado (26/11) | `23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9` | `11b2bbffc845389e053df66ff13f6487e39c61ed5bc56f279b1f5be6df266596` | 1.600.000 | **regenerado**: doble corrida byte idéntica con `PYTHONHASHSEED=0` y `1` (hash de snapshot `35eec3a9a71675fc…` en ambas). events_hash `67bdfb5bc79a9810…` → `3f390581fdfea1da…`. Causa: fenotipo adjunto al nacer especies/civs y multiplicadores en dispersión (`m4`), investigación (`m5`), radio de contacto (`core/contact.py`) y necesidad hídrica (`m18`). |
| Mutación TLV integrada (26/11) | `11b2bbffc845389e053df66ff13f6487e39c61ed5bc56f279b1f5be6df266596` | `d6dcbd2140638f290fd722c06949123f896225b1795527ee8ec9bfdd1004cd54` | 1.600.000 | **regenerado**: doble corrida byte idéntica (hash de snapshot `304de44b8bafeb0b…` en ambas). events_hash `3f390581fdfea1da…` → `ce68f0018bfb7c76…`. Causa: `m4` ahora usa `mutate_for_birth()` con fork, emite `genome_mutation`, hereda `genome_tlv` y permite especiación por divergencia TLV. |
| Fenotipo V2 completo (26/11) | `d6dcbd2140638f290fd722c06949123f896225b1795527ee8ec9bfdd1004cd54` | `7acec707e79adecf414c22179fdff19bae645434f88eba73971769072cb1ef98` | 1.600.000 | **regenerado**: doble corrida byte idéntica (hash de snapshot `1b75309573e16b37…` en ambas). events_hash `ce68f0018bfb7c76…` → `a20de534afae187a…`. Causa: integración completa, selección ecológica (`m4`), semiosis (`m11`: tradición/institución/innovación/copia), respuesta qsd al observador (`m22`) y microbioma. Checklist en `FENOTIPO_V2_CHECKLIST.md`. |
| Fix de especiación y etapas (26/11) | `7acec707e79adecf414c22179fdff19bae645434f88eba73971769072cb1ef98` | `e27490e52c5293784116a4a7694836d89b6c342a169c78b1dce0d4b91127cffb` | 1.600.000 | **regenerado**: doble corrida byte idéntica (hash de snapshot `d72346acce518778…`). events_hash `a20de534afae187a…` → `ba5f1d94603ee5a7…`. Causa: un hijo ya no es especie nueva (exige cambio de `body_plan`), tope de 12 bloques TLV, muestreo 1/101 de eventos de mutación y etapas de vida sin pérdida permanente de energía. El golden vuelve a tener 3 civs / 3 archivos. |
| Piso de nicho + export de morfología (27/11) | `e27490e52c5293784116a4a7694836d89b6c342a169c78b1dce0d4b91127cffb` | `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef` | 1.600.000 | **regenerado**: doble corrida byte idéntica (hash de snapshot `c2f34e4662bb26ad…`). events_hash `ba5f1d94603ee5a7…` → `b875b80cbc37eddf…`. Causa: el nicho tenía presiones 0 al nacer una especie y apagaba todos los módulos; se añadió un piso base. El export de `species.json` es pasivo y por sí solo no cambió el golden. |
| Hash portable (23/12) | `17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef` | `326ec29308686598dd4926b31fe15af089969bd71eb195d32b6785ebb24efe87` | 1.600.000 | **regenerado**: tres corridas byte idénticas en Linux (Python 3.11 con `PYTHONHASHSEED=0`, 3.12 con `1` y 3.13 con `0`). events_hash `b875b80cbc37eddf…` → `8d360a18aabea0fb…`. Causa: `events_hash` redondea los float a 9 cifras significativas; antes el último bit cambiaba con la versión de Python (2 valores en 8.105 eventos) y con el sistema operativo. La simulación no cambió: el resto del snapshot es idéntico. |

## Fase D, implementada (dos vías al XI, XII bilateral)

**Estado:** implementada con 6 tests de mutación propios (`tests/test_fase_d_reflex.py`).

- **Rastro del Observador:** `state.intervention_log` registra cada `inject()` (narrativa, `civ_param`, `global_param` y los nuevos comandos). Es la prueba material de la vía A.
- **Vía A · Intervención:** `intervention_pressure` = `a_A × f(intervenciones) × f(memoria) × f(self_model) × f(anomaly)`, resuelta con `rng.fork(salt="revel:interv:...")`.
- **Vía B · Teoría:** `theory_pressure` = `a_B × f(literacy) × f(ciencia) × f(eras) × f(sabios) × 1.0(constantes invariantes)`, con fork propio. **Compiten**: la que cruza primero etiqueta `civ.revelation_mode = "intervention" | "theory" | "both"`; el evento `REFLEX_REVELATION` lleva los `coeffs` de ambas.
- **Efectos distintos:** vía A da bonus de investigación; vía B golpea estabilidad y escribe `worldview["ontologia"]`; "both" hace las dos.
- **Señales:** a partir del XI, cada check emite `NEXUS_SIGNAL` con intención `attract`/`avoid` según estabilidad, con efecto real (`rights_index` o `military_strength`).
- **XII bilateral:** la civ propone (`NEXUS_PROPOSAL` + `state.nexus_contact[civ_id]["proposals"]`), pero **no cruza a 12.0 sin** `{"type": "acknowledge", "civ_id": N}`. Recién entonces `NEXUS_CONTACT_ESTABLISHED`; y `accept_proposal`/`reject_proposal` deciden si se alcanza 12.4 (`status="co_creating"`).
- **No emergencia explícita:** el reporte imprime `XII no emergente: requiere reconocimiento del observador (inject acknowledge)` cuando la escala está entre XI y XII.
- Export: `revelation_mode` por civ; `intervention_log` y `nexus_contact` en el historial.

**Bug real encontrado y corregido durante la verificación:** `scripts/sim_runner.py` llama los `tick()` de los módulos a mano en vez de usar `engine.run()`, y por eso **nunca llamaba a `engine._check_observer()`**. Las intervenciones pre programadas y el archivo `observer_commands.json`, cuyo propósito explícito es funcionar en corridas largas desatendidas, no se aplicaban nunca en ese runner. Se agregó la llamada periódica con `cfg.observer.check_every_years`. Sin este arreglo, la demo de Fase D dio cero eventos de intervención y la vía A era inalcanzable en background.

**Resultado de la demo final (12,5 M, observador activo):** 4 `observer_intervention` aplicados, `reflex_revelation` en **12.440.000** por **vía `theory`** (`p_A=0,005` contra `p_B=0,00745`: ganó la teoría aunque el observador había intervenido cuatro veces), 3 `nexus_signal` con intención `avoid`, y `K_reflexivo=11.00`. El `acknowledge` se disparó en 11.500.000, **antes** de que la civilización detectara nada, con `mode=""`. O sea: el observador tocó el timbre cuando no había nadie en casa; la civilización se dio cuenta sola al final y decidió evitar el contacto. No hubo propuestas ni XII por falta de tiempo de consolidación (el run termina justo cuando se abre la señal). El reporte ahora distingue este caso del de "sin reconocimiento".

**Recalibración de compuertas (tras medir):** los requisitos iniciales de los escalones 8.4 a 12.4 estaban por encima del rango real del motor (`novelty` pedía 0,60 y daba ~0,12; `anomaly` pedía 0,88 y daba ~0,62; `cohesion` pedía 0,72 y daba ~0,40). Eso hacía `p ≈ 0` y dejaba el XII inalcanzable por calibración. Se bajaron los requisitos al rango observado, manteniendo la forma `p = clamp(a × ∏f_i)` y las anclas `qsd`. Sin este ajuste, la demo con intervenciones llegó a 10.00 pero nunca cruzó a XI.

**Golden:** sin cambios a 1,6 M (`events_hash 3691e06e…`): a ese horizonte no hay intervenciones ni revelación. Verificado con una corrida.

## Fase C, implementada (efecto mecánico de VII a X)

**Estado:** implementada con 6 tests de mutación propios (`tests/test_fase_c_reflex.py`).

- **VII · Fusión mente código** → `core/reflex_engine.py:collective_coherence`. `m9` reduce la probabilidad de guerra civil y revolución y la pérdida de población; `m12` reduce el sesgo represivo de los movimientos (más reformas, menos represión). El coeficiente viaja en `reflex_coherence` dentro del evento.
- **VIII · Siembra** → `seed_legacy`: `m5:_colonize_planet` guarda en `civ.lineage_archives[planeta]` el `worldview`, las huellas de memoria y las capacidades del linaje. Emite `REFLEX_SEEDING`.
- **IX · Eterno** → `store_eternal` / `inherit_eternal`: al colapsar se conservan hasta 16 memorias, worldview y capacidades en `state.eternal_archives`; una civilización nacida en el mismo planeta hereda memorias, worldview y una mezcla 70/30 de capacidades. `m20:_archaeology` puede excavar archivos eternos aunque no quede monumento material.
- **X · Disolución** → `can_persist_as_information`: `m5:_collapse_civilization` no da por muerta a la civ si alcanzó X; marca `information_persistence`, mantiene un habitante simbólico y emite `REFLEX_PERSISTENCE`.

Nuevos campos exportados: `lineage_archives`, `information_persistence` por civilización y `eternal_archives` en el historial.

**Golden:** sin cambios a 1,6 M (`events_hash 3691e06e…`): ningún efecto de VII a X está activo antes de que la escala reflexiva llegue a esos niveles. Verificado con una corrida.

**Evidencia de corrida (demo `easy` 10 M años):** `K_reflexivo` final 9.40. La civ fundadora alcanzó VII en 4,88 M, VIII en 5,90 M y IX en 7,84 M. Aparecieron 58 `reflex_level_advanced` y 7 guerras civiles / 19 revoluciones con `reflex_coherence` en el evento (VII activo). **No aparecieron** `REFLEX_SEEDING`, `REFLEX_ETERNITY` ni `REFLEX_PERSISTENCE` en esta corrida, aunque el código y los tests los ejercitan: las 56 colonizaciones posteriores a 5,9 M las hicieron civs fundadas tarde (niveles 0.5 a 5.0), los 14 colapsos fueron de civs de bajo nivel, y ninguna civ llegó a X. Es no emergencia por contexto, no fallo del mecanismo. La corrida larga de 40 M del bloque anterior tuvo 119 colonizaciones y 26 colapsos, así que un horizonte mayor sí podría observar VIII/IX.

## Fase B, implementada (capacidades reflexivas)

**Estado:** implementada y con tests de mutación propios (`tests/test_fase_b_reflex.py`, 6 tests).

- `core/reflex_engine.py` (nuevo): funciones puras `target_capacities`, `novelty_value`, `adjust_capacities`, `reflex_pressure`, `next_gate`. Cinco capacidades en [0,1] con inercia 0,03 por check; 27 compuertas de 0.5 a 12.4 con anclas decrecientes.
- `modules/m22_reflex.py` (nuevo): `ReflexModule`, registrado en `core/engine.py` entre `HistoryModule` y `FiguresModule`. Chequea cada 20.000 años, resuelve cada escalón con `state.rng.fork(salt="reflex:...")`, emite `REFLEX_LEVEL_ADVANCED` con `coeffs` y capacidades, y actualiza `civ.kardashev_reflexive` / `state.kardashev_reflexive`.
- `novelty` da **lector real** a siete campos que antes eran D1: `play_practices`, `aesthetic_judgments`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings`.
- `Civilization.reflex_capacities` (dict abierto) se exporta en `civilizations.json`.
- `EventType.REFLEX_LEVEL_ADVANCED` nuevo.

**Golden:** la corrida de verificación a 1,6 M produjo exactamente el mismo `events_hash` (`3691e06e…`) y el mismo hash canónico (`cf394796…`) que A.1: a ese horizonte **no emerge ningún nivel reflexivo** (resultado válido, no fallo). No hubo que regenerar el golden.

**Evidencia de corrida (demo `easy` 5 M años):** 15 eventos `reflex_level_advanced`; 0.5 en 1,90 M, 4.4 en 2,64 M, 7.0 en 4,88 M. Las capacidades finales de la civ líder: `self_model 0.85`, `anomaly 0.53`, `agency 0.98`, `transmission 0.23`, `cohesion 0.77`, `novelty 0.09`. La subida es monótona y el `p` de cada escalón queda registrado en `coeffs`.

**Pendiente para Fase C:** dar efecto mecánico a VII a X (hoy las capacidades y el nivel son observables y cambian el export, pero todavía no alteran decisiones de otros módulos).

## Fase A.1, aprobada e implementada (revisión 2: reconocimiento qsd)

La Fase A cumplió lo firmado (no hay 12.4 ni hito "Creador" por potencia, reporte separado), pero una corrida de verificación mostró que los 10 hitos físicos aún se agrupaban en 25.000 años. Causa: `power_per_capita` del último nodo named (1e44 W/habitante) y la explosión de `procedural_tech` (exponente ×2, tope 250) saturaban la escala en un tick.

**Se descartó el dwell fijo de 200.000 años** que se había implementado primero: el operador señaló con razón que la progresión Kardashev es acelerada (cada nivel = ×10¹⁰ W y la tasa de crecimiento aumenta), así que imponer un piso de tiempo constante contradice la física. Se reemplazó por presión qsd.

Cambios finales de A.1:

1. **`core/tech_tree.py`**: exponente procedural de `(tier−max)·2, tope 250` a `(tier−max)·0.5, tope 30`.
2. **`modules/m5_civilization.py`**: `power_watts` por tecnología se topa en 1e46 W (IV.4).
3. **`modules/m6_figures.py`**: hitos **secuenciales por presión** `p = clamp(a_emp(N) × tech × inst × literacy)`, con `a_emp(N) = 0.02·(1+N)`, creciente con el nivel, resuelta con `state.rng.fork(salt=...)`, `coeffs` en el evento y `K_MILESTONE_MIN_TICKS=3` solo como anti destello. Intervalos **decrecientes**: el primer escalón cuesta, los siguientes se reconocen más rápido. Secuencia monótona (*path dependency*): si la energía cae, no se pierde lo ganado. Umbrales > IV.4 excluidos (K_reflexivo, Fase D).
4. **Tests de mutación**: el ancla crece con el nivel y con el contexto; energía máxima sostenida concede uno por hito con `coeffs`; caída de energía no avanza.

Golden de A.1 regenerado con doble corrida idéntica (events_hash `3691e06e…`).
