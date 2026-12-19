# MAPA DE ONDAS, Qué se hace primero y por qué

*Plan derivado de `MATURIDAD.md` y de `DECISION_EMOCION.md`. **No es una lista de 101 módulos**: es una secuencia de verticales que se cierran con evidencia (código + evento + test/golden) antes de pasar a la siguiente. Ninguna onda modifica el motor sin una corrida de verificación.*

---

## 1. Criterios de ordenación

Sube en la cola si:

1. **Desbloquea otras**: su estado es leído por varios módulos (emoción, memoria, clima, escala).
2. **Corrige un agujero de realismo documentado** (`TODO(real)` en m1/m2/m3/m4).
3. **Es consecuencia, no adorno**: cambia decisiones, no solo nombra cosas.
4. **Es verificable ya**: encaja con `rng.fork`, el golden existente y los 45 tests.
5. **Es continuidad** con lo que ya decidimos (emociones).

Baja en la cola si es una **lente sobre estado que aún no existe** (urbanismo sin densidad), depende de **escala** que hoy no tenemos (4000 agentes vs 100M), o sería un **módulo nuevo con lista cerrada** (riesgo de romper la filosofía).

**Regla de cierre**: no se pasa a la siguiente onda hasta que la actual tenga al menos una corrida reportada con números y el golden actualizado **conscientemente** (doble corrida antes de congelar, según `DECISION_EMOCION.md`).

---

## 2. Las ondas

### Onda 0, Gobernanza ✅ ENTREGADA

| | |
|---|---|
| **Categorías** | 101 SISTEMA NEXUS 0 |
| **Por qué primero** | Sin escala de madurez ni criterio de cierre, "desarrollar 101 categorías" degenera en el `_v2fuentes.md`: plantillas con probabilidades inventadas. |
| **Entregables** | `MATURIDAD.md` (102 entradas punteadas) · `herramientas/cobertura_categorias.py` + reporte (129 `.py` escaneados) · `DECISION_EMOCION.md` · este mapa |
| **Estado** | Hecho. Sin tocar el motor. |

---

### Onda 1, Vertical de emoción

| | |
|---|---|
| **Categorías** | 19 PSICOLOGÍA (Nivel 2→4), 31 MEMORIA (mantener 4), 21 RELIGIÓN (4), 24 FILOSOFÍA (0→2), 33 ÉTICA (0→2) |
| **Por qué** | Es la continuación natural de lo ya decidido. El sustrato afectivo **ya existe** (`mood`, `fear`, `grievance`, `sacralness`, `peace_culture`) y es leído por m8, m11, m12, m17 y m19: nombrarlo y cablearlo desbloquea cinco módulos a la vez con poco código nuevo. |
| **Qué se hace** | `EmotionArchive` por civ + `emotion_trace` por agente; agregación estocástica y contextual (nunca promedio); `AGENT_EMOTION`/`MEMORY_DIVERGENCE` al bus; sin `EmotionType(Enum)`; `rng.fork(salt="affect:…")`; Observador vetado para `emotion*`. |
| **Salida de onda** | 19 con evento + export + test; 24 y 33 con regla que cambie una decisión; golden regenerado con doble corrida; los 45 tests siguen en verde. |
| **Riesgo** | Romper el determinismo o caer en `civs_happiness`. Mitigación: la vertical slice y la tabla de riesgos de `DECISION_EMOCION.md`. |

---

### Onda 2, Descongelar el planeta (el mayor retorno de realismo)

| | |
|---|---|
| **Categorías** | 2 GEOLOGÍA, 3 HIDROGRAFÍA, 4 ATMÓSFERA, 7 ECOLOGÍA, 46 CLIMA, 47 ALIMENTACIÓN, 48 AGUA, 74 MIGRACIÓN CLIMÁTICA |
| **Por qué** | Hoy `tick()` está vacío en m1, m2 y m3: no hay deriva de placas, erosión ni clima natural. Peor aún: `m10` sube la anomalía térmica pero **no recalcula `precipitation_map`, `humidity_map` ni `biome_map`**. Agua y comida son promedios planetarios (`food_per_capita`, `avg_precip_mm`), no hidrología ni ecología por celda. Es el agujero que más categorías toca a la vez. |
| **Qué se hace** | Deriva lenta de placas + vulcanismo; erosión; recalcular biomas cuando cambia CO₂; precipitación por celda; capacidad de carga por bioma (el `TODO(real)` de `m3:151-155` y `m4:78`). |
| **Salida de onda** | Corrida larga con mapas que **cambian** y un golden climático dedicado (hoy solo existe el de memoria). |
| **Por qué no antes** | Necesita tocar m1/m2/m4, que son la base de todo; conviene hacerlo después de cerrar la capa afectiva para no regenerar el golden dos veces. |

---

### Onda 3, Núcleo socioeconómico + verificación barata

| | |
|---|---|
| **Categorías** | 9 ANATOMÍA, 11 DEMOGRAFÍA, 55 DERECHOS, 63 SALUD PÚBLICA, 73 VIVIENDA, 75 RESILIENCIA, 76 ANTIFRAGILIDAD, 82 CONOCIMIENTO |
| **Por qué** | Todas tienen **evento y estado reales**, les falta el test. Es la subida de nivel más barata del proyecto: extender `scripts/determinism_check.py:58-94` con un snapshot por categoría y congelar un golden equivalente a `tests/golden_memory.json`. 9 y 11 son además las dos prioridades Altas donde la spec es rica y el modelo más delgado. |
| **Qué se hace** | Tests por categoría; series demográficas y etarias en el export; transición demográfica real (no solo `life_stage_for_age`); separar absorción (resiliencia) de recuperación (antifragilidad). |
| **Salida de onda** | Ocho categorías a Nivel 4 con evidencia propia, sin depender del golden de memoria. |

---

### Onda 4, Cultura y significado

| | |
|---|---|
| **Categorías** | 20 CULTURA, 25 ARTE, 26 MEDIOS, 34 ESTÉTICA, 35 SEXUALIDAD, 36 FAMILIA, 38 DISCAPACIDAD, 51 MODA, 52 DEPORTE, 53 OCIO |
| **Por qué** | El motor ya tiene `cultural_output`, `ART_MOVEMENT_EMERGED`, `media_reach` y `PROPAGANDA_CAMPAIGN`, pero **cubren una fracción** de cada categoría; el resto sigue en plantilla. Estética es Nivel 3 para el humano y Nivel 0 para el script, síntoma de cobertura parcial. |
| **Qué se hace** | Vocabulario abierto para movimientos estéticos con **regla de juicio** con consecuencia (no solo evento); export de orientación y vínculos familiares; modelo social de discapacidad (no solo multiplicador de fitness). |
| **Salida de onda** | Golden de `cultural_output` y reglas de juicio que modifiquen `culture_value`/cisma. |
| **Por qué después** | Depende de la Onda 1 (la emoción colectiva alimenta el significado) y no desbloquea física ni escala. |

---

### Onda 5, Técnica, IA y autorreferencia

| | |
|---|---|
| **Categorías** | 42 TECNOLOGÍA Y SOCIEDAD, 43 IA, 44 ESPACIO, 45 ENERGÍA, 61 DESARROLLO, 81 INFORMACIÓN, 83 EDUCACIÓN SUPERIOR, 88 CIBERSEGURIDAD, 89 GUERRA DEL FUTURO, 90 PAZ, 91 DIH, 93 ECONOMÍA CIRCULAR, 95 ATENCIÓN, 98 ESPACIO, 99 SIMULACIÓN, 100 META |
| **Por qué** | Son las categorías donde **el cuello es la corrida, no el motor**: `ai_entities=[]`, 0 ciberataques (piso tech 0.7), 0 tribunales, 0 simulación (piso 2.0). El export llega a 3M años con una civ colapsada de `tech_level=0.2`. Hay que sembrar escenarios y correr largo, no escribir más módulos. |
| **Qué se hace** | Corridas sembradas/largas que activen IA hostil, ciberataque, propaganda, tratado de paz, tribunal y descubrimiento de simulación; test de no repetición; vigilancia/privacidad/singularidad con régimen propio. |
| **Salida de onda** | Tasas de disparo reportadas (incluido "0 en esta semilla") y golden por rama. |
| **Por qué al final** | Son el contenido más especulativo y el más dependiente de escala: sin millones de agentes, "economía de la atención" o "guerra del futuro" son decorativas. |

---

### Onda 6, La larga cola como lentes (no como módulos)

| | |
|---|---|
| **Categorías** | 32 FUTURO, 50 ARQUITECTURA, 54 JUEGOS, 66 TRANSPORTE, 72 CONSUMO, 77 COMPLEJIDAD, 78 CAS, 79 TEORÍA DE JUEGOS, 80 REDES, 84 CIENCIA CIUDADANA, 85 OPEN SOURCE, 86 BLOCKCHAIN, 87 METAVERSO, 92 DESARROLLO SOSTENIBLE, 94 COMPORTAMIENTO, 96 EXPERIENCIA, 97 LONGEVIDAD |
| **Por qué** | O son Nivel 0 del todo (54, 84 a 87), o son lentes sobre estado que ya existe. Crear 17 módulos nuevos sería exactamente el error que produjo el catálogo plantilla. |
| **Qué se hace** | Un **observador de lentes** que lea `SimState` + `EventBus` y emita métricas derivadas; para los Nivel 0, primero definir entrada→regla→salida y solo entonces código. `TEORÍA DE JUEGOS` necesita pagos/estrategias reales; `REDES` necesita grado/clustering; `TRANSPORTE` necesita flujos. |
| **Salida de onda** | Cada lente con una métrica exportada y una aserción. Ninguna categoría queda como texto sin consecuencia. |

---

## 3. Secuencia resumida

| Onda | Nombre | Categorías | Retorno | Coste |
|---|---|---|---|---|
| 0 | Gobernanza | 101 | Evita el relleno de plantillas | Ya pagado |
| 1 | Emoción | 19, 31, 21, 24, 33 | Desbloquea 5 módulos | Medio |
| 2 | Planeta | 2, 3, 4, 7, 46, 47, 48, 74 | Mayor realismo físico | Alto |
| 3 | Verificación | 9, 11, 55, 63, 73, 75, 76, 82 | 8 categorías a Nivel 4 | Bajo |
| 4 | Cultura | 20, 25, 26, 34 a 38, 51 a 53 | Profundidad semántica | Medio |
| 5 | Técnica/IA | 42 a 45, 61, 81, 83, 88 a 91, 93, 95, 98 a 100 | Autorreferencia | Alto (corridas) |
| 6 | Lentes | 17 categorías | Cobertura honesta | Bajo medio |

---

## 4. Qué NO hacer

1. **No crear 101 módulos**: ~20 son módulos reales, ~30 capas sobre módulos existentes, ~50 lentes.
2. **No "desarrollar" una categoría escribiendo más preguntas**: `fill_qsd_doc.py` ya demostró que eso produce plantillas的人工.
3. **No medir progreso por entradas Nivel ≥2**: hoy da 89% y es engañoso. Medir por **subcategorías con regla verificable** (real ~25 a 35%).
4. **No romper el golden en silencio**: cualquier cambio de comportamiento se regenera con doble corrida y se documenta.
5. **No usar `state.rng` directo**: siempre `fork(salt=...)`.
6. **No fabricar métricas agregadas tipo `happiness`**: prohibido en `MEGA_DOCUMENTATION.md:350-352`.
7. **No confundir ausencia de evento con ausencia de mecanismo**: en la corrida actual no aparecen guerras cibernéticas ni simulación porque no se alcanzó el piso tecnológico, no porque no estén implementados.
