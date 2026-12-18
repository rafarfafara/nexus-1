# ADR — Subsistema de emociones de NEXUS-0

**Estado:** Decidido (diseño). **Fecha:** 2026-11-21. **Alcance:** decisión de arquitectura; no se modifica código del motor. **Fuentes:** versión avanzada `nexus0_memoria` (fuente de verdad, `COMPRENSION_PROFUNDA.md:77`), versión anterior `extracted/nexus0`, catálogo de 101 categorías y los cuatro documentos de diseño.

---

## 0. Decisión ejecutiva

1. **Ambas capas (opción C), con asimetría:** la capa **individual** es la *génesis* (ya existe, sin nombre), la capa **colectiva** es la que se *nombra* (`EmotionArchive` por civilización). La agregación individuo→colectivo **no es un promedio**: es estocástica, contextual y event-driven, porque un promedio de 4000 agentes sería una "métrica mágica" disfrazada.
2. **El Observador NO puede forzar emociones.** Puede observarlas y puede co-crear *reglas*, no escribir *estados afectivos*. `inject()` queda vedado para cualquier campo `emotion*` / `EmotionArchive`.

El resto de este documento justifica ambas decisiones y da la arquitectura exacta.

---

## 1. Problema y restricción filosófica

NEXUS-0 ya tiene afectividad distribuida sin que ningún archivo se llame "emociones": `Agent.mood`, `personality`, `current_goal` (`core/types.py:349-352`); `LearningState.fear_level/curiosity/sociability/aggression/trust_in_species` (`:285-295`); `record_trauma`/`record_triumph` (`core/social.py:131-160`); carga emocional en la saliencia (`core/memory_engine.py:113-131`), `grievance_from_memory` (`:357-368`), `holy_war_pressure` (`core/belief_engine.py:161-168`). **No existe `happiness`, ni campo `emotion*`/`affect*`** (`COMPRENSION_PROFUNDA.md:153`). Y el catálogo da Emoción, Motivación y Personalidad como plantilla vacía — las mismas tres variantes (emergente 0.40 / institucional 0.35 / importada 0.25) con la regla: *"cada civilizacion pesa las variantes segun su propio contexto… no hay un valor fijo para todas"* (`NEXUS0_CATEGORIAS_Y_PREGUNTAS.md:8629`, `:8665`, `:8701`; confirmado en `:8635`, `:8671`, `:8707`).

Las restricciones que gobiernan la decisión, con fuente:

- **No forzar:** *"No se le dice a un planeta, a una civilización ni a una figura qué debe pasar. Se le dan las reglas y la capacidad de que pasen todas las cosas que podrían pasar"* (`COMPRENSION_PROFUNDA.md:9`; `README.md:6-8` vía `:15`). *"El sistema define REGLAS físicas y sociales, no RESULTADOS predeterminados"* (`MEGA_DOCUMENTATION.md:331`, vía `COMPRENSION_PROFUNDA.md:209`).
- **qsd:** *"Si no sabés la respuesta, el sistema generará TODAS las posibilidades con probabilidades y definiciones"* (`MEGADOC_B_nexus0.md:1869`, vía `COMPRENSION_PROFUNDA.md:19`); protocolo de cinco pasos en `NEXUS0_CATEGORIAS:28814-28822`.
- **Ausencia válida:** *"un mundo sin mitos es un resultado válido y se reporta como tal; el sistema no fuerza la sacralización"* (`NEXUS0_CATEGORIAS:12823`). Vale para el afecto: una civ que no internaliza emoción es resultado, no bug.
- **Sin métricas mágicas:** *"No hay métricas mágicas que no tengan base en nada. No existe un 'civs_happiness' o 'world_peace_index' que aparece de la nada"* (`MEGA_DOCUMENTATION.md:352`).
- **Campos abiertos:** *"no queremos predefinir que puede surgir"* (`core/types.py:4-7`); el `EventType` enum es solo para hitos estructurales, *"lo que PASA, no lo que ES"* (`core/types.py:27-28`).
- **Efecto real:** cada emoción debe mover fitness, mortalidad, guerra, cisma o movimiento, no solo loguear (`MEGADOC_B:1451-1453`, vía `COMPRENSION_PROFUNDA.md:181`).

Las dos preguntas abiertas están planteadas en `COMPRENSION_PROFUNDA.md:224-227`. Este ADR las cierra.

---

## 2. Opciones comparadas

| | **A) Solo individual** (extender `social.py`/`LearningState`) | **B) Solo colectiva** (`EmotionArchive` por civ) | **C) Ambas + agregación** (recomendada) |
|---|---|---|---|
| **Qué toca** | `core/types.py:285-295`, `core/social.py:131-160,407-424`; consume `m4_evolution.py:180-183,252,264,336,398-405`. | `core/state.py:67-71`, nuevo `core/emotion_engine.py` + módulo, `EventBus`; consume `m8`, `m12`, `m11`, `m19`. | Todo lo anterior más una función de agregación pura y eventos de disonancia. |
| **Qué permite** | Afecto con consecuencia mecánica inmediata en el agente (ya probado: herencia del temperamento). Vocabulario abierto por agente. | Afecto con memoria, decaimiento no lineal y contagio entre civs; reporte agregado sin depender de agentes vivos. | Génesis individual + persistencia colectiva + retroalimentación en ambos sentidos. Permite que la civ *no* internalice lo que el agente siente: disonancia como resultado. |
| **Qué impide** | Toda emoción colectiva: no hay modo de que una civ "sienta" sin un agente que aún viva. Con 4000 vivos y civilizaciones de población declarada, el afecto desaparece con la generación. | Sin génesis encarnada: el afecto nacería de eventos abstractos, sin el anclaje real de `record_trauma`/`record_triumph`. Riesgo de parecer una capa de reporting. | Nada de lo anterior; el costo es complejidad de contrato (dos capas que deben mantenerse coherentes sin forzarse). |
| **Costo** | Bajo. Casi ya está hecho. | Medio: un archivo, un módulo, dos eventos, migración de pickles. | Medio-alto: además, tests de agregación y de no-forzamiento. |
| **Riesgo filosófico** | **Alto**: reduce emoción a psicología individual; contradice la lectura contextual de `NEXUS0_CATEGORIAS:8629` ("cada civilización pesa…"). | **Medio**: si el archive se calcula como promedio, cae en `civs_happiness` (`MEGA_DOCUMENTATION.md:352`). | **Bajo**, *si* la agregación es sorteo contextual y no media aritmética. Es la única opción que honra "emergente / moldeada / importada" a la vez. |

**Veredicto:** A es insuficiente, B es frágil. **C**, con la salvedad de que la agregación no sea aritmética.

---

## 3. Recomendación y arquitectura concreta

### 3.1 Capa individual — nombrar, no reinventar

No crear `happiness`. El afecto individual ya es `mood` + `LearningState`; solo se le da un contenedor de vocabulario abierto.

- **`core/types.py:285-295` (`LearningState`)**: añadir `emotion_trace: dict = field(default_factory=dict)` (clave `str` libre → float en `[0,1]`) y `affect_updated_year: int = 0`. Diccionario, **no** `EmotionType(Enum)`: la filosofía de `core/types.py:4-7` prohíbe cerrar lo emergente.
- **`core/social.py:131-160`**: `record_trauma` y `record_triumph` ya escriben miedo/confianza/mood; ahí se alimenta `emotion_trace` con claves sorteadas del contexto (no un nombre fijo por función).
- **`core/social.py:407-424` (`get_behavioral_modifiers`)**: incorporar los modificadores derivados de `emotion_trace` junto a `mood_modifier`. Es el punto donde el afecto individual se vuelve consecuencia mecánica (`COMPRENSION_PROFUNDA.md:181`).
- `Agent.mood` (`core/types.py:351`) y `Agent.personality` (`:349`) se conservan intactos. Cero campos con nombre de valencia universal.

### 3.2 Capa colectiva — `EmotionArchive` por civ

- **`core/state.py:67-71`**, inmediatamente después de `belief_archives`: `emotion_archives: dict = field(default_factory=dict)  # civ_id -> EmotionArchive`. Mismo patrón que los dos archives existentes.
- **`core/emotion_engine.py`** (nuevo, paralelo a `core/memory_engine.py:56-85` y `core/belief_engine.py:34-47`): dataclass `EmotionArchive` con campos exactos: `civ_id: int`; `current: dict` (affect → intensidad `[0,1]`); `prevalence: dict` (affect → fracción de población); `peak: dict` (affect → máximo histórico); `dominant: str = ""`; `last_event_year: int = 0`; `contagion_count: int = 0`; `suppression_count: int = 0`; `dissonance_events: int = 0`. Todo `dict`/`str` libre.
- **`modules/m21_emotion.py`** (nuevo): réplica literal del patrón `_archive()` de `modules/m20_memory.py:85-96` — búsqueda en `state.emotion_archives`, creación si falta y **migración defensiva** por `__dataclass_fields__` para checkpoints pickleados anteriores al campo. El fork siempre `state.rng.fork(salt=f"affect:{civ.id}:{state.year}:{affect_key}")` (`core/rng.py:141-155`); nunca `state.rng` directo (`core/belief_engine.py:22-25`). Presiones continuas en `[0,1]` resueltas con `rng.chance` (`core/rng.py:105-107`), umbrales derivados del contexto, nunca duros (`core/memory_engine.py:175-197`).

### 3.3 Regla de agregación individuo→colectivo (el corazón de la decisión)

**No se promedian los `emotion_trace` de los agentes.** La regla es, en orden:

1. Un agente con afecto intenso **no escribe en el archive**; emite un evento al bus (o refuerza un `Memory` con `metadata`, `core/types.py:259`, ya con claves libres como `sacralized`/`against_civ`).
2. El `EmotionArchive` **decide si lo internaliza** con una presión derivada de su contexto: `grievance_from_memory` (`memory_engine.py:357-368`), `collective_identity_pressure` (`:371-381`), `myth_count_pressure` (`:384-388`), más alfabetización, estabilidad, gini e historia de contacto — exactamente las variables que `NEXUS0_CATEGORIAS:8629` manda ponderar. Se resuelve con `rng.chance(presión)`.
3. Si no internaliza, **no pasa nada y se reporta**: es la misma lógica de "mundo sin mitos" (`:12823`). La divergencia individual↔colectiva se convierte en `dissonance_events`, no en un error de sincronía.

Esto honra simultáneamente las tres variantes de la spec: *emergente* (no diseño central), *moldeada por instituciones* (alfabetización/estabilidad) e *importada* (contacto mediante el bus), sin fijar ninguna.

### 3.4 Eventos a usar y a crear

**Suscribirse** (todos ya existen y ya tienen emisores reales): `WAR_DECLARED`, `BATTLE`, `PEACE_TREATY`, `FAMINE`, `EPIDEMIC`, `NATURAL_DISASTER`, `MASS_EXTINCTION`, `CIVILIZATION_COLLAPSED`, `CIVIL_WAR`, `REVOLUTION`, `ECONOMIC_CRISIS`, `KARDASHEV_MILESTONE`, `GOVERNMENT_CHANGED`, `SOCIAL_MOVEMENT_EMERGED`, `IDENTITY_TENSION`, `AGENT_MEMORY`/`AGENT_RELATIONSHIP`/`AGENT_LEARNED` (emisores en `m20_memory.py:109-115,282-291,311-345`) y `OBSERVER_INTERVENTION` **solo para observar** (`core/engine.py:195-200,209-214,216-222`).

**Crear en `core/types.py:27-145`** cuatro hitos estructurales nuevos: `AFFECT_CONTAGION`, `AFFECT_SUPPRESSION`, `AFFECT_DISSONANCE`, `COLLECTIVE_MOOD_SHIFT`. El *vocabulario abierto* (qué afecto concreto) viaja en `Event.data["kind"]` como `str` libre, siguiendo `core/types.py:593-607`; el enum solo dice qué ocurrió.

### 3.5 Orden de inserción y el desfase de un tick

**Insertar `EmotionModule` en `core/engine.py:99-100`, entre `MemoryModule` y `SocietyModule`** —inmediatamente después de la memoria enriquecida, antes de que `m12` calcule movimientos (`:122-140`) y de que `m17` cierre el ciclo (`:109`). Pero **el orden no es la solución del desfase**: M8 corre en `:97`, *antes* que M20 en `:99`, y hoy ya lee la memoria de la tick anterior; `m12` lee `collective_memory` antes de que `m17` escriba (`COMPRENSION_PROFUNDA.md:184`).

Se evita con el patrón que **ya funciona en el motor**: exponer en `core/emotion_engine.py` una función pura `collective_affect(civ, state, year)` que calcula el afecto *en el momento de la consulta*, sin mutar, exactamente como `grievance_from_memory` es llamada por M8 en `m8_diplomacy.py:67-68` aunque M20 corra después. Complementariamente:

- **Formación:** reactiva vía `EventBus.on()` (síncrono, `COMPRENSION_PROFUNDA.md:57`), cero latencia, independiente del orden de módulos.
- **Deriva/decaimiento:** en el tick del módulo, detrás de M20.
- **Consumidores** (`m8:53-91`, `m12:122-140`, `m11`, `m19`): llaman a la función pura, no leen el archive diferido.

Así no se *introduce* un desfase nuevo y el existente deja de ser relevante para el afecto.

---

## 4. Política del Observador

**Recomendación: `inject()` NO puede tocar emociones.** Ni `civ_param` sobre un campo `emotion*`, ni escritura directa de `EmotionArchive`, ni un atajo para "sembrar" un sentimiento.

Argumentos:

1. **`inject()` es forcing externo por diseño.** Opera por `hasattr`/`setattr` sobre cualquier campo de la civilización (`core/engine.py:186-200`) y sobre `config.tuned` (`:202-214`), y su propio texto dice *"El Observador fuerza…"* (`:198,212`). Es la excepción explícita documentada (`COMPRENSION_PROFUNDA.md:62`), pensada para parámetros de simulación —`stability`, `mutation_rate_pct`— no para el estado afectivo que la civ debe pesar por sí misma (`NEXUS0_CATEGORIAS:8629`). Forzar `current["dread"]=0.9` le quita a la civilización la ponderación: le dicta qué siente. Es exactamente lo que la tesis prohíbe (`COMPRENSION_PROFUNDA.md:9`).
2. **La escala Kardashev ya distingue los tres regímenes** (`core/kardashev_extended.py:71-105`): 8.2 *"Observación externa — observar sin intervenir"* (`:74`), 8.3 *"Intervención controlada (Modo Dios)"* (`:75`), 12.2 *"Dios — edición en tiempo real"* (`:102`); y del lado de la civilización, 11.1 *"Comunicación"*, 11.2 *"Parcheo — proponer cambios al código"*, 11.3 *"Co-creación — Rafa acepta parches y co-crea"* (`:94-97`). Co-creación es **aceptar parches a las reglas**, no editar el afecto de un año. El Observador puede co-crear el *motor* de emociones, sus rangos y sus sorteos; no el *resultado*.
3. **Es coherente con el `inject()` actual**: el modo `narrative` ya existe sin efecto mecánico (`core/engine.py:216-222`). Un disparador narrativo debe entrar como evento al bus, y la civ decide si lo internaliza (§3.3). Nunca como `setattr`.

**Tres reglas operativas:**

- **Observar — permitido.** Leer `EmotionArchive` en `_snapshot()` y en `export()` (`core/engine.py:253-282,329-524`), con el mismo criterio con que se exportan `memory.json` y `beliefs.json` (`:499-546`). Que el afecto sea visible no lo vuelve editable.
- **Forzar externo — vedado para emociones.** Agregar una guardia explícita en `inject()` que rechace `field_name`/`key` que empiece con `emotion`/`affect` o que apunte a `emotion_archives`, emitiendo un `OBSERVER_INTERVENTION` de rechazo. Se mantiene intacto el forcing sobre parámetros físicos/sociales.
- **Co-creación — permitida solo como regla.** Vía parches al código o a `config.tuned` de parámetros *generales* del motor de emociones (frecuencias, escalas), nunca vía un valor de afecto por civ. Esto preserva la asimetría 12.x (creador) ↔ 11.x (civilización que propone).

Corolario: si una civilización alcanza 11.3 y co-crea el motor, el afecto resultante **sigue siendo emergente** — cambiaron las reglas, no se escribió el sentimiento.

---

## 5. Vertical slice mínima (sin código)

**Objetivo:** probar el contrato con el menor riesgo para el golden.

**Fase 1 — solo capa colectiva, una sola presión compuesta.** Crear `core/emotion_engine.py` con `EmotionArchive` y la función pura `collective_affect()`; crear `modules/m21_emotion.py` con `_archive()` y `tick()`; agregar `emotion_archives` en `core/state.py:71`; insertar el módulo en `core/engine.py:99-100`. Alimentar el archive **únicamente** de tres fuentes ya existentes —`grievance_from_memory`, `collective_identity_pressure`, `myth_count_pressure`— con `rng.chance` sobre forks por `(civ, año, clave)`. **Sin** campo en agente, **sin** contagio entre civs, **sin** eventos nuevos emitidos en la slice, **sin** cambios en `inject()` salvo la guardia. Las cuatro claves de afecto se sortean de un vocabulario abierto definido en el módulo, no se fijan por diseño.

**Tests nuevos** (espejo de `tests/test_memory_engine.py`, 45 tests existentes):

- `tests/test_emotion_engine.py`: presión acotada `[0,1]`; presión cero sin memoria; mismo fork → mismo afecto; **vocabulario abierto** (una clave arbitraria nueva es aceptada); pureza de `collective_affect()` (mismo estado → mismo valor, sin mutar); migración `_archive()` sobre un pickle sin el campo nuevo.
- `tests/test_emotion_integration.py`: un `WAR_DECLARED` cambia el afecto del defensor; una civ sin insumo **no** desarrolla afecto y eso se reporta; un `OBSERVER_INTERVENTION` no altera ningún `EmotionArchive`; cableo determinista de dos corridas.

**Golden sin romperlo en silencio.** Hoy `tests/test_memory_integration.py:3-16,42-50` congela `5ab71214…` (hash del snapshot; `events_hash` calculado en `scripts/determinism_check.py:61-64`; hash secundario `37f08851…`, `COMPRENSION_PROFUNDA.md:185`). Procedimiento obligatorio: (1) correr dos veces la config de `tests/config_memory_test.toml` y confirmar que **ambas** dan el mismo hash nuevo; (2) congelar el JSON en `tests/golden_memory.json`; (3) actualizar la aserción y documentar el hash anterior y el nuevo con la razón; (4) correr la suite rápida y la lenta. Si la slice no emite eventos nuevos, el `events_hash` no debería moverse — y eso se verifica, no se asume. **Nunca** actualizar el golden hasta que pase el test de determinismo entre corridas.

---

## 6. Riesgos y mitigación

| Riesgo | Mitigación concreta |
|---|---|
| **Determinismo** | `state.rng.fork(salt=...)` siempre (`core/rng.py:141-155`; `COMPRENSION_PROFUNDA.md:179`). El salt incluye `civ_id + año + clave`, de modo que cambiar la frecuencia de un check no altere la historia física (`scripts/lab_b.py:5-15`). Test de "misma frecuencia distinta → misma historia". |
| **Golden `5ab71214…` y 45 tests** | Cualquier evento nuevo cambia `events_hash` (`determinism_check.py:61-64`). Regeneración consciente con doble corrida (§5). La slice solo **añade** campos con default y un módulo: no cambia firmas existentes, por lo que los 45 tests siguen pasando. |
| **Escala 4000 agentes** (`COMPRENSION_PROFUNDA.md:194`; `MAX_LIVING_AGENTS=4000`, `:120`) | **Prohibido** escanear agentes por civ por tick. El campo individual se actualiza solo en hooks que ya iteran agentes (`social.py:131-160`, `m4_evolution.py`); la agregación es event-driven. Costo por tick: O(eventos), no O(agentes × civs). |
| **Ausencia de `happiness`** | No crear `civ.happiness`, `world_peace_index` ni campo de valencia universal (`MEGA_DOCUMENTATION.md:352`). `EmotionArchive.current` es un `dict` derivado del contexto; "no sentir" es resultado válido y reportado (`NEXUS0_CATEGORIAS:12823`). |
| **Dos capas que se contradigan** | La disonancia se modela: `dissonance_events` + `AFFECT_DISSONANCE`. No se corrige forzando convergencia —se deja que cada civilización pese (`NEXUS0_CATEGORIAS:8629`). |
| **Pickles antiguos** | `_archive()` con migración por `__dataclass_fields__` (`m20_memory.py:85-96`), idéntico para `EmotionArchive`. |
| **Emoción convertida en logging** | Todo campo nuevo debe alimentar `m8:53-91`, `m12:122-140`, `m11` o `m19` con efecto mecánico real (`COMPRENSION_PROFUNDA.md:181`). Si no mueve nada, no se implementa. |

---

## 7. Cierre

La decisión no es "añadir un módulo de emociones". Es **nombrar y cablear un espacio de posibilidades afectivas que ya está medio escrito** (`COMPRENSION_PROFUNDA.md:171`), respetando los siete contratos de `:175-187`. Ambas capas, agregación contextual estocástica, imaginación abierta, Observador como lector y co-creador de reglas —nunca como escritor de sentimientos. El sistema puede producir civilizaciones que sienten, que no sienten, que sienten distinto de sus agentes y que cambian sus reglas. Todas son respuestas válidas; ninguna se fuerza.
