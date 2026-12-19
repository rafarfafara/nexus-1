# NEXUS 0, Comprensión profunda del proyecto

*Documento de trabajo previo al subsistema de emociones. Generado tras lectura íntegra de los 9 documentos, de los 70 archivos `.py` de la versión de 19 módulos, de la versión avanzada `nexus0_memoria` (incluidos sus 45 tests), del catálogo de 101 categorías y de los 13 JSON exportados.*

---

## 0. La tesis, en tus términos

> **No se le dice a un planeta, a una civilización ni a una figura qué debe pasar. Se le dan las reglas y la capacidad de que pasen todas las cosas que podrían pasar.**

Eso es NEXUS 0. El sistema no tiene una historia que contar: tiene un **espacio de posibilidades** y un mecanismo para recorrerlo. Lo que ocurre, un océano al 69%, una especie que se extingue a los 19.000 años, un imperio que nace de una tribu, un tirano, un mito, una ciudad abandonment, es **resultado de reglas actuando sobre un estado**, nunca una escena escrita de antemano.

La frase rectora del `README.md:6-8`:

> *"Filosofía: se definen las **reglas**. Todo lo demás surge desde el primer agente. Nada de civilizaciones, religiones o arquetipos predefinidos, el sistema los inventa."*

Y su formulación más radical, en `MEGADOC_B_nexus0.md:1869`:

> *"'qsd' (que se defina): Si no sabés la respuesta, el sistema generará TODAS las posibilidades con probabilidades y definiciones."*

Con dos consecuencias que definen todo lo demás:

- **El objetivo es el enmarañamiento, no la respuesta correcta** (`MEGADOC_B:1870-1871`): *"No hay respuestas correctas. Solo hay respuestas que generan más simulación."*
- **Lo que no pasa también es un resultado**: *"un mundo sin mitos es un resultado válido y se reporta como tal; el sistema no fuerza la sacralización"* (`NEXUS0_CATEGORIAS:12823`; `m20_memory.py:296-297`).

Esta es la lente con la que hay que leer cada archivo: **¿esto define una regla o impone un resultado, **

---

## 1. `qsd`: el mecanismo operativo de la filosofía

`qsd` = **"que se define"**. Es tres cosas a la vez:

1. **Valor de configuración** (`config.toml:2`): *"Valores 'qsd' = que se define: el sistema elige según probabilidades"*. Aplica a `metabolism`, `dominant_belief`, `tech_speed`.
2. **Modo de dificultad** (`core/difficulty.py:144-162`): cada parámetro se sortea **independientemente** dentro de un rango plausible con el RNG determinista. Mismo seed → mismos valores; distinto seed → historia distinta.
3. **Epistemología de diseño**: en la spec de 101 categorías, la respuesta canónica es *"cada civilización pesa las variantes según su propio contexto (tecnología, gobierno, cultura, historia de contacto), **no hay un valor fijo para todas**"* (ej. `NEXUS0_CATEGORIAS:8629`).

El protocolo completo está en el **Apéndice A** (`NEXUS0_CATEGORIAS:28814-28838`):

1. Generar espacio de posibilidades (variantes conocidas + especulativas).
2. Asignar probabilidades (evidencia física, convergencia evolutiva o contingencia histórica).
3. Definir parámetros (rangos, distribuciones, umbrales críticos).
4. Conectar con otras categorías.
5. Generar 3 a 5 preguntas derivadas por variante.

**Y una precisión importante**: hay dos implementaciones de qsd. La rica (categorías 0 a 15, escrita en detalle, decisiones `fijo`/`qsd`/`híbrido`/`emergente según modo`/`PROHIBIDA`) y la de plantilla (categorías 16 a 30 y 32 a 101), que repite las mismas tres variantes y probabilidades (0.35/0.35/0.30, 0.40/0.35/0.25, etc.) para casi todo. La plantilla es andamiaje, no filosofía aplicada: la filosofía real está en los **sorteos** y en los **campos abiertos** del código.

**qsd no es libertad absoluta**: los rangos están preescritos en `core/difficulty.py:24-139` (~60 parámetros). La emergencia ocurre *dentro* de un espacio de posibilidades diseñado. Eso no contradice la idea, es exactamente "dar capacidad" en vez de "imponer resultado", pero conviene no romanticizarlo.

---

## 2. Arquitectura: cómo se materializa

| Elemento | Implementación | Función filosófica |
|---|---|---|
| **`SimState`** | `core/state.py:25-99` (versión 19 mod); `67-71` (versión memoria) | El único estado compartido. Contenedores **vacíos** al arrancar: `civilizations`, `figures`, `beliefs`, `technologies`, etc. Los IDs salen de `next_id()`. Nada se precarga. |
| **`EventBus`** | `core/events.py:16-53` | Los módulos no se llaman entre sí: publican hitos y reaccionan. *"La lista completa de eventos ES la historia emergente del mundo"* (`MEGADOC_B:622-637`). `emit()` es síncrono y tolerante a fallos. |
| **`Rng`** | `core/rng.py:1-155` | SplitMix64 para tiradas rápidas + SHA 256 en `fork(salt)`. Misma semilla → árbol de forks idéntico → historia byte a byte idéntica. `fork()` es el contrato sagrado: cada rama (reproducción, idioma, fundador, IA) es independiente del stream global. |
| **`Module`** | `modules/base.py:17-34` | `setup(state)` una vez, `tick(state, dt_years)` por paso. Comunicación solo por `SimState` + `EventBus`. |
| **Orden de módulos** | `core/engine.py:75-95` | No es numérico: M1→M2→M3→M4→M5→M7→M8→M9→M12→M13→M14→M15→M16→M19→M11→M10→M18→M17→M6. Cultura va *después* de sociedad/ley/tecnología; historia antes de figuras. |
| **Campos abiertos** | `core/types.py:1567-1570` (MEGADOC) | *"No queremos predefinir qué puede surgir"*: gobierno, creencia, arquetipo y kind son `str` libre / `dict`, **no enums**. El `EventType` Enum es solo para hitos estructurales (*"lo que PASA, no lo que ES"*). |
| **Observador** | `core/engine.py:155-235` | `inject()` puede forzar parámetros (**la excepción explícita** a la no intervención). Escala Kardashev extendida con niveles VIII XII: "Observación externa", "Intervención controlada (Modo Dios)", "co creación", "EL CREADOR (RAFA)" (`core/kardashev_extended.py:71-105`). |

---

## 3. Dos versiones del código (y por qué importa)

|    | `extracted\nexus0` | `nexus0_memoria` |
|---|---|---|
| Módulos | 19 (`m1_planet` … `m19_security`) | 20 (`m20_memory.py`) |
| Motores |  | `core/memory_engine.py`, `core/belief_engine.py` |
| Estado |  | `memory_archives`, `belief_archives` por civ (`core/state.py:67-71`) |
| Eventos | 44 tipos, 6 huérfanos | +7 eventos de memoria/fe |
| Tests | 0 | 45 (incluye golden SHA 256) |
| Salidas | 13 JSON | + `memory.json`, `beliefs.json` |

**La versión avanzada es la fuente de verdad para emociones.** Los JSON y el README extraídos corresponden a la versión anterior.

Y tres desajustes documentales que hay que conocer para no guiarse mal:

- El **README quedó en 6 módulos** (`MEGADOC_B:3164-3176`) aunque el código tiene 19/20.
- El **MEGA_DOCUMENTATION describe otro proyecto**: `config.yaml`, `requirements.txt`, `git clone .../rc-neo`, Python 3.9 + numpy obligatorio (`MEGADOC_B:3012-3037`) vs `config.toml`, `main.py`, stdlib puro 3.11+ (`MEGADOC_B:3150-3151`).
- El catálogo **`_v2fuentes.md` no añade fuentes: las quita**. Es una regeneración degenerada de la categoría 31 MEMORIA: reemplaza las respuestas verificadas por la plantilla genérica y elimina la subcategoría `Arqueología` (42 inserciones / 114 borrados, 14.608 bytes). **La versión sustantiva es `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md`** (la de 1.537.382 bytes).

---

## 4. Qué está realmente implementado

`core/engine.py:42-151`: `Config.load` → `Engine` (crea `EventBus` y `SimState(rng=Rng(seed))`) → `setup` resuelve dificultad y corre los módulos en orden → `run` avanza `year_step` (100 años) hasta `stop_at`, con snapshots y observador → `report` + `export`.

El descubrimiento de bugs más instructivo del proyecto (todos encontrados **ejecutando**, no leyendo, `README.md:54-60`):

1. Fundador desadaptado → LUCA se extinguía a los **19.000 años**. Fix: genoma inicial sesgado a la temperatura real del origen.
2. Población congelada sin mortalidad de fondo → cero mutación, cero especiación. Fix: `NATURAL_DEATH_PROB`.
3. Umbral de montaña fijo → 2 de cada 3 celdas de tierra clasificadas como montaña. Fix: percentil sobre la tierra.
4. Potencia tecnológica `2**tier` → ~10²⁶ W y Kardashev 6.81 con una tribu. Fix: `1.03` por tier.
5. Fórmula de Kardashev sin calibrar → K≈0.23 con 1000 personas. Fix: `K = (log10(W) − 6)/10`.

**Números verificados** (seed 42): océano real 69,1% vs 70% objetivo; 10,3 °C y 578 mm/año; 11 biomas sin vacíos; 0/2000 agentes en tierra, profundidades −1 a −2264 m, radio de siembra 6°; a 15M años, **74 especies emergieron** (14 vivas) con especiación disparando desde ~10,5M; a 5M años, **K=1,20** y **32 figuras** (1 fundador, 1 legislador, 1 tirano, 19 profetas, 5 sabios, 5 exploradores); 556 tecnologías; hash final `0dcd881c220ebbb5caf39c7fe031d2d9`.

**Los JSON no son semillas**: son salidas de `Engine.export()` (`core/engine.py:313-496`). `Config.load` solo lee TOML; `SimState` arranca vacío. Ningún JSON se lee al arrancar (salvo `chronicle.py` para hacer una crónica, y `observer_commands.json`). No hay "Roma" ni "Napoleón" precargados: los nombres son composicionales (`f"civ-{next_id()}"`, `f"fundador-{next_id()}"`). **La emergencia es real también en el dato.**

---

## 5. Emergencia real vs. límites hardcodeados (mapa honesto)

**Emergente de verdad** = hay retroalimentación y consecuencia mecánica:

- Fitness contra la temperatura **real** de la celda, modulada por ánimo/red/miedo (`m4_evolution.py:172-187`).
- Especiación por distancia de Hamming al genoma fundador (`m4:460-488`).
- Decisión de guerra por valor esperado: ventaja militar, tiles disputados, venganza acumulada, estabilidad, agresión del gobierno, tolerancia de creencia y `peace_culture` (`m8_diplomacy.py:53-91`).
- Deriva y préstamo lingüístico con Hamming sobre un genoma de vocabulario (`m11_culture.py:92-159`).
- Inercia path dependiente en gini, crimen, corrupción, sectores, alfabetización, mezcla energética, IA y medios (`*_ADJUST_RATE`).
- CO₂ → anomalía → mapa de temperatura → fitness (`m10_climate_feedback.py:58-72`).
- Memoria colectiva y antifragilidad (`m17`, `m12`, `m13`, `m18`).

**Hardcodeado** = el espacio de posibilidades está delimitado a mano:

- ~60 parámetros en rangos fijos (`core/difficulty.py:24-139`).
- Umbrales de gobierno 150/5000/100000 (`m5:62-86`); `MAX_LIVING_AGENTS=4000`, `SEED_AGENTS=2000`.
- Listas cerradas: 5 creencias, 4 sistemas legales, 3 regímenes de PI, 7 categorías tech, 8 movimientos, 8 artes, 5 ideologías de facción, 8 `MemoryType`, 10 `RelationshipType`. La revolución elige siempre entre 4 gobiernos (`m9_politics.py:183`).
- `tick()` vacío en M1, M2 y M3 (`m1_planet.py:121-126`, `m2:155-159`, `m3:151-155`): tras el setup no hay deriva de placas ni clima natural; el clima solo cambia por emisiones.
- Vida nativa nace "ya organizada", sin agentes (`m5:192-200,236-243`).

**Conclusión**: la filosofía no se viola, se implementa con presupuesto finito. La emergencia está en las **retroalimentaciones**; los **vocabularios** son plantillas. Un sistema de emociones debe añadir retroalimentaciones nouvelles, no más listas cerradas.

---

## 6. La afectividad ya existe, pero no tiene nombre

Este es el hallazgo más importante para lo que viene. NEXUS 0 **ya tiene un subsistema afectivo distribuido**, sin que ningún archivo se llame "emociones":

### Nivel agente (`core/social.py`, `core/types.py`)

- `Agent.mood` (0 deprimido → 1 eufórico), `personality`, `current_goal` (`core/types.py:313-368`).
- `LearningState`: `fear_level`, `curiosity`, `sociability`, `aggression`, `trust_in_species`, `trauma_count`, `triumph_count` (`:285-295`).
- `record_trauma`: miedo += intensidad × 0.1, mood −= intensidad × 0.2 (`core/social.py:131-144`).
- `record_triumph`: confianza += ×0.1, mood += ×0.15 (`:146-160`).
- `get_memory_influence`: TRAUMA/DANGER/HUNGER → miedo; TRIUMPH → agresión; SKILL → curiosidad (`:183-212`).
- `get_behavioral_modifiers`: `mood_modifier = (mood − 0.5) × 0.2` (`:407-424`).
- `m4_evolution.py` consume todo eso: fitness (`:180-183`), probabilidad de muerte (`:252`), curiosidad→aprendizaje (`:264`), agresión en conflicto (`:336`), y **herencia del temperamento**: un padre miedoso tiene hijos miedosos (`:398-405`).

### Nivel civilización (`core/memory_engine.py`, `core/belief_engine.py`, módulos)

- `saliencia = intensity × recency × carga_emocional × instability_amp × reinforcement` (`memory_engine.py:113-131`), donde **`carga_emocional = 0.5 + 0.5 × intensity`** (`:126`), no es un campo nuevo, es función de la intensidad.
- Decaimiento no lineal `x²/(1+x²)`: lento, aceleración media, cola larga (`:89-95`). TRAUMA/TRIUMPH tienen **vida media ×1.8** (`:98-108`).
- `grievance_from_memory` (`:357-368`): **odio acumulado**, agravado por la distorsión `×(0.7 + distortion)`. *"La venganza es por lo que se RECUERDA, no por lo que pasó"* (`MEMORIA_DISENO.md:70-73`).
- `myth_pressure = intensidad × min(1, retransmisiones/25) × sacredness`, solo TRAUMA, con **`rng.chance(presión)`**, nunca umbral duro (`memory_engine.py:175-211`).
- `destruction_pressure = grievance × (0.4 + 0.6 × sacredness del atacante)` (`:503-552`).
- `holy_war_pressure = fundamentalismo × sacralidad del blanco` (`belief_engine.py:161-168`).
- `peace_culture` (m19), `antifragility` (m17), `IdentityGroup.tension` (m12), `Relationship.trust/war_count` (diplomacia): todas son emociones colectivas sin nombre.

**No existe `happiness`, ni ningún campo `emotion*` o `affect*`.** Y con razón: el proyecto prohíbe explícitamente *"métricas mágicas que no tengan base en nada… no existe un 'civs_happiness' o 'world_peace_index' que aparece de la nada"* (`MEGA_DOCUMENTATION.md:350-352`).

---

## 7. El vacío de "Emoción" en la spec

En el catálogo de 101 categorías, **Emoción es una subcategoría de 19 PSICOLOGÍA** (`NEXUS0_CATEGORIAS:8614-8645`). Su respuesta no define la emoción: solo tres variantes plantilla,

- *Emergente, sin diseño central* (0.40)
- *Moldeada por instituciones existentes* (0.35)
- *Importada/heredada de otra civilización en contacto* (0.25)

con la regla: *"cada civilización pesa las variantes según su propio contexto; ninguna se fija a mano"*. **Motivación y Personalidad tienen exactamente el mismo texto** (`:8650-8716`). No hay valencias, taxonomías ni mecanismos.

En cambio, **Trauma sí está densamente modelado** (categoría 31, `:12798-12833`): intensidad [0,1], vida media ×1.8, `mito = intensidad × retransmisiones × sacredness`, sorteo proporcional, y la frase que resume la filosofía aplicada al afecto:

> *"un mundo sin mitos es un resultado válido y se reporta como tal; el sistema no fuerza la sacralización."*

**Traducción para el trabajo que viene**: no se trata de "implementar emociones" como un módulo que asigne sentimientos. Se trata de **nombrar y cablear un espacio de posibilidades afectivas** que ya está medio escrito en `social.py`, `memory_engine.py` y `belief_engine.py`, y dejar que cada civilización, según su alfabetización, estabilidad, gini, historia de contacto y memoria, **decida** qué siente. Que pueda no sentir nada, y que eso también se reporte.

---

## 8. Contratos que cualquier trabajo futuro debe respetar

Extraídos del código y los tests, no de la teoría:

1. **Determinismo con forks**: nunca usar `state.rng` directo para azar nuevo; usar `state.rng.fork(salt=...)` (`core/rng.py:141-155`). Cambiar la frecuencia de un check no debe alterar la historia física (`scripts/lab_b.py:5-15`).
2. **Presiones continuas, no umbrales duros**: patrones `rng.chance(presión)` con presión en [0,1] y umbrales **derivados del contexto** (`core/culture.py:12-15,61-69`; `core/belief_engine.py:22-25`).
3. **Efecto mecánico real, no logging**: el estándar del proyecto es que cada emoción/modificador cambie fitness, mortalidad, probabilidad de guerra, cisma o movimiento (`MEGADOC_B:1451-1453, 2693-2694`).
4. **Vocabulario abierto**: un `dict`/`str` libre en un archivo nuevo, **no un `EmotionType(Enum)`**. El Enum de `EventType` es solo para hitos.
5. **Campos por civ con patrón de archivo**: `SimState.<x>_archives: dict` (`core/state.py:67-71`) y migración defensiva `_archive()` (`m20_memory.py:85-96`) para checkpoints pickleados.
6. **Orden de inserción**: un módulo puramente de agente iría antes de M4 (`core/engine.py:78`) o se integraría en `core/social.py`; uno colectivo, después de M17 (`core/engine.py:93`). Ojo: hoy M12 lee `collective_memory` **antes** de que M17 escriba en ese tick, desfase de un tick que hay que decidir explícitamente.
7. **Red de seguridad**: golden `5ab71214…` (`scripts/determinism_check.py` + `tests/golden_memory.json`), hash `37f08851…`, 45 tests. Si la emoción cambia la historia, el golden debe actualizarse **conscientemente**, no romperse en silencio.
8. **Puntos de anclaje naturales**: `record_trauma`/`record_triumph` (`core/social.py:131-160`), `Memory.metadata` (`core/types.py:259`, ya con claves libres como `sacralized`, `against_civ`, `desecration`), `grievance_from_memory`, `holy_war_pressure`, `evaluate_war_option` (`m8:53-91`), `_maybe_spawn_movement` (`m12:122-164`), `m11`/`m17`/`m19`.
9. **Eventos huérfanos**: `AGENT_MEMORY`, `AGENT_RELATIONSHIP`, `AGENT_LEARNED`, `CONFLICT`, `BATTLE`, `TERRITORY_CONQUERED` están definidos; en la versión memoria los tres primeros ya tienen emisor real (`m20:109-115, 282-291, 311-345`).

---

## 9. Trampas y contradicciones que tengo presentes

- **README = 6 módulos** vs código 19/20. **MEGA_DOCUMENTATION = otro proyecto**. No usarlos como fuente de parámetros: la fuente es `config.toml` y `config_memory_test.toml`.
- **100M son años** en `stop_at`, pero `initial_population=100_000_000` es población declarada mientras el motor corre con 2000 semillas y 4000 vivos. La brecha 100M ↔ 4000 es el problema abierto de escala (`README.md:414-422`).
- `qsd` acota a rangos preescritos; `difficulty="easy"` y `tech_speed="fast"` en el laboratorio de memoria **sí cambian la historia** respecto a la config real.
- El **Observador** puede forzar parámetros y hay niveles Kardashev con "Modo Dios": si trabajamos con emociones, hay que decidir si el Observador siente, manipula o solo observa.
- `MEGADOC_B` dice 59 `.py`, 13 TODO, 0 tests; la versión memoria tiene 45 tests y ningún TODO en los motores nuevos.
- El catálogo usa una **numeración heredada** en la categoría 31 (2=VIDA, 5=ARTE, 9=GUERRA, 11=RELIGIÓN…) que no coincide con la lista de 101 (9 es ANATOMÍA, 11 es DEMOGRAFÍA). Hay que mapearla antes de cablear.

---

## 10. Citas ancla

| Idea | Texto | Fuente |
|---|---|---|
| Filosofía | *"Se definen las reglas. Todo lo demás surge desde el primer agente."* | `README.md:6-8` |
| qsd | *"Si no sabés la respuesta, el sistema generará TODAS las posibilidades con probabilidades y definiciones."* | `MEGADOC_B:1869` |
| Enmarañamiento | *"No hay respuestas correctas. Solo hay respuestas que generan más simulación."* | `MEGADOC_B:1870-1871` |
| No forzar | *"El sistema define REGLAS físicas y sociales, no RESULTADOS predeterminados."* | `MEGA_DOCUMENTATION.md:331` |
| Sin métricas mágicas | *"No existe un 'civs_happiness' o 'world_peace_index' que aparece de la nada."* | `MEGA_DOCUMENTATION.md:350-352` |
| Campos abiertos | *"No encerramos en enums lo que debe surgir."* | `README.md:299-300` |
|qsd contextual | *"Cada civilización pesa las variantes según su propio contexto; no hay un valor fijo para todas."* | `NEXUS0_CATEGORIAS:8629` |
| Ausencia válida | *"Un mundo sin mitos es un resultado válido y se reporta como tal; el sistema no fuerza la sacralización."* | `NEXUS0_CATEGORIAS:12823` |
| Memoria distorsionada | *"La venganza es por lo que se RECUERDA, no por lo que pasó."* | `MEMORIA_DISENO.md:70-73` |
| Efecto real | *"Efecto mecánico real, no solo logging."* | `MEGADOC_B:1451-1453` |
| Escala | *"Repensar M4 como densidad poblacional por celda… no alcanzan para saltar 4 a 5 órdenes de magnitud."* | `README.md:414-422` |

---

## 11. Estado de comprensión

Puedo explicarte y defender, con archivo y línea: la filosofía de no forzar; el protocolo qsd; el orden real de los 19/20 módulos; el determinismo por forks; cada bug corregido y su número; la arquitectura de memoria en tres capas; por qué los JSON no son semillas; dónde está la afectividad hoy; por qué "Emoción" en la spec es una plantilla vacía; y qué contratos hay que respetar para dar el siguiente paso.

Lo que **no** está resuelto y conviene decidir entre los dos antes de tocar código:

1. ¿La emoción es **estado de agente** (extender `social.py`/`LearningState`) o **estado colectivo** (nuevo `EmotionArchive` por civ), o las dos capas con reglas de agregación,
2. ¿El Observador **puede** intervenir sobre emociones, o las emociones son territorio puramente emergente donde ni él debe forzar,

El resto, mecánica, determinismo, tests, anclajes, ya está entendido.
