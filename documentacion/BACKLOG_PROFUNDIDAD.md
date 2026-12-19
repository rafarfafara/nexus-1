# BACKLOG de profundidad, de la auditoría al cableado

Este documento convierte `PROFUNDIDAD.md` en trabajo concreto. **No es un plan prometido**: es un inventario priorizado con el precio y el efecto esperado de cada cambio.

Regla de oro derivada de la campaña de corridas: **correr más años no sube un D1 a D3**. Los 8,3 M años confirmaron que los campos de `m21` emiten eventos y se exportan, pero ningún módulo los lee. Solo cablear código cambia el nivel.

## Estado actual (medido, 23/11/2026)

Verificado con `python verificar_profundidad.py`: 102 encabezados, 726 filas, cero inconsistencias de distribución por categoría.

|    | Subcategorías |
|---|---:|
| D0 Ausente | 243 |
| D1 Etiqueta | 122 |
| D2 Proxy | 114 |
| D3 Estructurado | 161 |
| D4 Acoplado | 86 |
| **D3+ total** | **268/726** (tras T0.1, T0.2, los diez lectores, cat. 38, bloque final, T0.4, cat. 40, cat. 16 y cat. 22) |
| Categorías con D3+ = 0 | 0 |

La auditoría inicial era D0 249 · D1 161 · D2 133 · D3 99 · D4 84 → D3+ 183/726 y 28 categorías en cero. El ascenso a 247 y 0 es efecto de cablear mecanismos, no de correr más años. Desglose: 183 → 198 (fases B/C) → 219 (reauditoría + T0.1/T0.2 + siete lectores) → 221 (T0.3/2) → 222 (T0.3/3) → 223 (cat. 38) → **247 (bloque final de 10 categorías, +24 filas)**. T0.3/1 y las ramas §32/§54 no movieron el recuento porque sus filas ya eran D3 por otras vías.

## Cómo se ordenó

1. **El mecanismo ya está escrito pero no se usa** (máximo retorno por línea cambiada).
2. **Un solo lector nuevo** puede mover varias subcategorías a la vez.
3. **El efecto debe ser mecánico**, no logging: el campo leído debe cambiar una decisión, un target o un multiplicador que el motor ya consume.
4. **Sin enum para fenómenos emergentes**: `dict`/`str` abiertos, pesos `qsd` calibrables en `core/difficulty.py`.
5. **Todo sorteo con `state.rng.fork(salt=...)`**, nunca el RNG global.
6. **Presión con la forma canónica** `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, con `a_emp` citada y `coeffs` en el evento.
7. **No emerger también es resultado**: no se fuerza que ocurra.

---

## T0, Cablear lo que ya existe (costo bajo, impacto alto)

### T0.1 · `core/game_theory.py` → decisiones reales (**CERRADO**)

- **Afecta:** TEORÍA DE JUEGOS (79), 0/5 → objetivo 3/5.
- **Código existente:** `payoffs`, `perceived_payoffs`, `softmax_weights` (funciones puras, 0 importadores). `perceived_payoffs` ya mezcla pago real con `KnownCivInfo.reliability` (`core/diplomacy.py:49,63-67`).
- **Cableado:** `m8.evaluate_war_option` y `m7._evaluate_trade_pair` pasan de comparar escalares a comparar `softmax_weights(perceived_payoffs(...))`. La percepción usa `reliability`, que ya decae con el tiempo desde el último contacto: la guerra pasa a depender de *lo que cada civ cree saber del otro*, no solo de su poder.
- **Ancla empírica:** frecuencias de guerra/diplomacia ya presentes en `core/difficulty.py:PARAM_RANGES`. No inventar matriz de pagos fija.
- **Efecto verificable:** con dos civs, mismo poder pero distinta `reliability`, la decisión de atacar debe cambiar. Test con mutación de `reliability` (no test de existencia de función).
- **Precio:** 1 archivo de core sin tocar + 2 call sites. **Riesgo:** medio (cambia decisiones → golden).

### T0.2 · `core/transport_engine.py` → flujo medible (**CERRADO**)

- **Afecta:** TRANSPORTE (66) 1/6 → 3/6; MIGRACIÓN (39) y COMERCIO (69) se benefician.
- **Código existente:** `coverage`, `measure_flow` (puros, 0 importadores). Hoy el motor solo tiene `contact_radius_deg`.
- **Cableado:** reemplazar el booleano `civs_in_contact` por un flujo continuo que module volumen de comercio (`m7:_process_trade`) y probabilidad de migración (`m18:_maybe_climate_migration`). La cobertura depende de tech, no de un Interruptor nuevo.
- **Ancla empírica:** distancia angular entre capitales y radio de contacto ya calculado.
- **Efecto verificable:** mismo par de civs, distinta tech de transporte → distinto volumen de comercio, no solo distinta probabilidad de "haber contacto".
- **Precio:** 3 call sites. **Riesgo:** medio.

### T0.3 · Dar lectores a los campos abiertos de `m21` (10/10 cerrado)

`m21` escribe 10 campos, emite evento y los exporta. Los diez tienen consumidor real: siete en `core/emergence_readers.py`, más `worldview["epistemologia"]` (→ pesos de `m5`), `future_imaginaries` (→ `research_allocation` en `m5`, §32) y `play_practices` (→ `culture_value` en `m11`, §54). Las dos **ramas de spec** también están cerradas: `utopía → peace_culture` (§32 → `m19`) y `play_practices → tech_progress_speed` (§54 → `m21`/`m5`).

**Tres cierres, tres resultados:** epistemología **+0** (filas ya D3 por Fase B), `future_imaginaries` **+2** (Prospectiva y Transhumanismo D1→D3), `play_practices` **+1** (JUEGOS de CULTURA D1→D3). El efecto depende del estado previo de cada fila, no del número de lectores. Medir siempre con `verificar_profundidad.py`. El tercer cierre además **regeneró el golden** (canonical `cf394796… → a324c907…`, events_hash `3691e06e… → 58b459976…`), registrado en `KARDASHEV_REDISENO.md`.

| Campo | Lector propuesto | Efecto mecánico concreto |
|---|---|---|
| `worldview["epistemologia"]` **(CERRADO)** | `m5:_select_next_research` | `auto` favorece tecnologías que cruzan categorías; `rule` favorece mayor `tier`; `chaos` favorece categorías poco exploradas. Ancla §24 `2e-2`. Test de mutación con RNG fijo. Recuento D3+ sin cambio (ya era D3 por Fase B). |
| `future_imaginaries` **(CERRADO)** | `m5:research_allocation` y `m19:peace_culture` | Colapso → `medicine`/`agriculture`, transhumanismo → `communication`/`materials`, eternidad → `communication` (+2 D3+); `utopía` → `peace_culture` en `m19` (reduce beligerancia en `m8`), sin cambio de recuento. |
| `ethos["normativa"]` | `m8:evaluate_war_option`, `m13:target_corruption` | `cuidado` reduce agresividad; `deontológica` reduce corrupción; `consecuencialista` la tolera más |
| `play_practices` **(CERRADO)** | `m11:_update_cultural_output` y `m5:tech_progress_speed` | Forma cambia arte/ocio en `culture_value` (+1 D3+); `play_research_multiplier` acumula `tech_progress_speed` en `m21` al emerger cada forma (sin cambio de recuento). Golden regenerado en ambas ramas. |
| `citizen_science` | `core/knowledge.py:literacy_research_multiplier` | `participation` eleva el peso de la masa en el research multiplier (hoy 0,1) |
| `commons_practices` | `m8:TECH_LEAKAGE_CHANCE` | gobernanza abierta multiplica fuga tecnológica, igual que ya hace `IP_REGIME_LEAKAGE_MULT` |
| `ledger_mode` | `m7:currency_value` y `m19` | modo institucional estabiliza moneda; modo emergente la vuelve más volátil |
| `shared_worlds` | `m16:media_reach` y `m11:borrow_vocabulary` | mundo fragmentado reduce convergencia cultural y alcance de medios |
| `sustainability_posture` | `m18:target_energy_mix`, `m15` adopción circular | `mitigacion` acelera mix limpio; `negacion` lo frena y sube emisiones |
| `behavioral_bias` | `m7:compute_market_price` | sesgo `anclaje` amortigua el cambio de precio; `marco` amplifica propaganda |

**Afecta (estado actual):** FILOSOFÍA 5/10 (el lector de epistemología reforzó evidencia, no subió nivel), FUTURO 6/8 (+2 medido), CULTURA 6/12 (+1 medido), JUEGOS 2/7, ÉTICA 1/8, CIENCIA CIUDADANA 1/5, OPEN SOURCE 1/5, BLOCKCHAIN 1/5, METAVERSO 1/5, ECONOMÍA DEL COMPORTAMIENTO 1/5, DESARROLLO SOSTENIBLE 2/5.
**Efecto medido:** 219/726 → **268/726**. Los cierres dieron +0, +2, +1, +1, +0, +0, +24, +8, +4, +5 y +4 según el estado previo de cada fila: no hay incremento plano por lector.
**Precio:** 10 lectores pequeños + parametros en `difficulty.py`.
**Riesgo:** alto para golden (muchas decisiones cambian a la vez) → conviene **commits/revisiones por campo**, no un único bloque.

### T0.3bis · Categoría 38 · Tipos (**CERRADO**)

`maybe_assign_disability` (`core/social.py:77-88`) calculaba fitness 0.85 a 0.97 **y** aprendizaje 1.05 a 1.25, pero solo el primero se aplicaba (`m4:187`). `disability_learning_mult` se guardaba y nadie lo leía: bug de cableado, no feature nueva. `disability_learning_modifier` lo conecta en `SocialSystem.learn_skill` (+1 D3+, 11 → 10 categorías en cero). Golden regenerado (`fb59f355…`).

**Lección para las 10 restantes:** la mayoría (55, 69, 71, 73, 75, 80, 95) **ya tiene lectores**; lo que falta es estructura interna para pasar de D2 (un escalar) a D3 (registro con dimensiones, regla de actualización y efecto). No basta con añadir otro consumidor. Las que sí tienen un campo escrito sin usar son 56, 81 y 96 (sin campo de género / información / experiencia). Priorizar estas tres antes que intentar "engordar" escalares existentes.

### T0.4 · Escritores para los siete campos que nunca se escriben (**CERRADO**)

`aesthetic_judgments`, `architectural_styles`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings`: **0 stores**, 1 load (export). Están en el JSON como promesa incumplida.

- **Afecta:** MODA 0/8, DEPORTE 0/8, OCIO 0/5, ESTÉTICA 0/7, ARTE 1/10, CONSUMO 0/6.
- **Mecanismo:** siete presiones nuevas en `m21`, mismas reglas (p = clamp(a·∏f), fork, evento, no emerger válido). Fuentes ya disponibles: `cultural_output`, `employment_rate`, `media_reach`, `literacy`, `institutions`, `class_shares`.
- **Efecto esperado:** ~+10 subcategorías D3+, siempre que además tengan lector (si no, quedan en D1 y no sirve).
- **Precio:** alto en líneas, bajo en dificultad conceptual. **Riesgo:** medio.

---

## T1, Acoplamientos nuevos (costo medio)

| Ítem | Afecta | Qué habría que hacer | Por qué no va antes |
|---|---|---|---|
| Vulcanismo / erosión / sismicidad | GEOLOGÍA 1/10 | `m1.tick()` dejó de ser `pass`; deriva de placas + clima de `m2` | módulo nuevo con acoplamiento circular m1↔m2; alto riesgo de orden de ejecución |
| Ríos / lagos / glaciares / agua subterránea | HIDROGRAFÍA 1/8 | acumulación por celda sobre `elevation` + `precipitation_map` (hoy muerto) | necesita reactivar mapas muertos y definir escala temporal |
| Cadenas tróficas / depredación / simbiosis | ECOLOGÍA 1/11 | grafo de especies con biomas de `m2` y energía de `m4` | cambia el fitness de todas las especies → golden completo |
| Jerarquía taxonómica | TAXONOMÍA 2/9 | dominio→reino→filo→… derivado de Hamming | es etiqueta derivada; sin efecto mecánico salvo que algo la lea |
| Sistemas corporales / percepción / locomoción | ANATOMÍA 4/10 | nuevos rasgos del genoma + costo energético | expande el genoma de 8 a N rasgos → rebuild de golden |
| Escuelas / currículo / evaluación | EDUCACIÓN 3/8 | instituciones con cohorts y credenciales | nueva entidad con estado propio |
| Policía / prisiones / penas | CRIMEN 1/7 | ya existe `crime_rate`; falta el aparato que lo ejecuta | nuevo subsistema |
| Elecciones / separación de poderes | POLÍTICA 4/10 | `Faction` → competencia electoral con `rng.fork` | cambia `_update_government` |

---

## T2, Cerrados / fuera de alcance

| Ítem | Decisión | Razón |
|---|---|---|
| **A6** (refactor de densidad por celda en `m4`) | **Cerrado, no ejecutar** | Profile: `EvolutionModule` 99,6 % del runtime, pero interacción social solo 7 %; costos reales `_reproduce` 31 %, `get_behavioral_modifiers` 22 %, RNG 19 %, `decode_traits` 11 %. A6 cambia orden RNG por ≤13 % del problema. |
| **A10** (panel con árbitro) | **Fuera de alcance** | Es proceso, no producto: no cambia ninguna categoría ni ningún número del motor. |
| **Correr a 4.000 M años** | **No justificado** | La campaña verificó que todo lo observable aparece antes de 50 M; el compuesto de Kardashev no escala con tiempo. |

---

## Pendiente descubierto el 25/11/2026 (no ejecutado)

Tras el fix de determinismo y la regeneración v2 quedan cuatro frentes:

1. **T1 (arriba) sigue sin tocar.** Vulcanismo, hidrografía, cadenas tróficas,
   taxonomía, anatomía, escuelas y elecciones son mejoras reales de profundidad,
   pero cambian decisiones: exigen regenerar golden (doble corrida + hashes) y
   luego todo el dataset v2, los modelos, la demo y el paper. Se ejecutan como
   **un lote**, no de a una, para no regenerar los datos dos veces.
2. **Evento ausente para civilizaciones nativas por contacto.** `m5:272` las
   crea y cuenta, pero no emite `civilization_born` (ese evento solo lo emite la
   fundación en `m5:452`). Explicado en `PAPER_NEXUS0.md` §4.6. Añadir el evento
   mejoraría la trazabilidad pero cambiaría el golden: va en el mismo lote que T1.
3. **Corridas largas:** seed 8080 a 16 M y seed 42 a 40 M en curso con el motor
   corregido. Si terminan, se archivan y se reportan; si no, se documenta el fallo.
4. **Decisión de producto/licencia:** externa al motor. No se publicó ni subió nada.

## Política de cambios (no negociable)

1. Un cambio = una revision; nunca varios mecanismos a la vez.
2. Test que **mute** el campo o coeficiente y verifique el cambio de decisión. Los tests de "existe la función" no cuentan.
3. Golden solo se regenera con **dos corridas idénticas** y se registran hash viejo y nuevo.
4. Nunca dos corridas largas escribiendo el mismo `save_dir`/golden en paralelo.
5. `MEGADOC_B_nexus0.md` y `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md` no se reescriben.

## Efecto agregado estimado

| Escenario | D3+ | Delta | Naturaleza |
|---|---:|---:|---|
| Auditoría inicial | 183/726 |  | medido |
| + T0.1 + T0.2 + 7 lectores | 219/726 | +36 | medido |
| + T0.3/1 epistemología + T0.3/2 `future_imaginaries` + T0.3/3 `play_practices` | 222/726 | +3 | medido |
| + cat. 38 `disability_learning_mult` (**estado actual**) | **223/726** | +1 | **medido** |
| + ramas `utopía → peace_culture` (§32) y `tech_progress_speed` (§54) | 223/726 | 0 | medido: ambas filas ya eran D3 |
| + bloque final de 10 categorías | 247/726 | +24 | medido |
| + T0.4 (7 escritores) | 255/726 | +8 | medido |
| + cat. 40 aparato penal | 259/726 | +4 | medido |
| + cat. 16 instituciones políticas | 264/726 | +5 | medido |
| + cat. 22 sistema educativo (**estado actual**) | **268/726** | +4 | **medido** |
| + T1 completo | ~290/726 | +45 | estimado |

Solo las dos primeras filas están **medidas** con el parser de `PROFUNDIDAD.md`. El resto son estimaciones de **recuento de mecanismos**, no de calidad ni de "potencial desarrollado", y deben recalcularse con el mismo parser antes de citarse como dato.
