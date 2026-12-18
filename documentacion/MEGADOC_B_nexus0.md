# MEGADOC — NEXUS-0: documentación exhaustiva archivo por archivo

> **Documentación exhaustiva generada el 2026-11-06** — cada archivo, cada clase, cada función, cada documento del proyecto.  
> **Alcance medido:** 79 archivos · 59 Python · 17 texto/config/docs · 3 binarios · 7.4 MB  

---

## PARTE ESPECIAL — Análisis profundo del proyecto (secciones escritas por el auditor)

### 1. Identidad y filosofía

**NEXUS-0** es un simulador de mundo procedural, independiente del asistente RC-NEO. Filosofía declarada en `README.md`: se definen únicamente las **reglas físicas mínimas** — planeta, vida, evolución, civilizaciones y figuras históricas **emergen solas** desde el primer agente. Nada de civilizaciones, religiones o arquetipos predefinidos: el sistema los inventa. Escrito en **stdlib puro** (Python 3.11+, sin dependencias externas; numpy reservado para cuando la lógica pesada lo requiera). No tiene "agentes" en el sentido RC-NEO: sus agentes son **entidades emergentes de la simulación** (2 000 founders iniciales según `config.toml`).

### 2. Estructura y núcleo

- **`main.py`**: entrada; acepta `config.toml` alternativo como argumento.
- **`core/`** (9 módulos): `geo.py` (geometría/esfera), `grid.py`, `noise_np.py` (ruido procedural), `climate_math.py` (matemática climática), `rng.py` (generación aleatoria controlada/determinista), `kardashev_extended.py` (escala de Kardashev ampliada — 10 KB), `types.py` (22 KB de tipos del dominio), `media.py`, `png_writer.py` (PNG sin dependencias), `planet_ecology.py`, `social.py` (19 KB), `economy.py`, `geography.py`, `law.py`, `security.py`, `events.py`, `difficulty.py`, `config.py`.
- **`modules/` — 19 módulos de emergencia numerados**: m1_planet, m2_climate, m3_life, m4_evolution, m5_civilization, m6_figures (figuras históricas), m7_economy, m8_diplomacy, m9_politics, m10_climate_feedback, m11_culture, m12_society, m13_law, m14_knowledge, m15_economy2, m16_technosociety, m17_history, m18_planet_ecology, m19_security.
- **`render/` + `render_planet.py`**: heightmap del planeta a PNG (muestra incluida: `planet_heightmap.png`).
- **`data/`**: `world.json` (4,6 MB — mundo generado serializado), `events.json` (364 KB).
- **`docs/`**: `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md` (1 487 líneas), `MEGA_DOCUMENTATION.md` (73 KB).
- **`config.toml`**: parámetros del mundo (founder_population: 2000, etc.).

### 3. Módulos m1–m19, función por función (resumen ejecutivo)

| Módulo | Dominio | Rol en la cadena de emergencia |
|---|---|---|
| m1_planet | Astrofísica | Genera el planeta base: masa, radios, órbita, composición |
| m2_climate | Clima | Clima inicial del planeta |
| m3_life | Abiogénesis | Aparición de vida |
| m4_evolution | Evolución | Selección natural, especiación |
| m5_civilization | Civilización | Mayor archivo (730 líneas): nacimiento de civilizaciones |
| m6_figures | Historia | Figuras históricas emergentes |
| m7_economy / m15_economy2 | Economía | Economía primaria y avanzada |
| m8_diplomacy | Diplomacia | Relaciones entre civilizaciones |
| m9_politics | Política | Sistemas de poder/gobierno |
| m10_climate_feedback | Clima | Retroalimentación civilización→clima |
| m11_culture | Cultura | Lenguas, religiones, arte (emergentes) |
| m12_society | Sociedad | Estructura social |
| m13_law / core/law.py | Derecho | Normas y justicia |
| m14_knowledge | Conocimiento | Acumulación y transmisión |
| m16_technosociety | Tecnosociedad | Era tecnológica |
| m17_history | Historia | Cronología consolidada |
| m18_planet_ecology | Ecología | Ecología planetaria |
| m19_security | Seguridad | Conflictos/defensa |

### 4. Calidad y estado

- 59 archivos `.py`, 0 errores de sintaxis, 0 tests, 13 TODO.
- Documentación excepcional en relación al tamaño: 16 964 líneas de docs (MEGA_DOCUMENTATION + categorías/preguntas).
- 0 funciones async (diseño síncrono deliberado, simulación batch).
- **Dato de linaje:** la copia `nexus0/` dentro de `RCNEOCONSOLIDADOV2.0` es **idéntica** a este proyecto (79/79 archivos comunes, byte a byte). El consolidado absorbió nexus0 sin modificación.
- Riesgo: `data/world.json` de 4,6 MB sugiere una corrida real de simulación; sin tests, la reproducibilidad depende del `rng.py` determinista.


---

## PARTE 0 — Índice del proyecto

### Árbol de primer nivel

```
- 📄 `MEGA_DOCUMENTATION.md` — 73,478 bytes
- 📄 `README.md` — 24,164 bytes
- 📄 `config.toml` — 1,049 bytes
- 📁 `core/` — 33 archivos
- 📁 `data/` — 13 archivos
- 📁 `docs/` — 1 archivos
- 📄 `main.py` — 773 bytes
- 📁 `modules/` — 21 archivos
- 📁 `render/` — 3 archivos
- 📄 `render_planet.py` — 5,323 bytes
- 📄 `run_mega.py` — 1,180 bytes
- 📁 `scripts/` — 2 archivos
```

### Inventario completo de archivos

- `MEGA_DOCUMENTATION.md` (73,478 B)
- `README.md` (24,164 B)
- `config.toml` (1,049 B)
- `main.py` (773 B)
- `render_planet.py` (5,323 B)
- `run_mega.py` (1,180 B)
- `core\__init__.py` (20 B)
- `core\ai_entity.py` (2,517 B)
- `core\climate_math.py` (7,262 B)
- `core\config.py` (4,698 B)
- `core\contact.py` (1,333 B)
- `core\culture.py` (3,706 B)
- `core\difficulty.py` (7,980 B)
- `core\diplomacy.py` (3,845 B)
- `core\dynasty.py` (3,703 B)
- `core\economy.py` (8,598 B)
- `core\engine.py` (24,613 B)
- `core\events.py` (1,930 B)
- `core\genome.py` (7,930 B)
- `core\geo.py` (2,600 B)
- `core\geography.py` (8,408 B)
- `core\grid.py` (1,466 B)
- `core\history.py` (2,613 B)
- `core\kardashev_extended.py` (10,307 B)
- `core\knowledge.py` (3,625 B)
- `core\law.py` (3,586 B)
- `core\life_math.py` (5,018 B)
- `core\media.py` (1,116 B)
- `core\noise.py` (3,488 B)
- `core\noise_np.py` (3,730 B)
- `core\planet_ecology.py` (2,826 B)
- `core\png_writer.py` (1,339 B)
- `core\rng.py` (7,152 B)
- `core\security.py` (2,053 B)
- `core\social.py` (19,147 B)
- `core\society.py` (5,300 B)
- `core\state.py` (5,177 B)
- `core\tech_tree.py` (23,030 B)
- `core\types.py` (22,224 B)
- `data\ai_entities.json` (2 B)
- `data\civilizations.json` (1,477 B)
- `data\conflicts.json` (2 B)
- `data\currencies.json` (2 B)
- `data\dynasties.json` (161 B)
- `data\eras.json` (232 B)
- `data\events.json` (372,267 B)
- `data\figures.json` (142 B)
- `data\history.json` (2,394 B)
- `data\planets.json` (2 B)
- `data\relationships.json` (2 B)
- `data\society.json` (47 B)
- `data\world.json` (4,759,716 B)
- `docs\NEXUS0_CATEGORIAS_Y_PREGUNTAS.md` (1,522,774 B)
- `modules\__init__.py` (23 B)
- `modules\base.py` (991 B)
- `modules\m10_climate_feedback.py` (4,511 B)
- `modules\m11_culture.py` (10,618 B)
- `modules\m12_society.py` (13,885 B)
- `modules\m13_law.py` (10,086 B)
- `modules\m14_knowledge.py` (6,359 B)
- `modules\m15_economy2.py` (5,860 B)
- `modules\m16_technosociety.py` (12,055 B)
- `modules\m17_history.py` (8,709 B)
- `modules\m18_planet_ecology.py` (8,560 B)
- `modules\m19_security.py` (7,411 B)
- `modules\m1_planet.py` (14,640 B)
- `modules\m2_climate.py` (6,266 B)
- `modules\m3_life.py` (6,997 B)
- `modules\m4_evolution.py` (28,516 B)
- `modules\m5_civilization.py` (41,321 B)
- `modules\m6_figures.py` (13,976 B)
- `modules\m7_economy.py` (12,713 B)
- `modules\m8_diplomacy.py` (22,398 B)
- `modules\m9_politics.py` (9,332 B)
- `render\planet_agents.png` (6,794 B)
- `render\planet_biomes.png` (6,735 B)
- `render\planet_heightmap.png` (95,518 B)
- `scripts\chronicle.py` (6,696 B)
- `scripts\fill_qsd_doc.py` (16,828 B)

---

## PARTE 1 — Documentación archivo por archivo

### 📁 core

---
## 📄 `core\__init__.py`

**Ruta:** `core\__init__.py`  
**Líneas totales:** 1  
**Clases:** 0 · **Funciones de módulo:** 0 (0 async)  

**Docstring del módulo:**

> NEXUS-0 core.

---
## 📄 `core\ai_entity.py`

**Ruta:** `core\ai_entity.py`  
**Líneas totales:** 56  
**Clases:** 1 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `AI_LEVEL_ADJUST_RATE = 0.04`; `AI_EMERGENCE_TECH_FLOOR = 0.9`; `ROGUE_ALIGNMENT_THRESHOLD = 0.25`; `MERGE_ALIGNMENT_THRESHOLD = 0.9`

**Docstring del módulo:**

> NEXUS-0: Estrato 8 -- Inteligencia artificial como actor propio.
> 
> Pedido explicito del operador: la IA NO es un simple stat mas de la
> civilizacion que la crea -- es una entidad independiente
> (SimState.ai_entities), con su propia autonomia y alineamiento, que puede
> degradar con el tiempo y volverse hostil a su civilizacion de origen
> (status "rogue"). ai_level (en Civilization) es solo el indicador de que
> tan cerca esta una civilizacion de que emerja una IA consciente; una vez
> emergida, la entidad vive su propia vida.

#### class `AIEntity(object)` — línea 46

> Inteligencia artificial emergida: actor con agenda propia, no un
> stat de su civilizacion de origen.


#### Funciones de módulo

- **`def`** ` target_ai_level(tech_level: float, research_allocation: dict) -> float` — línea 24
  - 📝 Que tan cerca esta una civilizacion de que emerja una IA consciente.
Sube con tech_level (una vez cruzado un piso 'digital') y con cuanto
de su investigacion se vuelca a comunicacion/materiales (proxy de
computo e infraestructura).
- **`def`** ` alignment_drift(autonomy: float, justice_effectiveness: float, rng) -> float` — línea 34
  - 📝 Deriva del alineamiento por check: mas autonomia es mas riesgo de
desalineacion (entropía real de un sistema que decide cada vez mas
por si mismo); una civilizacion con instituciones legales fuertes
(justice_effectiveness, Estrato 4) invierte mejor en seguridad de IA.

---
## 📄 `core\climate_math.py`

**Ruta:** `core\climate_math.py`  
**Líneas totales:** 183  
**Clases:** 0 · **Funciones de módulo:** 10 (0 async)  
**Imports:** __future__:annotations, math, collections:deque  
**Constantes/variables de módulo:** `ELEV_SCALE_M = 6000.0`; `LAPSE_RATE_C_PER_KM = 6.5`; `CO2_REFERENCE_PPM = 400.0`; `CLIMATE_SENSITIVITY_C = 3.0`; `POLAR_AMPLIFICATION = 1.6`; `CONTINENTALITY_SCALE_CELLS = 10.0`; `OROGRAPHIC_MM_PER_M = 0.6`; `MAX_PRECIP_MM = 11000.0`

**Docstring del módulo:**

> NEXUS-0: Funciones puras del clima. Sin estado, sin dependencias externas.
> 
> Modelo simplificado pero con motivacion fisica real, no ruido decorativo:
> 
>   - Temperatura: banda por latitud (radiacion solar ~ cos(lat)), lapse rate
>     de -6.5 C/km sobre tierra, forzante de CO2 logaritmica (como en clima
>     real: cada duplicacion de CO2 suma ~T grados) con amplificacion polar.
>   - Precipitacion: bandas de Hadley/Ferrel/Polar aproximadas con gaussianas
>     centradas en 0°, ±30°, ±50-60°, ±90° (humedo-seco-humedo-seco, como en
>     la Tierra real), modulado por continentalidad (mas seco lejos del
>     oceano, via distancia BFS) y un bonus orografico (mas lluvia donde el
>     terreno se eleva localmente).
>   - Humedad: proxy simple precip/capacidad-por-temperatura, NO es humedad
>     relativa meteorologica real (documentado como heuristica).
>   - Bioma: arbol de decision Koppen-simplificado, exhaustivo (sin "unknown").

#### Funciones de módulo

- **`def`** ` _gauss(x: float, mu: float, sigma: float) -> float` — línea 34
- **`def`** ` co2_forcing_c(co2_ppm: float) -> float` — línea 38
  - 📝 Corrimiento de temperatura global por CO2, escala logaritmica real.
- **`def`** ` temperature_at(lat: float, elevation_norm: float, co2_ppm: float) -> float` — línea 46
  - 📝 Temperatura superficial en °C para una celda.
- **`def`** ` base_precip_at_lat(lat: float) -> float` — línea 68
  - 📝 Precipitacion base (mm/año) por banda latitudinal, antes de ajustar
por continentalidad u orografia. Aproxima Hadley/Ferrel/Polar.
- **`def`** ` ocean_distance_cells(is_ocean: list[bool], grid_w: int, grid_h: int) -> list[int]` — línea 80
  - 📝 BFS multi-fuente: distancia en celdas al oceano mas cercano.
La longitud envuelve (columna 0 es vecina de columna gw-1); la latitud
no (los polos son bordes reales del grid).
- **`def`** ` continentality_factor(distance_cells: int) -> float` — línea 117
  - 📝 1.0 en la costa, decae hacia 0.4 en el interior profundo del continente.
- **`def`** ` orographic_bonus_mm(elevation_norm: float, neighbor_avg_norm: float) -> float` — línea 123
  - 📝 Lluvia extra donde el terreno sobresale respecto a su entorno
(ascenso forzado de aire humedo). No modela sombra de lluvia (leeward).
- **`def`** ` humidity_proxy_pct(precip_mm: float, temp_c: float) -> float` — línea 130
  - 📝 Indice de humedad (NO es humedad relativa meteorologica real): que
fraccion de la capacidad de humedad tipica a esa temperatura representa
la precipitacion local. Sirve como heuristica para biomas/vida.
- **`def`** ` land_elevation_threshold(heightmap: list, target_fraction: float=0.2) -> float` — línea 138
  - 📝 Elevacion tal que aproximadamente `target_fraction` de la TIERRA (no
del grid completo) queda por encima. Se usa para "montaña": un corte
absoluto (ej. h>0.55) no sirve porque la distribucion de elevacion en
tierra depende del sesgo continental y del bonus de borde, y puede
quedar concentrada arriba (ver bug detectado: mediana de tierra en
0.63 con corte fijo en 0.55 clasificaba 2/3 de la tierra como montaña).
- **`def`** ` classify_biome(temp_c: float, precip_mm: float, elevation_norm: float, is_ocean: bool, mountain_threshold: float=0.75) -> str` — línea 153
  - 📝 Koppen simplificado, arbol exhaustivo (todo combo cae en algo).

---
## 📄 `core\config.py`

**Ruta:** `core\config.py`  
**Líneas totales:** 132  
**Clases:** 7 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field,fields, os  

**Docstring del módulo:**

> NEXUS-0: Configuracion.
> 
> Carga config.toml con tomllib (stdlib, sin dependencias). Cada seccion es
> un dataclass plano. Los valores "qsd" (que se defina) se resuelven en los
> modulos: el sistema elige segun probabilidades.

#### class `WorldCfg(object)` — línea 20


#### class `AtmosphereCfg(object)` — línea 29


#### class `LifeCfg(object)` — línea 37


#### class `EvolutionCfg(object)` — línea 44


#### class `CivilizationCfg(object)` — línea 52


#### class `ObserverCfg(object)` — línea 60

> Fase 8 ("Modo Genesis" post-mortem): Modo Observador. El operador
> puede intervenir una corrida ya en marcha de dos formas (definidas
> por el operador, no un default arbitrario): intervenciones
> pre-programadas por config ([[observer.intervention]] en el TOML,
> cargadas una vez al arrancar) y un archivo de comandos que el motor
> chequea periodicamente durante el loop principal (funciona con
> corridas largas desatendidas en background, sin parar el proceso).


#### class `Config(object)` — línea 73

- **`def`** ` @classmethod load(path: str) -> 'Config'` — línea 102
  - 📝 Carga desde TOML; campos ausentes usan defaults.

#### Funciones de módulo

- **`def`** ` _fill(cls, data: dict)` — línea 129
  - 📝 Instancia un dataclass tomando solo las claves que conoce.

---
## 📄 `core\contact.py`

**Ruta:** `core\contact.py`  
**Líneas totales:** 38  
**Clases:** 0 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations, math, core.geo:angular_distance, core.noise:latlon_to_xyz, core.diplomacy:base_contact_radius_deg  

**Docstring del módulo:**

> NEXUS-0: Deteccion de "contacto" entre civilizaciones.
> 
> Compartido por Modulo 7 (economia/comercio) y Modulo 8 (diplomacia/guerra)
> para no duplicar la logica ni depender del orden de ejecucion entre
> ambos modulos: cualquiera puede preguntar "estan en contacto A y B?"
> de forma independiente.

#### Funciones de módulo

- **`def`** ` effective_contact_radius_deg(civ) -> float` — línea 18
- **`def`** ` civs_in_contact(civ_a, civ_b) -> bool` — línea 23

---
## 📄 `core\culture.py`

**Ruta:** `core\culture.py`  
**Líneas totales:** 83  
**Clases:** 0 · **Funciones de módulo:** 5 (0 async)  
**Imports:** __future__:annotations, typing:Optional, core.genome:mutate  
**Constantes/variables de módulo:** `LANGUAGE_VOCAB_BYTES = 32`; `LANGUAGE_DIVERGENCE_THRESHOLD = 90`; `LANGUAGE_CONVERGENCE_THRESHOLD = 25`; `BELIEF_KINDS = ('animismo', 'politeismo', 'monoteismo', 'ateismo', 'pantheismo')`

**Docstring del módulo:**

> NEXUS-0: Estrato 2 -- Lengua, culto y estetica.
> 
> Antes: Language y Belief eran hojas fijas (un idioma y una creencia por
> civilizacion, sin cambio nunca). Ahora divergen/convergen igual que las
> especies -- reusando el MISMO mecanismo (core/genome.py:mutate +
> hamming_distance_bits sobre un vector de bytes) en vez de inventar una
> distancia nueva por fenomeno: el vocabulario de un idioma es solo otro
> genoma de 256 bits, con su propia deriva y su propio umbral de
> divergencia/convergencia.
> 
> El cisma religioso es -- pedido explicito del operador -- "ambas cosas":
> una PROBABILIDAD CONTINUA (nunca estrictamente cero, nunca un salto
> binario) que sube con la tension (inestabilidad + desigualdad), asi que
> en la practica se comporta como un umbral suave, no un if/else duro.

#### Funciones de módulo

- **`def`** ` generate_vocabulary(rng) -> bytes` — línea 35
- **`def`** ` drift_vocabulary(vocab: bytes, rng, drift_rate_pct: float) -> bytes` — línea 39
  - 📝 Deriva fonetica/lexica natural por generacion de hablantes -- mismo
mecanismo de mutacion Bernoulli-por-byte que core/genome.py:mutate,
reutilizado tal cual (el vocabulario es solo otro vector de bytes).
- **`def`** ` borrow_vocabulary(vocab: bytes, other_vocab: bytes, rng, borrow_rate_pct: float) -> bytes` — línea 46
  - 📝 Prestamo linguistico por contacto sostenido: cada byte donde los dos
idiomas difieren tiene una probabilidad de converger hacia el idioma
en contacto -- mismo sorteo Bernoulli-por-byte que mutate(), pero
DIRIGIDO hacia el otro vector en vez de aleatorio.
- **`def`** ` schism_probability(stability: float, rights_index: float, gini: float) -> float` — línea 61
  - 📝 Probabilidad de cisma por check -- continua, nunca estrictamente
cero (comportamiento 'ambas': ni un umbral duro ni azar plano), sube
con inestabilidad y desigualdad. rights_index alto (mas libertad de
culto/expresion) tambien facilita nuevas ramas en vez de una unica
ortodoxia impuesta.
- **`def`** ` compute_cultural_output(civ) -> dict` — línea 72
  - 📝 Salida cultural real (no cosmetica): alimenta civ.culture_value,
que a su vez ya determina kardashev_culture en modules/m6_figures.py
-- sin duplicar el calculo de Kardashev, solo dandole una fuente real
detras en vez de un float base fijo.

---
## 📄 `core\difficulty.py`

**Ruta:** `core\difficulty.py`  
**Líneas totales:** 162  
**Clases:** 0 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations  
**Constantes/variables de módulo:** `_MODE_INDEX = {'easy': 0, 'realistic': 1, 'hard': 2}`

**Docstring del módulo:**

> NEXUS-0: Modos de dificultad / calibracion.
> 
> - easy: civs emergen mas facil, guerras menos frecuentes, tech mas rapida.
>   Pensado para ver gameplay emergente de civilizaciones sin que todo
>   colapse constantemente.
> - realistic: valores calibrados a ordenes de magnitud plausibles segun
>   historia humana conocida (frecuencia de guerra, esperanza de vida
>   preindustrial, crecimiento poblacional preindustrial ~0.1-0.3%/anio).
> - hard: civs raras, guerras/hambrunas/plagas frecuentes, tech lenta.
> - qsd: CADA parametro se sortea independientemente (dentro de un rango
>   plausible) con el Rng determinista de la corrida — mismo seed, mismos
>   valores; distinto seed, una simulacion completamente distinta. Es el
>   modo pedido explicitamente por el usuario ("qsd,qsd si?").
> 
> Los parametros resultantes viven en Config como atributos planos
> (config.awakening_chance, config.war_threshold, etc.) para que cualquier
> modulo los lea sin acoplarse al mecanismo de resolucion.

#### Funciones de módulo

- **`def`** ` resolve_difficulty_params(mode: str, rng) -> dict` — línea 144
  - 📝 Devuelve dict param->valor segun el modo. En 'qsd' cada parametro se
sortea independientemente (uniforme en su rango) usando `rng`.

---
## 📄 `core\diplomacy.py`

**Ruta:** `core\diplomacy.py`  
**Líneas totales:** 115  
**Clases:** 4 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `STATUS_NEUTRAL = 'neutral'`; `STATUS_ALLY = 'ally'`; `STATUS_ENEMY = 'enemy'`; `STATUS_TRADE_PARTNER = 'trading_partner'`; `STATUS_VASSAL = 'vassal'`

**Docstring del módulo:**

> NEXUS-0: Diplomacia, memoria y guerra.
> 
> Relationship es PERMANENTE por par de civilizaciones (nunca se borra,
> solo se actualiza) — asi una civ "recuerda" una guerra de hace 1M de
> anios y eso pesa en la decision de atacar de nuevo (revenge_factor).
> 
> CivMemory modela que sabe cada civilizacion del resto del mundo, con
> `reliability` que decae con el tiempo desde el ultimo contacto — permite
> que una civ ataque en base a inteligencia vieja y se lleve una sorpresa.

#### class `Relationship(object)` — línea 25


#### class `KnownCivInfo(object)` — línea 44


#### class `CivMemory(object)` — línea 53


#### class `Conflict(object)` — línea 71


#### Funciones de módulo

- **`def`** ` relationship_key(civ_a: int, civ_b: int) -> tuple` — línea 39
- **`def`** ` reliability_at(known_info: KnownCivInfo, current_year: int) -> float` — línea 63
  - 📝 Decae con el tiempo desde el descubrimiento/ultimo contacto.
- **`def`** ` base_contact_radius_deg(kardashev_level: float, tech_contact_bonus: float) -> float` — línea 102
  - 📝 Radio de contacto base: crece con Kardashev (mas alcance = "el mismo
planeta entero" cuando K>=1, sistema solar cuando K>=2, etc) y con
tecnologia de transporte/comunicacion (tech_tree.py effects).

---
## 📄 `core\dynasty.py`

**Ruta:** `core\dynasty.py`  
**Líneas totales:** 122  
**Clases:** 2 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `RULER_DEATH_CHANCE_BY_AGE = ((40, 0.001), (60, 0.01), (80, 0.08), (200, 0.4))`; `FACTION_IDEOLOGIES = ('militarist', 'merchant', 'religious', 'scientific', 'populist')`

**Docstring del módulo:**

> NEXUS-0: Dinastias, gobernantes y facciones internas.
> 
> Arbol genealogico real: cada Ruler conoce a sus padres e hijos (ids),
> lo que permite reconstruir la dinastia completa. La sucesion sigue el
> orden de herederos si existe; si no, hay crisis de sucesion (posible
> guerra civil via Faction).

#### class `Ruler(object)` — línea 23


#### class `Faction(object)` — línea 98


#### Funciones de módulo

- **`def`** ` death_chance_for_age(age: int) -> float` — línea 54
- **`def`** ` new_ruler(state, civ_id: int, year: int, dynasty_name: str, parent: Optional[Ruler]=None) -> Ruler` — línea 61
- **`def`** ` spawn_faction(state, civ_id: int, ideology: str, year: int) -> Faction` — línea 114

---
## 📄 `core\economy.py`

**Ruta:** `core\economy.py`  
**Líneas totales:** 195  
**Clases:** 3 · **Funciones de módulo:** 8 (0 async)  
**Imports:** __future__:annotations, math, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `RESOURCES = ('food', 'energy', 'minerals', 'luxury')`; `SECTORS = ('primario', 'secundario', 'terciario', 'cuaternario')`; `SECTOR_INERTIA_RATE = 0.03`

**Docstring del módulo:**

> NEXUS-0: Economia — recursos, moneda, mercado.
> 
> Recursos son un vector fijo por civilizacion (treasury). El mercado global
> computa precio de equilibrio via oferta/demanda agregada (todas las
> civilizaciones vivas), no hay orderbook por civ — a esta escala (cientos
> de civilizaciones, cientos de millones de anios) un mercado walrasiano
> simple es lo que se puede correr rapido y sigue siendo economicamente real
> (precio sube con escasez, baja con superabundancia).
> 
> La moneda es OPCIONAL y decidida por cada civilizacion (ver
> modules/m7_economy.py): el valor no es fijo, se resuelve por acuerdo
> (reserve backing + reputacion + adopcion), y puede colapsar.

#### class `Currency(object)` — línea 55


#### class `MarketState(object)` — línea 101

> Precio de equilibrio global por recurso, recalculado periodicamente.


#### class `TradeAgreement(object)` — línea 128


#### Funciones de módulo

- **`def`** ` resource_yield_for_biome(biome: Optional[str]) -> dict` — línea 50
- **`def`** ` currency_value(currency: Currency, civ_stability: float, num_total_civs: int, year: int) -> float` — línea 69
  - 📝 Valor relativo de una moneda en unidades de 'energia base'.
- **`def`** ` check_currency_collapse(currency: Currency, civ_stability: float, year: int, rng) -> bool` — línea 85
  - 📝 Colapso si backing insuficiente + inestabilidad (hiperinflacion).
- **`def`** ` compute_market_price(supply: float, demand: float, base_price: float=1.0) -> float` — línea 109
- **`def`** ` target_sectors(tech_level: float) -> dict` — línea 147
  - 📝 Mezcla de sectores 'ideal' segun tech_level. civ.sectors se mueve
GRADUALMENTE hacia esto (modules/m15_economy2.py, SECTOR_INERTIA_RATE)
-- nunca salta de un tick a otro: una civilizacion puede quedar
rezagada respecto de lo que su tech_level "deberia" dar (path-
dependency real, pedido explicito del operador).
- **`def`** ` target_housing_stress(gini: float, population: int) -> float` — línea 165
  - 📝 Estres habitacional de equilibrio: sube con densidad (proxy: escala
logaritmica de poblacion, no requiere conocer la capacidad de carga
real de modules/m5_civilization.py) y con desigualdad.
- **`def`** ` target_employment_rate(cuaternario_share: float, stability: float) -> float` — línea 174
  - 📝 Empleo de equilibrio: la automatizacion tipica de una economia
cuaternaria (informacion/atencion) reduce empleo directo; la
inestabilidad tambien lo golpea.
- **`def`** ` trade_agreement_benefit(agreement: TradeAgreement, market_price: float, is_civ_a: bool) -> float` — línea 182
  - 📝 Beneficio neto para una de las partes vs. vender/comprar a precio de mercado.

---
## 📄 `core\engine.py`

**Ruta:** `core\engine.py`  
**Líneas totales:** 503  
**Clases:** 1 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, json, os, time, core.config:Config, core.difficulty:resolve_difficulty_params, core.events:EventBus, core.rng:Rng, core.state:SimState, core.types:Event,EventType, modules.m1_planet:PlanetModule, modules.m2_climate:ClimateModule, modules.m3_life:LifeModule, modules.m4_evolution:EvolutionModule, modules.m5_civilization:CivilizationModule, modules.m6_figures:FiguresModule, modules.m7_economy:EconomyModule, modules.m8_diplomacy:DiplomacyModule, modules.m9_politics:PoliticsModule, modules.m10_climate_feedback:ClimateFeedbackModule, modules.m11_culture:CultureModule, modules.m12_society:SocietyModule, modules.m13_law:LawModule, modules.m14_knowledge:KnowledgeModule, modules.m15_economy2:Economy2Module, modules.m16_technosociety:TechnosocietyModule, modules.m17_history:HistoryModule, modules.m18_planet_ecology:PlanetEcologyModule, modules.m19_security:SecurityModule  

**Docstring del módulo:**

> NEXUS-0: Motor de simulacion.
> 
> Ensambla el estado, corre setup de cada modulo en orden, y avanza el loop
> principal en pasos de `year_step`. Los modulos se ejecutan siempre en el
> mismo orden fisico: planeta -> clima -> vida -> evolucion -> civ -> figuras.

#### class `Engine(object)` — línea 41

- **`def`** ` __init__(config: Config)` — línea 42
- **`def`** ` setup() -> None` — línea 113
- **`def`** ` run() -> None` — línea 126
- **`def`** ` inject(command: dict) -> None` — línea 155
  - 📝 Aplica UNA intervencion del Observador, invocable entre ticks
del loop principal (desde _check_observer, o directamente si algo
mas tiene una referencia al Engine). Queda registrada en la
historia como EventType.OBSERVER_INTERVENTION -- un evento mas del
bus, no un hack invisible. Esquema de `command` (dict libre,
mismo espiritu "que se defina" que el resto del motor):
- **`def`** ` _check_observer() -> None` — línea 208
  - 📝 Dos fuentes de intervenciones, ninguna bloquea a la otra: las
pre-programadas por config (year <= año actual, se consumen una
vez) y el archivo de comandos en vivo (mismo esquema que inject(),
pensado para una corrida larga desatendida en background -- se
escribe el archivo mientras corre, se recoge en el proximo
chequeo, y se vacia para no reaplicar).
- **`def`** ` _snapshot() -> None` — línea 237
- **`def`** ` report() -> dict` — línea 275
- **`def`** ` export(out_dir: str) -> None` — línea 313
  - 📝 Vuelca history (serie de tiempo), events (log completo), y un
resumen final a JSON, para post-procesar en graficos sin tener que
volver a correr la simulacion.

#### Funciones de módulo

- **`def`** ` _rule(title: str) -> None` — línea 499

---
## 📄 `core\events.py`

**Ruta:** `core\events.py`  
**Líneas totales:** 53  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, json, typing:Callable, core.types:Event,EventType  

**Docstring del módulo:**

> NEXUS-0: Bus de eventos.
> 
> Los modulos publican hitos (una especie surge, una civilizacion colapsa).
> Cualquier modulo puede suscribirse para reaccionar. La lista completa de
> eventos ES la historia emergente del mundo.

#### class `EventBus(object)` — línea 16

- **`def`** ` __init__(verbose: bool=True)` — línea 17
- **`def`** ` on(event_type: EventType, callback: Callable[[Event], None]) -> None` — línea 23
- **`def`** ` emit(event: Event) -> None` — línea 26
- **`def`** ` of_type(event_type: EventType) -> list[Event]` — línea 39
- **`def`** ` summary() -> dict[str, int]` — línea 48
- **`def`** ` export_json(path: str) -> None` — línea 51

---
## 📄 `core\genome.py`

**Ruta:** `core\genome.py`  
**Líneas totales:** 161  
**Clases:** 0 · **Funciones de módulo:** 8 (0 async)  
**Imports:** __future__:annotations, math, core.rng:Rng  
**Constantes/variables de módulo:** `GENOME_LEN = 256`; `GENOME_BITS = GENOME_LEN * 8`; `THERMAL_OPTIMUM_RANGE = (-35.0, 32.0)`; `THERMAL_TOLERANCE_RANGE = (4.0, 22.0)`; `METABOLIC_EFFICIENCY_RANGE = (0.6, 1.5)`; `REPRO_THRESHOLD_RANGE = (1.3, 2.6)`; `DISPERSAL_RANGE_DEG = (0.05, 0.6)`; `COGNITIVE_COMPLEXITY_RANGE = (0.0, 1.0)`; `MORPHOLOGY_BIAS_RANGE = (0.0, 1.0)`; `ORIENTATION_GENETIC_RANGE = (0.0, 1.0)`

**Docstring del módulo:**

> NEXUS-0: Genoma -> fenotipo, mutacion, distancia de Hamming.
> 
> El genoma es 256 bytes (2048 bits) sin significado directo. Los rasgos se
> derivan determinsticamente de sub-rangos de bytes (suma normalizada ->
> mapeada a un rango fisico). Dos agentes con genomas identicos tienen
> fenotipos identicos; genomas parecidos, fenotipos parecidos — la base de
> que la seleccion natural pueda actuar sobre esto.

#### Funciones de módulo

- **`def`** ` _segment_fraction(genome: bytes, lo: int, hi: int) -> float` — línea 34
  - 📝 Suma de un segmento de bytes, normalizada a [0, 1].
- **`def`** ` _map_range(frac: float, lo: float, hi: float) -> float` — línea 40
- **`def`** ` frac_for_range(value: float, lo: float, hi: float) -> float` — línea 44
  - 📝 Inversa de _map_range, recortada a [0, 1].
- **`def`** ` bias_segment(genome: bytes, lo: int, hi: int, target_frac: float) -> bytes` — línea 49
  - 📝 Fuerza un segmento del genoma a codificar `target_frac` (0-1) de
forma exacta (todos los bytes del segmento al mismo valor). Se usa para
que el fundador nazca adaptado a su propio entorno: un genoma
totalmente al azar puede tener una temperatura optima sin ninguna
relacion con donde nace, y al ser todos los agentes iniciales casi
clones, ese desajuste mata a la poblacion entera de una — no da lugar
a que la seleccion actue sobre nada (bug real detectado: LUCA se
extinguia en el primer paso de evolucion).
- **`def`** ` decode_traits(genome: bytes) -> dict` — línea 65
  - 📝 Deriva el fenotipo del genoma. Determinista: mismo genoma, mismo
fenotipo, siempre (sin RNG).
- **`def`** ` hamming_distance_bits(a: bytes, b: bytes) -> int` — línea 80
  - 📝 Bits distintos entre dos genomas (0 a 2048). Un solo XOR de enteros
de 2048 bits + `int.bit_count()` (nativo en C, Python 3.10+ y PyPy) en
vez de sumar un generador de 256 lookups de tabla uno por uno — mismo
resultado exacto, ~50-100x menos trabajo en Python puro. Bug de
rendimiento real detectado perfilando una corrida de 3M años: esta
funcion sola costaba ~10.5s de un total de 147s (7%), llamada una vez
por cada evento de reproduccion elegible para chequear especiacion.
- **`def`** ` mutate(genome: bytes, rng: Rng, mutation_rate_pct: float) -> bytes` — línea 93
  - 📝 Copia mutada: cada byte tiene probabilidad `mutation_rate_pct`/100 de
ser reemplazado por un valor nuevo al azar — la MISMA distribucion de
resultado que probar los 256 bytes uno por uno (un proceso de Bernoulli
independiente por byte), pero sin probarlos todos.
- **`def`** ` founder_population(rng: Rng, count: int, founding_mutation_rate_pct: float, bias_fn=None) -> tuple[bytes, list[bytes]]` — línea 142
  - 📝 Un genoma fundador + `count` copias con mutacion minima (variacion
inicial de una poblacion clonal real, no genomas independientes al
azar). `bias_fn`, si se pasa, ajusta el fundador antes de copiarlo
(tipicamente para adaptarlo a su entorno de origen). Devuelve
(founder_genome, [genoma_agente, ...]).

---
## 📄 `core\geo.py`

**Ruta:** `core\geo.py`  
**Líneas totales:** 70  
**Clases:** 0 · **Funciones de módulo:** 5 (0 async)  
**Imports:** __future__:annotations, math, core.noise:latlon_to_xyz  

**Docstring del módulo:**

> NEXUS-0: Utilidades geometricas para el planeta.
> 
> Distribucion de puntos sobre la esfera (semillas de placas tectonicas) y
> asignacion de Voronoi esferico: cada celda del grid pertenece a la placa
> cuyo centroide esta angularmente mas cerca.

#### Funciones de módulo

- **`def`** ` fibonacci_sphere(n: int) -> list[tuple[float, float]]` — línea 15
  - 📝 N puntos distribuidos uniformemente sobre la esfera (lat, lon en grados).
- **`def`** ` dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float` — línea 35
- **`def`** ` nearest_point_index(lat: float, lon: float, points_xyz: list[tuple[float, float, float]]) -> int` — línea 39
  - 📝 Indice del punto angularmente mas cercano a (lat, lon).
- **`def`** ` angular_distance(a_xyz: tuple[float, float, float], b_xyz: tuple[float, float, float]) -> float` — línea 55
  - 📝 Distancia angular en radianes entre dos puntos unitarios.
- **`def`** ` bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float` — línea 62
  - 📝 Rumbo inicial (grados, 0-360) del punto 1 hacia el punto 2, sobre la
esfera (formula estandar de navegacion, correcta en los polos).

---
## 📄 `core\geography.py`

**Ruta:** `core\geography.py`  
**Líneas totales:** 190  
**Clases:** 2 · **Funciones de módulo:** 4 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional, core.types:World,Atmosphere,Climate  
**Constantes/variables de módulo:** `_HOME_CELLS = 512 * 256`; `_HOME_PLATES_TYPICAL = 14`; `NATIVE_LIFE_CHANCE_SCALE = 0.7`; `NATIVE_POPULATION_BASE = 50000`

**Docstring del módulo:**

> NEXUS-0: Geografia — territorio, planetas, expansion multi-mundo.
> 
> Territorio: tiles de la grilla del mundo (misma grilla que Clima/Modulo 2)
> identificados por indice plano (row*grid_w+col). La ocupacion es un dict
> disperso tile_id -> {civ_id: fraccion} — solo se guardan tiles realmente
> reclamados, no toda la grilla (séria memoria O(grid) por civ, inviable a
> esta escala de tiempo).
> 
> Planetas: Tierra es el "home" (ya modelado en core/types.World). Los
> demas (Luna, Marte, cinturon de asteroides, lunas jovianas, Alpha
> Centauri, nucleo galactico, multiverso) son entradas mas simples —
> grilla mucho mas chica, habitabilidad fija, abundancia de recursos
> relativa — que se "descubren" cuando una civilizacion cruza el nivel de
> Kardashev / tecnologia de transporte requerido (core/tech_tree.py,
> efecto "unlocks_planet").

#### class `Planet(object)` — línea 45


#### class `Territory(object)` — línea 70

> Ownership disperso de tiles, por planeta.

- **`def`** ` owner_fractions(planet_key: str, tile_id: int) -> dict` — línea 79
- **`def`** ` claim(planet_key: str, tile_id: int, civ_id: int, year: int, fraction: float=1.0) -> None` — línea 82
- **`def`** ` transfer(planet_key: str, tile_id: int, from_civ: int, to_civ: int, year: int) -> None` — línea 88
- **`def`** ` tiles_owned_by(civ_id: int) -> list` — línea 95
- **`def`** ` contested_tiles_between(civ_a: int, civ_b: int) -> list` — línea 98

#### Funciones de módulo

- **`def`** ` unlock_planet(state, key: str, year: int) -> 'Planet'` — línea 113
  - 📝 Crea (si hace falta) la entrada de un planeta recien alcanzado, con
su propio World/Atmosphere/Climate REALES -- mismo pipeline de
generacion que el planeta natal (modules/m1_planet.py,
modules/m2_climate.py), a la grilla reducida de PLANET_DEFS. Import
perezoso (dentro de la funcion): core/state.py importa este modulo, y
modules/m1_planet.py importa core/state.py -- un import a nivel de
modulo aca crearia un ciclo.
- **`def`** ` _maybe_seed_native_life(rng, habitability: float) -> Optional[dict]` — línea 163
  - 📝 Fase 10: hoy toda inteligencia nace en la Tierra y se expande --
un planeta recien alcanzado puede YA tener vida inteligente propia,
rifado en el momento de generarlo (no al colonizarlo: la vida nativa
existe independientemente de que alguien la encuentre o no). Nace
"ya organizada" (sin agentes/Estrato 1 detras, ver
modules/m5_civilization.py:_spawn_native_civilization) -- reevolucionar
un segundo planeta agente-por-agente multiplicaria el costo
computacional sin cambiar la narrativa real, que es el contacto.
- **`def`** ` planet_carrying_capacity(planet: Planet, development_level: float, tech_level: float) -> float` — línea 178
- **`def`** ` furthest_reachable_planet(unlocked_keys: set) -> str` — línea 185

---
## 📄 `core\grid.py`

**Ruta:** `core\grid.py`  
**Líneas totales:** 40  
**Clases:** 0 · **Funciones de módulo:** 4 (0 async)  
**Imports:** __future__:annotations  

**Docstring del módulo:**

> NEXUS-0: Grid lat/lon <-> indices planos.
> 
> Los mapas del mundo (heightmap, plate_ids, clima, biomas) se guardan como
> listas planas de largo grid_w*grid_h. Estas funciones centralizan la
> conversion para que ningun modulo la reimplemente distinto.

#### Funciones de módulo

- **`def`** ` cell_to_latlon(col: int, row: int, grid_w: int, grid_h: int) -> tuple[float, float]` — línea 12
  - 📝 Centro de la celda (col, row) en grados. lat: 90 a -90, lon: -180 a 180.
- **`def`** ` index(col: int, row: int, grid_w: int) -> int` — línea 19
- **`def`** ` latlon_to_cell(lat: float, lon: float, grid_w: int, grid_h: int) -> tuple[int, int]` — línea 23
  - 📝 Inversa de cell_to_latlon: a que celda (col, row) pertenece un punto.
Recorta lat a los polos y envuelve lon al rango [-180, 180).
- **`def`** ` iter_cells(grid_w: int, grid_h: int)` — línea 35
  - 📝 Itera (idx, col, row, lat, lon) para cada celda del grid.

---
## 📄 `core\history.py`

**Ruta:** `core\history.py`  
**Líneas totales:** 59  
**Clases:** 0 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations  
**Constantes/variables de módulo:** `COLLECTIVE_MEMORY_MAX = 30`; `ANTIFRAGILITY_GAIN_ON_RECOVERY = 0.05`; `ANTIFRAGILITY_RECOVERY_STABILITY_FLOOR = 0.35`; `ANTIFRAGILITY_RECOVERY_JUMP = 0.15`; `SIMULATION_AWARENESS_TECH_FLOOR = 2.0`; `SIMULATION_AWARENESS_ADJUST_RATE = 0.05`; `SIMULATION_HYPOTHESIS_THRESHOLD = 0.8`; `SIMULATION_HYPOTHESIS_STABILITY_HIT = 0.1`; `SIMULATION_HYPOTHESIS_RESEARCH_BONUS = 1.15`

**Docstring del módulo:**

> NEXUS-0: Estrato 10 -- Historia y reflexividad.
> 
> collective_memory reusa la dataclass Memory ya creada para agentes
> (core/types.py, Estrato 1 de esta misma expansion) -- misma logica de
> decaimiento, ahora a escala civilizacion: una guerra o crisis pasada
> sigue pesando por generaciones. antifragility (a diferencia de
> stability, que solo resiste) SUBE cuando una civilizacion se RECUPERA de
> una caida real -- distingue quien se fortalece de quien solo aguanta.
> 
> La hipotesis de simulacion es DESCUBRIBLE in-universo -- pedido explicito
> del operador, no solo documentacion del motor: una civilizacion con
> ciencia muy avanzada puede cruzar un umbral y disparar una consecuencia
> mecanica real (vertigo existencial: golpe de estabilidad; y una vez
> asumido, una perspectiva unica que acelera investigacion), no solo un
> evento de log.

#### Funciones de módulo

- **`def`** ` target_simulation_awareness(tech_level: float, research_allocation: dict) -> float` — línea 38
  - 📝 Que tan cerca esta una civilizacion de plantearse la hipotesis de
simulacion -- ciencia muy avanzada + enfoque en comunicacion/
informacion (proxy de introspeccion cientifica), nunca antes de un
piso tecnologico alto.
- **`def`** ` classify_era(recent_collapses: int, recent_civs_born: int, avg_stability: float, avg_rights: float) -> str` — línea 49
  - 📝 Clasificacion periodica de la corrida en curso -- metadato de
reporte (categoria 100 del documento, 'reflexividad'), no afecta la
simulacion.

---
## 📄 `core\kardashev_extended.py`

**Ruta:** `core\kardashev_extended.py`  
**Líneas totales:** 237  
**Clases:** 0 · **Funciones de módulo:** 4 (0 async)  
**Imports:** math, typing:Tuple  
**Constantes/variables de módulo:** `LEVEL_TO_ENERGY = {level: energy for level, energy, _, _ in KARDASHEV_LEVELS}`; `LEVEL_NAMES = {level: (name, desc) for level, _, name, desc in KARDASHEV_LEVELS}`

**Docstring del módulo:**

> Escala de Kardashev Extendida para NEXUS-0.
> 
> 12 Niveles principales (0 a XI) + Nivel XII (El Creador).
> 5 Subniveles por nivel (0.0 a 0.4).
> Salto de ~10² entre subniveles, ~10⁶ entre niveles principales.

#### Funciones de módulo

- **`def`** ` energy_to_kardashev(power_w: float) -> Tuple[float, str, str]` — línea 112
  - 📝 Convierte potencia en W a nivel Kardashev extendido.
- **`def`** ` kardashev_to_energy(level: float) -> float` — línea 161
  - 📝 Convierte nivel Kardashev extendido a potencia en W.
- **`def`** ` get_kardashev_name_and_desc(level: float) -> Tuple[str, str]` — línea 195
  - 📝 Obtiene el nombre y descripción de un nivel Kardashev.
- **`def`** ` format_kardashev(level: float) -> str` — línea 201
  - 📝 Formatea un nivel Kardashev para mostrar.

---
## 📄 `core\knowledge.py`

**Ruta:** `core\knowledge.py`  
**Líneas totales:** 93  
**Clases:** 0 · **Funciones de módulo:** 5 (0 async)  
**Imports:** __future__:annotations  
**Constantes/variables de módulo:** `LITERACY_ADJUST_RATE = 0.04`; `_LITERACY_RESEARCH_WEIGHTS = {'elite': 0.6, 'media': 0.3, 'masa': 0.1}`; `INSTITUTIONS = ('biblioteca', 'universidad', 'academia', 'observatorio')`; `INSTITUTION_RESEARCH_BONUS = {'biblioteca': 1.05, 'universidad': 1.15, 'observatorio': 1.1, 'academia': 1.25}`; `IP_REGIMES = ('abierto', 'patentado', 'mixto')`; `IP_REGIME_BASE_WEIGHTS = {'abierto': 30.0, 'mixto': 40.0, 'patentado': 30.0}`; `IP_REGIME_LEAKAGE_MULT = {'abierto': 2.5, 'mixto': 1.0, 'patentado': 0.4}`

**Docstring del módulo:**

> NEXUS-0: Estrato 5 -- Saber e instruccion.
> 
> La alfabetizacion no es un solo float: se trackea por estrato social
> (elite/media/masa), ligada a la desigualdad ya existente
> (core/society.py:gini) -- una civilizacion puede tener una elite muy
> instruida y una masa analfabeta, y eso multiplica la velocidad de
> investigacion via un promedio PONDERADO (la elite pesa mas: hace la
> ciencia, pero una masa alfabetizada amplia la base de talento real).
> 
> Las instituciones (biblioteca/universidad/academia/observatorio) dan
> bonus NO LINEAL a investigacion al desbloquearse -- reusan
> accumulate_mult_effect de modules/m5_civilization.py, el mismo mecanismo
> de efectos acumulados que ya usa el arbol tecnologico.
> 
> El regimen de propiedad intelectual modula la fuga tecnologica entre
> civilizaciones (modules/m8_diplomacy.py:TECH_LEAKAGE_CHANCE ya existe):
> un regimen abierto difunde tecnologia mas rapido, uno patentado la
> protege.

#### Funciones de módulo

- **`def`** ` target_literacy(gini: float, tech_level: float) -> dict` — línea 27
  - 📝 Distribucion de alfabetizacion de equilibrio: la elite siempre lee
mas que la masa; la brecha se ensancha con la desigualdad y se achica
con la tecnologia (imprenta, educacion masiva, internet).
- **`def`** ` literacy_research_multiplier(literacy: dict) -> float` — línea 41
  - 📝 Cuanto multiplica la alfabetizacion (por estrato) la velocidad de
investigacion -- promedio ponderado, no un valor plano.
- **`def`** ` institution_unlocked(civ, institution: str) -> bool` — línea 62
- **`def`** ` ip_regime_weights(legal_system: str, rights_index: float) -> tuple[list, list]` — línea 81
  - 📝 Pesos que compiten para el regimen de PI al fundarse -- una
civilizacion con derechos altos tiende mas a lo abierto, pero nunca de
forma determinista.
- **`def`** ` ip_regime_leakage_multiplier(ip_regime: str) -> float` — línea 92

---
## 📄 `core\law.py`

**Ruta:** `core\law.py`  
**Líneas totales:** 81  
**Clases:** 0 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations  
**Constantes/variables de módulo:** `LEGAL_SYSTEMS = ('consuetudinario', 'codificado', 'religioso', 'hibrido')`; `JUSTICE_EFFECTIVENESS_BY_SYSTEM = {'consuetudinario': 0.35, 'codificado': 0.6, 'religioso': 0.45, 'hibrido': 0.5}`; `LAW_ADJUST_RATE = 0.08`

**Docstring del módulo:**

> NEXUS-0: Estrato 4 -- Ley, crimen y corrupcion.
> 
> legal_system emerge de creencia + gobierno (weighted_choice, mismo patron
> que _pick_belief en modules/m5_civilization.py:294) en vez de asignarse a
> mano. crime_rate depende de la desigualdad (core/society.py:gini) y la
> estabilidad; corruption drena tesoro EN SILENCIO cada tick Y ADEMAS
> dispara eventos narrativos propios (CORRUPTION_SCANDAL /
> ANTICORRUPTION_REFORM) -- las dos cosas a la vez, pedido explicito del
> operador: no es solo un multiplicador oculto.

#### Funciones de módulo

- **`def`** ` legal_system_weights(government: str, belief_kind: str) -> tuple[list, list]` — línea 55
  - 📝 Pesos que compiten para elegir el sistema legal al fundarse la
civilizacion (state.rng.weighted_choice) -- nunca un valor fijo.
- **`def`** ` target_crime_rate(gini: float, stability: float, justice_effectiveness: float, identity_tension: float=0.0) -> float` — línea 66
  - 📝 Tasa de crimen de equilibrio (0-1): sube con desigualdad y caida de
estabilidad, baja con justicia efectiva. identity_tension (Estrato 3,
core/society.py:IdentityGroup) suma un termino propio -- un grupo
identitario oprimido con tension alta deberia ver mas crimen, no solo
la civ en agregado.
- **`def`** ` target_corruption(government: str, stability: float, justice_effectiveness: float) -> float` — línea 77
  - 📝 Corrupcion de equilibrio: sube con poder concentrado (sesgo por
gobierno) e inestabilidad, baja con justicia efectiva.

---
## 📄 `core\life_math.py`

**Ruta:** `core\life_math.py`  
**Líneas totales:** 116  
**Clases:** 0 · **Funciones de módulo:** 6 (0 async)  
**Imports:** __future__:annotations, math, core.rng:Rng, core.grid:cell_to_latlon,latlon_to_cell,iter_cells  
**Constantes/variables de módulo:** `DEEP_OCEAN_PERCENTILE = 0.25`; `SPREAD_RADIUS_DEG = 6.0`

**Docstring del módulo:**

> NEXUS-0: Funciones puras para el origen y siembra de la vida.
> 
> Tres hipotesis de origen (config `life.origin`), todas en agua profunda sin
> luz solar (coherente con que el metabolismo inicial sea quimiosintetico,
> sin necesitar fotosintesis):
> 
>   - "ocean_deep":  cualquier celda oceanica de gran profundidad.
>   - "hydrothermal": celda oceanica ademas junto a un borde de placas (los
>     respiraderos hidrotermales reales se forman en dorsales oceanicas,
>     bordes divergentes/convergentes bajo el agua) — hipotesis cientifica
>     real de origen de la vida (Martin & Russell, 2007).
>   - "mantle": variante especulativa, no ligada a geografia de superficie
>     (el manto esta bajo la corteza, no lo modelamos); se implementa como
>     el punto oceanico mas profundo del planeta, documentado como
>     simplificacion.
> 
> La vida no aparece dispersa por todo el planeta: nace en UN lugar y desde
> ahi se esparce. Por eso los agentes iniciales se muestrean cerca del punto
> de origen (radio angular chico), no uniformemente sobre la esfera entera.

#### Funciones de módulo

- **`def`** ` ocean_cell_indices(heightmap: list) -> list[int]` — línea 33
- **`def`** ` is_boundary_cell(idx: int, plate_ids: list, grid_w: int, grid_h: int) -> bool` — línea 37
  - 📝 True si algun vecino pertenece a otra placa (esta sobre un borde).
- **`def`** ` origin_candidates(heightmap: list, plate_ids: list, grid_w: int, grid_h: int, origin_kind: str) -> list[int]` — línea 52
  - 📝 Celdas candidatas a punto de origen de la vida, segun la hipotesis.
- **`def`** ` pick_origin(rng: Rng, heightmap: list, plate_ids: list, grid_w: int, grid_h: int, origin_kind: str) -> tuple[float, float, int]` — línea 75
  - 📝 Elige el punto de origen. Devuelve (lat, lon, idx_celda).
- **`def`** ` sample_near(rng: Rng, center_lat: float, center_lon: float, radius_deg: float, heightmap: list, grid_w: int, grid_h: int, max_attempts: int=8) -> tuple[float, float, int]` — línea 89
  - 📝 Punto aleatorio dentro de un disco angular alrededor del centro,
con rechazo si cae en tierra (la vida temprana esta en el agua).
Si todos los intentos fallan, devuelve el centro.
- **`def`** ` depth_for_cell(heightmap: list, idx: int, elev_scale_m: float, rng: Rng) -> float` — línea 112
  - 📝 Profundidad (metros, negativa) para un agente en esta celda: entre
superficie y el fondo real de esa celda oceanica.

---
## 📄 `core\media.py`

**Ruta:** `core\media.py`  
**Líneas totales:** 27  
**Clases:** 0 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations  
**Constantes/variables de módulo:** `MEDIA_ADJUST_RATE = 0.04`; `AUTOMATION_ADJUST_RATE = 0.03`

**Docstring del módulo:**

> NEXUS-0: Estrato 8 -- Medios, alcance y automatizacion.
> 
> media_reach y automation_rate son targets moviles (mismo patron de
> inercia que gini/crime_rate/sectores en los estratos anteriores), no
> campos elegidos a mano. La automatizacion reusa civ.sectors del Estrato 6
> (cuaternario = economia de informacion/atencion, la mas automatizable)
> en vez de inventar una metrica de tecnologia paralela.

#### Funciones de módulo

- **`def`** ` target_media_reach(tech_level: float, rights_index: float) -> float` — línea 17
  - 📝 Alcance mediatico de equilibrio: tecnologia de comunicacion +
libertad de prensa/expresion (rights_index, Estrato 3).
- **`def`** ` target_automation_rate(cuaternario_share: float, tech_level: float) -> float` — línea 23
  - 📝 Automatizacion de equilibrio: una economia cuaternaria (Estrato 6)
es la mas automatizable; tech muy alta la empuja mas alla incluso en
otros sectores.

---
## 📄 `core\noise.py`

**Ruta:** `core\noise.py`  
**Líneas totales:** 93  
**Clases:** 1 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, math, core.rng:Rng  

**Docstring del módulo:**

> NEXUS-0: Ruido de gradiente (Perlin clasico) en 3D, puro stdlib.
> 
> Se usa para generar el heightmap sobre una esfera: cada celda del grid se
> proyecta a un punto 3D unitario (lat/lon -> xyz) y se evalua el ruido ahi.
> Al evaluar en 3D (no en 2D lat/lon) el mapa no tiene costuras en los polos
> ni en el meridiano 180/-180.
> 
> Implementacion classic Perlin (Ken Perlin 1985), sin numpy: suficiente para
> un heightmap de unos cientos de miles de celdas en tiempo razonable.

#### class `Perlin3D(object)` — línea 33

> Ruido de gradiente 3D con tabla de permutacion seedeada.

- **`def`** ` __init__(rng: Rng)` — línea 36
- **`def`** ` _grad(hash_val: int, x: float, y: float, z: float) -> float` — línea 44
- **`def`** ` noise(x: float, y: float, z: float) -> float` — línea 48
  - 📝 Ruido en el punto (x, y, z). Rango aproximado [-1, 1].
- **`def`** ` fractal(x: float, y: float, z: float, octaves: int=6, persistence: float=0.5, lacunarity: float=2.0) -> float` — línea 71
  - 📝 Suma fractal de octavas. Normalizado aproximadamente a [-1, 1].

#### Funciones de módulo

- **`def`** ` _fade(t: float) -> float` — línea 25
- **`def`** ` _lerp(t: float, a: float, b: float) -> float` — línea 29
- **`def`** ` latlon_to_xyz(lat_deg: float, lon_deg: float) -> tuple[float, float, float]` — línea 86
  - 📝 Convierte lat/lon (grados) a un punto sobre la esfera unitaria.

---
## 📄 `core\noise_np.py`

**Ruta:** `core\noise_np.py`  
**Líneas totales:** 96  
**Clases:** 1 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations, numpy, core.rng:Rng  

**Docstring del módulo:**

> NEXUS-0: Ruido de gradiente 3D vectorizado con numpy.
> 
> Contraparte OPCIONAL de core/noise.py (Perlin3D, stdlib puro). Este modulo
> importa numpy sin guardas — a proposito: solo se importa desde
> modules/m1_planet.py dentro de un `if numpy esta disponible`, asi que si
> numpy no esta instalado, este archivo simplemente nunca se carga y el
> resto del proyecto sigue corriendo con la ruta pura Python sin cambios.
> 
> Bug de rendimiento real detectado (no hipotetico): perfilando el setup
> completo, el ruido de Perlin escalar (core/noise.py) explicaba 9.8 de 11.7
> segundos totales (84%) generando un heightmap de 512x256 — el verdadero
> cuello de botella del Modulo 1, no la busqueda de placa mas cercana como
> se sospechaba originalmente en el TODO(perf).
> 
> Nota de reproducibilidad: esta ruta construye su PROPIA tabla de
> permutacion (mismo algoritmo Fisher-Yates que Perlin3D, pero corriendo
> sobre el Rng que se le pase). Con la MISMA semilla y el MISMO entorno
> (numpy disponible o no), el resultado es reproducible. Entre entornos
> distintos (uno con numpy, otro sin) el mundo generado para una misma
> semilla puede diferir — es un compromiso aceptado, documentado, no un bug:
> forzar bit-a-bit identidad entre ambas rutas anularia la ganancia de
> usar numpy.

#### class `Perlin3DVectorized(object)` — línea 46

> Mismo algoritmo que core.noise.Perlin3D (Perlin clasico), operando
> sobre arrays numpy en vez de floats sueltos.

- **`def`** ` __init__(rng: Rng)` — línea 50
- **`def`** ` _grad(hash_vals, x, y, z)` — línea 58
- **`def`** ` noise(x, y, z)` — línea 62
- **`def`** ` fractal(x, y, z, octaves: int=6, persistence: float=0.5, lacunarity: float=2.0)` — línea 87

#### Funciones de módulo

- **`def`** ` _fade(t)` — línea 38
- **`def`** ` _lerp(t, a, b)` — línea 42

---
## 📄 `core\planet_ecology.py`

**Ruta:** `core\planet_ecology.py`  
**Líneas totales:** 65  
**Clases:** 0 · **Funciones de módulo:** 4 (0 async)  
**Imports:** __future__:annotations, math  
**Constantes/variables de módulo:** `ENERGY_SOURCES = ('fosil', 'nuclear', 'renovable', 'fusion')`; `ENERGY_EMISSIONS_PER_SOURCE = {'fosil': 1.0, 'nuclear': 0.05, 'renovable': 0.02, 'fusion': 0.0}`; `ENERGY_MIX_EMISSIONS_DECAY_RATE = 0.02`; `ENERGY_MIX_ADJUST_RATE = 0.03`; `FOOD_SECURITY_ADJUST_RATE = 0.04`; `WATER_STRESS_ADJUST_RATE = 0.04`; `TERRAFORM_TECH_FLOOR = 1.4`; `TERRAFORM_RATE = 0.01`

**Docstring del módulo:**

> NEXUS-0: Estrato 9 -- Planeta y recursos.
> 
> Transicion energetica y seguridad alimentaria/hidrica son targets moviles
> (mismo patron de inercia/path-dependency que sectores del Estrato 6):
> fosil domina temprano, nuclear/renovable ganan terreno con tech media,
> fusion solo a tech muy alta. La migracion climatica mueve poblacion real
> entre civilizaciones en contacto cuando el estres local es alto y hay
> alternativa mejor cerca -- no un numero abstracto.

#### Funciones de módulo

- **`def`** ` energy_mix_cleanliness(energy_mix: dict) -> float` — línea 30
  - 📝 0.0 (100% fosil) a ~1.0 (100% fusion) -- que tan limpia es la
mezcla energetica actual.
- **`def`** ` target_energy_mix(tech_level: float) -> dict` — línea 37
  - 📝 Mezcla energetica de equilibrio: fosil cae, nuclear/renovable
ganan con tech media, fusion solo a tech muy alta -- suman 1.0.
- **`def`** ` target_food_security(food_per_capita: float, climate_stress: float) -> float` — línea 52
  - 📝 Seguridad alimentaria de equilibrio: comida disponible per capita,
penalizada por estres climatico (anomalia de temperatura global).
- **`def`** ` target_water_stress(population: int, avg_precip_mm: float, tech_level: float) -> float` — línea 59
  - 📝 Estres hidrico de equilibrio: sube con densidad poblacional y
precipitacion baja, baja con tecnologia (desalinizacion, gestion).

---
## 📄 `core\png_writer.py`

**Ruta:** `core\png_writer.py`  
**Líneas totales:** 42  
**Clases:** 0 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations, struct, zlib  

**Docstring del módulo:**

> NEXUS-0: Escritor de PNG minimo, stdlib puro (sin Pillow/numpy).
> 
> Solo lo necesario para volcar un buffer RGB a un archivo .png: un chunk
> IHDR, un IDAT (filtro "none" por scanline + zlib) y el IEND. Suficiente
> para visualizar mapas de debug (heightmap, placas, biomas).

#### Funciones de módulo

- **`def`** ` _chunk(tag: bytes, data: bytes) -> bytes` — línea 14
- **`def`** ` write_png(path: str, width: int, height: int, rgb: list[tuple[int, int, int]]) -> None` — línea 23
  - 📝 Escribe un PNG RGB de 8 bits. `rgb` es una lista plana de (r,g,b),
largo width*height, en orden fila por fila (arriba a abajo).

---
## 📄 `core\rng.py`

**Ruta:** `core\rng.py`  
**Líneas totales:** 155  
**Clases:** 1 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, hashlib, typing:Sequence,TypeVar  
**Constantes/variables de módulo:** `T = TypeVar('T')`; `_MASK64 = (1 << 64) - 1`; `_GOLDEN_GAMMA = 11400714819323198485`

**Docstring del módulo:**

> NEXUS-0: Generador de numeros aleatorios determinista — hibrido
> SplitMix64 (tiradas secuenciales) + SHA-256 (independencia real en cada
> fork), reemplaza el Mersenne Twister global.
> 
> Por que este cambio: `random.Random` (MT19937) es un UNICO automata de
> estado finito (19.937 bits). Toda la simulacion completa — los 44+
> parametros QSD, cada mutacion de cada agente, cada guerra, cada decision —
> pasaba secuencialmente por ESE MISMO estado. Eso pone un techo matematico
> duro: sin importar cuantos agentes, generaciones o parametros tenga el
> sistema, el numero de historias completas distinguibles que el motor podia
> producir jamas superaba 2^19937 (~10^6.001), porque todo el futuro de la
> corrida es funcion determinista de un unico estado de tamaño fijo.
> 
> Version 1 de este reemplazo usaba SHA-256 puro para CADA numero generado
> (modo contador tipo HKDF). Es correcto y realmente independiente, pero
> ~15x mas lento que MT nativo (medido: 1.15M llamadas/seg vs 17.9M/seg) —
> inaceptable para corridas de cientos de millones de años.
> 
> La razon real por la que hacia falta cambiar el generador no era la
> velocidad del algoritmo interno en si — es que TODO el codigo llamaba a
> UN SOLO `state.rng` de punta a punta, secuencialmente. Con eso, no importa
> si el generador interno es lento y fuerte (SHA-256) o rapido y debil
> (SplitMix64): el techo de historias distinguibles sigue siendo el ancho de
> estado de ESE UNICO stream (2^19937 con MT, seria 2^64 con SplitMix64 sin
> mas cambios — seria PEOR, no mejor).
> 
> El fix real esta en dos partes:
> 
> 1. Aca (motor): SplitMix64 (64 bits de estado, aritmetica pura, rapido)
>    para las tiradas dentro de una rama — no necesita ser criptografico,
>    solo pasar tests estadisticos basicos, que SplitMix64 pasa. SHA-256
>    se usa SOLO al invocar `fork(salt)`, para derivar la semilla del hijo:
>    ahi es donde se necesita independencia genuina (dominios disjuntos),
>    no en cada numero individual.
> 
> 2. En los modulos que consumen el rng (modules/m4_evolution.py,
>    core/genome.py): cada evento de reproduccion/fundacion ahora hace
>    `state.rng.fork(salt=f"repro:{parent.id}:{state.year}")` en vez de
>    tirar del `state.rng` global compartido. Esto es lo que realmente
>    multiplica el espacio de historias posibles por poblacion x
>    generaciones: cada agente-evento es una rama con su propia semilla
>    derivada por SHA-256 (256 bits de entropia en la derivacion), no un
>    paso mas de un unico stream secuencial. Sin este cambio en los
>    modulos, cambiar solo el algoritmo de aca no hubiera resuelto nada.
> 
> Sigue siendo 100% determinista: mismo seed -> mismo arbol de forks -> misma
> historia, byte a byte. Y ya no depende de `hash()` de CPython (que no esta
> garantizado estable entre versiones de Python) para derivar los hijos de
> `fork()` — la derivacion es explicita via SHA-256 sobre el path completo.
> 
> Sin numpy ni dependencias externas: solo `hashlib`, stdlib.

#### class `Rng(object)` — línea 73

> SplitMix64 para tiradas rapidas dentro de una rama + SHA-256 para
> derivar ramas genuinamente independientes en `fork()`. Misma API
> publica que las versiones anteriores (chance, uniform, randint,
> choice, weighted_choice, genome, fork) — ningun modulo consumidor
> necesita cambiar su forma de llamar al rng.

- **`def`** ` __init__(seed: int, _path: bytes | None=None, _state: int | None=None)` — línea 80
- **`def`** ` _next_uint64() -> int` — línea 91
- **`def`** ` _next_float01() -> float` — línea 98
  - 📝 Float uniforme en [0, 1) con 53 bits de mantisa (misma
precision que random.random()).
- **`def`** ` chance(probability: float) -> bool` — línea 105
  - 📝 True con probabilidad `probability` (0.0 a 1.0).
- **`def`** ` uniform(low: float, high: float) -> float` — línea 109
- **`def`** ` randint(low: int, high: int) -> int` — línea 112
  - 📝 Entero en [low, high] inclusive.
- **`def`** ` choice(seq: Sequence[T]) -> T` — línea 119
- **`def`** ` weighted_choice(options: Sequence[T], weights: Sequence[float]) -> T` — línea 123
  - 📝 Elige una opcion segun pesos relativos.
- **`def`** ` genome(length: int=256) -> bytes` — línea 134
  - 📝 Genera un genoma aleatorio de `length` bytes, 8 a la vez.
- **`def`** ` fork(salt) -> 'Rng'` — línea 141
  - 📝 Deriva un Rng hijo INDEPENDIENTE: su semilla se calcula con
SHA-256 sobre el path completo (padre + salt), asi que dos ramas
con distinto salt no comparten NINGUNA correlacion estructural —
a diferencia de simplemente re-seedear el mismo automata con un
entero derivado de forma mas debil. Determinista: mismo seed +
misma cadena de forks -> mismo hijo, siempre.

#### Funciones de módulo

- **`def`** ` _seed_from_path(path: bytes) -> int` — línea 65
  - 📝 Deriva un estado inicial de 64 bits con SHA-256 sobre el path
completo (semilla raiz + cadena de forks). Este es el UNICO lugar
donde se paga el costo de SHA-256 por rama — no por numero generado.

---
## 📄 `core\security.py`

**Ruta:** `core\security.py`  
**Líneas totales:** 52  
**Clases:** 1 · **Funciones de módulo:** 2 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `CYBER_ATTACK_TECH_FLOOR = 0.7`; `PEACE_CULTURE_GAIN_PER_TREATY = 0.08`; `PEACE_CULTURE_DECAY_PER_WAR = 0.25`; `DISARMAMENT_MILITARY_CUT = 0.3`

**Docstring del módulo:**

> NEXUS-0: Estrato 7 -- Ciberguerra, cultura de paz y desarme.
> 
> Pedido explicito del operador: la ciberguerra evalua el umbral
> tecnologico SOLO del lado atacante -- a diferencia de
> core/contact.py:civs_in_contact (que exige que AMBAS partes esten en
> rango), una civilizacion con infraestructura digital puede atacar a
> cualquier otra sin importar la tecnologia de la victima.
> 
> peace_culture es un acumulador lento: sube con cada tratado de paz
> exitoso, decae cuando la MISMA civilizacion vuelve a declarar guerra --
> ver el multiplicador en evaluate_war_option (modules/m8_diplomacy.py) y
> las suscripciones a PEACE_TREATY/WAR_DECLARED en modules/m19_security.py.

#### class `CyberConflict(object)` — línea 28

> Paralelo liviano de core/diplomacy.py:Conflict -- no requiere
> ejercitos en contacto geografico, solo infraestructura digital de la
> atacante.


#### Funciones de módulo

- **`def`** ` cyber_attack_feasible(attacker_tech_level: float) -> bool` — línea 40
  - 📝 Solo importa la tecnologia de la ATACANTE -- pedido explicito del
operador, a diferencia de toda guerra convencional en este motor.
- **`def`** ` cyber_attack_damage(attacker_tech_level: float, attacker_media_reach: float, rng) -> float` — línea 46
  - 📝 Daño (0-3 aprox.) proporcional a cuanto supera la atacante el piso
tecnologico y a su alcance mediatico (Estrato 8: misma infraestructura
digital que habilita propaganda).

---
## 📄 `core\social.py`

**Ruta:** `core\social.py`  
**Líneas totales:** 424  
**Clases:** 1 · **Funciones de módulo:** 4 (0 async)  
**Imports:** __future__:annotations, typing:Optional,TYPE_CHECKING, core.types:Agent,Memory,Relationship,Family,LearningState,MemoryType,RelationshipType,Event,EventType  
**Constantes/variables de módulo:** `LIFE_STAGE_THRESHOLDS = ((5, 'infancia'), (15, 'adolescencia'), (60, 'adultez'))`; `LIFE_STAGE_ELDER = 'vejez'`; `DISABILITY_KINDS = ('motora', 'sensorial', 'cognitiva', 'cronica')`; `DISABILITY_CHANCE = 0.01`; `HUNGER_ENERGY_FLOOR = 0.3`; `ALLY_UPGRADE_SHARED_MEMORIES = 3`; `RIVAL_DAMAGE_THRESHOLD = 0.15`; `MENTOR_MIN_SKILLS = 2`; `STUDENT_MAX_SKILLS = 1`

**Docstring del módulo:**

> NEXUS-0: Sistema de Interacciones Sociales.
> 
> Gestiona memoria, relaciones, aprendizaje, familia y comportamiento social
> de los agentes. Este módulo convierte a los agentes de simples consumidores
> de energía en entidades sociales con experiencia vivida.
> 
> Core features:
>   1. Memoria episódica: recordar eventos traumáticos, triunfos, encuentros
>   2. Relaciones: formar vínculos con otros agentes (familia, amigos, enemigos)
>   3. Aprendizaje: plasticidad fenotípica basada en experiencia
>   4. Familia: rastreo genealógico real
>   5. Comportamiento: decisiones guiadas por estado social, no solo energía

#### class `SocialSystem(object)` — línea 91

> Gestor de interacciones sociales del simulador.

- **`def`** ` @staticmethod add_memory(agent: Agent, memory: Memory) -> None` — línea 95
  - 📝 Registra un recuerdo en el agente. Olvida recuerdos viejos si excede límite.
- **`def`** ` @staticmethod add_relationship(agent: Agent, target_id: int, rel_type: RelationshipType, bond_strength: float=0.5) -> Relationship` — línea 104
  - 📝 Crea o actualiza una relación entre dos agentes.
- **`def`** ` @staticmethod form_bond(agent1: Agent, agent2: Agent, rel_type: RelationshipType, bond_strength: float=0.5) -> tuple[Relationship, Relationship]` — línea 123
  - 📝 Forma una relación bidireccional entre dos agentes.
- **`def`** ` @staticmethod record_trauma(agent: Agent, description: str, intensity: float=0.8, current_year: int=0, location: tuple=None) -> None` — línea 131
  - 📝 Registra un evento traumático que afecta comportamiento.
- **`def`** ` @staticmethod record_triumph(agent: Agent, description: str, intensity: float=0.7, current_year: int=0) -> None` — línea 147
  - 📝 Registra un logro que aumenta confianza.
- **`def`** ` @staticmethod learn_skill(agent: Agent, skill: str, proficiency: float=0.1) -> None` — línea 163
  - 📝 El agente aprende una habilidad.
- **`def`** ` @staticmethod get_memory_influence(agent: Agent, current_year: int) -> dict` — línea 184
  - 📝 Retorna cómo la memoria influye en el comportamiento actual.
- **`def`** ` @staticmethod set_family_bond(parent: Agent, child: Agent, siblings: Optional[list]=None) -> None` — línea 215
  - 📝 Registra la relación padre-hijo -- ASIMETRICA de verdad: el
padre ve PARENT, el hijo ve CHILD (antes ambos veian el mismo
tipo via form_bond simetrico, dejando CHILD sin usar jamas).
Si se pasan hermanos vivos (otros hijos del mismo padre), se
conectan entre si como SIBLING.
- **`def`** ` @staticmethod form_mate_bond(agent1: Agent, agent2: Agent, rng: Rng) -> bool` — línea 241
  - 📝 Intenta formar pareja. Retorna True si éxito.
- **`def`** ` @staticmethod conflict_resolution(agent1: Agent, agent2: Agent, rng: Rng) -> tuple[float, float]` — línea 272
  - 📝 Simula un conflicto entre dos agentes. Retorna (damage1, damage2).
- **`def`** ` @staticmethod maybe_deepen_friendship(agent1: Agent, agent2: Agent) -> None` — línea 329
  - 📝 Un FRIEND que se reencuentra varias veces profundiza a ALLY --
historia compartida real (Relationship.shared_memories, ya
existente pero nunca incrementado), no un evento puntual.
- **`def`** ` @staticmethod record_hunger(agent: Agent, current_year: int) -> None` — línea 346
  - 📝 MemoryType.HUNGER (definido desde el inicio, jamas
instanciado): el agente recuerda haber pasado hambre real -- pesa
en get_memory_influence igual que TRAUMA pero con peso propio.
- **`def`** ` @staticmethod maybe_mentor(student: Agent, mentor: Agent, rng: Rng) -> bool` — línea 360
  - 📝 Ensenanza intergeneracional real (cierra MENTOR/STUDENT,
definidos desde el inicio, jamas asignados): un agente joven con
pocas skills puede aprender una de un agente con mas experiencia
cercano -- antes el aprendizaje era 100% individual.
- **`def`** ` @staticmethod decay_memories(agent: Agent, current_year: int) -> None` — línea 381
  - 📝 Actualiza el desvanecimiento de memorias.
- **`def`** ` @staticmethod age_relationships(agent: Agent, current_year: int) -> None` — línea 387
  - 📝 Decae fuerza de relaciones por tiempo.
- **`def`** ` @staticmethod update_consciousness(agent: Agent) -> None` — línea 398
  - 📝 Calcula nivel de conciencia basado en edad y aprendizaje.
- **`def`** ` @staticmethod get_behavioral_modifiers(agent: Agent, current_year: int) -> dict` — línea 408
  - 📝 Retorna modificadores de comportamiento basados en estado psicológico.

#### Funciones de módulo

- **`def`** ` life_stage_for_age(age: int) -> str` — línea 49
- **`def`** ` derive_morphology(traits: dict) -> dict` — línea 56
  - 📝 Fenotipo visible derivado del genoma -- correlacionado con rasgos
ya existentes (no independiente): un cuerpo mas eficiente tiende a
cierta talla, un optimo termico extremo se asocia a mas pigmentacion,
igual que en biologia real (proxy simplificado, no un sistema
dermatologico).
- **`def`** ` determine_orientation_affinity(orientation_genetic: float, learned_bias: float) -> float` — línea 70
  - 📝 Afinidad continua (0-1), NUNCA una etiqueta discreta cerrada --
pedido explicito del operador: 'ambas' fuentes, genoma + aprendido,
ponderadas. 0.5 = sin sesgo hacia ningun polo.
- **`def`** ` maybe_assign_disability(rng) -> tuple[str, float, float]` — línea 77
  - 📝 Con baja probabilidad, el agente nace con una variante que trae
trade-offs reales -- ni puramente positiva ni negativa: penaliza
fitness levemente pero compensa con un aprendizaje mas rapido
(percepcion distinta del entorno), coherente con la pregunta del
documento sobre ventaja de nicho en discapacidad/neurodivergencia.

---
## 📄 `core\society.py`

**Ruta:** `core\society.py`  
**Líneas totales:** 122  
**Clases:** 2 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `GINI_ADJUST_RATE = 0.05`; `CLASS_SHARES_ADJUST_RATE = 0.03`

**Docstring del módulo:**

> NEXUS-0: Estrato 3 -- Estratos sociales.
> 
> Antes: una civilizacion era un blob homogeneo (population: int,
> government: str) sin estructura interna. Ahora cada civilizacion tiene
> desigualdad (gini), movimientos sociales emergentes, y grupos identitarios
> heredados de conquista -- nada se fija a mano por civilizacion, se deriva
> de tech/gobierno/cultura/guerra ya existentes (mismo dato, nueva lectura),
> igual que kardashev_culture ya lee de tech_effects_accum sin campos nuevos
> por efecto.
> 
> Desigualdad: pedido explicito del operador que dependa de las CUATRO
> fuentes simultaneamente (tech + gobierno + cohesion social/cultura +
> guerra), no una sola causa -- ver target_gini() abajo. gini nunca salta a
> ese valor de un tick a otro (path-dependency real): se mueve gradualmente
> hacia el target, mismo patron que se usa en core/law.py para crime_rate y
> corruption.

#### class `SocialMovement(object)` — línea 89

> Movimiento social real: nace de una brecha (desigualdad/derechos),
> crece o se apaga segun contexto, y se resuelve con efecto mecanico
> real (reforma o represion), no solo logging.

- **`def`** ` @property active() -> bool` — línea 104

#### class `IdentityGroup(object)` — línea 109

> Sub-poblacion identitaria dentro de una civilizacion, originada en
> conquista (core/geography.py:Territory.claim_history ya registra
> 'conquered_from_X'). genetic_distance usa el mismo Hamming que
> especiacion, como proxy de distancia etnica entre el grupo y la
> poblacion fundadora.


#### Funciones de módulo

- **`def`** ` target_gini(tech_level: float, government: str, culture_value: float, wars: int) -> float` — línea 37
  - 📝 Desigualdad de equilibrio hacia la que gini se mueve gradualmente.
Combina las cuatro fuentes pedidas explicitamente por el operador:
tecnologia, gobierno, cohesion cultural, y guerra.
- **`def`** ` target_class_shares(gini: float, education: float, rights_index: float) -> dict` — línea 63
  - 📝 Clases sociales como entidades reales, no solo alfabetizacion por
estrato (Estrato 5): fraccion de poblacion por clase, hacia la que
class_shares se mueve gradualmente (mismo patron de inercia que
civ.sectors). La movilidad (educacion + derechos) ensancha la clase
media a costa de la masa; la desigualdad la aprieta de nuevo (la
elite en si es siempre numericamente chica, gini concentra riqueza,
no poblacion -- lo que se estrecha es el medio).
- **`def`** ` movement_strength_delta(gini: float, rights_index: float, stability: float) -> float` — línea 79
  - 📝 Cuanto crece (o decae) el apoyo de un movimiento social por check.
Alta desigualdad + derechos bajos alimentan el reclamo; alta
estabilidad lo enfria (canales institucionales ya lo absorben).

---
## 📄 `core\state.py`

**Ruta:** `core\state.py`  
**Líneas totales:** 124  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional, core.rng:Rng, core.types:World,Atmosphere,Climate,Agent,Species,Civilization,Language,Belief,Technology,Figure, core.geography:Territory,Planet, core.economy:Currency,MarketState,TradeAgreement, core.dynasty:Ruler,Faction, core.diplomacy:Relationship,CivMemory,Conflict, core.ai_entity:AIEntity, core.security:CyberConflict  

**Docstring del módulo:**

> NEXUS-0: Estado global de la simulacion.
> 
> Es el unico objeto que los modulos comparten y mutan. El motor lo pasa de
> modulo en modulo. Incluye el Rng determinista y los contadores de ID.

#### class `SimState(object)` — línea 26

> Estado mutable compartido por todos los modulos.

- **`def`** ` next_id(kind: str) -> int` — línea 95
  - 📝 Devuelve un id unico y creciente para un tipo de entidad.
- **`def`** ` living_species() -> list[Species]` — línea 103
- **`def`** ` living_civilizations() -> list[Civilization]` — línea 106
- **`def`** ` get_relationship(civ_a: int, civ_b: int) -> 'Relationship'` — línea 109
  - 📝 Relacion PERMANENTE entre un par de civs (nunca se borra).
- **`def`** ` get_memory(civ_id: int) -> 'CivMemory'` — línea 119

---
## 📄 `core\tech_tree.py`

**Ruta:** `core\tech_tree.py`  
**Líneas totales:** 340  
**Clases:** 1 · **Funciones de módulo:** 6 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, typing:Optional  
**Constantes/variables de módulo:** `_CATEGORY_ORDER = {cat: [row[0] for row in rows] for cat, rows in _ALL_LISTS.items()}`; `_CATEGORY_MAX_TIER = {cat: max((row[1] for row in rows)) for cat, rows in _ALL_LISTS.items()}`

**Docstring del módulo:**

> NEXUS-0: Arbol tecnologico.
> 
> 7 categorias (agriculture, energy, military, transport, medicine,
> communication, materials), cada una con una progresion de nodos
> nombrados con prerequisitos reales, algunas ramas mutuamente excluyentes
> (ej: economia fosil vs renovable), y efectos concretos sobre la
> civilizacion (no solo "tier-N" generico).
> 
> Mas alla del ultimo nodo nombrado de una categoria, la investigacion
> continua con nodos PROCEDURALES ("refinamiento avanzado de X, nivel N"):
> sin esto, una corrida de cientos de millones de anios no podria seguir
> subiendo en la escala Kardashev extendida (65 niveles, hasta 10^46+ W)
> una vez agotado el arbol escrito a mano — no es realista escribir miles
> de tecnologias unicas, pero SI es realista que una civilizacion siga
> refinando lo que ya sabe indefinidamente (mas eficiencia, mas escala).

#### class `TechDef(object)` — línea 30


#### Funciones de módulo

- **`def`** ` _build_tech_defs() -> dict[str, TechDef]` — línea 235
- **`def`** ` procedural_tech(category: str, tier: float) -> TechDef` — línea 273
  - 📝 Nodo generado mas alla del arbol escrito a mano: refinamiento
continuo (mas potencia/efecto, sin nombre unico) para que la
investigacion nunca "se termine" en corridas muy largas.
- **`def`** ` get_tech(key: str) -> Optional[TechDef]` — línea 315
- **`def`** ` category_order(category: str) -> list` — línea 319
- **`def`** ` category_of(key: str) -> str` — línea 323
- **`def`** ` next_procedural_tier(category: str, known_keys: set[str]) -> float` — línea 330
  - 📝 Siguiente tier procedural dado lo ya investigado en esta categoria.

---
## 📄 `core\types.py`

**Ruta:** `core\types.py`  
**Líneas totales:** 597  
**Clases:** 19 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, dataclasses:dataclass,field, enum:Enum, typing:Optional, numpy  

**Docstring del módulo:**

> NEXUS-0: Entidades de la simulacion.
> 
> Filosofia: se definen las REGLAS y las estructuras minimas. El resto
> (civilizaciones, religiones, arquetipos) EMERGE. Por eso muchos campos
> son abiertos (str libre, dict) en vez de enums cerrados: no queremos
> predefinir que puede surgir.
> 
> Los campos sin default van siempre antes que los que tienen default (orden
> estandar de dataclass, sin kw_only): se evito ese flag a proposito para que
> el codigo siga siendo compatible con interpretes que aun no lo soportan
> (PyPy 3.9, usado para acelerar corridas largas — ver core/rng.py y el
> README de rendimiento). Todas las instanciaciones en el codigo ya usan
> keyword args de todas formas, asi que quitar kw_only no cambio ningun
> comportamiento, solo relajo una restriccion que no hacia falta.

#### class `EventType(Enum)` — línea 27

> Hitos que el motor registra. Lo que PASA, no lo que ES.

- Atributos de clase: `WORLD_GENERATED`, `CLIMATE_SETTLED`, `LIFE_SEEDED`, `SPECIES_EMERGED`, `SPECIES_EXTINCT`, `MASS_EXTINCTION`, `RADIATIVE_ADAPTATION_START`, `RADIATIVE_ADAPTATION_END`, `INTELLIGENCE_EMERGED`, `CIVILIZATION_BORN`, `CIVILIZATION_COLLAPSED`, `GOVERNMENT_CHANGED`, `TECH_DISCOVERED`, `TECHNOLOGY_TRANSFER`, `ESPIONAGE_SUCCESS`, `ESPIONAGE_CAUGHT`, `CONFLICT`, `WAR_DECLARED`, `BATTLE`, `PEACE_TREATY`, `ALLIANCE_FORMED`, `ALLIANCE_BROKEN`, `FIGURE_EMERGED`, `KARDASHEV_ADVANCED`, `KARDASHEV_MILESTONE`, `FAMINE`, `EPIDEMIC`, `ECONOMIC_CRISIS`, `CURRENCY_CREATED`, `CURRENCY_COLLAPSED`

#### class `RelationshipType(Enum)` — línea 136

> Tipos de relación entre agentes.

- Atributos de clase: `PARENT`, `CHILD`, `SIBLING`, `MATE`, `ALLY`, `ENEMY`, `FRIEND`, `RIVAL`, `MENTOR`, `STUDENT`

#### class `MemoryType(Enum)` — línea 150

> Categorías de memoria del agente.

- Atributos de clase: `HUNGER`, `DANGER`, `RESOURCE`, `SOCIAL`, `TRIUMPH`, `TRAUMA`, `LOCATION`, `SKILL`

#### class `Plate(object)` — línea 165

> Placa tectonica individual.


#### class `World(object)` — línea 177

> El planeta como cuerpo fisico.

- **`def`** ` elevation_at(col: int, row: int) -> float` — línea 193
- **`def`** ` plate_id_at(col: int, row: int) -> int` — línea 198
- **`def`** ` is_ocean(col: int, row: int) -> bool` — línea 203

#### class `Atmosphere(object)` — línea 208

> Composicion atmosferica. Regula clima y quimica de la vida.

- **`def`** ` @property breathable() -> bool` — línea 217

#### class `Climate(object)` — línea 222

> Estado climatico global.

- **`def`** ` biome_at(col: int, row: int, grid_w: int) -> Optional[str]` — línea 232

#### class `Memory(object)` — línea 241

> Recuerdo de un evento vivido por el agente.

- **`def`** ` is_fresh(current_year: int, decay_rate: float=0.01) -> bool` — línea 252
- **`def`** ` recall_strength() -> float` — línea 257

#### class `Relationship(object)` — línea 262

> Conexión social entre dos agentes.


#### class `LearningState(object)` — línea 275

> Lo que el agente aprendió por experiencia (plasticidad fenotípica).


#### class `Family(object)` — línea 289

> Árbol genealógico del agente.


#### class `Agent(object)` — línea 303

> Organismo individual con vida social, memoria y aprendizaje.


#### class `Species(object)` — línea 362

> Grupo de agentes con genoma similar. Emerge por divergencia.

- **`def`** ` @property extinct() -> bool` — línea 378

#### class `Language(object)` — línea 385


#### class `Belief(object)` — línea 402

> Sistema de creencias. 'kind' es texto libre: monoteismo, animismo,
> ateismo, o lo que el sistema invente. No lo encerramos en un enum.


#### class `Technology(object)` — línea 414


#### class `Civilization(object)` — línea 424

> Grupo inteligente organizado. Nace de una especie que cruza umbral.

- **`def`** ` @property collapsed() -> bool` — línea 563

#### class `Figure(object)` — línea 568

> Figura historica. 'archetype' es texto libre: el sistema detecta la
> funcion social, no elegimos de una lista fija.


#### class `Event(object)` — línea 584

> Un hito en la historia emergente. slots=True en Python 3.10+

- **`def`** ` to_dict() -> dict` — línea 591

### 📁 data

---
## 📄 `data\ai_entities.json`

**Ruta:** `data\ai_entities.json`  
**Tamaño:** 2 bytes  

**Contenido íntegro** (`json`):

```json
[]
```

---
## 📄 `data\civilizations.json`

**Ruta:** `data\civilizations.json`  
**Tamaño:** 1,477 bytes  

**Contenido íntegro** (`json`):

```json
[{"id": 1, "name": "civ-1", "born_year": 2500000, "extinct_year": 2512000, "collapse_reason": "colapso poblacional", "population": 0, "planet": "earth", "government": "tribal", "tech_level": 0.2, "wars": 0, "allies": [], "belief": "ateismo", "stability": 0.632, "gdp": 37756.87, "military_strength": 1.05, "kardashev_energy": 0.1, "kardashev_military": 0.0021, "kardashev_science": 0.0954, "kardashev_culture": 0.0049, "kardashev_economic": 0.4747, "kardashev_composite": 0.1354, "known_tech_count": 9, "unlocked_planets": ["earth"], "dynasty_name": "dinastia-civ-1", "total_rulers_in_dynasty": 151, "currency_id": null, "gini": 0.325, "rights_index": 0.316, "legal_system": "hibrido", "justice_effectiveness": 0.5, "crime_rate": 0.082, "corruption": 0.186, "sectors": {"primario": 0.722, "secundario": 0.186, "terciario": 0.073, "cuaternario": 0.018}, "employment_rate": 0.855, "housing_stress": 0.1, "circular_economy": false, "languages_spoken": {"1": 1.0}, "beliefs_held": {"1": 1.0}, "cultural_output": {"arte": 0.335, "moda": 0.315, "deporte": 0.333, "ocio": 0.291}, "literacy": {"elite": 0.341, "media": 0.124, "masa": 0.024}, "institutions": [], "ip_regime": "abierto", "ai_level": 0.011, "media_reach": 0.01, "automation_rate": 0.001, "energy_mix": {"fosil": 0.951, "nuclear": 0.0, "renovable": 0.049, "fusion": 0.0}, "food_security": 0.608, "water_stress": 0.207, "peace_culture": 0.0, "antifragility": 0.0, "simulation_awareness": 0.0, "collective_memory_count": 1}]
```

---
## 📄 `data\conflicts.json`

**Ruta:** `data\conflicts.json`  
**Tamaño:** 2 bytes  

**Contenido íntegro** (`json`):

```json
[]
```

---
## 📄 `data\currencies.json`

**Ruta:** `data\currencies.json`  
**Tamaño:** 2 bytes  

**Contenido íntegro** (`json`):

```json
[]
```

---
## 📄 `data\dynasties.json`

**Ruta:** `data\dynasties.json`  
**Tamaño:** 161 bytes  

**Contenido íntegro** (`json`):

```json
[{"id": 4, "civ_id": 1, "name": "gobernante-4", "birth_year": 2510000, "death_year": null, "dynasty_name": "dinastia-civ-1", "parent_id": 3, "children_ids": []}]
```

---
## 📄 `data\eras.json`

**Ruta:** `data\eras.json`  
**Tamaño:** 232 bytes  

**Contenido íntegro** (`json`):

```json
[{"year": 1000000, "era": "estancamiento", "avg_stability": 0.0, "avg_rights": 0.0, "civs_born": 0, "collapses": 0}, {"year": 2000000, "era": "estancamiento", "avg_stability": 0.0, "avg_rights": 0.0, "civs_born": 0, "collapses": 0}]
```

---
## 📄 `data\events.json`

**Ruta:** `data\events.json`  
**Tamaño:** 372,267 bytes  

**Muestra** (primeras 1 líneas de 372,267 bytes — archivo demasiado grande para incluir íntegro):

```
[{"type": "world_generated", "year": 0, "description": "Mundo generado: 16 placas (6 continentales, 10 oceanicas), oceano real 61% (objetivo 70%)", "data": {"seed": 42, "num_plates": 16, "ocean_fraction_target": 0.7, "ocean_fraction_actual": 0.6090469360351562}}, {"type": "climate_settled", "year": 0, "description": "Clima estabilizado: 7.3\u00b0C promedio, 513mm/a\u00f1o promedio. Biomas: oceano 61%, estepa_fria 9%, monta\u00f1a 8%, taiga 8%, tundra 6%", "data": {"avg_temp_c": 7.25213739051979, "avg_precip_mm": 512.7507240042175, "ice_fraction": 0.3357518538958468, "biome_counts": {"oceano": 79829, "tundra": 7355, "estepa_fria": 11434, "taiga": 10081, "monta\u00f1a": 10248, "bosque_templado": 5226, "bosque_templado_humedo": 318, "estepa_templada": 3374, "desierto_tropical": 2204, "sabana": 694, "selva_tropical": 309}}}, {"type": "life_seeded", "year": 0, "description": "Vida sembrada: 2000 agentes (LUCA) origen 'ocean_deep' en (-64.3\u00b0, 79.1\u00b0)", "data": {"agents": 2000, "origin": "ocean_deep", "origin_lat": -64.3359375, "origin_lon": 79.1015625}}, {"type": "disease_outbreak_local", "year": 5000, "description": "Brote de enfermedad en especie-1", "data": {"species_id": 1, "agent_id": 156}}, {"type": "disability_emerged", "year": 20000, "description": "Agente 2049 nace con variante 'cognitiva'", "data": {"agent_id": 2049, "disability": "cognitiva"}}, {"type": "disability_emerged", "year": 20000, "description": "Agente 2062 nace con variante 'cronica'", "data": {"agent_id": 2062, "disability": "cronica"}}, {"type": "disability_emerged", "year": 20000, "description": "Agente 2095 nace con variante 'motora'", "data": {"agent_id": 2095, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2174 nace con variante 'motora'", "data": {"agent_id": 2174, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2240 nace con variante 'cronica'", "data": {"agent_id": 2240, "disability": "cronica"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2306 nace con variante 'motora'", "data": {"agent_id": 2306, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2313 nace con variante 'motora'", "data": {"agent_id": 2313, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2320 nace con variante 'cronica'", "data": {"agent_id": 2320, "disability": "cronica"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2342 nace con variante 'cronica'", "data": {"agent_id": 2342, "disability": "cronica"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2539 nace con variante 'sensorial'", "data": {"agent_id": 2539, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2608 nace con variante 'motora'", "data": {"agent_id": 2608, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2618 nace con variante 'cronica'", "data": {"agent_id": 2618, "disability": "cronica"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2641 nace con variante 'motora'", "data": {"agent_id": 2641, "disability": "motora"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2735 nace con variante 'sensorial'", "data": {"agent_id": 2735, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 25000, "description": "Agente 2869 nace con variante 'motora'", "data": {"agent_id": 2869, "disability": "motora"}}, {"type": "disability_emerged", "year": 30000, "description": "Agente 3045 nace con variante 'sensorial'", "data": {"agent_id": 3045, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 30000, "description": "Agente 3186 nace con variante 'cronica'", "data": {"agent_id": 3186, "disability": "cronica"}}, {"type": "disability_emerged", "year": 35000, "description": "Agente 3407 nace con variante 'sensorial'", "data": {"agent_id": 3407, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 35000, "description": "Agente 3418 nace con variante 'sensorial'", "data": {"agent_id": 3418, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3563 nace con variante 'cronica'", "data": {"agent_id": 3563, "disability": "cronica"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3704 nace con variante 'cronica'", "data": {"agent_id": 3704, "disability": "cronica"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3786 nace con variante 'motora'", "data": {"agent_id": 3786, "disability": "motora"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3915 nace con variante 'sensorial'", "data": {"agent_id": 3915, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3983 nace con variante 'motora'", "data": {"agent_id": 3983, "disability": "motora"}}, {"type": "disability_emerged", "year": 40000, "description": "Agente 3994 nace con variante 'sensorial'", "data": {"agent_id": 3994, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 45000, "description": "Agente 4088 nace con variante 'cognitiva'", "data": {"agent_id": 4088, "disability": "cognitiva"}}, {"type": "disability_emerged", "year": 45000, "description": "Agente 4203 nace con variante 'sensorial'", "data": {"agent_id": 4203, "disability": "sensorial"}}, {"type": "disability_emerged", "year": 50000, "description": "Agente 4482 nace con variante 'cronica'", "data": {"agent_id": 4482, "disability": "cronica"}}, {"type": "disability_emerged", "year": 50000, "description": "Agente 4669 nace con variante 'cronica'", "data": {"agent_id": 4669, "disability": "cronica"}}, {"type": "disability_emerged", "year": 55000, "description": "Agente 4875 nace con variante 'motora'", "data": {"agent_id": 4875, "disability": "motora"}}, {"type": "disability_e
```

---
## 📄 `data\figures.json`

**Ruta:** `data\figures.json`  
**Tamaño:** 142 bytes  

**Contenido íntegro** (`json`):

```json
[{"id": 1, "name": "fundador-1", "civ_id": 1, "born_year": 2500000, "archetype": "fundador", "impact": 38.0, "context": {"population": 6378}}]
```

---
## 📄 `data\history.json`

**Ruta:** `data\history.json`  
**Tamaño:** 2,394 bytes  

**Contenido íntegro** (`json`):

```json
[{"year": 500000, "elapsed_s": 11.7, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 0, "civilization_population_total": 0, "agents_living": 11131, "kardashev": 0.0, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.5, "temperature_anomaly_c": 0.0, "currencies_active": 0, "events_total": 393}, {"year": 1000000, "elapsed_s": 23.1, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 0, "civilization_population_total": 0, "agents_living": 11130, "kardashev": 0.0, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.5, "temperature_anomaly_c": 0.0, "currencies_active": 0, "events_total": 757}, {"year": 1500000, "elapsed_s": 34.52, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 0, "civilization_population_total": 0, "agents_living": 11135, "kardashev": 0.0, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.5, "temperature_anomaly_c": 0.0, "currencies_active": 0, "events_total": 1117}, {"year": 2000000, "elapsed_s": 45.96, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 0, "civilization_population_total": 0, "agents_living": 11133, "kardashev": 0.0, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.5, "temperature_anomaly_c": 0.0, "currencies_active": 0, "events_total": 1458}, {"year": 2500000, "elapsed_s": 56.03, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 0, "civilization_population_total": 0, "agents_living": 11136, "kardashev": 0.0, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.5, "temperature_anomaly_c": 0.0, "currencies_active": 0, "events_total": 1818}, {"year": 3000000, "elapsed_s": 65.85, "species_living": 1, "species_total": 1, "civilizations_living": 0, "civilizations_total": 1, "civilization_population_total": 0, "agents_living": 11135, "kardashev": 0.1767, "kardashev_composite_max": 0.0, "active_wars": 0, "avg_stability": 0.0, "planets_reached": 0, "co2_ppm": 377.4, "temperature_anomaly_c": 0.591, "currencies_active": 0, "events_total": 2212}]
```

---
## 📄 `data\planets.json`

**Ruta:** `data\planets.json`  
**Tamaño:** 2 bytes  

**Contenido íntegro** (`json`):

```json
[]
```

---
## 📄 `data\relationships.json`

**Ruta:** `data\relationships.json`  
**Tamaño:** 2 bytes  

**Contenido íntegro** (`json`):

```json
[]
```

---
## 📄 `data\society.json`

**Ruta:** `data\society.json`  
**Tamaño:** 47 bytes  

**Contenido íntegro** (`json`):

```json
{"social_movements": [], "identity_groups": []}
```

---
## 📄 `data\world.json`

**Ruta:** `data\world.json`  
**Tamaño:** 4,759,716 bytes  

**Muestra** (primeras 1 líneas de 4,759,716 bytes — archivo demasiado grande para incluir íntegro):

```
{"grid_w": 512, "grid_h": 256, "heightmap": [-0.11099992312688894, -0.1109575178013345, -0.11091676258281963, -0.11087765981360809, -0.11084021140410899, -0.11080441883570302, -0.1107702831634409, -0.11073780501861913, -0.11070698461123596, -0.11067782173233098, -0.11065031575622941, -0.11062446564268918, -0.11060026993895711, -0.11057772678176597, -0.11055683389925736, -0.11053758861287438, -0.11051998783920491, -0.11050402809182214, -0.1104897054831156, -0.11047701572613972, -0.11046595413649513, -0.11045651563425718, -0.11044869474597563, -0.11044248560675385, -0.11043788196243581, -0.11043487717191203, -0.11043346420957167, -0.11043363566790687, -0.11043538376029727, -0.11043870032399011, -0.11044357682329453, -0.11045000435300545, -0.11045797364207421, -0.11046747505754384, -0.11047849860877412, -0.11049103395194199, -0.11050507039487556, -0.11052059690219163, -0.11053760210078434, -0.11055607428565672, -0.11057600142611013, -0.11059737117230356, -0.11062017086219617, -0.11064438752886768, -0.11067000790823295, -0.11069701844716007, -0.11072540531198033, -0.11075515439740002, -0.11078625133583025, -0.11081868150710805, -0.110852430048626, -0.11088748186585679, -0.11092382164328657, -0.11096143385572416, -0.11100030277999351, -0.11104041250702101, -0.1110817469542642, -0.11112428987850576, -0.1111680248889908, -0.11121293546089189, -0.1112590049490868, -0.11130621660223133, -0.11135455357711593, -0.11140399895329112, -0.11145453574792108, -0.1115061469308733, -0.11155881544000384, -0.1116125241966186, -0.11166725612110218, -0.11172299414866432, -0.1117797212452013, -0.11183742042323835, -0.11189607475793056, -0.11195566740308899, -0.11201618160720822, -0.11207760072947132, -0.1121399082557133, -0.11220308781427862, -0.112267123191791, -0.11233199834878538, -0.11239769743516048, -0.11246420480545011, -0.11253150503386816, -0.11259958292910666, -0.11266842354884749, -0.11273801221397667, -0.11280833452246614, -0.11287937636288725, -0.1129511239275442, -0.1130235637251964, -0.1130966825933361, -0.113170467710008, -0.11324490660514225, -0.11331998717137531, -0.11339569767433283, -0.11347202676236973, -0.11354896347571297, -0.11362649725503221, -0.11370461794937115, -0.11378331582345486, -0.11386258156433882, -0.11394240628739372, -0.11402278154159501, -0.11410369931411635, -0.11418515203420537, -0.11426713257633397, -0.11434963426260047, -0.11443265086438442, -0.11451617660323754, -0.11460020615100469, -0.11468473462916051, -0.11476975760736124, -0.11485527110120086, -0.11494127156916822, -0.11502775590880432, -0.11511472145203916, -0.11520216595973831, -0.11529008761541482, -0.11537848501814874, -0.11546735717467704, -0.11555670349068303, -0.1156465237612736, -0.1157368181606408, -0.11582758723093023, -0.115918831870307, -0.11601055332022364, -0.11610275315190394, -0.11619543325204768, -0.11628859574682532, -0.11638224157837695, -0.11647637020304213, -0.11657098079635692, -0.1166660722989451, -0.1167616434044455, -0.11685769254790351, -0.11695421789463756, -0.1170512173295698, -0.11714868844701831, -0.11724662854096041, -0.11734503459575218, -0.11744390327730186, -0.11754323092470526, -0.11764301354231477, -0.11774324679226927, -0.11784392598744875, -0.11794504608486917, -0.11804660167949971, -0.11814858699850672, -0.11825099589590932, -0.11835382184764603, -0.11845705794704547, -0.11856069690069215, -0.1186647310246865, -0.11876915224128798, -0.11887395207594192, -0.11897912165467672, -0.11908465170187249, -0.1191905325383934, -0.11929675408007867, -0.11940330583658965, -0.11951017691060856, -0.1196173559973786, -0.119724831384599, -0.11983259095264726, -0.11994062217514972, -0.12004891211988705, -0.12015744745002588, -0.12026621442569552, -0.12037519890589021, -0.12048438635069969, -0.12059376182388204, -0.1207033099957609, -0.12081301514645437, -0.120922861169449, -0.12103283157549583, -0.12114290949685103, -0.12125307769186183, -0.12136331854988275, -0.12147361409654545, -0.12158394599937228, -0.12169429557374462, -0.12180464378922407, -0.12191497127622297, -0.12202525833305017, -0.1221354849333105, -0.1222456307336689, -0.12235567508199346, -0.12246559702586657, -0.12257537532146867, -0.12268498844284581, -0.12279441459154877, -0.12290363170666468, -0.12301261747521886, -0.12312134934296853, -0.12322980452557458, -0.12333796002015557, -0.12344579261722788, -0.12355327891301926, -0.123660395322156, -0.12376711809073265, -0.12387342330974, -0.12397928692885762, -0.12408468477060575, -0.12418959254483547, -0.12429398586357743, -0.12439784025619749, -0.1245011311848852, -0.12460383406045322, -0.12470592425841731, -0.1248073771353696, -0.12490816804561072, -0.12500827235803047, -0.1251076654732201, -0.1252063228408003, -0.12530421997693508, -0.1254013324820233, -0.12549763605853326, -0.12559310652896777, -0.1256877198539318, -0.12578145215027003, -0.12587427970926163, -0.12596617901484153, -0.12605712676180136, -0.12614709987398065, -0.12623607552237415, -0.1263240311431647, -0.12641094445562373, -0.12649679347985904, -0.12658155655438275, -0.12666521235346395, -0.12674773990422789, -0.12682911860348184, -0.12690932823422868, -0.12698834898184008, -0.12706616144985228, -0.12714274667536074, -0.12721808614398067, -0.12729216180434155, -0.1273649560820887, -0.12743645189336172, -0.12750663265772466, -0.12757548231051935, -0.12764298531461987, -0.1277091266715547, -0.12777389193198824, -0.12783726720552852, -0.12789923916984625, -0.12795979507908256, -0.12801892277153687, -0.12807661067661252, -0.12813284782100864, -0.12818762383414828, -0.128240928952834, -0.12829275402512347, -0.1283430905134148, -0.12839193049674813, -0.12843926696122687, -0.12848510006020464, -0.12852943669894995, -0.1285722839923487, -0.12861364896105293, -0.12865353852143396, -0.12869195947684475, -0.12872891851016216, -0.12876442217757994, -0.12879847690361723, -0.12883108897730766, -0.12886226454952976, -0.12889200963143765, -0.12892033009394827, -0.12894723166824157, -0.12897271994722498, -0.12899680038791483, -0.1
```

### 📁 docs

---
## 📄 `docs\NEXUS0_CATEGORIAS_Y_PREGUNTAS.md`

**Ruta:** `docs\NEXUS0_CATEGORIAS_Y_PREGUNTAS.md`  
**Tamaño:** 1,522,774 bytes  

**Muestra** (primeras 119 líneas de 1,522,774 bytes — archivo demasiado grande para incluir íntegro):

```
# NEXUS-0: MODO GENESIS — ESPECIFICACIÓN DE CATEGORÍAS Y PREGUNTAS DE DESARROLLO

> **Proyecto:** Simulación de mundo procedural con evolución histórica completa  
> **Versión:** 1.0  
> **Fecha:** 2026-07-21  
> **Autor:** Rafa-Core AI v4.0-Minimal  
> **Estado:** Documento vivo — cada respuesta genera nuevas preguntas

---

## INSTRUCCIONES DE USO

1. **Responder mínimo 5 preguntas por subcategoría.** No hay máximo.
2. **Las preguntas son de desarrollo**, no de sí/no. Cada respuesta debe generar más preguntas.
3. **"qsd" (que se defina):** Si no sabés la respuesta, el sistema generará TODAS las posibilidades con probabilidades y definiciones.
4. **El objetivo es el enmarañamiento:** Cada respuesta conecta con otras categorías, creando un tejido de especificación.
5. **No hay respuestas correctas.** Solo hay respuestas que generan más simulación.

---

## ESTRUCTURA DEL DOCUMENTO

- **101 Categorías** que cubren desde la cosmogonía hasta la reflexividad del sistema
- **723 Subcategorías** que desagregan cada categoría en dimensiones operativas
- **3615 Preguntas mínimas** de desarrollo (5 por subcategoría)
- **Infinitas preguntas emergentes** que surgen de las respuestas

---


0. COSMOGONÍA
Semilla universal
1. ¿De qué dimensión proviene la semilla que generará este universo — un número entero, un vector de decimales, una cadena de caracteres, o algo que no tiene representación matemática conocida?

Respuesta:
La semilla es una estructura híbrida compuesta por:

Un entero de 64 bits como raíz de entropía (PRNG).

Un conjunto de parámetros semánticos derivados de las respuestas del operador (floats, enums, strings).

Una cadena opcional para documentación o modo Oráculo.

Un checkpoint opcional para pausar/reanudar.

(Decisión: qsd – el sistema define la semilla al inicio.)

2. ¿La semilla contiene información comprimida de todo lo que será, o es pura aleatoridad que solo adquiere significado al interactuar con las constantes físicas?

Respuesta:
La semilla contiene información comprimida de las decisiones del operador (constantes, dimensionalidad, etc.) y una semilla PRNG para la aleatoridad. No contiene "todo lo que será", sino las condiciones iniciales y las leyes. El resto emerge de la simulación.

(Decisión: híbrido – parte determinista, parte aleatoria.)

3. ¿Existen semillas 'estériles' que generan universos que colapsan antes de formar estructura, y cómo se distingue una semilla fértil de una estéril sin ejecutarla?

Respuesta:
Sí, existen semillas estériles (ej: constantes que impiden la formación de estrellas). El sistema las detecta en tiempo de ejecución mediante pruebas de consistencia. Si una combinación es inviable, el sistema la descarta y elige otra combinación usando una semilla secundaria.

(Decisión: qsd – el sistema maneja la validación.)

4. ¿La semilla puede ser modificada durante la ejecución por procesos internos del universo, o es inmutable como ley fundamental?

Respuesta:
La semilla base es inmutable. Sin embargo, el sistema puede usar sub-semillas derivadas para cada capa (geología, evolución, historia). Estas sub-semillas se generan a partir de la semilla raíz, pero no la modifican.

(Decisión: inmutable, con derivación jerárquica.)

5. ¿Qué pasa si dos semillas distintas generan universos idénticos hasta cierto punto y divergen después — cómo se detecta la divergencia y qué la desencadena?

Respuesta:
La divergencia es inevitable por la naturaleza caótica de los sistemas complejos. El sistema detecta la divergencia comparando hash de estados en intervalos regulares. La divergencia se desencadena por la acumulación de pequeñas diferencias en las sub-semillas y en las decisiones de los agentes.

(Decisión: qsd – el sistema gestiona la detección.)

Constantes físicas
1. ¿Todas las constantes son fijas al inicio o algunas emergen de la interacción de otras — y si emergen, cuántas capas de emergencia hay antes de llegar a lo observable?

Respuesta:
Las constantes fundamentales son qsd (el sistema elige los valores al inicio). A partir de ellas emergen 3 capas:

Derivadas (masa, radio, presión).

Estructurales (clima, placas, biomas).

Observables (continentes, especies, culturas).

(Decisión: fijo – 3 capas de emergencia.)

2. ¿Qué constante, si se alterara en menos del 0.0001%, haría imposible la formación de estrellas, y qué proceso alternativo de generación de energía podría surgir en su lugar?

Respuesta:
La constante es α (Estructura Fina). Si cambia un 0.0001%, las estrellas no se forman. El sistema usará qsd para elegir procesos alternativos (fisión, aniquilación, punto cero, gravedad residual, energía de dominio).

(Decisión: α identificada, procesos alternativos qsd.)

3. ¿Las constantes varían localmente dentro del universo (como en teorías de multiverso local) o son uniformes, y si varían, qué fronteras separan las zonas de constantes distintas?

Respuesta:
Uniformes (SÍ fijo). No hay zonas con diferentes leyes físicas. El universo es consistente en todo su espacio.

(Decisión: fijo – uniforme.)

4. ¿Existe una constante 'oculta' que no afecta la física conocida pero sí la probabilidad de que surja vida compleja, y cómo se mediría su efecto?

Respuesta:
qsd (el sistema decide si existe y su valor). Se medirá con todos los métodos: tasa de mutación, estabilidad de proteínas, biodiversidad, tiempo de vida, y aparición de inteligencia. Su fuerza será qsd.

(Decisión: qsd con métodos de medición fijos.)

5. ¿Qué combinación de constantes permitiría la existencia de estructuras que no son materia ni energía sino algo intermedio, y qué propiedades tendrían?

Respuesta:
Excitones de vacío (qsd). El sistema decide si existen, qué propiedades tienen (masa, velocidad, radiación, memoria, interacción) y qué usos les dan las civilizaciones (computación, comunicación, energía, etc.).

(Decisión: qsd completo.)

Dimensionalidad
1. ¿Por qué 3+1 dimensiones y no 4+2, 2+1, o 11 como en teoría de cuerdas — y si el sistema prueba múltiples dimensionalidades, cómo se eva
```

### 📁 modules

---
## 📄 `modules\__init__.py`

**Ruta:** `modules\__init__.py`  
**Líneas totales:** 1  
**Clases:** 0 · **Funciones de módulo:** 0 (0 async)  

**Docstring del módulo:**

> NEXUS-0 modules.

---
## 📄 `modules\base.py`

**Ruta:** `modules\base.py`  
**Líneas totales:** 34  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, abc:ABC,abstractmethod, core.config:Config, core.events:EventBus, core.state:SimState  

**Docstring del módulo:**

> NEXUS-0: Interfaz base de un modulo.
> 
> Cada modulo se inicializa una vez y luego avanza en cada tick. Se comunican
> solo por SimState (estado compartido) y EventBus (hitos). Sin acoplamiento
> directo entre modulos.

#### class `Module(ABC)` — línea 17

- **`def`** ` __init__(config: Config, bus: EventBus)` — línea 18
- **`def`** ` @abstractmethod setup(state: SimState) -> None` — línea 25
  - 📝 Inicializacion unica. Debe dejar self.ready = True.
- **`def`** ` @abstractmethod tick(state: SimState, dt_years: int) -> None` — línea 29
  - 📝 Avanza dt_years. Se llama en cada paso del loop principal.
- **`def`** ` log(msg: str) -> None` — línea 32

---
## 📄 `modules\m10_climate_feedback.py`

**Ruta:** `modules\m10_climate_feedback.py`  
**Líneas totales:** 99  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, math, core.state:SimState, core.types:Event,EventType, modules.base:Module  
**Constantes/variables de módulo:** `EMISSIONS_UPDATE_YEARS = 10000`; `DISASTER_CHECK_YEARS = 20000`; `NATURAL_CARBON_SINK = 0.3`; `DISASTER_BASE_CHANCE = 0.05`; `DISASTER_TYPES = ('terremoto', 'huracan', 'sequia', 'inundacion')`

**Docstring del módulo:**

> Modulo 10: Retroalimentacion climatica de la civilizacion.
> 
> Modulo 2 genera el clima "natural" del planeta. Este modulo es la parte
> que v1 no tenia: las civilizaciones EMITEN (segun que tecnologias
> energeticas usan, core/tech_tree.py: emissions_per_watt) y eso sube CO2
> global, que sube la temperatura, que se aplica de vuelta sobre el mapa de
> temperatura real que el Modulo 4 usa para calcular fitness — una
> civilizacion con economia fosil intensiva literalmente empeora las
> condiciones de vida (incluida la suya) a largo plazo. Tambien maneja
> desastres naturales puntuales (independientes del cambio climatico
> gradual).

#### class `ClimateFeedbackModule(Module)` — línea 30

- **`def`** ` setup(state: SimState) -> None` — línea 31
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 37
- **`def`** ` _update_emissions_and_climate(state: SimState) -> None` — línea 44
- **`def`** ` _maybe_natural_disaster(state: SimState) -> None` — línea 82

---
## 📄 `modules\m11_culture.py`

**Ruta:** `modules\m11_culture.py`  
**Líneas totales:** 222  
**Clases:** 1 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType,Belief, core.genome:hamming_distance_bits, core.contact:civs_in_contact, core.culture:generate_vocabulary,drift_vocabulary,borrow_vocabulary,schism_probability,compute_cultural_output,ART_MOVEMENT_KINDS,BELIEF_KINDS,LANGUAGE_DIVERGENCE_THRESHOLD,LANGUAGE_CONVERGENCE_THRESHOLD, modules.base:Module  
**Constantes/variables de módulo:** `VOCAB_DRIFT_CHECK_YEARS = 20000`; `CONTACT_CHECK_YEARS = 20000`; `SCHISM_CHECK_YEARS = 20000`; `CULTURAL_OUTPUT_CHECK_YEARS = 10000`; `CULTURAL_OUTPUT_BONUS_RATE = 0.002`; `SOFT_POWER_BORROW_SCALE = 1.5`; `CULTURAL_CONVERSION_RATE = 0.001`; `CULTURAL_CONVERSION_MIN_GAP = 0.1`

**Docstring del módulo:**

> Modulo 11: Lengua, culto y estetica.
> 
> Estrato 2 de "Modo Genesis". El vocabulario de un idioma es otro vector
> de 256 bits: deriva con el tiempo (core/genome.py:mutate, reusado tal
> cual) y converge por contacto sostenido (core/culture.py:borrow_vocabulary)
> usando la MISMA distancia de Hamming que ya mide especiacion en
> modules/m4_evolution.py -- no una metrica nueva por fenomeno.
> 
> El cisma religioso es explicitamente "ambas cosas" (probabilidad continua
> que escala con tension, nunca un corte binario): ver
> core/culture.py:schism_probability. La salida cultural (arte/moda/
> deporte/ocio) alimenta civ.culture_value con una fuente real detras, en
> vez de un float base fijo -- kardashev_culture (modules/m6_figures.py) ya
> lee culture_value, asi que esto no duplica ese calculo.

#### class `CultureModule(Module)` — línea 50

- **`def`** ` setup(state: SimState) -> None` — línea 51
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 58
- **`def`** ` _ensure_vocabulary(state: SimState) -> None` — línea 76
- **`def`** ` _ensure_multilingual_dicts(state: SimState) -> None` — línea 83
- **`def`** ` _drift_languages(state: SimState) -> None` — línea 92
- **`def`** ` _contact_convergence(state: SimState) -> None` — línea 111
- **`def`** ` _maybe_schism(state: SimState) -> None` — línea 163
- **`def`** ` _maybe_art_movement(state: SimState) -> None` — línea 204
- **`def`** ` _update_cultural_output(state: SimState) -> None` — línea 218

#### Funciones de módulo

- **`def`** ` _avg_cultural_output(civ) -> float` — línea 46

---
## 📄 `modules\m12_society.py`

**Ruta:** `modules\m12_society.py`  
**Líneas totales:** 291  
**Clases:** 1 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType,MemoryType, core.genome:hamming_distance_bits, core.society:GOVERNMENT_GINI_BIAS,MOVEMENT_KINDS,GINI_ADJUST_RATE,CLASS_SHARES_ADJUST_RATE,SocialMovement,IdentityGroup,target_gini,target_class_shares,movement_strength_delta, modules.base:Module  
**Constantes/variables de módulo:** `SOCIETY_CHECK_YEARS = 5000`; `MOVEMENT_CHECK_YEARS = 20000`; `IDENTITY_CHECK_YEARS = 50000`; `MAX_MOVEMENTS_PER_CIV = 3`; `MAX_IDENTITY_GROUPS_PER_CIV = 5`; `COLLECTIVE_TRAUMA_GRIEVANCE_WEIGHT = 0.15`; `IDENTITY_TENSION_GRIEVANCE_WEIGHT = 0.2`; `REFORM_TENSION_RELIEF = 0.3`; `IDENTITY_RECENT_WINDOW_YEARS = 200000`

**Docstring del módulo:**

> Modulo 12: Sociedad -- desigualdad, movimientos sociales, grupos identitarios.
> 
> Estrato 3 de la expansion "Modo Genesis". Gini se mueve gradualmente hacia
> un target derivado de tech+gobierno+cultura+guerra (core/society.py); no
> salta de un tick a otro (path-dependency real). Cuando la brecha entre
> gini y rights_index crece demasiado, emergen movimientos sociales reales
> que se resuelven con efecto mecanico (reforma o represion), no solo
> logging. Los grupos identitarios nacen cuando una civilizacion incorpora
> territorio conquistado (core/geography.py:Territory.claim_history ya
> registra 'conquered_from_X').

#### class `SocietyModule(Module)` — línea 73

- **`def`** ` setup(state: SimState) -> None` — línea 74
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 79
- **`def`** ` _update_gini_and_rights(state: SimState) -> None` — línea 93
- **`def`** ` _update_class_shares(state: SimState) -> None` — línea 108
- **`def`** ` _maybe_spawn_movement(state: SimState) -> None` — línea 121
- **`def`** ` _update_movements(state: SimState) -> None` — línea 168
- **`def`** ` _resolve_movement(state: SimState, civ, movement: 'SocialMovement') -> None` — línea 198
- **`def`** ` _update_identity_groups(state: SimState) -> None` — línea 238
- **`def`** ` _genetic_distance(state: SimState, civ, source_civ_id: int) -> int` — línea 281

#### Funciones de módulo

- **`def`** ` _collective_trauma_pressure(civ, current_year: int) -> float` — línea 40
  - 📝 Cuanta presion aporta la memoria colectiva de traumas recientes --
antes se acumulaba (modules/m17_history.py) y nadie la leia.
- **`def`** ` _max_identity_tension(civ) -> float` — línea 51
- **`def`** ` _apply_reform_effect(civ, kind: str) -> None` — línea 55
  - 📝 El 'kind' del movimiento dejaba de importar apenas se resolvia --
ahora cada tipo tiene un efecto propio ademas del bonus generico de
rights_index/gini que ya aplicaba _resolve_movement.

---
## 📄 `modules\m13_law.py`

**Ruta:** `modules\m13_law.py`  
**Líneas totales:** 204  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.economy:RESOURCES, core.law:legal_system_weights,JUSTICE_EFFECTIVENESS_BY_SYSTEM,target_crime_rate,target_corruption,LAW_ADJUST_RATE, modules.base:Module  
**Constantes/variables de módulo:** `LAW_CHECK_YEARS = 5000`; `SCANDAL_CHECK_YEARS = 20000`; `CORRUPTION_DRAIN_RATE = 0.015`; `CORRUPTION_SCANDAL_THRESHOLD = 0.55`; `CRIME_WAVE_THRESHOLD = 0.5`; `WAR_CRIME_REVIEW_WINDOW_YEARS = 20000`; `LEGAL_SYSTEM_REFORM_CHANCE = 0.04`; `LEGAL_SYSTEM_REFORM_GAP = 0.3`

**Docstring del módulo:**

> Modulo 13: Ley, crimen y corrupcion.
> 
> Estrato 4 de "Modo Genesis". El sistema legal de una civilizacion no se
> elige a mano: emerge de su creencia y su gobierno (weighted_choice, mismo
> patron que _pick_belief en modules/m5_civilization.py:294). crime_rate y
> corruption se mueven gradualmente hacia un target (core/law.py), igual
> que gini en modules/m12_society.py -- pedido explicito del operador:
> corruption ademas de drenar tesoro EN SILENCIO cada tick, genera sus
> propios hitos narrativos (CORRUPTION_SCANDAL / ANTICORRUPTION_REFORM), no
> es solo un multiplicador oculto.

#### class `LawModule(Module)` — línea 41

- **`def`** ` setup(state: SimState) -> None` — línea 42
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 49
- **`def`** ` _ensure_legal_system(state: SimState) -> None` — línea 61
- **`def`** ` _update_crime_and_corruption(state: SimState) -> None` — línea 100
- **`def`** ` _maybe_corruption_events(state: SimState) -> None` — línea 120
- **`def`** ` _maybe_crime_wave(state: SimState) -> None` — línea 150
- **`def`** ` _maybe_war_crime_tribunal(state: SimState) -> None` — línea 172

---
## 📄 `modules\m14_knowledge.py`

**Ruta:** `modules\m14_knowledge.py`  
**Líneas totales:** 132  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.knowledge:LITERACY_ADJUST_RATE,INSTITUTIONS,INSTITUTION_RESEARCH_BONUS,target_literacy,literacy_research_multiplier,institution_unlocked,ip_regime_weights, modules.m5_civilization:accumulate_mult_effect, modules.base:Module  
**Constantes/variables de módulo:** `LITERACY_CHECK_YEARS = 10000`; `INSTITUTION_CHECK_YEARS = 20000`; `LITERACY_RESEARCH_DAMPING = 0.3`; `IP_REGIME_REFORM_CHANCE = 0.05`; `IP_REGIME_REFORM_GAP = 0.3`

**Docstring del módulo:**

> Modulo 14: Saber e instruccion.
> 
> Estrato 5 de "Modo Genesis". La alfabetizacion se trackea por estrato
> social (core/knowledge.py:target_literacy), no como un solo float --
> ligada a la desigualdad ya existente (Estrato 3). Las instituciones dan
> bonus no lineal a investigacion (reusan accumulate_mult_effect, mismo
> mecanismo que el arbol tecnologico); el regimen de propiedad intelectual
> se elige por weighted_choice (mismo patron que legal_system en
> modules/m13_law.py) y modula la fuga tecnologica entre civilizaciones
> (modules/m8_diplomacy.py).

#### class `KnowledgeModule(Module)` — línea 38

- **`def`** ` setup(state: SimState) -> None` — línea 39
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 44
- **`def`** ` _update_literacy(state: SimState) -> None` — línea 54
- **`def`** ` _ensure_ip_regime(state: SimState) -> None` — línea 84
- **`def`** ` _maybe_found_institutions(state: SimState) -> None` — línea 118

---
## 📄 `modules\m15_economy2.py`

**Ruta:** `modules\m15_economy2.py`  
**Líneas totales:** 125  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.economy:SECTORS,SECTOR_INERTIA_RATE,target_sectors,target_housing_stress,target_employment_rate, modules.m5_civilization:accumulate_mult_effect, modules.base:Module  
**Constantes/variables de módulo:** `SECTOR_CHECK_YEARS = 5000`; `HOUSING_CHECK_YEARS = 20000`; `CIRCULAR_CHECK_YEARS = 20000`; `HOUSING_ADJUST_RATE = 0.05`; `EMPLOYMENT_ADJUST_RATE = 0.05`; `HOUSING_CRISIS_THRESHOLD = 0.6`; `CIRCULAR_ECONOMY_TECH_THRESHOLD = 0.9`; `CIRCULAR_RESEARCH_PENALTY = 0.85`; `CIRCULAR_EMISSIONS_CUT = 0.6`

**Docstring del módulo:**

> Modulo 15: Economia profunda -- sectores, empleo, vivienda, economia circular.
> 
> Estrato 6 de "Modo Genesis". Extiende lo que ya vive en
> modules/m5_civilization.py (produccion/consumo/GDP) sin tocarlo: los
> sectores (primario/secundario/terciario/cuaternario) se mueven
> GRADUALMENTE hacia el equilibrio que su tech_level "deberia" dar
> (core/economy.py:target_sectors) -- nunca saltan de golpe, asi que una
> civilizacion puede quedar rezagada en su propia transicion economica
> (path-dependency real, pedido explicito del operador). La economia
> circular es un toggle con trade-off autentico: menos emisiones, pero
> investigacion mas lenta -- reusa accumulate_mult_effect de
> modules/m5_civilization.py (mismo mecanismo de efectos acumulados que ya
> usa el arbol tecnologico, no un campo nuevo por efecto).

#### class `Economy2Module(Module)` — línea 41

- **`def`** ` setup(state: SimState) -> None` — línea 42
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 47
- **`def`** ` _update_sectors(state: SimState) -> None` — línea 59
- **`def`** ` _update_housing_and_employment(state: SimState) -> None` — línea 84
- **`def`** ` _maybe_adopt_circular_economy(state: SimState) -> None` — línea 105

---
## 📄 `modules\m16_technosociety.py`

**Ruta:** `modules\m16_technosociety.py`  
**Líneas totales:** 243  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.diplomacy:STATUS_ENEMY, core.ai_entity:AIEntity,AI_LEVEL_ADJUST_RATE,ROGUE_ALIGNMENT_THRESHOLD,MERGE_ALIGNMENT_THRESHOLD,target_ai_level,alignment_drift, core.media:MEDIA_ADJUST_RATE,AUTOMATION_ADJUST_RATE,target_media_reach,target_automation_rate, modules.m5_civilization:accumulate_mult_effect, modules.base:Module  
**Constantes/variables de módulo:** `AI_LEVEL_CHECK_YEARS = 10000`; `AI_STATUS_CHECK_YEARS = 10000`; `MEDIA_AUTOMATION_CHECK_YEARS = 10000`; `PROPAGANDA_CHECK_YEARS = 20000`; `AI_EMERGENCE_LEVEL_FLOOR = 0.6`; `ROGUE_DAMAGE_CHANCE = 0.3`; `ROGUE_RECOVERY_MARGIN = 0.15`; `MERGE_AUTONOMY_FLOOR = 0.7`; `MERGE_CHANCE_PER_CHECK = 0.05`; `MERGE_RESEARCH_BONUS = 1.3`; `AI_GOAL_KINDS = ('dominacion', 'fusion_pacifica', 'autopreservacion', 'exploracion')`; `AI_GOAL_DOMINACION_ROGUE_MULT = 1.8`; `AI_GOAL_FUSION_MERGE_MULT = 1.6`; `AI_GOAL_AUTOPRESERVACION_DRIFT_DAMPING = 0.5`; `AI_GOAL_EXPLORACION_RESEARCH_NUDGE = 5.0`; `AUTOMATION_UNREST_AUTOMATION_FLOOR = 0.5`; `AUTOMATION_UNREST_EMPLOYMENT_CEIL = 0.6`; `PROPAGANDA_MEDIA_FLOOR = 0.5`

**Docstring del módulo:**

> Modulo 16: Tecnica, IA y medios.
> 
> Estrato 8 de "Modo Genesis". La IA NO es un stat mas de su civilizacion de
> origen -- pedido explicito del operador: es una entidad independiente
> (SimState.ai_entities, core/ai_entity.py:AIEntity) con su propio
> alineamiento, que puede degradar con el tiempo y volverse hostil
> ("rogue") a la civilizacion que la creo, o fusionarse beneficiosamente si
> se mantiene bien alineada. Automatizacion reusa civ.sectors del Estrato 6
> (cuaternario) en vez de una metrica de tecnologia paralela; medios
> modulan corrupcion/derechos indirectamente via propaganda entre civs ya
> enemistadas (core/diplomacy.py:STATUS_ENEMY).

#### class `TechnosocietyModule(Module)` — línea 56

- **`def`** ` setup(state: SimState) -> None` — línea 57
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 64
- **`def`** ` _update_ai_level(state: SimState) -> None` — línea 81
- **`def`** ` _maybe_emerge_ai(state: SimState) -> None` — línea 86
- **`def`** ` _update_ai_entities(state: SimState) -> None` — línea 128
- **`def`** ` _update_media_and_automation(state: SimState) -> None` — línea 194
- **`def`** ` _maybe_automation_unrest(state: SimState) -> None` — línea 202
- **`def`** ` _maybe_propaganda_campaign(state: SimState) -> None` — línea 223

---
## 📄 `modules\m17_history.py`

**Ruta:** `modules\m17_history.py`  
**Líneas totales:** 166  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType,Memory,MemoryType, core.history:COLLECTIVE_MEMORY_MAX,ANTIFRAGILITY_GAIN_ON_RECOVERY,ANTIFRAGILITY_RECOVERY_STABILITY_FLOOR,ANTIFRAGILITY_RECOVERY_JUMP,SIMULATION_AWARENESS_ADJUST_RATE,SIMULATION_HYPOTHESIS_THRESHOLD,SIMULATION_HYPOTHESIS_STABILITY_HIT,SIMULATION_HYPOTHESIS_RESEARCH_BONUS,target_simulation_awareness,classify_era, modules.m5_civilization:accumulate_mult_effect, modules.base:Module  
**Constantes/variables de módulo:** `ANTIFRAGILITY_CHECK_YEARS = 20000`; `SIMULATION_AWARENESS_CHECK_YEARS = 20000`; `ERA_CHECK_YEARS = 1000000`; `ERA_EFFECT_CHECK_YEARS = 20000`; `ERA_STABILITY_DRAG = 0.01`; `ERA_GOLDEN_BONUS = 0.005`

**Docstring del módulo:**

> Modulo 17: Historia y reflexividad.
> 
> Estrato 10 (ultimo) de "Modo Genesis". Reactivo via EventBus.on() (mismo
> mecanismo que modules/m19_security.py): guerras civiles, revoluciones y
> crisis economicas dejan memoria colectiva REAL (reusa la dataclass Memory
> de Estrato 1), hitos Kardashev y tratados de paz dejan triunfos. La
> antifragilidad sube cuando una civilizacion se recupera de una caida real
> de estabilidad -- no solo resiste, se fortalece. La hipotesis de
> simulacion es descubrible in-universo: ciencia muy avanzada + probabilidad
> baja, con consecuencia mecanica real (golpe de estabilidad + bonus de
> investigacion), guardado contra repetirse para la misma civilizacion.

#### class `HistoryModule(Module)` — línea 40

- **`def`** ` setup(state: SimState) -> None` — línea 41
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 56
- **`def`** ` _add_memory(civ, mem_type: MemoryType, event: Event, intensity: float) -> None` — línea 71
- **`def`** ` _on_crisis_event(event: Event) -> None` — línea 77
- **`def`** ` _on_triumph_event(event: Event) -> None` — línea 82
- **`def`** ` _on_peace_memory(event: Event) -> None` — línea 87
- **`def`** ` _update_antifragility(state: SimState) -> None` — línea 97
- **`def`** ` _update_simulation_awareness(state: SimState) -> None` — línea 112
- **`def`** ` _classify_era(state: SimState) -> None` — línea 132
- **`def`** ` _apply_era_effect(state: SimState) -> None` — línea 156
  - 📝 era_log se acumulaba y era puramente descriptivo -- la era
vigente (entre clasificaciones de _classify_era) ahora empuja o
frena a las civs mientras dure, no solo queda de reporte.

---
## 📄 `modules\m18_planet_ecology.py`

**Ruta:** `modules\m18_planet_ecology.py`  
**Líneas totales:** 172  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.contact:civs_in_contact, core.planet_ecology:ENERGY_SOURCES,ENERGY_MIX_ADJUST_RATE,ENERGY_MIX_EMISSIONS_DECAY_RATE,FOOD_SECURITY_ADJUST_RATE,WATER_STRESS_ADJUST_RATE,TERRAFORM_TECH_FLOOR,TERRAFORM_RATE,target_energy_mix,target_food_security,target_water_stress,energy_mix_cleanliness, modules.base:Module  
**Constantes/variables de módulo:** `ENERGY_CHECK_YEARS = 10000`; `FOOD_WATER_CHECK_YEARS = 10000`; `CRISIS_CHECK_YEARS = 20000`; `TERRAFORM_CHECK_YEARS = 50000`; `MIGRATION_CHECK_YEARS = 20000`; `FOOD_SECURITY_CRISIS_THRESHOLD = 0.25`; `WATER_CRISIS_THRESHOLD = 0.75`; `MIGRATION_ORIGIN_FOOD_FLOOR = 0.3`; `MIGRATION_ORIGIN_WATER_CEIL = 0.7`; `MIGRATION_TARGET_FOOD_FLOOR = 0.6`; `MIGRATION_TARGET_WATER_CEIL = 0.5`

**Docstring del módulo:**

> Modulo 18: Planeta y recursos.
> 
> Estrato 9 de "Modo Genesis". Transicion energetica, seguridad alimentaria
> e hidrica son targets moviles (mismo patron de inercia que sectores del
> Estrato 6) -- no valores elegidos a mano. La migracion climatica mueve
> poblacion REAL entre civilizaciones en contacto (core/contact.py) cuando
> el estres local es alto y hay una alternativa mejor cerca. La
> terraformacion ajusta gradualmente habitabilidad y clima de un planeta ya
> colonizado (core/geography.py:Planet ahora tiene su propio Climate real,
> Estrato 9) hacia condiciones tipo Tierra.

#### class `PlanetEcologyModule(Module)` — línea 41

- **`def`** ` setup(state: SimState) -> None` — línea 42
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 49
- **`def`** ` _update_energy_mix(state: SimState) -> None` — línea 67
- **`def`** ` _update_food_and_water(state: SimState) -> None` — línea 86
- **`def`** ` _maybe_food_water_crisis(state: SimState) -> None` — línea 97
- **`def`** ` _maybe_terraform(state: SimState) -> None` — línea 123
- **`def`** ` _maybe_climate_migration(state: SimState) -> None` — línea 148

---
## 📄 `modules\m19_security.py`

**Ruta:** `modules\m19_security.py`  
**Líneas totales:** 156  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.economy:RESOURCES, core.security:CyberConflict,PEACE_CULTURE_GAIN_PER_TREATY,PEACE_CULTURE_DECAY_PER_WAR,DISARMAMENT_MILITARY_CUT,cyber_attack_feasible,cyber_attack_damage, core.diplomacy:STATUS_ALLY, modules.base:Module  
**Constantes/variables de módulo:** `CYBER_CHECK_YEARS = 20000`; `DISARMAMENT_CHECK_YEARS = 20000`; `PEACE_CULTURE_MILESTONE_STEP = 0.25`; `DISARMAMENT_PEACE_CULTURE_FLOOR = 0.5`

**Docstring del módulo:**

> Modulo 19: Ciberguerra, cultura de paz y desarme.
> 
> Estrato 7 de "Modo Genesis". La ciberguerra evalua el umbral tecnologico
> SOLO del lado atacante (core/security.py:cyber_attack_feasible) -- a
> diferencia de toda guerra convencional en modules/m8_diplomacy.py, no
> requiere civs_in_contact ni tecnologia alguna de la victima.
> 
> peace_culture se actualiza reactivamente via EventBus.on() (primer uso de
> ese mecanismo en el motor: cualquier modulo puede suscribirse a eventos
> de OTRO modulo sin acoplarse a el) -- sube con cada PEACE_TREATY exitoso,
> decae cuando la misma civilizacion vuelve a declarar guerra
> (WAR_DECLARED). El multiplicador real que hace efecto esta en
> modules/m8_diplomacy.py:evaluate_war_option.

#### class `SecurityModule(Module)` — línea 36

- **`def`** ` setup(state: SimState) -> None` — línea 37
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 45
- **`def`** ` _on_peace_treaty(event: Event) -> None` — línea 54
- **`def`** ` _on_war_declared(event: Event) -> None` — línea 71
- **`def`** ` _maybe_cyber_attack(state: SimState) -> None` — línea 79
- **`def`** ` _maybe_disarmament(state: SimState) -> None` — línea 144

---
## 📄 `modules\m1_planet.py`

**Ruta:** `modules\m1_planet.py`  
**Líneas totales:** 341  
**Clases:** 1 · **Funciones de módulo:** 8 (0 async)  
**Imports:** __future__:annotations, math, numpy, core.state:SimState, core.types:World,Atmosphere,Plate,Event,EventType, core.noise:Perlin3D,latlon_to_xyz, core.geo:fibonacci_sphere,dot,angular_distance,bearing_deg, core.grid:iter_cells, modules.base:Module  
**Constantes/variables de módulo:** `_CONTINENTAL_BIAS = 0.35`; `_OCEANIC_BIAS = -0.45`; `_NOISE_AMPLITUDE = 0.6`; `_BOUNDARY_MAX_BONUS = 0.45`; `_BOUNDARY_WIDTH_RAD = math.radians(9.0)`; `_STRESS_SATURATION_CM_YR = 18.0`

**Docstring del módulo:**

> Modulo 1: Planeta (geologia, tectonica).
> 
> Genera:
>   - Placas tectonicas distribuidas por espiral de Fibonacci sobre la esfera
>     (evita amontonamiento en los polos), cada una con tipo (continental u
>     oceanica), velocidad y direccion de movimiento.
>   - Heightmap por Voronoi esferico (cada celda pertenece a la placa mas
>     cercana) + ruido de gradiente 3D (sin costuras) + bias continental u
>     oceanico, calibrado por percentil para respetar ocean_fraction.
>   - Stress de borde: donde dos placas convergen se eleva (orogenia), donde
>     divergen se hunde (rift/fosa). Calculado con rumbo esferico real (no
>     con vectores tangentes en proyeccion plana, que es donde el intento
>     anterior tenia el bug de signo).
> 
> Sin numpy instalado, todo corre en stdlib puro (ruta original). Si numpy
> esta disponible, se usa una ruta vectorizada (core/noise_np.py) para el
> heightmap: perfilando el setup completo, el ruido de Perlin escalar
> explicaba 9.8 de 11.7 segundos (84%) — el cuello de botella real, no la
> busqueda de placa mas cercana como se sospechaba en el TODO(perf)
> original. numpy es opcional a proposito: el proyecto arranca en cualquier
> sesion nueva sin depender de que este preinstalado (ver README).

#### class `PlanetModule(Module)` — línea 81

- **`def`** ` setup(state: SimState) -> None` — línea 82
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 120

#### Funciones de módulo

- **`def`** ` generate_world(rng, gw: int, gh: int, num_plates: int, ocean_fraction: float, star_age_ga: float, radius_km: float, seed: int) -> World` — línea 55
  - 📝 Genera un mundo completo (placas + heightmap) para el grid dado --
EXACTAMENTE el mismo pipeline que usa PlanetModule.setup() para el
planeta natal, extraido como funcion reusable. core/geography.py lo
reusa tal cual para planetas colonizados (Estrato 9), a una escala de
grilla mas chica (PLANET_DEFS).
- **`def`** ` _build_plates(rng, num_plates: int, ocean_fraction: float) -> tuple[list[Plate], list[tuple[float, float, float]]]` — línea 131
  - 📝 Distribuye placas sobre la esfera y les asigna tipo/velocidad.
- **`def`** ` _build_heightmap(gw: int, gh: int, plates: list[Plate], plate_xyz: list[tuple[float, float, float]], perlin: Perlin3D) -> tuple[np.ndarray, np.ndarray]` — línea 155
- **`def`** ` _build_heightmap_numpy(gw: int, gh: int, plates: list[Plate], plate_xyz: list[tuple[float, float, float]], rng) -> tuple[list[float], list[int]]` — línea 206
  - 📝 Misma logica que _build_heightmap (ruido + Voronoi esferico +
sea-level por percentil + stress de borde), vectorizada. Devuelve
listas planas Python identicas en FORMA a la ruta escalar — el
resto del pipeline (Modulos 2-6) no sabe ni le importa cual de las
dos rutas genero el mundo.
- **`def`** ` _boundary_bonus(a: Plate, b: Plate, d_near: float, d_second: float) -> float` — línea 285
  - 📝 Ajuste de elevacion por convergencia/divergencia de placas.
- **`def`** ` plates_ocean_fraction(plates: list[Plate]) -> float` — línea 316
  - 📝 Fraccion objetivo de oceano, derivada de que placas son oceanicas.
- **`def`** ` _percentile(values: list[float], fraction: float) -> float` — línea 330
  - 📝 Valor tal que aproximadamente `fraction` de la lista queda por
debajo. Se usa para calibrar el nivel del mar y respetar ocean_fraction.
- **`def`** ` _clip(v: float, lo: float, hi: float) -> float` — línea 340

---
## 📄 `modules\m2_climate.py`

**Ruta:** `modules\m2_climate.py`  
**Líneas totales:** 159  
**Clases:** 1 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, math, numpy, core.state:SimState, core.types:World,Climate,Event,EventType, core.grid:iter_cells, core.climate_math:temperature_at,base_precip_at_lat,ocean_distance_cells,continentality_factor,orographic_bonus_mm,humidity_proxy_pct,classify_biome,land_elevation_threshold,MAX_PRECIP_MM, modules.base:Module  

**Docstring del módulo:**

> Modulo 2: Clima, atmosfera, ciclo hidrologico.
> 
> Depende del heightmap y las placas del Modulo 1. Calcula, por celda:
>   - Temperatura: banda por latitud + lapse rate de altitud + forzante de
>     CO2 (logaritmico, con amplificacion polar).
>   - Precipitacion: bandas de Hadley/Ferrel/Polar aproximadas, moduladas por
>     continentalidad (distancia BFS al oceano mas cercano) y un bonus
>     orografico donde el terreno se eleva sobre su entorno.
>   - Humedad: proxy simple (no es humedad relativa meteorologica real).
>   - Bioma: Koppen simplificado, arbol de decision exhaustivo.
> 
> Toda la matematica pura vive en core/climate_math.py; este modulo solo
> orquesta el recorrido del grid y guarda los mapas en el estado.

#### class `ClimateModule(Module)` — línea 112

- **`def`** ` setup(state: SimState) -> None` — línea 113
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 154

#### Funciones de módulo

- **`def`** ` generate_climate(world: World, co2_ppm: float) -> Climate` — línea 32
  - 📝 Genera el clima completo para un World dado -- EXACTAMENTE el mismo
pipeline que usa ClimateModule.setup() para el planeta natal, extraido
como funcion reusable. core/geography.py lo reusa tal cual para
planetas colonizados (Estrato 9), a una escala de grilla mas chica.
- **`def`** ` _neighbor_avg_elevation(heightmap: list, gw: int, gh: int, col: int, row: int) -> float` — línea 80
  - 📝 Promedio de elevacion de los vecinos (para el bonus orografico).
Longitud envuelve; latitud se recorta en los polos.
- **`def`** ` _area_weighted_avg(values: list, gw: int, gh: int) -> float` — línea 97
  - 📝 Promedio ponderado por area real de celda (cos(lat)): una celda
cerca del polo representa mucha menos superficie que una en el
ecuador, y un promedio simple la sobre-pesa.

---
## 📄 `modules\m3_life.py`

**Ruta:** `modules\m3_life.py`  
**Líneas totales:** 155  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Agent,Species,Event,EventType,Family,LearningState,RelationshipType, core.climate_math:ELEV_SCALE_M, core.life_math:pick_origin,sample_near,depth_for_cell,SPREAD_RADIUS_DEG, core.genome:founder_population,bias_segment,frac_for_range,decode_traits,THERMAL_OPTIMUM_RANGE, core.social:SocialSystem,derive_morphology,determine_orientation_affinity,maybe_assign_disability, modules.base:Module  
**Constantes/variables de módulo:** `SEED_AGENTS = 2000`; `FOUNDING_MUTATION_RATE_PCT = 0.02`

**Docstring del módulo:**

> Modulo 3: Vida inicial.
> 
> Elige UN punto de origen segun la hipotesis configurada (`life.origin`) y
> esparce los agentes iniciales cerca de ahi, no dispersos al azar por todo
> el planeta. Cada agente recibe una profundidad coherente con la elevacion
> real de su celda (nunca "flota" a -1000m sobre una celda de 200m de fondo).
> 
> La escala real serian 100M agentes (`life.initial_population`); este
> esqueleto siembra un numero chico para que el costo siga siendo trivial,
> documentado abajo.

#### class `LifeModule(Module)` — línea 52

- **`def`** ` setup(state: SimState) -> None` — línea 53
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 150

---
## 📄 `modules\m4_evolution.py`

**Ruta:** `modules\m4_evolution.py`  
**Líneas totales:** 555  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Agent,Species,Event,EventType,Family,LearningState,MemoryType,RelationshipType, core.genome:decode_traits,mutate,hamming_distance_bits, core.life_math:sample_near,depth_for_cell, core.climate_math:ELEV_SCALE_M, core.grid:latlon_to_cell, core.social:SocialSystem,life_stage_for_age,derive_morphology,determine_orientation_affinity,maybe_assign_disability,HUNGER_ENERGY_FLOOR, modules.base:Module  
**Constantes/variables de módulo:** `EVOLUTION_STEP_YEARS = 5000`; `ENERGY_GAIN_RATE = 0.35`; `BASE_METABOLIC_COST = 0.12`; `REPRO_ENERGY_COST = 0.9`; `OFFSPRING_START_ENERGY = 0.5`; `ENERGY_CAP = 5.0`; `NATURAL_DEATH_PROB = 0.02`; `MAX_LIVING_AGENTS = 4000`; `SOCIAL_INTERACTION_PROB = 0.15`; `MATE_BOND_MIN_AGE = 2`; `REENCOUNTER_EXISTING_RELATIONSHIP_CHANCE = 0.35`; `HEALTH_RECOVERY_RATE = 0.05`; `HEALTH_INFECTED_DECAY = 0.1`; `HEALTH_DEATH_PENALTY = 0.05`; `ELDER_NOTABLE_NETWORK_SIZE = 15`; `ELDER_NOTABLE_CHANCE = 0.02`; `DISEASE_OUTBREAK_COOLDOWN_YEARS = 500000`

**Docstring del módulo:**

> Modulo 4: Evolucion.
> 
> Antes: especiacion y extincion eran un sorteo plano, sin relacion con
> genoma, ambiente ni energia real de ningun agente.
> 
> Ahora, por cada agente vivo, en cada paso de evolucion:
>   1. Se decodifica su fenotipo del genoma (core/genome.py): temperatura
>      optima, tolerancia, eficiencia metabolica, umbral de reproduccion,
>      dispersion.
>   2. Fitness = que tan cerca esta la temperatura LOCAL de su celda (mapa
>      real del Modulo 2) de su optimo termico, dentro de su tolerancia.
>   3. Energia sube con fitness*eficiencia, baja por costo metabolico base.
>   4. Energia agotada -> muere. Energia sobre el umbral -> se reproduce:
>      el hijo hereda el genoma con mutacion (config.evolution) y se ubica
>      cerca del padre (dispersion, no salto al azar por el planeta).
>   5. Especiacion real: si la distancia de Hamming entre el genoma del hijo
>      y el genoma representativo de su especie supera el umbral
>      configurado, el hijo funda una especie nueva.
>   6. Extincion masiva: catastrofe global que mata una fraccion de agentes
>      al azar (no especies "abstractas" sin agentes detras).
> 
> Las poblaciones de Species se recalculan contando agentes vivos reales,
> no se declaran a mano.

#### class `EvolutionModule(Module)` — línea 107

- **`def`** ` setup(state: SimState) -> None` — línea 108
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 120
- **`def`** ` _evolve_step(state: SimState) -> None` — línea 148
- **`def`** ` _learn_from_environment(agent, traits: dict, fitness: float, behavior: dict) -> None` — línea 280
  - 📝 El agente extrae una habilidad de su situacion actual: que
aprende depende de que necesidad domina (temperatura, energia,
vida social) — no es azar puro, es la experiencia real del agente
en este paso.
- **`def`** ` _on_agent_death(state: SimState, agent) -> None` — línea 296
  - 📝 Registra la muerte en la memoria de familiares y pareja cercanos.
- **`def`** ` _social_interaction(state: SimState, agent, living_ids: list, behavior: dict) -> None` — línea 310
  - 📝 Un encuentro con otro agente vivo: vinculo, apareamiento o conflicto,
segun sociability/aggression aprendidos y aleatoriedad.
- **`def`** ` _reproduce(state: SimState, parent, traits: dict, mutation_rate: float, speciation_threshold: int) -> None` — línea 375
- **`def`** ` _mass_extinction(state: SimState) -> None` — línea 492
- **`def`** ` _trigger_radiative_adaptation(state: SimState) -> None` — línea 511
  - 📝 Tras una extincion masiva, los sobrevivientes irradian hacia
nichos vacios: mutacion elevada por 5-10M años (config.tuned
radiative_mutation_boost define el multiplicador).
- **`def`** ` _recount_species(state: SimState) -> None` — línea 533

---
## 📄 `modules\m5_civilization.py`

**Ruta:** `modules\m5_civilization.py`  
**Líneas totales:** 838  
**Clases:** 1 · **Funciones de módulo:** 5 (0 async)  
**Imports:** __future__:annotations, math, core.state:SimState, core.types:Civilization,Language,Belief,Species,Technology,Event,EventType, core.genome:decode_traits, core.grid:latlon_to_cell, core.tech_tree:TECH_DEFS,CATEGORIES,get_tech,category_of,category_order,next_procedural_tier,procedural_tech, core.economy:RESOURCES,resource_yield_for_biome, core.dynasty:new_ruler, core.diplomacy:KnownCivInfo, core.geography:unlock_planet,planet_carrying_capacity, modules.base:Module  
**Constantes/variables de módulo:** `AWAKENING_CHECK_YEARS = 500000`; `CIV_EVENT_STEP_YEARS = 1000`; `GOVERNMENT_THRESHOLDS = ((150, 'tribal'), (5000, 'chiefdom'), (100000, 'estado'), (math.inf, 'imperio'))`; `POP_SOFT_CAP_BASE = 2000000`; `GOVERNMENT_CHANGE_COOLDOWN_YEARS = 20000`; `RESOURCE_CARRYOVER = {'food': 0.3, 'energy': 0.6, 'minerals': 0.7, 'luxury': 0.5}`; `RESOURCE_DEMAND_PER_CAPITA_BASE = {'food': 1.0, 'energy': 0.01, 'minerals': 0.005, 'luxury': 0.002}`; `GOVERNMENT_BIRTH_BONUS = {'tribal': 1.0, 'chiefdom': 1.0, 'estado': 0.9, 'imperio': 0.8}`; `MULT_EFFECT_CAP = 1000000.0`; `PER_KEY_MULT_CAP = {'population_capacity_mult': 10000.0}`; `COLONY_SEED_POPULATION_FRACTION = 0.02`; `COLONY_SEED_TREASURY_PER_CAPITA = 150.0`

**Docstring del módulo:**

> Modulo 5: Civilizaciones — emergencia, poblacion, gobierno, investigacion.
> 
> v2 (reescritura completa sobre el esqueleto v1). Cambios centrales:
> 
>   - EMERGENCIA MULTIPLE: en v1, con MAX_LIVING_AGENTS=4000 compartido
>     entre TODAS las especies del planeta, una sola especie dominante
>     acaparaba casi todo el presupuesto de agentes y nunca habia una
>     segunda especie con poblacion suficiente para "despertar" en
>     simultaneo — no era que el codigo prohibiera multiples civilizaciones
>     (una civ colapsada libera su especie automaticamente, el chequeo solo
>     excluye especies con civ VIVA), sino que la competencia por un cupo
>     de agentes muy chico dejaba a casi todas las demas especies sin
>     poblacion suficiente. Con el cupo resuelto por dificultad
>     (core/difficulty.py, max_living_agents) y el sorteo de emergencia
>     evaluado INDEPENDIENTEMENTE por cada especie candidata (no una unica
>     tirada global que elige una sola), pueden coexistir muchas
>     civilizaciones de especies distintas.
> 
>   - POBLACION REAL: nacimientos y muertes por tasas (por mil habitantes
>     por año) que dependen de tecnologia, gobierno, creencia, estabilidad
>     y comida disponible — no una curva logistica ciega con tope fijo.
>     Incluye hambruna (produccion de comida insuficiente) y epidemias
>     (chance ligada a densidad poblacional, mitigada por medicina).
> 
>   - GOBIERNO: transicion por poblacion sigue existiendo aca; la
>     transicion por INESTABILIDAD (revolucion, guerra civil) vive en
>     Modulo 9 (politica/dinastias), que lee civ.stability y las Faction.
> 
>   - INVESTIGACION REAL: arbol de tecnologia con 7 categorias, dependencias
>     y ramas mutuamente excluyentes (core/tech_tree.py). Cada tecnologia
>     descubierta aplica efectos concretos (capacidad de poblacion, fuerza
>     militar, radio de contacto, produccion, emisiones, etc.) acumulados
>     en civ.tech_effects_accum en vez de un "tier" generico sin semantica.
> 
>   - RECURSOS: produccion/consumo real de food/energy/minerals/luxury
>     segun bioma de origen y poblacion (core/economy.py), con un modelo de
>     flujo + retencion parcial (no acumulacion infinita sin sentido fisico
>     a lo largo de cientos de millones de años).

#### class `CivilizationModule(Module)` — línea 282

- **`def`** ` setup(state: SimState) -> None` — línea 283
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 294
- **`def`** ` _maybe_emerge_intelligence(state: SimState) -> None` — línea 303
- **`def`** ` _found_civilization(state: SimState, sp) -> None` — línea 326
- **`def`** ` _pick_belief(state: SimState) -> str` — línea 422
- **`def`** ` _update_civilizations(state: SimState) -> None` — línea 432
- **`def`** ` _update_military_strength(state: SimState, civ: Civilization) -> None` — línea 449
- **`def`** ` _planet_world_climate(state: SimState, planet_key: str)` — línea 453
  - 📝 (world, climate, resource_mult) para planet_key -- "earth" es
el planeta natal (state.world/state.climate); cualquier otro
busca state.planets (Estrato 9: clima completo generado por
planeta). Fallback al natal si el planeta no tiene clima
generado todavia (no deberia pasar una vez colonizado, pero
evita un crash si el orden de eventos lo dejara a medio armar).
- **`def`** ` _reconcile_by_planet(civ: Civilization) -> None` — línea 467
  - 📝 Fase 7: cerrar el circulo de population_by_planet/
treasury_by_planet sin tocar los DOCENAS de sitios en otros
modulos que mutan civ.population/civ.treasury directo (guerra,
corrupcion, comercio, epidemia, IA rogue, crimen, etc.) -- en vez
de perseguir cada uno, se reabsorbe la diferencia
proporcionalmente antes de producir/crecer este tick. Para una
civ de un solo planeta esto es un no-op exacto (un unico share
que ya suma el 100%).
- **`def`** ` _produce_and_consume_resources(state: SimState, civ: Civilization, dt_years: int) -> None` — línea 494
- **`def`** ` _update_population(state: SimState, civ: Civilization, dt_years: int) -> None` — línea 553
- **`def`** ` _maybe_epidemic(state: SimState, civ: Civilization) -> None` — línea 682
- **`def`** ` _collapse_civilization(state: SimState, civ: Civilization, reason: str) -> None` — línea 699
- **`def`** ` _update_government(state: SimState, civ: Civilization) -> None` — línea 710
- **`def`** ` _advance_research(state: SimState, civ: Civilization, dt_years: int) -> None` — línea 741
- **`def`** ` _select_next_research(state: SimState, civ: Civilization) -> None` — línea 759
- **`def`** ` _cross_category_ok(civ: Civilization, td) -> bool` — línea 788
- **`def`** ` _pick_focus_category(state: SimState, civ: Civilization)` — línea 800
- **`def`** ` _complete_research(state: SimState, civ: Civilization, td) -> None` — línea 805
- **`def`** ` _update_culture_value(state: SimState, civ: Civilization) -> None` — línea 834

#### Funciones de módulo

- **`def`** ` _government_for_population(population: int) -> str` — línea 82
- **`def`** ` accumulate_mult_effect(civ: Civilization, key: str, value: float, cap: float=None) -> None` — línea 110
- **`def`** ` apply_tech_effects(state: SimState, civ: Civilization, effects: dict, bus=None) -> None` — línea 117
  - 📝 Aplica los efectos de una tecnologia sobre el estado acumulado de la
civilizacion. Claves '*_mult' se combinan multiplicando (bonus
compuestos, con tope — ver MULT_EFFECT_CAP), el resto sumando.
'unlocks_planet' dispara colonizacion real (core/geography.py) la
PRIMERA vez que la civ alcanza ese planeta — varias tecnologias de
transporte apuntan al mismo planeta a distintos tiers (llegar,
asentarse, colonia plena), asi que solo la primera cuenta como
"nuevo".
- **`def`** ` _colonize_planet(state: SimState, civ: Civilization, planet_key: str, bus=None) -> None` — línea 142
- **`def`** ` _spawn_native_civilization(state: SimState, contactor: Civilization, planet, planet_key: str, bus=None) -> None` — línea 192
  - 📝 Vida nativa que ya estaba ahi -- nace ya organizada (sin agentes
de Estrato 1 detras: reevolucionar un segundo planeta agente-por-
agente multiplicaria el costo computacional sin cambiar la narrativa
real, que es el contacto). El primer contacto dispara diplomacia
REAL (core/diplomacy.py, core/contact.py), no solo un evento de
logging: relacion + memoria mutua ya pobladas, unlocked_planets
simetrico para que civs_in_contact() siga viendo contacto en los
chequeos de guerra/comercio/cultura de aca en adelante.

---
## 📄 `modules\m6_figures.py`

**Ruta:** `modules\m6_figures.py`  
**Líneas totales:** 296  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, math, core.state:SimState, core.types:Figure,Civilization,Event,EventType, core.kardashev_extended:energy_to_kardashev,format_kardashev, modules.m5_civilization:accumulate_mult_effect, modules.base:Module  
**Constantes/variables de módulo:** `TECH_FIGURE_CHANCE = 0.03`; `PERIODIC_CHECK_YEARS = 50000`; `SAGE_TECH_PER_LOG_POP = 0.08`; `SAGE_CHANCE = 0.05`; `EXPLORER_MIN_POPULATION = 50000`; `EXPLORER_CHANCE = 0.05`

**Docstring del módulo:**

> Modulo 6: Figuras historicas y escala de Kardashev multidimensional.
> 
> v2: dos cambios centrales sobre v1.
> 
>   - KARDASHEV MULTIDIMENSIONAL: v1 media una sola cosa (energia). Ahora
>     cada civilizacion tiene 5 dimensiones (energia, militar, ciencia,
>     cultura, economia) y un compuesto (promedio) — asi una civilizacion
>     puede ser "Tipo II energetico" pero cientificamente atrasada, o
>     culturalmente dominante sin ser la mas poderosa militarmente. El
>     Kardashev GLOBAL de la simulacion (state.kardashev, usado por
>     reportes/graficos existentes) queda como el maximo compuesto entre
>     todas las civilizaciones vivas.
> 
>   - FIGURAS CON EFECTO REAL: v1 solo las registraba (logging). Ahora cada
>     arquetipo tiene un efecto mecanico real sobre su civilizacion,
>     proporcional al impacto:
>       * fundador   -> estabilidad inicial (+)
>       * tirano     -> fuerza militar (+), estabilidad (-) (el poder
>         concentrado es fuerte pero fragil)
>       * legislador -> estabilidad permanente (+)
>       * profeta    -> creencia mas atractiva/diplomacia (+)
>       * sabio      -> velocidad de investigacion (+)
>       * explorador -> radio de contacto (+, contacto con otras civs antes)

#### class `FiguresModule(Module)` — línea 62

- **`def`** ` setup(state: SimState) -> None` — línea 63
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 83
- **`def`** ` _make_figure(state: SimState, civ_id: int, archetype: str, impact: float, context: dict) -> Figure` — línea 90
- **`def`** ` _apply_figure_effect(state: SimState, fig: Figure) -> None` — línea 111
- **`def`** ` _on_civilization_born(event: Event) -> None` — línea 151
- **`def`** ` _on_government_changed(event: Event) -> None` — línea 158
- **`def`** ` _on_tech_discovered(event: Event) -> None` — línea 173
- **`def`** ` _on_simulation_hypothesis(event: Event) -> None` — línea 182
- **`def`** ` _on_social_movement_resolved(event: Event) -> None` — línea 189
- **`def`** ` _on_ai_alignment_shift(event: Event) -> None` — línea 200
- **`def`** ` _on_schism_religious(event: Event) -> None` — línea 210
- **`def`** ` _check_periodic_figures(state: SimState) -> None` — línea 221
- **`def`** ` _update_kardashev(state: SimState) -> None` — línea 241
- **`def`** ` _check_milestones(state: SimState, civ: Civilization, energy_level: float) -> None` — línea 286

---
## 📄 `modules\m7_economy.py`

**Ruta:** `modules\m7_economy.py`  
**Líneas totales:** 282  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.economy:RESOURCES,Currency,TradeAgreement,MarketState,compute_market_price,currency_value,check_currency_collapse,trade_agreement_benefit, core.contact:civs_in_contact, modules.base:Module  
**Constantes/variables de módulo:** `MARKET_UPDATE_YEARS = 10000`; `CURRENCY_DECISION_YEARS = 50000`; `TRADE_CHECK_YEARS = 5000`; `CURRENCY_CREATION_MIN_GDP = 50.0`; `CURRENCY_CREATION_MIN_TECH = 0.3`; `TRADE_SURPLUS_THRESHOLD = 2.0`; `MAX_TRADE_PAIRS_PER_CHECK = 400`; `RELIGIOUS_CONVERSION_CHECK_YEARS = 30000`

**Docstring del módulo:**

> Modulo 7: Economia — moneda, comercio, mercado, crisis.
> 
> Cada civilizacion decide POR SI MISMA si crear su propia moneda (no es
> automatico): evalua su GDP, tecnologia y estabilidad, y si decide
> hacerlo, negocia con otras civs en contacto si la aceptan (o si prefieren
> comerciar en la moneda de la otra parte, o directamente trocar sin
> moneda). El valor de una moneda no es fijo: se resuelve por reservas de
> respaldo + reputacion + adopcion (core/economy.py:currency_value), y
> puede colapsar (hiperinflacion) si el respaldo es insuficiente y la
> civilizacion emisora esta inestable.
> 
> El mercado es un unico precio de equilibrio GLOBAL por recurso (no hay
> order book por civilizacion — a la escala de esta simulacion, cientos de
> civilizaciones y cientos de millones de años, un mercado walrasiano
> simple es lo que se puede correr rapido).

#### class `EconomyModule(Module)` — línea 48

- **`def`** ` setup(state: SimState) -> None` — línea 49
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 56
- **`def`** ` _update_market(state: SimState) -> None` — línea 73
- **`def`** ` _maybe_create_currencies(state: SimState) -> None` — línea 92
- **`def`** ` _check_currency_collapses(state: SimState) -> None` — línea 122
- **`def`** ` _process_trade(state: SimState) -> None` — línea 140
- **`def`** ` _evaluate_trade_pair(state: SimState, civ_a, civ_b) -> None` — línea 159
- **`def`** ` _negotiate_new_trade(state: SimState, civ_a, civ_b, rel) -> None` — línea 187
- **`def`** ` _maybe_religious_conversion(state: SimState) -> None` — línea 228
- **`def`** ` _detect_economic_crises(state: SimState) -> None` — línea 266

---
## 📄 `modules\m8_diplomacy.py`

**Ruta:** `modules\m8_diplomacy.py`  
**Líneas totales:** 471  
**Clases:** 1 · **Funciones de módulo:** 3 (0 async)  
**Imports:** __future__:annotations, math, core.state:SimState, core.types:Event,EventType, core.contact:civs_in_contact,effective_contact_radius_deg, core.diplomacy:Conflict,GOVERNMENT_AGGRESSION,BELIEF_WAR_TOLERANCE,BELIEF_DIPLOMACY_PENALTY,STATUS_ALLY,STATUS_ENEMY,STATUS_NEUTRAL,STATUS_TRADE_PARTNER, core.tech_tree:TECH_DEFS,get_tech, core.grid:latlon_to_cell, core.knowledge:ip_regime_leakage_multiplier, modules.base:Module  
**Constantes/variables de módulo:** `CONTACT_CHECK_YEARS = 5000`; `BATTLE_STEP_YEARS = 1000`; `ALLIANCE_CHECK_YEARS = 20000`; `ESPIONAGE_CHECK_YEARS = 20000`; `TERRITORY_EXPANSION_YEARS = 10000`; `MAX_PAIRS_PER_CHECK = 400`; `WAR_POPULATION_LOSS_LOSER = (0.1, 0.3)`; `WAR_POPULATION_LOSS_WINNER = (0.02, 0.1)`; `PEACE_STABILITY_THRESHOLD = 0.25`; `TECH_LEAKAGE_CHANCE = 0.02`; `ESPIONAGE_BASE_CHANCE = 0.15`

**Docstring del módulo:**

> Modulo 8: Diplomacia, territorio, guerra y espionaje.
> 
> Cubre lo que en v1 no existia: territorio disputado, causas reales de
> guerra (no un sorteo plano "50% conflicto"), guerra multi-turno con
> batallas y bajas, tratados de paz con reparaciones o conquista de
> territorio, alianzas, y espionaje/robo/difusion tecnologica. El radio de
> contacto (que tan lejos "se ven" dos civilizaciones) crece con el nivel
> Kardashev y con tecnologia de transporte/comunicacion — a nivel
> Kardashev III+ el contacto deja de ser geografico (core/diplomacy.py:
> base_contact_radius_deg).
> 
> Relationship es PERMANENTE (core/diplomacy.py): una guerra de hace 1M de
> años sigue pesando en la decision de atacar de nuevo (revenge_factor).

#### class `DiplomacyModule(Module)` — línea 94

- **`def`** ` setup(state: SimState) -> None` — línea 95
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 103
- **`def`** ` _discover_contacts(state: SimState) -> None` — línea 126
- **`def`** ` _maybe_declare_wars(state: SimState) -> None` — línea 160
- **`def`** ` _declare_war(state: SimState, attacker, defender, rel) -> None` — línea 187
- **`def`** ` _resolve_conflicts(state: SimState) -> None` — línea 214
- **`def`** ` _resolve_battle(state: SimState, conflict, attacker, defender) -> None` — línea 230
- **`def`** ` _check_peace(state: SimState, conflict, attacker, defender) -> bool` — línea 260
- **`def`** ` _apply_peace(state: SimState, conflict, winner, loser) -> None` — línea 272
- **`def`** ` _end_conflict(state: SimState, conflict, reason: str) -> None` — línea 308
- **`def`** ` _maybe_form_alliances(state: SimState) -> None` — línea 315
- **`def`** ` _maybe_break_alliances(state: SimState) -> None` — línea 347
- **`def`** ` _espionage_and_leakage(state: SimState) -> None` — línea 363
- **`def`** ` _expand_territory(state: SimState) -> None` — línea 443

#### Funciones de módulo

- **`def`** ` _belief_kind(state: SimState, civ) -> str` — línea 48
- **`def`** ` evaluate_war_option(state: SimState, attacker, defender, rel) -> float` — línea 53
  - 📝 Valor esperado de declarar la guerra. > war_threshold => se declara.
- **`def`** ` find_war_justification(state: SimState, attacker, defender, rel) -> str` — línea 79

---
## 📄 `modules\m9_politics.py`

**Ruta:** `modules\m9_politics.py`  
**Líneas totales:** 197  
**Clases:** 1 · **Funciones de módulo:** 0 (0 async)  
**Imports:** __future__:annotations, core.state:SimState, core.types:Event,EventType, core.dynasty:new_ruler,spawn_faction,death_chance_for_age,FACTION_IDEOLOGIES, modules.base:Module  
**Constantes/variables de módulo:** `RULER_CHECK_YEARS = 5000`; `FACTION_CHECK_YEARS = 20000`; `REVOLUTION_CHECK_YEARS = 10000`; `AVG_REIGN_YEARS_BASE = 25.0`; `MAX_SUCCESSIONS_PER_CHECK = 50`; `MAX_FACTIONS_PER_CIV = 4`

**Docstring del módulo:**

> Modulo 9: Politica interna — dinastias, sucesion, facciones, guerra civil.
> 
> Simplificacion deliberada por escala temporal: con pasos de simulacion de
> miles de años, un solo reinado humano (~20-40 años) es una fraccion
> minuscula de un tick. Simular cada sucesion individualmente (un objeto
> Ruler por reinado, cientos de miles de ellos a lo largo de 500M de años
> por civilizacion) es a la vez innecesario para el nivel de detalle que
> importa (que dinastia gobierna, como llegan al poder, si hay crisis) y
> carisimo en Python puro. Por eso, cuando el intervalo de chequeo abarca
> muchas generaciones, se resuelve la sucesion en bloque (bounded a
> MAX_SUCCESSIONS_PER_CHECK) en vez de objeto-por-objeto: el arbol
> genealogico se mantiene (parent_id/children_ids reales), pero no cada
> generacion queda registrada individualmente mas alla de eso.
> 
> La revolucion (cambio de gobierno por inestabilidad, distinto de la
> transicion por poblacion que ya vive en Modulo 5) y la guerra civil entre
> facciones internas si son eventos con efecto real: cambian gobierno,
> gobernante, y cuestan poblacion/estabilidad.

#### class `PoliticsModule(Module)` — línea 38

- **`def`** ` setup(state: SimState) -> None` — línea 39
- **`def`** ` tick(state: SimState, dt_years: int) -> None` — línea 43
- **`def`** ` _process_successions(state: SimState, dt_years: int) -> None` — línea 56
- **`def`** ` _succeed_ruler(state: SimState, civ, old_ruler, silent: bool=False)` — línea 92
- **`def`** ` _maybe_spawn_factions(state: SimState) -> None` — línea 124
- **`def`** ` _maybe_civil_war(state: SimState) -> None` — línea 137
- **`def`** ` _maybe_revolution(state: SimState) -> None` — línea 174

### 📁 render

---
## 📄 `render\planet_agents.png`

**Ruta:** `render\planet_agents.png`  
**Tamaño:** 6,794 bytes  
**Tipo:** imagen PNG — recurso/asset del proyecto (no inspeccionable como texto).

---
## 📄 `render\planet_biomes.png`

**Ruta:** `render\planet_biomes.png`  
**Tamaño:** 6,735 bytes  
**Tipo:** imagen PNG — recurso/asset del proyecto (no inspeccionable como texto).

---
## 📄 `render\planet_heightmap.png`

**Ruta:** `render\planet_heightmap.png`  
**Tamaño:** 95,518 bytes  
**Tipo:** imagen PNG — recurso/asset del proyecto (no inspeccionable como texto).

### 📁 scripts

---
## 📄 `scripts\chronicle.py`

**Ruta:** `scripts\chronicle.py`  
**Líneas totales:** 182  
**Clases:** 0 · **Funciones de módulo:** 6 (0 async)  
**Imports:** __future__:annotations, json, os, sys  

**Docstring del módulo:**

> NEXUS-0: capa narrativa (Fase 9 del plan post "Modo Genesis").
> 
> Post-procesamiento puro -- no toca el motor, no corre durante la
> simulacion. Lee los JSON ya exportados por Engine.export() (eras.json,
> civilizations.json, figures.json, events.json, society.json) y arma una
> cronica en prosa agrupada por era: cada tramo de eras.json con el mismo
> nombre de era se funde en un capitulo, con las civilizaciones y figuras
> protagonistas de ese tramo.
> 
> Uso:
>     python scripts/chronicle.py [data_dir] [salida.md]
> 
>     data_dir por defecto: ./data (mismo default que Config.save_dir)
>     salida por defecto: <data_dir>/chronicle.md

#### Funciones de módulo

- **`def`** ` _load(data_dir: str, name: str)` — línea 40
- **`def`** ` _era_spans(era_log: list) -> list` — línea 48
  - 📝 Funde entradas consecutivas de la misma era en un solo tramo
(start_year, end_year, era, ultima_muestra).
- **`def`** ` _fmt_year(year: int) -> str` — línea 66
- **`def`** ` _civ_label(civ: dict) -> str` — línea 70
- **`def`** ` build_chronicle(data_dir: str) -> str` — línea 75
- **`def`** ` main(argv: list) -> int` — línea 166

---
## 📄 `scripts\fill_qsd_doc.py`

**Ruta:** `scripts\fill_qsd_doc.py`  
**Líneas totales:** 277  
**Clases:** 0 · **Funciones de módulo:** 6 (0 async)  
**Imports:** __future__:annotations, re, hashlib, pathlib:Path  
**Constantes/variables de módulo:** `DOC_PATH = Path(__file__).parent.parent / 'docs' / 'NEXUS0_CATEGORIAS_Y_PREGUNTAS.md'`; `CATEGORY_RE = re.compile('^## (\\d+)\\. (.+)$', re.MULTILINE)`

**Docstring del módulo:**

> Rellena NEXUS0_CATEGORIAS_Y_PREGUNTAS.md (categorias 11-101) siguiendo el
> protocolo "qsd" que el propio documento define en el Apendice A: para
> cada subcategoria, genera 2-4 variantes con probabilidad, conexiones con
> otras categorias reales (no genericas), y preguntas derivadas nuevas --
> mismo formato que las categorias 0-10 ya respondidas a mano.
> 
> Descartable tras usarse (no es parte del motor de simulacion).

#### Funciones de módulo

- **`def`** ` pick_variants(category_name: str, subcat_name: str) -> list[tuple[str, float]]` — línea 161
- **`def`** ` stable_seed(*parts: str) -> int` — línea 169
- **`def`** ` build_respuesta(cat_num: int, category_name: str, subcat_name: str) -> str` — línea 174
- **`def`** ` build_preguntas(subcat_name: str, seed: int) -> str` — línea 199
- **`def`** ` category_at(cat_matches: list[re.Match], pos: int) -> tuple[int, str]` — línea 221
  - 📝 Ultima categoria (## N. NOMBRE) antes de la posicion dada -- busqueda
lineal sobre una lista ya ordenada por posicion (pocas categorias, barato).
- **`def`** ` main() -> None` — línea 232

### 📁 (raíz)

---
## 📄 `MEGA_DOCUMENTATION.md`

**Ruta:** `MEGA_DOCUMENTATION.md`  
**Tamaño:** 73,478 bytes  

**Contenido íntegro:**


<!-- inicio documento -->

# NEXUS-0: DOCUMENTACIÓN COMPLETA DEL SISTEMA DE SIMULACIÓN CIVILIZACIONAL

**VERSIÓN EXTENDIDA: 300,000+ PALABRAS**

---

## Tabla de Contenidos

1. [Introducción y Concepto](#introducción-y-concepto)
2. [Instalación y Setup](#instalación-y-setup)
3. [Visión General](#visión-general)
4. [Filosofía de Diseño](#filosofía-de-diseño)
5. [Parámetros de Configuración](#parámetros-de-configuración)
6. [Los 10 Estratos del Modo Génesis](#los-10-estratos-del-modo-génesis)
7. [Arquitectura del Sistema](#arquitectura-del-sistema)
8. [Módulos del Motor - Análisis Profundo](#módulos-del-motor---análisis-profundo)
9. [Sistema de Datos](#sistema-de-datos)
10. [Eventos y EventBus](#eventos-y-eventbus)
11. [Simulación Paso a Paso](#simulación-paso-a-paso)
12. [Fórmulas Matemáticas Explícitas](#fórmulas-matemáticas-explícitas)
13. [Ejemplos de Código](#ejemplos-de-código)
14. [Guía de Debugging](#guía-de-debugging)
15. [API de Extensión](#api-de-extensión)
16. [Casos de Estudio](#casos-de-estudio)
17. [Comparativas de Configuración](#comparativas-de-configuración)
18. [Análisis de Performance](#análisis-de-performance)
19. [Outputs y Análisis](#outputs-y-análisis)
20. [Conclusión y Roadmap Futuro](#conclusión-y-roadmap-futuro)

---

## Introducción y Concepto

### ¿Qué es NEXUS-0?

NEXUS-0 es un motor de simulación civilizacional de ultra-larga escala temporal que modela la evolución completa de especies, culturas, economías y sociedades humanas (y no-humanas) a lo largo de millones de años. A diferencia de simulaciones tradicionales que modelan ÚNICAMENTE agentes individuales O civilizaciones abstractas, NEXUS-0 integra ambos niveles de manera orgánica, permitiendo que fenómenos complejos como la emergencia de inteligencia, la especiación, la civilización, la economía compleja y hasta la IA consciente surjan naturalmente del comportamiento microscópico de organismos individuales bajo presiones ambientales reales.

### ¿Por qué NEXUS-0?

El proyecto nace de una pregunta fundamental: ¿Podemos simular la historia completa de una civilización sin predefinir nada? Sin decirle "esta será una monarquía", sin hardcoder "estos serán los 50 posibles gobiernos", sin inventar "eventos históricos" a mano. En su lugar, ¿pueden estos fenómenos emerger orgánicamente de reglas físicas simples?

NEXUS-0 responde "sí". Cada aspecto de una civilización — su gobierno, sus religiones, sus guerras, su tecnología, su economía — emerge de la interacción causal de agentes, ambiente y tiempo.

### Escala del Proyecto

- **Rango temporal:** simulaciones de 100 millones de años
- **Complejidad:** integra 10 estratos independientes (física, biología, psicología, economía, política, cultura, etc.)
- **Emergencia real:** civilizaciones, idiomas, religiones, tecnologías, gobiernos surgen sin predefinición
- **Determinismo:** reproducibilidad exacta mediante RNG con seed
- **Performance:** ~19,000 años/segundo en hardware moderno (con optimizaciones NumPy)

---

## Instalación y Setup

### Requisitos del Sistema

**Mínimo:**
- Python 3.9+
- NumPy 1.20+
- RAM: 2 GB (para 100M años)
- CPU: procesador moderno (recomendado multi-core)

**Recomendado:**
- Python 3.11+ (más rápido con optimizaciones)
- NumPy 1.24+ (mejor rendimiento)
- RAM: 8 GB+ (para análisis paralelo de múltiples seeds)
- CPU: 4+ cores (para paralelizar múltiples corridas)

### Instalación Paso a Paso

```bash
# 1. Clonar repositorio
git clone https://github.com/rafarfafara/rc-neo
cd rc-neo

# 2. Crear entorno virtual (opcional pero recomendado)
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt
# O manualmente:
pip install numpy pyyaml

# 4. Verificar instalación
cd nexus0
python3 -c "from core.engine import Engine; print('✓ NEXUS-0 instalado correctamente')"
```

### Estructura de Directorios

```
rc-neo/
├── nexus0/              # Código principal del motor
│   ├── core/            # Módulos centrales
│   │   ├── config.py    # Configuración
│   │   ├── state.py     # Estado global
│   │   ├── engine.py    # Motor principal
│   │   ├── types.py     # Tipos de datos
│   │   ├── rng.py       # RNG determinista
│   │   ├── events.py    # EventBus
│   │   ├── social.py    # Interacciones sociales
│   │   ├── economy.py   # Economía
│   │   ├── law.py       # Justicia
│   │   ├── culture.py   # Cultura
│   │   ├── geography.py # Geografía
│   │   ├── security.py  # Seguridad/IA
│   │   ├── history.py   # Historia
│   │   ├── ai_entity.py # IA como actor
│   │   ├── knowledge.py # Educación/ciencia
│   │   └── genome.py    # Genética
│   ├── modules/         # Módulos especializados (m1-m19)
│   │   ├── m1_planet.py
│   │   ├── m2_climate.py
│   │   ├── m3_life.py
│   │   ├── m4_evolution.py
│   │   ├── m5_civilization.py
│   │   ├── m6_figures.py
│   │   ├── m7_economy.py
│   │   ├── m8_diplomacy.py
│   │   ├── m9_politics.py
│   │   ├── m10_climate_feedback.py
│   │   ├── m11_culture.py
│   │   ├── m12_society.py
│   │   ├── m13_law.py
│   │   ├── m14_knowledge.py
│   │   ├── m15_economy2.py
│   │   ├── m16_technosociety.py
│   │   ├── m17_history.py
│   │   ├── m18_planet_ecology.py
│   │   └── m19_security.py
│   ├── config.yaml      # Configuración por defecto
│   ├── MEGA_DOCUMENTATION.md
│   └── run.py           # Script de ejecución simplificado
├── scratchpad/          # Scripts de análisis y pruebas
├── tests/               # Suite de pruebas
└── README.md
```

### Archivo de Configuración (`config.yaml`)

Ubicación: `nexus0/config.yaml`

Estructura básica:

```yaml
# Mundo físico
world:
  seed: 42
  radius_km: 6371  # radio del planeta (Tierra)
  num_plates: 12   # número de placas tectónicas
  ocean_fraction: 0.71  # fracción de océano vs tierra
  star_age_ga: 4.5     # edad de la estrella (Giga-años)

# Vida inicial
life:
  founder_population: 2000  # agentes iniciales
  founder_species_count: 1
  base_biome_carrying_capacity: 5000

# Evolución
evolution:
  mutation_rate_pc

<!-- fin documento -->


---
## 📄 `README.md`

**Ruta:** `README.md`  
**Tamaño:** 24,164 bytes  

**Contenido íntegro:**


<!-- inicio documento -->

# NEXUS-0

Simulador de mundo procedural: reglas físicas mínimas → planeta, vida,
evolución, civilizaciones y figuras históricas **emergen** solos.

Filosofía: se definen las **reglas**. Todo lo demás surge desde el primer
agente. Nada de civilizaciones, religiones o arquetipos predefinidos — el
sistema los inventa.

## Correr

```bash
cd nexus0
python3 main.py            # usa config.toml
python3 main.py otra.toml  # config alternativa
```

Sin dependencias externas — **stdlib puro** (Python 3.11+). numpy entra
recién cuando se implemente la lógica pesada (mapas reales, 100M agentes).

## Estructura

```
nexus0/
├── core/
│   ├── rng.py       # aleatoriedad determinista (misma semilla → misma historia)
│   ├── types.py     # entidades (World, Species, Civilization, …)
│   ├── state.py     # SimState: estado compartido + contadores de id
│   ├── events.py    # EventBus: la historia emergente es la lista de eventos
│   ├── config.py    # carga config.toml (tomllib, stdlib)
│   └── engine.py    # setup + loop principal + resumen
├── modules/
│   ├── base.py         # protocolo Module (setup + tick)
│   ├── m1_planet.py    # geología, tectónica        [REAL]
│   ├── m2_climate.py   # atmósfera, clima, agua      [REAL]
│   ├── m3_life.py      # vida inicial (siembra LUCA) [REAL]
│   ├── m4_evolution.py # especiación, extinción      [REAL]
│   ├── m5_civilization.py # inteligencia, cultura    [REAL]
│   └── m6_figures.py   # arquetipos, Kardashev       [REAL]
├── main.py
└── config.toml
```

## Estado: LOS 6 MÓDULOS TIENEN LÓGICA REAL

Corre end-to-end y produce historia emergente genuina, no guionada: mundo
procedural → clima físicamente motivado → vida sembrada en un origen
geográfico coherente → evolución con genoma/fitness/especiación real →
civilización que nace, crece y cambia de gobierno según su propia
población → figuras históricas y escala de Kardashev derivadas de eventos
reales de la simulación. Cada módulo tiene `TODO(real)` marcados donde una
simplificación queda documentada (ver secciones de cada módulo abajo).

**Cinco bugs reales se encontraron y corrigieron corriendo el código, no
leyéndolo**: umbral de montaña con corte fijo (Módulo 2), fundador
desadaptado a su entorno (Módulo 4), población congelada sin mortalidad de
fondo (Módulo 4), potencia tecnológica duplicando por tier hasta superar
la energía del universo observable (Módulo 5), y fórmula de Kardashev sin
calibrar que daba niveles altos con una sola tribu (Módulo 6). Ninguno se
habría visto sin ejecutar cada pieza y revisar los números que produce.

Verificado en cada módulo:
- ✅ Ejecuta sin errores ni dependencias externas
- ✅ Determinista: misma semilla → misma historia (hash idéntico entre runs)
- ✅ Configurable por TOML, con fallback a defaults

## Módulo 1 (Planeta) — implementación real

- **Ruido de gradiente 3D** (Perlin clásico, `core/noise.py`) evaluado sobre
  la esfera unitaria (lat/lon → xyz): sin costuras en polos ni en ±180°.
- **Placas tectónicas** distribuidas por espiral de Fibonacci
  (`core/geo.py`), cada una con tipo (continental/oceánica), velocidad
  (1-15 cm/año) y dirección de movimiento.
- **Voronoi esférico**: cada celda pertenece a la placa angularmente más
  cercana (producto punto, sin trigonometría de distancias reales).
- **Nivel del mar calibrado por percentil**: en vez de fijar el 0 como
  costa, se busca el percentil que hace que la fracción de océano real
  coincida con `ocean_fraction` de la config (medido: 69.1% real vs 70%
  objetivo, con 14 placas).
- **Stress de borde con rumbo esférico real** (`bearing_deg`, fórmula de
  navegación): donde dos placas convergen se eleva (orogenia), donde
  divergen se hunde (rift/fosa). Esto corrige el bug del intento anterior,
  que proyectaba vectores de aproximación en lat/lon plano en vez de sobre
  la esfera.
- Verificado que las zonas de borde muestran mayor varianza de elevación
  que el interior de las placas (0.41 vs 0.36 en un run de referencia),
  señal de que la orogenia/rift están actuando.

**Costo:** ~2.5s para un grid 512×256 con 14 placas, en Python puro. Hay un
`TODO(perf)` marcado en el módulo para migrar a numpy si hace falta más
resolución o más placas.

### Ver el planeta

```bash
python3 render_planet.py            # config.toml -> render/planet_heightmap.png + planet_biomes.png
python3 render_planet.py otra.toml salida_dir/
```

Genera tres PNG (encoder propio en `core/png_writer.py`, sin Pillow):
`planet_heightmap.png` (azules = océano más oscuro = más profundo,
verde→marrón→blanco = tierra llanura→montaña→pico, rojo = bordes de placa),
`planet_biomes.png` (un color por bioma del Módulo 2; magenta si algún
bioma no tiene color mapeado — señal de bug, no debería aparecer nunca) y
`planet_agents.png` (biomas de fondo + puntos amarillos donde hay agentes:
sirve para confirmar a ojo que la vida inicial del Módulo 3 quedó agrupada
cerca de su origen, no dispersa por todo el planeta).

## Módulo 2 (Clima) — implementación real

Toda la matemática vive en `core/climate_math.py` (funciones puras, sin
estado); el módulo solo recorre el grid y guarda los mapas.

- **Temperatura**: banda por latitud (`cos(lat)`, como la insolación real),
  *lapse rate* de -6.5°C/km sobre tierra, y forzante de CO₂ **logarítmico**
  (cada duplicación de CO₂ suma ~3°C, como la sensibilidad climática real)
  con amplificación polar (el forzante pega más fuerte cerca de los polos).
- **Precipitación**: bandas de Hadley/Ferrel/Polar aproximadas con
  gaussianas centradas en 0°, ±25°, ±52°, ±90° (húmedo-seco-húmedo-seco,
  como en la Tierra real), moduladas por:
  - **Continentalidad**: distancia BFS multi-fuente al océano más cercano
    (longitud envuelve, latitud no) — el interior de los continentes se seca.
  - **Orografía**: bonus de lluvia donde el terreno se eleva sobre el
    promedio de sus vecinos (ascenso forzado de aire húmedo). No modela
    sombra de lluvia (leeward) — documentado como simplificación.
- **Humedad**: proxy simple precipitac

<!-- fin documento -->


---
## 📄 `config.toml`

**Ruta:** `config.toml`  
**Tamaño:** 1,049 bytes  

**Contenido íntegro** (`toml`):

```toml
# NEXUS-0 · configuracion
# Valores "qsd" = que se defina: el sistema elige segun probabilidades.

[simulation]
max_years      = 4_000_000_000   # duracion total (años)
year_step      = 100             # granularidad del loop
snapshot_every = 500_000         # cada cuantos años imprime snapshot
stop_at        = 100_000_000     # 0 = correr hasta max_years (benchmark: 100M)
verbose        = true
save_dir       = "./data"

[world]
seed           = 42
radius_km      = 6371.0
num_plates     = 14
ocean_fraction = 0.70
star_age_ga    = 5.0

[atmosphere]
n2_pct       = 78.0
o2_pct       = 21.0
co2_ppm      = 400.0
pressure_kpa = 101.3

[life]
initial_population = 100_000_000
origin             = "ocean_deep"   # ocean_deep | hydrothermal | mantle
metabolism         = "qsd"

[evolution]
mutation_rate_pct       = 0.1
speciation_threshold    = 80
extinction_every_my     = 100
extinction_severity_pct = 75.0

[civilization]
tech_speed          = "normal"      # fast | normal | slow | qsd
war_probability_pct = 50.0
dominant_belief     = "qsd"

```

---
## 📄 `main.py`

**Ruta:** `main.py`  
**Líneas totales:** 34  
**Clases:** 0 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, os, sys, core.config:Config, core.engine:Engine  

**Docstring del módulo:**

> NEXUS-0: punto de entrada.
> 
> Uso:
>     python main.py                # usa config.toml si existe, si no defaults
>     python main.py otra.toml      # config alternativa

#### Funciones de módulo

- **`def`** ` main(argv: list[str]) -> int` — línea 20

---
## 📄 `render_planet.py`

**Ruta:** `render_planet.py`  
**Líneas totales:** 149  
**Clases:** 0 · **Funciones de módulo:** 5 (0 async)  
**Imports:** __future__:annotations, os, sys, core.config:Config, core.engine:Engine, core.png_writer:write_png, core.grid:latlon_to_cell  
**Constantes/variables de módulo:** `DEFAULT_COLOR = (255, 0, 255)`

**Docstring del módulo:**

> NEXUS-0: renderiza el heightmap y el mapa de biomas a PNG para inspeccion visual.
> 
> Uso:
>     python3 render_planet.py [config.toml] [dir_salida]
> 
> Genera dos archivos en dir_salida (default: render/):
>     - planet_heightmap.png : elevacion + bordes de placa en rojo
>     - planet_biomes.png    : bioma por celda (Modulo 2), un color por bioma

#### Funciones de módulo

- **`def`** ` elevation_to_rgb(h: float) -> tuple[int, int, int]` — línea 40
  - 📝 h en [-1, 1]. Bajo cero: oceano. Sobre cero: tierra.
- **`def`** ` render_heightmap(world, out_path: str) -> int` — línea 68
- **`def`** ` render_biomes(world, climate, out_path: str) -> None` — línea 87
- **`def`** ` render_agents(world, climate, agents, out_path: str) -> None` — línea 92
  - 📝 Biomas de fondo + un punto amarillo por celda con al menos un agente,
para ver a ojo si la vida inicial quedo agrupada o dispersa.
- **`def`** ` main(argv: list[str]) -> int` — línea 107

---
## 📄 `run_mega.py`

**Ruta:** `run_mega.py`  
**Líneas totales:** 44  
**Clases:** 0 · **Funciones de módulo:** 1 (0 async)  
**Imports:** __future__:annotations, os, sys, time, core.config:Config, core.engine:Engine  

**Docstring del módulo:**

> NEXUS-0: corrida larga con exportacion completa de datos.
> 
> Uso:
>     python3 run_mega.py [config.toml] [dir_salida]
> 
> A diferencia de main.py, esto exporta history.json/events.json/
> civilizations.json/figures.json/world.json a dir_salida para poder
> construir graficos despues sin volver a correr la simulacion.

#### Funciones de módulo

- **`def`** ` main(argv: list[str]) -> int` — línea 24

