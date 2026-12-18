# PROFUNDIDAD — auditoría subcategoría por subcategoría

**Eje distinto de `MATURIDAD.md`.** MATURIDAD mide *mecanismo → observabilidad → evidencia* (0–4). PROFUNDIDAD mide **cuánto del fenómeno nombrado por cada subcategoría está realmente modelado**. Un mismo número no implica el otro:

- `GEOLOGÍA`, `ECOLOGÍA`, `ASTRONOMÍA`, `ANATOMÍA` están en madurez 4 y aun así tienen subcategorías en D0 (sin código).
- `PSICOLOGÍA`, `CULTURA`, `FILOSOFÍA` están en madurez 3 por observabilidad de campos, pero eso no dice si esos campos hacen algo.

Esto **no es un porcentaje de "potencial"**. El potencial de una subcategoría no es una magnitud medible del sistema; lo que se mide aquí es la estructura del modelo: qué estado existe, qué lo mueve y qué consecuencia tiene.

## Escala D (profundidad)

| Nivel | Nombre | Criterio verificable |
|---|---|---|
| **D0** | Ausente | No hay campo, función ni camino de código. La palabra puede aparecer en un docstring o un `TODO`, pero nada la lee ni la escribe. |
| **D1** | Etiqueta | Hay un campo `str`/`float`/`dict` que se escribe (o un parámetro de config), pero nada lo consume para cambiar una decisión; o solo se exporta. Presencia sin consecuencia. |
| **D2** | Proxy | Un escalar o una fórmula simple representa todo el fenómeno. Se mueve y affecta algo, pero colapsa la estructura interna (un número para un sistema entero). |
| **D3** | Estructurado | Estado propio con varias dimensiones (registros/entidades/campos), regla de actualización con inercia/umbrales, y al menos un efecto real aguas abajo. Faltan dimensiones que el catálogo nombra. |
| **D4** | Acoplado | D3 + realimentación en ambas direcciones con otros subsistemas + desenlaces emergentes (eventos, *path-dependency*, umbrales) + ancla empírica citada cuando aplica. **Sigue sin ser "completo"**: se documenta explícitamente lo que falta. |

## Reglas de evidencia

1. Cada asignación cita `archivo:línea` o `Clase.campo` y una función. Sin cita, no se asigna nivel.
2. "0 ocurrencias" = búsqueda en `modules/` + `core/` (excluye `tests/`, `scripts/` y docstrings). Un comentario no es un mecanismo.
3. Campo escrito y nunca leído = **D1**, no D3. Los campos abiertos de `m21` que solo se exportan entran aquí.
4. Función pura no cableada al estado = **D1** en la categoría que la promete (`core/transport_engine.py`, `core/game_theory.py`). El código existe; el fenómeno no ocurre en la simulación.
5. Las 5.487 preguntas del catálogo **no** son evidencia de profundidad en las categorías 11–101: son plantillas sin responder. En 0–10 se reporta `respuestas/preguntas` solo como dato del catálogo.
6. No se promedian los niveles. Se reporta la distribución `D0/D1/D2/D3/D4` y el recuento `D3+ = D3+D4`. Es un recuento de subcategorías con mecanismo estructurado, **no** un índice de calidad ni un "porcentaje de potencial".

## Cómo se lee cada bloque

`Madurez` es el nivel humano de `MATURIDAD.md`. `Resp.` es `respuestas/preguntas` del catálogo. La columna **Falta** nombra el siguiente escalón concreto, no una idea general.

Dos columnas agregadas en la reauditoría profunda (22/11/2026):

- **Obs** = `c=n/20`: en cuántas de las 20 corridas archivadas apareció **algún evento** citado por la fila (por nombre de subcategoría o por símbolo). `—` = sin evento mapeado. Es confianza observacional, **no** profundidad: un `c=10/10` puede ser D0 si el evento es de otra categoría.
- **O** = acoplamiento con el observador: `O0` sin canal · `O1` canal existe pero la civ no lo detecta · `O2` la civ detecta o emite señal · `O3` contacto bilateral con propuestas y respuesta del operador. Es un eje **separado** de D; nunca se promedia con él.

---

## Bloque A — categorías 0 a 10 (catálogo con respuestas reales)

### 0. COSMOGONÍA — madurez 4 — resp. 27/27 — D0 0 · D1 3 · D2 0 · D3 3 · D4 0 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Semilla universal | D3 | c=18/20 | O0 | `core/rng.py:65-87` SplitMix64 + SHA-256 con `fork(salt=...)`; `config.world.seed`; `engine.py:133` | sin espacio de condiciones iniciales; un solo entero fijo |
| Constantes físicas | D1 | — | O0 | `config.py:WorldCfg/AtmosphereCfg` (`radius_km`, `star_age_ga`, `n2_pct`, `o2_pct`, `co2_ppm`, `pressure_kpa`); `difficulty.py:PARAM_RANGES` | no hay G, c ni α; `star_age_ga` se guarda en `World.star_age_ga` y nunca se usa |
| Dimensionalidad | D1 | c=20/20 | O0 | implícita en `core/grid.py` (grilla lat/lon sobre esfera) | dimensión fija, sin parámetro ni mecanismo |
| Energía inicial | D3 | c=18/20 | O0 | `m4:ENERGY_GAIN_RATE`, `BASE_METABOLIC_COST`, `REPRO_ENERGY_COST`, `OFFSPRING_START_ENERGY`, `ENERGY_CAP`; `Agent.energy` | valor inicial constante; sin fuente energética planetaria acoplada |
| Entropía base | D1 | — | O0 | solo mencionada en el docstring de `core/rng.py` como justificación del RNG | sin entropía termodinámica ni producción de entropía |
| Modo de Civilización | D3 | — | O0 | `core/difficulty.py:144 resolve_difficulty_params`, cableado en `engine.py:133`; `config.difficulty` | el modo solo selectorea rangos de parámetros; sin mecánicas propias por modo |

### 1. ASTRONOMÍA — madurez 4 — resp. 30/30 — D0 1 · D1 3 · D2 1 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Estrella central | D1 | — | O0 | `config.world.star_age_ga`, `core/types.py:210 World.star_age_ga` | sin tipo espectral, luminosidad, masa ni viento estelar |
| Sistema planetario | D3 | c=18/20 | O0 | `core/geography.py:PLANET_DEFS` (earth, moon, mars, belt, jupiter_moons), `unlock_planet`, `m5:_colonize_planet`, `tech_tree.py:unlocks_planet` | multi-mundo por desbloqueo tecnológico, sin órbitas ni periodos |
| Lunas | D2 | — | O0 | `PLANET_DEFS["moon"]` con `habitability=0.05` y `resource_mult=1.5`; tech `trans_moon_colony` | sin mareas, rotación ni efecto sobre vida o clima |
| Asteroides / cometas | D1 | c=19/20 | O0 | `PLANET_DEFS["belt"]`; hitos narrativos en `core/kardashev_extended.py:30-31` | sin cuerpos, impacto ni dinámica orbital |
| Radiación cósmica | D1 | — | O0 | mención de radiación solar en el docstring de `core/climate_math.py` | sin radiación como variable ni efecto mutagénico |
| Vecindario estelar | D0 | — | O0 | 0 ocurrencias en `modules/` y `core/` | sin estrellas vecinas ni escala interestelar |

### 2. GEOLOGÍA — madurez 4 — resp. 50/50 — D0 5 · D1 0 · D2 4 · D3 1 · D4 0 — D3+ 1/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Forma global | D3 | c=20/20 | O0 | `m1:generate_world`, `_build_heightmap` (Voronoi esférico + Perlin 3D), `World.elevation_at` | forma generada una vez, sin evolución |
| Tamaño | D2 | — | O0 | `config.world.radius_km` → geometría de grilla y `star_age_ga` | radio fijo; sin cambio de escala |
| Estructura interna | D0 | — | O0 | 0 ocurrencias | sin núcleo, manto ni corteza |
| Tectónica de placas | D2 | — | O0 | `m1:_build_plates` (tipo, velocidad, dirección, estrés de borde); `tick` es `pass` | la velocidad se guarda y nunca se usa; `TODO(real)` en `m1:121-126` |
| Vulcanismo | D0 | — | O0 | solo `TODO(real)` en `m1:121-126` | sin erupciones ni gases volcanicos |
| Sismicidad | D0 | — | O0 | 0 ocurrencias | sin terremotos |
| Magnetosfera | D0 | c=20/20 | O0 | 0 ocurrencias | sin campo magnético ni protección |
| Erosión | D0 | — | O0 | solo `TODO(real)` en `m1:121-126` | sin erosión hídrica/glacial |
| Ciclo del carbono / nitrógeno / azufre | D2 | — | O0 | `m10` emisiones → `atmosphere.co2_ppm`, `NATURAL_CARBON_SINK` | solo carbono; nitrógeno y azufre ausentes |
| Minerales y recursos | D2 | c=20/20 | O0 | `core/economy.py:RESOURCES`, `resource_yield_for_biome`, `PLANET_DEFS[*].resource_mult` | recursos abstractos, sin yacimientos ni geología económica |

### 3. HIDROGRAFÍA — madurez 4 — resp. 40/40 — D0 6 · D1 0 · D2 1 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Océanos | D3 | — | O0 | `config.world.ocean_fraction`, `m1` heightmap, `core/life_math.py:ocean_cell_indices`, `depth_for_cell` | sin circulación, corrientes ni masa de agua dinámica |
| Mares cerrados | D0 | — | O0 | 0 ocurrencias | ausente |
| Lagos | D0 | — | O0 | 0 ocurrencias | ausente |
| Ríos | D0 | — | O0 | 0 ocurrencias | ausente |
| Glaciares | D0 | — | O0 | 0 ocurrencias | ausente |
| Agua subterránea | D0 | — | O0 | 0 ocurrencias | ausente |
| Ciclo hidrológico | D2 | c=18/20 | O0 | `m2` precipitación por celda y `m18:target_water_stress`; `Climate.precipitation_map` y `humidity_map` con 0 lectores | mapas muertos; agua como promedio planetario, no por celda |
| Hielo polar | D0 | — | O0 | 0 ocurrencias | ausente |

### 4. ATMÓSFERA — madurez 4 — resp. 40/40 — D0 2 · D1 1 · D2 1 · D3 2 · D4 2 — D3+ 4/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Composición | D3 | — | O0 | `config.atmosphere` (N2/O2/CO2/presión); `m10` muta `co2_ppm`; `Atmosphere.breathable` | O2 y N2 fijos; sin fotoquímica |
| Presión | D2 | — | O0 | `config.pressure_kpa` y `config.tuned`; leída en `m2:120-125` | parámetro estático, sin dinámica |
| Estructura vertical | D0 | c=20/20 | O0 | 0 ocurrencias | sin troposfera, estratosfera ni perfiles |
| Dinámica | D0 | — | O0 | 0 ocurrencias | sin vientos ni circulación; solo bandas de precipitación por latitud |
| Clima global | D4 | c=20/20 | O0 | `core/climate_math.py:temperature_at/base_precip_at_lat`, `m2:generate_climate`, `m10` acoplado a `m4` por temperatura | sin circulación atmosférica u oceánica explícita |
| Eventos extremos | D3 | — | O0 | `m10:82-89 DISASTER_TYPES` (terremoto, huracán, sequía, inundación) + `_maybe_natural_disaster` | probabilidad no dependiente del estado climático local |
| Cambio climático | D4 | c=20/20 | O0 | `m10:_update_emissions_and_climate`: tecnología → emisiones → CO2 → temperatura → mapa → fitness | solo CO2; sin otros forzantes ni retroalimentación de biomas |
| Calidad del aire | D1 | — | O0 | emisiones en `m10` y `m15` existen solo como CO2 | sin contaminantes ni métrica de calidad de aire |

### 5. BIOGEOGRAFÍA — madurez 4 — resp. 35/35 — D0 3 · D1 3 · D2 0 · D3 1 · D4 0 — D3+ 1/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Biomas terrestres | D3 | — | O0 | `climate_math.classify_biome`, `m2.biome_map`, `resource_yield_for_biome`, fitness en `m4` | bioma estático tras el setup; sin sucesión |
| Biomas acuáticos | D1 | — | O0 | celdas oceánicas y `life.origin=ocean_deep`; sin clasificación acuática | sin biomas marinos ni zonas pelágicas |
| Biomas extremos | D1 | — | O0 | `life.origin` (`hydrothermal`, `mantle`) elige celdas de origen | sin biomas extremófilos como entidades |
| Corredores biológicos | D1 | — | O0 | `genome.py:DISPERSAL_RANGE_DEG`, `dispersal_deg` | dispersión individual, sin corredores geográficos |
| Islas | D0 | — | O0 | 0 ocurrencias | ausente |
| Fragmentación | D0 | — | O0 | 0 ocurrencias | ausente |
| Sucesión ecológica | D0 | — | O0 | 0 ocurrencias | ausente |

### 6. TAXONOMÍA — madurez 4 — resp. 45/45 — D0 6 · D1 0 · D2 1 · D3 1 · D4 1 — D3+ 2/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Dominios | D0 | — | O0 | 0 ocurrencias | solo existen `Species` y `Family` |
| Reinos | D0 | c=20/20 | O0 | 0 ocurrencias | sin jerarquía por encima de especie |
| Filos | D0 | c=20/20 | O0 | 0 ocurrencias | sin jerarquía |
| Clases | D0 | c=20/20 | O0 | 0 ocurrencias | sin jerarquía |
| Órdenes | D0 | c=20/20 | O0 | 0 ocurrencias | sin jerarquía |
| Familias, géneros, especies | D2 | c=15/20 | O0 | `core/types.py:Family`, `Species`; `m4:_recount_species`, distancia de Hamming | `Family` es una etiqueta, sin árbol taxonómico ni géneros |
| Especies icónicas | D0 | c=15/20 | O0 | 0 ocurrencias | sin individualización de especies |
| Extinciones masivas | D4 | c=15/20 | O0 | `m4:_mass_extinction`, `_trigger_radiative_adaptation`, evento de extinción, `Species.extinct` | una sola causa (catástrofe global) |
| Radiaciones adaptativas | D3 | c=15/20 | O0 | `m4:_trigger_radiative_adaptation` posterior a extinción | sin nichos ecológicos explícitos |

### 7. ECOLOGÍA — madurez 4 — resp. 55/55 — D0 5 · D1 3 · D2 2 · D3 0 · D4 1 — D3+ 1/11

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Cadenas tróficas | D0 | — | O0 | 0 ocurrencias | sin productores, consumidores ni niveles tróficos |
| Redes alimentarias | D0 | c=0/20 | O0 | 0 ocurrencias | sin grafo de alimentación |
| Simbiosis | D0 | — | O0 | 0 ocurrencias | ausente |
| Competencia | D1 | c=15/20 | O0 | fitness en `m4:175-190` depende de clima y energía, no de otras especies | sin competencia interespecífica por recursos |
| Depredación | D0 | — | O0 | 0 ocurrencias | ausente |
| Polinización / dispersión | D2 | c=18/20 | O0 | `dispersal_deg` y movimiento de agentes | sin polinizadores ni dispersión de propágulos |
| Ciclos biogeoquímicos | D1 | — | O0 | solo carbono en `m10` | nitrógeno, fósforo y azufre ausentes |
| Dinámica de poblaciones | D4 | c=15/20 | O0 | `m4:_reproduce`, `NATURAL_DEATH_PROB`, `_mass_extinction`, conteo real de agentes | sin capacidad de carga explícita por especie |
| Sucesión ecológica | D0 | — | O0 | 0 ocurrencias | ausente |
| Biodiversidad | D2 | c=15/20 | O0 | `state.species` + Hamming; sin índice | sin riqueza, diversidad ni uniformidad calculadas |
| Servicios ecosistémicos | D1 | — | O0 | `food_security` y `water_stress` en `m18`, desconectados de `biome_map` | sin servicio ecosistémico derivado del bioma |

### 8. EVOLUCIÓN — madurez 4 — resp. 50/50 — D0 4 · D1 0 · D2 1 · D3 1 · D4 4 — D3+ 5/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Variación genética | D4 | c=18/20 | O0 | `core/genome.py:mutate`, `founder_population`, `decode_traits` | sin recombinación sexual de genoma |
| Selección natural | D4 | c=20/20 | O0 | `m4` fitness = temperatura local, energía y eficiencia; mortalidad diferencial | sin selección dependiente de otras especies |
| Deriva genética | D2 | c=18/20 | O0 | mutación estocástica; `state.rng.fork` | sin deriva por tamaño poblacional pequeño |
| Especiación | D4 | c=15/20 | O0 | `hamming_distance_bits`, `config.evolution.speciation_threshold`, `m4:_recount_species` | sin aislamiento geográfico explícito |
| Extinción | D4 | c=15/20 | O0 | `m4:_mass_extinction` + muerte individual + `Species.extinct` | sin extinción por competencia o cambio de nicho |
| Coevolución | D0 | c=15/20 | O0 | 0 ocurrencias | sin presión recíproca entre especies |
| Convergencia | D0 | — | O0 | 0 ocurrencias | sin convergencia de fenotipos |
| Vestigialidad | D0 | — | O0 | 0 ocurrencias | sin rasgos residuales |
| Evolución cultural | D3 | — | O0 | `core/culture.py:drift_vocabulary/borrow_vocabulary`, `m11:_drift_languages`, `_contact_convergence` | sin selección cultural ni transmisión vertical/horizontal separada |
| Evolución extendida | D0 | — | O0 | 0 ocurrencias | sin nicho construido ni heredabilidad ecológica |

### 9. ANATOMÍA Y FISIOLOGÍA — madurez 4 — resp. 50/50 — D0 2 · D1 1 · D2 3 · D3 4 · D4 0 — D3+ 4/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sistemas corporales | D0 | — | O0 | 0 ocurrencias | sin órganos ni subsystems fisiológicos |
| Metabolismo | D3 | — | O0 | `metabolic_efficiency`, `ENERGY_GAIN_RATE`, `BASE_METABOLIC_COST`, `ENERGY_CAP` | una sola vía metabólica; sin digestión, respiración ni balance hídrico |
| Percepción | D0 | — | O0 | 0 ocurrencias | sin sentidos ni información sensorial |
| Locomoción | D2 | c=18/20 | O0 | `dispersal_deg` (genoma) como habilidad de dispersión | sin cinemática ni costo energético del movimiento |
| Manipulación | D1 | — | O0 | `morphology_bias` se decodifica, `social.py:62` lo usa para `coloration_bias` | sin extremidades ni manipulación física |
| Comunicación | D2 | c=1/20 | O0 | `Language`, vocabulario de 256 bytes, `m11` | sin comunicación no verbal ni señales |
| Cognición | D3 | c=19/20 | O0 | `cognitive_complexity` → `m5:322` peso de emergencia de inteligencia | sin arquitectura cognitiva ni memoria de trabajo |
| Socialidad | D3 | c=20/20 | O0 | `core/social.py` (memoria episódica, relaciones, vínculos, familia, mentoría) | sin jerarquías ni estructura de grupo estable |
| Longevidad | D3 | c=20/20 | O0 | `life_stage_for_age`, mortalidad por edad en `m4`, `ELD_NOTABLE_*` | esperanza de vida emergente, sin curva de mortalidad explicada |
| Sexualidad | D2 | — | O0 | `form_mate_bond`, `orientation_affinity`, `orientation_genetic` | reproducción asexual en `m4`; sin reproducción sexual ni placer |

### 10. HOMINIZACIÓN — madurez 4 — resp. 50/50 — D0 2 · D1 1 · D2 3 · D3 4 · D4 0 — D3+ 4/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Bipedismo | D0 | — | O0 | 0 ocurrencias | ausente |
| Manipulación manual | D0 | — | O0 | 0 ocurrencias | ausente |
| Cerebro | D3 | — | O0 | `genome.py:COGNITIVE_COMPLEXITY_RANGE`, `m5:322` | cerebro como escalar, sin estructura ni costo metabólico |
| Lenguaje | D3 | c=14/20 | O0 | `Language`, `m11:_drift_languages`, `core/culture.py` | sintaxis, semántica y pragmática ausentes |
| Fuego | D2 | — | O0 | tech `energy_fire` en `core/tech_tree.py` | sin uso energético real del fuego en el clima o el metabolismo |
| Tecnología acumulativa | D3 | c=20/20 | O0 | `core/tech_tree.py` con prerrequisitos y efectos, `m5:advance_research` | sin transmisión intergeneracional modelada |
| Cooperación | D2 | c=20/20 | O0 | vínculos en `core/social.py`, alianzas en `m8:_maybe_form_alliances` | sin cooperación como decisión con costo/beneficio |
| Moralidad | D1 | — | O2 | `civilization.ethos`/`worldview` escritos por `m21` y solo exportados | sin regla moral que cambie decisiones |
| Conciencia | D2 | c=20/20 | O0 | `core/social.py:405 consciousness_level = 0.4·edad + 0.3·aprendizaje + 0.3·social` | se calcula y se exporta, sin efecto mecánico |
| Cultura | D3 | — | O0 | `m11:_update_cultural_output`, `ART_MOVEMENT_EMERGED`, `core/culture.py:compute_cultural_output` | sin normas ni transmisión de significado |

**Lectura del bloque A.** Las 11 categorías del catálogo con respuestas reales tienen **472/472 respuestas**: la cobertura documental es total y no distingue entre subcategorías. La profundidad del código sí distingue: van de **D3+ 0/6** en ASTRONOMÍA e HIDROGRAFÍA a **D3+ 5/10** en EVOLUCIÓN. El patrón dominante es *setup rico, dinámica ausente*: `m1`, `m2` y `m3` producen estado elaborado en `setup()` y tienen `tick()` vacío; `m4` es el único módulo pesado de este bloque. Madurez 4 en GEOLOGÍA convive con 7 de 10 subcategorías en D0.

---

## Bloque B — categorías 11 a 21 (plantilla sin responder; profundidad por mecanismo)

### 11. DEMOGRAFÍA — madurez 4 — resp. 0/45 — D0 1 · D1 0 · D2 4 · D3 1 · D4 3 — D3+ 4/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Natalidad | D4 | c=18/20 | O0 | `m5:558-603 _update_population`: tasa por 1000 con tech, gobierno, creencia, estabilidad y comida; `difficulty.py` ancla demográfica | sin nupcialidad ni fecundidad por estrato |
| Mortality | D4 | c=20/20 | O0 | `m5:593-603` (`death_rate_reduction`, `war_penalty`, `starvation_penalty`), `m5:_maybe_epidemic` | sin causas de muerte desagregadas |
| Migración | D3 | c=17/20 | O0 | `m18:_maybe_climate_migration` mueve `civilization.population` real entre civs en contacto | sin selección por edad/sexo ni asentamiento |
| Estructura por edad | D2 | — | O0 | `core/social.py:LIFE_STAGE_THRESHOLDS`, `AGENT_LIFE_STAGE_CHANGED`; `civ.population` es un entero | sin distribución etaria en la civilización |
| Estructura por sexo | D0 | — | O0 | 0 ocurrencias (`orientation_affinity` no es sexo) | sin ratio ni estructura por sexo |
| Urbanización | D2 | — | O0 | `m15:_update_housing_and_employment`, `housing_stress` | sin asentamientos ni morfología urbana |
| Densidad | D2 | — | O0 | `food_per_capita` en `m5:581`, `population_by_planet`, `Territory.owner_fractions` | sin densidad por celda de grilla |
| Crecimiento | D4 | — | O0 | `m5:630-656` solución cerrada logística con capacidad de carga contextual | sin transición entre regímenes |
| Transición demográfica | D2 | — | O0 | tech reduce natalidad y mortalidad en `m5:562,593` | sin etapas de transición ni cambio de régimen |

### 12. ANTROPOLOGÍA FÍSICA — madurez 4 — resp. 0/35 — D0 0 · D1 0 · D2 2 · D3 5 · D4 0 — D3+ 5/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Morfología | D3 | — | O0 | `core/social.py:62 derive_morphology`, `coloration_bias`; `morphology_bias` del genoma | sin anatomía 3D ni variación corporal funcional |
| Genética poblacional | D2 | c=18/20 | O0 | `core/genome.py` (256 bytes, Hamming, `founder_population`) | sin frecuencias alélicas ni estructura de población |
| Nutrición | D2 | — | O0 | `food_per_capita`, `food_security` en `m18`, `BASE_REGEN_BY_BIOME` | sin nutrientes ni requerimientos |
| Salud | D3 | c=20/20 | O0 | `Agent.health`, `HEALTH_RECOVERY_RATE`, `HEALTH_INFECTED_DECAY`, epidemias | sin sistema de salud ni diagnóstico |
| Deporte | D3 | — | O0 | T0.4: `sport_practices` escrito por presion qsd (`art_movement_chance=0.08`) y leido en `m11` (`scope` modula `deporte`) | sin competicion entre civs |
| Belleza | D3 | — | O0 | T0.4: `aesthetic_judgments` escrito y su `criterion` sesga la eleccion de movimiento artistico en `m11` |  sin juicio agregado multi-civ |
| Longevidad | D3 | — | O0 | `life_stage_for_age`, mortalidad por edad en `m4`, tech `death_rate_reduction` | sin curva de supervivencia por estrato |

### 13. LINGÜÍSTICA — madurez 4 — resp. 0/50 — D0 5 · D1 2 · D2 1 · D3 1 · D4 1 — D3+ 2/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Fonología | D0 | — | O0 | `Language.num_phonemes` 0 stores | sin inventario fonológico |
| Morfología | D0 | — | O0 | `Language.grammar_complexity` 0 stores | sin morfología de palabras |
| Sintaxis | D0 | — | O0 | 0 ocurrencias | sin reglas sintácticas |
| Semántica | D0 | — | O0 | vocabulario es un vector de 256 bytes sin significado | sin representación del significado |
| Pragmática | D0 | c=14/20 | O0 | 0 ocurrencias | sin uso contextual del lenguaje |
| Lexicología | D1 | — | O0 | `LANGUAGE_VOCAB_BYTES=256`, `Language.vocabulary` 0 stores | el vector muta, pero no hay entradas léxicas |
| Escritura | D1 | c=20/20 | O0 | `Language.has_writing` 0 stores; `literacy` vive en `m14`, desconectado | sin sistema de escritura |
| Dialectología | D2 | — | O0 | `LANGUAGE_DIVERGENCE_THRESHOLD`, `_ensure_multilingual_dicts` | variantes por Hamming, sin geografía dialectal |
| Contacto lingüístico | D3 | c=17/20 | O0 | `core/culture.py:borrow_vocabulary`, `m11:_contact_convergence`, `LANGUAGE_CONVERGED` | sin préstamo direccional por prestige |
| Evolución del lenguaje | D4 | c=14/20 | O0 | `drift_vocabulary` reusa `genome.mutate` + Hamming; cisma y convergencia | sin cambio fonológico ni sintáctico |

### 14. TECNOLOGÍA — madurez 4 — resp. 0/55 — D0 0 · D1 0 · D2 5 · D3 5 · D4 1 — D3+ 6/11

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Materiales | D2 | — | O0 | `_MATERIALS` en `core/tech_tree.py` con efectos | sin propiedades de materiales ni cadena de suministro |
| Energía | D4 | — | O0 | `_ENERGY` + `m10` emisiones por watt + `m18:target_energy_mix` con inercia | sin redes ni almacenamiento |
| Agricultura | D3 | c=15/20 | O0 | `_AGRICULTURE`, `BASE_REGEN_BY_BIOME`, `m18:target_food_security` | sin cultivos ni rendimientos por especie |
| Manufactura | D2 | — | O0 | `civ.sectors` (secundario) y efectos de tech | sin procesos de producción |
| Transporte | D2 | — | O0 | `contact_radius_deg`, tech `trans_*`; `core/transport_engine.py` sin cablear | sin flujo medible (`MECANISMOS_NIVEL1B.md`) |
| Comunicación | D3 | — | O0 | `_COMMUNICATION`, `media_reach`, `languages_spoken` | sin canales ni códigos |
| Información | D2 | — | O0 | `known_tech_keys`, vocabulario; sin teoría de la información | sin entropía, ruido ni codificación |
| Medicina | D3 | c=20/20 | O0 | `_MEDICINE`, `death_rate_reduction`, `epidemic_resistance` | sin especialidades ni tratamientos |
| Construcción | D2 | c=18/20 | O0 | `housing_stress`, `m18:_maybe_terraform` | sin edificios ni infraestructura física |
| Militar | D3 | — | O0 | `_MILITARY`, `military_strength`, `m8` batallas | sin sistemas de armas concretos |
| Exploración | D3 | c=19/20 | O0 | `contact_radius_deg`, `PLANET_UNLOCK_ORDER`, figuras explorador | sin misiones ni cartografía |

### 15. ECONOMÍA — madurez 4 — resp. 0/50 — D0 0 · D1 1 · D2 1 · D3 5 · D4 3 — D3+ 8/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sistemas de producción | D3 | — | O0 | `m5:_produce_and_consume_resources`, `resource_yield_for_biome`, `civ.gdp` | sin firmas ni decisiones de producción |
| Propiedad | D1 | — | O0 | `civ.treasury` agregado; `core/types.py` sin campo de propiedad | sin regimen de propiedad ni tenencia |
| Intercambio | D4 | c=18/20 | O0 | `m7:_maybe_create_currencies`, `_process_trade`, `TradeAgreement` | trueque y moneda decididos por civ |
| Mercados | D3 | — | O0 | `MarketState.compute_market_price` por oferta y demanda global | sin orderbook ni precios relativos por bien |
| Sectores | D4 | — | O0 | `core/economy.py:SECTORS`, `target_sectors`, `SECTOR_INERTIA_RATE`, empleo y vivienda | sin firmas dentro de cada sector |
| Finanzas | D2 | c=20/20 | O0 | `Currency`, `currency_value`, `check_currency_collapse`, `relationships.debt` | sin crédito, deuda soberana ni bancos |
| Desigualdad | D4 | — | O0 | `target_gini` de cuatro fuentes, `target_class_shares`, `gini` con inercia | sin distribución de ingresos individual |
| Comercio internacional | D3 | c=20/20 | O0 | `m7:_evaluate_trade_pair`, `_negotiate_new_trade`, `m8` contacto | sin flujos bilaterales por bien |
| Recursos naturales | D3 | c=18/20 | O0 | `core/economy.py:RESOURCES`, `resource_yield_for_biome`, `resource_mult` por planeta | sin agotamiento de yacimientos |
| Desarrollo | D3 | c=19/20 | O0 | `civ.gdp`, `gdp_history`, `kardashev_composite` en `m6` | sin índice compuesto de desarrollo humano |

### 16. POLÍTICA — madurez 3 — resp. 0/50 — D0 0 · D1 0 · D2 1 · D3 5 · D4 4 — D3+ 9/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Formas de gobierno | D4 | — | O0 | `m5:GOVERNMENT_THRESHOLDS`, `_update_government`, `m9` sucesión, eventos `GOVERNMENT_CHANGED` | ocho formas con umbrales y efectos reales |
| Estructura del Estado | D3 | c=5/20 | O0 | T1: `political_institutions` con poderes/burocracia/forma, escrito con presion qsd y efecto en la guerra civil | sin territorio administrativo |
| Separación de poderes | D3 | — | O0 | T1: `political_institutions.poderes` (unificado/parcial/separado) derivado de instituciones, con efecto real | sin organos separados |
| Partidos e ideologías | D3 | — | O0 | T1: `political_institutions.representacion` agrega el apoyo de facciones y modula la guerra civil | sin partidos como entidades |
| Elecciones y representación | D3 | — | O0 | T1: `political_institutions.sufragio` derivado de derechos y alfabetizacion; amortigua la guerra civil | sin votacion explicita |
| Burocracia | D3 | — | O0 | T1: `political_institutions.burocracia` derivada de instituciones y poblacion | sin funcionarios ni carrera |
| Derechos | D4 | c=15/20 | O0 | `civ.rights_index`, `m12:_apply_reform_effect`, `RIGHTS_EXPANDED` | sin catálogo de derechos |
| Relaciones internacionales | D4 | c=17/20 | O0 | `m8` (guerra, paz, alianzas, espionaje, territorio) | sin organismos ni derecho |
| Organismos supranacionales | D2 | — | O0 | `m8:_maybe_form_alliances` (estado `_ALLY`) | alianzas sin estructura permanente |
| Revolución y cambio | D4 | c=18/20 | O0 | `m9:_maybe_revolution`, `m12` movimientos, eventos `REVOLUTION`/`CIVIL_WAR` | sin proceso político dentro de la revolución |

### 17. DERECHO — madurez 3 — resp. 0/40 — D0 2 · D1 1 · D2 4 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Fuentes del derecho | D2 | c=20/20 | O0 | `m13:_ensure_legal_system`, `legal_system_weights` (creencia + gobierno) | sin fuentes formales ni jerarquía de normas |
| Ramas | D0 | — | O0 | 0 ocurrencias | sin división por materia |
| Sistemas jurídicos | D3 | — | O0 | `LEGAL_SYSTEMS` (4), `JUSTICE_EFFECTIVENESS_BY_SYSTEM`, reforma por brecha | sin doctrina ni procedimiento |
| Derechos fundamentales | D2 | c=20/20 | O0 | `rights_index` agregado, sin enumeración | sin derechos concretos |
| Proceso judicial | D0 | — | O0 | 0 ocurrencias | sin tribunales ordinarios ni juicios |
| Penas | D1 | c=19/20 | O0 | `m13:_maybe_war_crime_tribunal` emite memoria y evento | sin penas ni ejecución |
| Justicia transicional | D2 | c=17/20 | O0 | `m13` tribunal de crímenes de guerra; `m8` reparaciones de paz | sin verdad, reparación ni garantías |
| Derecho internacional | D2 | c=15/20 | O0 | `m8:_apply_peace` con reparaciones y conquista; sin norma jurídica | sin tratados como fuente de derecho |

### 18. SOCIOLOGÍA — madurez 3 — resp. 0/50 — D0 1 · D1 1 · D2 3 · D3 3 · D4 2 — D3+ 5/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Estratificación | D4 | — | O0 | `gini`, `target_class_shares` (elite/media/masa), `m12:_update_class_shares` | sin estratosocupacionales |
| Movilidad social | D3 | c=20/20 | O0 | `target_class_shares` usa educación y derechos como motores | sin tasas de movilidad intergeneracional |
| Instituciones | D3 | c=18/20 | O0 | `core/knowledge.py:INSTITUTIONS` con requisitos y bonus no lineal | sin instituciones políticas o judiciales |
| Desviación | D2 | — | O0 | `target_crime_rate` (gini, estabilidad, tensión identitaria) | sin tipos de desviación |
| Control social | D2 | — | O0 | `JUSTICE_EFFECTIVENESS_BY_SYSTEM` reduce crimen; sin policía | sin agencias de control |
| Redes sociales | D2 | — | O0 | `social_network_size`, `Relationship`, vínculos | sin grado, clustering ni topología |
| Identidad | D3 | — | O0 | `IdentityGroup` (origin, genetic_distance, tension) nacido de conquista | sin identidad elegida ni simbólica |
| Movimientos sociales | D4 | c=20/20 | O0 | `SocialMovement` con 8 `MOVEMENT_KINDS`, fuerza, desenlace reforma/represión | sin liderazgo ni agenda negociada |
| Urbanismo | D1 | c=18/20 | O0 | `housing_stress` en `m15` sin asentamientos | sin espacio urbano |
| Anomia | D0 | — | O0 | 0 ocurrencias | ausente |

### 19. PSICOLOGÍA — madurez 3 — resp. 0/50 — D0 0 · D1 3 · D2 4 · D3 1 · D4 2 — D3+ 3/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Cognición | D2 | — | O0 | `cognitive_complexity`, `LearningState.skills`, `AGENT_LEARNED` | sin arquitectura cognitiva |
| Emoción | D2 | c=20/20 | O0 | `MemoryType` con carga emocional, ponderación en `get_behavioral_modifiers` | sin emociones como estado durable |
| Motivación | D1 | — | O0 | `Agent.current_goal` 0 stores | presencia sin consecuencia |
| Personalidad | D1 | — | O0 | `Agent.personality` 0 stores | presencia sin consecuencia |
| Desarrollo | D3 | c=20/20 | O0 | `LIFE_STAGE_THRESHOLDS`, mentoría, aprendizaje por edad | sin hitos del ciclo vital |
| Aprendizaje | D4 | c=20/20 | O0 | `core/social.py:learn_skill/maybe_mentor`, `LearningState`, evento `AGENT_LEARNED` | sin currículo ni transferencia |
| Consciencia | D2 | — | O0 | `social.py:405` `consciousness_level` calculado y exportado | sin efecto sobre decisiones |
| Salud mental | D1 | c=20/20 | O0 | `trauma_count`/`triumph_count` (0 stores, 1 load) | sin trastornos ni terapia |
| Interpersonal | D4 | c=19/20 | O0 | `Relationship`, `form_bond`, `form_mate_bond`, `conflict_resolution`, memoria compartida | sin teoría de vínculo |
| Grupal | D2 | — | O0 | `Faction`, `IdentityGroup`, `social_network_size` | sin dinámica de grupo a nivel agente |

### 20. CULTURA — madurez 3 — resp. 0/60 — D0 1 · D1 2 · D2 1 · D3 6 · D4 2 — D3+ 8/12

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Religión | D4 | c=18/20 | O0 | `Belief`, `beliefs_held`, `core/belief_engine.py`, `m11:_belief_dynamics` | ver categoría 21 para límites |
| Mitología | D4 | c=18/20 | O0 | `m20:_mitos`, `core/memory_engine.py:myth_pressure/sacralize`, retransmisión | sin panteón estructurado |
| Ritual | D2 | c=18/20 | O0 | fracción de `beliefs_held` como intensidad; `play_practices` sin stores | sin prácticas rituales discretas |
| Arte | D3 | c=18/20 | O0 | `ART_MOVEMENT_KINDS`, `m11:_maybe_art_movement`, `ART_MOVEMENT_EMERGED` | sin obras ni estilos derivados del contexto |
| Estética | D3 | c=18/20 | O0 | T0.4: `aesthetic_judgments` con criterion/weight/ano y efecto en `m11` | sin normas esteticas compartidas |
| Gastronomía | D0 | — | O0 | 0 ocurrencias (recurso `food` no es cocina) | ausente |
| Juegos | D3 | c=18/20 | O0 | T0.3/3: `play_practices` escrito por `m21` y leído por `play_culture_output_weights` en `m11` → `culture_value` → `kardashev_culture`; antes "0 stores" | sin efecto en `tech_progress_speed` (rama §54 pendiente) |
| Ocio | D3 | c=18/20 | O0 | T0.4: `leisure_patterns` con destino/flows y efecto en la migracion climatica de `m18` | sin turismo entre civs |
| Tradición | D3 | c=20/20 | O0 | `m20:_retransmit`, `_generational_transfer`, `_institutionalize` | sin selección de tradiciones |
| Subculturas | D1 | — | O0 | `IdentityGroup` es origen conquista/migración, no subcultura | sin grupos de estilo |
| Contracultura | D1 | — | O0 | `MOVEMENT_KINDS` sin contracultura | sin oposición simbólica |
| Globalización cultural | D3 | — | O0 | `m11:_contact_convergence`, `belief_engine.apply_diffusion`, `compute_cultural_output` | sin flujos de mercado ni hibridación |

### 21. RELIGIÓN — madurez 4 — resp. 0/45 — D0 1 · D1 2 · D2 0 · D3 2 · D4 4 — D3+ 6/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Creencia | D4 | c=18/20 | O0 | `Belief`, `BeliefArchive`, difusión, secularización, fundamentalismo | sin teología interna |
| Práctica | D3 | c=18/20 | O0 | `civ.beliefs_held` como intensidad; umbral 0.05 de extinción local | sin rituales ni calendario |
| Organización | D1 | — | O0 | `government="teocracia"` sesúa `legal_system`; sin clero | sin estructura eclesiástica |
| Experiencia | D0 | — | O0 | 0 ocurrencias | sin experiencia subjetiva |
| Ética religiosa | D1 | c=18/20 | O0 | `Belief.core_value` es texto libre, `ethos` sin stores | sin norma ética derivada de la fe |
| Secularización | D4 | c=18/20 | O0 | `secularization_pressure/apply_secularization` (alfabetización, tech, mitos, miedo) | sin pluralismo denominacional |
| Fundamentalismo | D4 | — | O0 | `fundamentalism_pressure/apply_fundamentalism`, `holy_war_pressure` consumido por `m8` | sin violencia religiosa estructurada |
| Nuevos movimientos | D4 | c=18/20 | O0 | `new_movement_pressure/form_new_movement`, `form_syncretism` con genealogía | sin difusión posterior del movimiento |
| Religión civil | D3 | c=18/20 | O0 | `civil_religion_detected` + evento `CIVIL_RELIGION` en `m11:374-378` | detección sin consecuencia mecánica |

**Lectura del bloque B.** El contraste con el bloque A es inversiones: aquí no hay respuestas de catálogo, pero sí mecanismos vivos. `core/belief_engine.py` y `core/knowledge.py` llevan RELIGIÓN y parte de EDUCACIÓN a D4; `m5:_update_population` lleva DEMOGRAFÍA a tres subcategorías D4. En el otro extremo, los siete campos abiertos de `Civilization` (`aesthetic_judgments`, `architectural_styles`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings`) eran **D1 por definición** hasta T0.4: estaban en el JSON, no en el comportamiento. Madurez 3 no implica D3.

---

## Bloque C — categorías 22 a 32

### 22. EDUCACIÓN — madurez 3 — resp. 0/40 — D0 1 · D1 0 · D2 0 · D3 5 · D4 2 — D3+ 7/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sistemas educativos | D3 | — | O0 | `core/knowledge.py:INSTITUTIONS` con requisitos de tech/población y bonus a investigación | sin escuelas, calendarización ni currículo |
| Currículo | D3 | — | O0 | T1: `education_system.curriculo` (tecnico/humanistico/mixto) derivado de `research_allocation` |  sin contenidos por asignatura |
| Métodos | D3 | — | O0 | T1: `education_system.metodo` (memoristico/mixto/dialogico) segun `rights_index`, con efecto en alfabetizacion | sin metodos por nivel |
| Acceso | D3 | c=20/20 | O0 | T1: `education_system.cobertura` agrega alfabetizacion, instituciones y gini; modula la tasa de alfabetizacion | sin matriculacion real |
| Evaluación | D3 | — | O0 | T1: `education_system.evaluacion` (credencial/examen/continua) y `credenciales` derivados de instituciones | sin examenes individuales |
| Alfabetización | D4 | c=20/20 | O0 | `m14:_update_literacy` con inercia, `literacy_research_multiplier` ponderado | sin contenido de lo que se lee |
| Investigación | D4 | — | O0 | `m5:_advance_research`, `m5:_select_next_research`, `research_allocation` | sin revisión por pares |
| Filosofía de la educación | D0 | c=20/20 | O0 | 0 ocurrencias | ausente |

### 23. CIENCIA — madurez 3 — resp. 0/45 — D0 3 · D1 2 · D2 2 · D3 1 · D4 1 — D3+ 2/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Disciplinas | D2 | c=19/20 | O0 | 7 categorías de `core/tech_tree.py` (agricultura, energía, militar, transporte, medicina, comunicación, materiales) | tecnología no es disciplina científica |
| Método científico | D0 | — | O0 | 0 ocurrencias | sin hipótesis, experimento ni replicación |
| Revoluciones científicas | D1 | c=19/20 | O0 | `m6:KARDASHEV_MILESTONES` describe hitos narrativos | sin cambio de paradigma |
| Instituciones | D4 | c=18/20 | O0 | `m14:_maybe_found_institutions`, `INSTITUTION_RESEARCH_BONUS` no lineal | sin estructura interna |
| Financiamiento | D0 | — | O0 | 0 ocurrencias | sin presupuesto de investigación |
| Ética | D3 | c=18/20 | O0 | `core/emergence_readers.py:normative_modifiers`: la regla ética modula agresión, corrupción y alineamiento de IA | sin principios éticos enumerados |
| Divulgación | D2 | c=20/20 | O0 | `media_reach` y `literacy` como canales implícitos | sin divulgación como actividad |
| Big Science | D0 | — | O0 | 0 ocurrencias | ausente |
| Ciencia ciudadana | D1 | c=20/20 | O0 | `m21:_science` escribe `citizen_science`; 0 lectores fuera del export | ausencia mecánica pese al evento |

### 24. FILOSOFÍA — madurez 3 — resp. 0/50 — D0 4 · D1 0 · D2 0 · D3 6 · D4 0 — D3+ 6/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Metafísica | D3 | c=12/20 | O2 | Fase B: `core/reflex_engine.py:target_capacities` lee `worldview` y alimenta `self_model` → nivel reflexivo | sin realimentación del nivel al campo |
| Epistemología | D3 | c=12/20 | O2 | Fase B: `worldview` es fuente de `self_model`; T0.3: `epistemology_research_modifier` lee `worldview["epistemologia"]` y sesga los pesos de `m5:_select_next_research` | sin realimentación del efecto al campo |
| Ética | D3 | c=18/20 | O0 | `normative_modifiers` lee `ethos["normativa"]` y ajusta `m8`, `m13` y `alignment_drift` | sin consecuencia |
| Estética | D3 | c=18/20 | O0 | T0.4: `aesthetic_judgments` escrito; su criterion modula el movimiento artistico en `m11` | sin realimentacion al juicio |
| Lógica | D0 | — | O0 | 0 ocurrencias | ausente |
| Filosofía política | D3 | c=18/20 | O2 | Reauditoría: `worldview` leído por `target_capacities` (`self_model`); Fase D escribe `worldview["ontologia"]` al revelarse | sin efecto en decisiones de `m9` |
| Filosofía de la mente | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Filosofía de la ciencia | D3 | c=18/20 | O2 | Reauditoría: `worldview` alimenta `self_model` y detecta invariancia; T0.3: el mismo campo modula la selección de tecnología en `m5` (`test_epistemologia_wiring`) | sin realimentación al campo |
| Existencialismo | D0 | — | O0 | 0 ocurrencias | ausente |
| Postmodernismo | D0 | — | O0 | 0 ocurrencias | ausente |

**Nota.** FILOSOFÍA es el caso más claro de *madurez por observabilidad sin profundidad*: `m21` emite tres eventos y exporta los campos, pero ningún módulo los lee. Es D1, no D3.

### 25. ARTE — madurez 3 — resp. 0/50 — D0 7 · D1 1 · D2 0 · D3 1 · D4 1 — D3+ 2/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Literatura | D0 | c=20/20 | O0 | 0 ocurrencias | sin obra literaria |
| Música | D0 | — | O0 | 0 ocurrencias | sin música |
| Visual | D1 | — | O0 | `ART_MOVEMENT_KINDS` nombra estilos genéricos, sin medio | sin obra visual |
| Arquitectura | D3 | — | O0 | T0.4: `architectural_styles` con material/form/prestige; el prestige modula `arte` en `m11` | sin edificios como entidades |
| Cine y video | D0 | — | O0 | 0 ocurrencias | ausente |
| Danza | D0 | — | O0 | 0 ocurrencias | ausente |
| Diseño | D0 | — | O0 | 0 ocurrencias | ausente |
| Arte digital | D0 | c=18/20 | O0 | `shared_worlds` de `m21` no es arte | ausente |
| Patrimonio | D4 | — | O0 | `m20` monumentos, archivos, arqueología, `Monument.kind` | sin mercado ni valoración |
| Mercado del arte | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 26. MEDIOS — madurez 3 — resp. 0/45 — D0 4 · D1 2 · D2 2 · D3 0 · D4 1 — D3+ 1/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D1 | — | O0 | `civ.media_reach` es un escalar | sin tipología de canales |
| Propiedad | D0 | — | O0 | 0 ocurrencias | sin propiedad de medios |
| Regulación | D0 | — | O0 | 0 ocurrencias | ausente |
| Economía | D0 | c=18/20 | O0 | 0 ocurrencias | sin modelo de negocio |
| Tecnología | D2 | c=19/20 | O0 | `_COMMUNICATION` en `tech_tree`, `comm_internet` como prerrequisito | sin infraestructura de red modelada |
| Periodismo | D0 | — | O0 | 0 ocurrencias | ausente |
| Propaganda | D4 | c=18/20 | O0 | `m16:_maybe_propaganda_campaign`, efecto en corrupción y `STATUS_ENEMY` | sin audiencia segmentada |
| Redes sociales | D2 | — | O0 | `social_network_size` y relaciones entre agentes | sin plataforma ni topología de medios |
| IA generativa | D1 | c=20/20 | O0 | `AIEntity` con metas; ninguna genera contenido | ausente |

### 27. MEDICINA — madurez 3 — resp. 0/50 — D0 5 · D1 1 · D2 2 · D3 2 · D4 0 — D3+ 2/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Especialidades | D0 | c=15/20 | O0 | 0 ocurrencias | sin especialidades |
| Sistemas de salud | D0 | — | O0 | 0 ocurrencias | sin hospitales ni cobertura |
| Prevención | D2 | c=20/20 | O0 | `epidemic_resistance` acumulado por tech | sin vacunación ni cribado |
| Diagnóstico | D0 | — | O0 | 0 ocurrencias | ausente |
| Tratamiento | D2 | c=20/20 | O0 | `death_rate_reduction` acumulado por tech | sin terapias concretas |
| Medicina alternativa | D0 | — | O0 | 0 ocurrencias | ausente |
| Ética médica | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Epidemiología | D3 | c=20/20 | O0 | `m5:_maybe_epidemic`: densidad, resistencia, severidad, letalidad, evento | sin transmisión persona a persona |
| Salud pública | D1 | c=3/20 | O0 | `food_security`/`water_stress` no son salud pública | ausente |
| Longevidad | D3 | — | O0 | `_MEDICINE` con `med_radical_lifespan`, `med_digital_consciousness`, `death_rate_reduction` | sin vejez biológica modelada |

### 28. GUERRA — madurez 3 — resp. 0/50 — D0 1 · D1 2 · D2 3 · D3 2 · D4 2 — D3+ 4/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Causas | D4 | c=18/20 | O0 | `m8:evaluate_war_option`/`find_war_justification`: territorio, creencia, agravio, poder, `holy_war_pressure` | sin causas económicas explícitas |
| Tipos | D2 | c=17/20 | O0 | guerra convencional (`m8`) y ciber (`m19`) | sin tipología de conflictos |
| Estrategia | D2 | — | O0 | `military_strength`, umbrales de `evaluate_war_option` | sin planes ni objetivos |
| Táctica | D2 | — | O0 | `_resolve_conflicts`/`_resolve_battle` multi-turno con bajas | sin unidades ni maniobras |
| Logística | D0 | — | O0 | 0 ocurrencias | sin suministro ni distancia |
| Tecnología | D3 | c=19/20 | O0 | `_MILITARY` con prerrequisitos y efectos en `military_strength` | sin armas concretas |
| Consecuencias | D4 | c=19/20 | O0 | pérdida de población, conquista/transferencia de territorio, reparaciones, memoria | sin daño civil desagregado |
| Post-conflicto | D3 | c=19/20 | O0 | `_apply_peace`, `peace_culture`, memoria colectiva | sin reconstrucción |
| Guerra fría | D1 | c=17/20 | O0 | `m19` compite con disuasión, sin estado de guerra fría | ausente |
| Guerra total | D1 | c=17/20 | O0 | `WAR_POPULATION_LOSS_LOSER` escala con población | sin movilización total |

### 29. DIPLOMACIA — madurez 3 — resp. 0/35 — D0 0 · D1 0 · D2 3 · D3 2 · D4 2 — D3+ 4/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Bilateral | D4 | c=20/20 | O0 | `Relationship` permanente por par, `get_relationship`, `KnownCivInfo` | sin embajadas |
| Multilateral | D2 | c=20/20 | O0 | `_maybe_form_alliances` con estados `_ALLY` | sin instituciones multilaterales |
| Económica | D4 | c=18/20 | O0 | `m7:TradeAgreement`, moneda aceptada por negociación, `compute_market_price` | sin sanciones |
| Cultural | D3 | c=20/20 | O0 | `m11:_contact_convergence`, `belief_engine.apply_diffusion`, `compute_cultural_output` | sin diplomacia cultural deliberada |
| Secreta | D3 | — | O0 | `m8:_espionage_and_leakage`, `KnownCivInfo.reliability` decae | sin servicios de inteligencia |
| Crisis | D2 | c=17/20 | O0 | guerra/paz y `CivMemory`; sin gestión de crisis | sin escalada controlada |
| Derecho internacional | D2 | c=15/20 | O0 | `m8:_apply_peace` con reparaciones y conquista | sin tratados como norma |

### 30. HISTORIA — madurez 4 — resp. 0/45 — D0 2 · D1 1 · D2 1 · D3 3 · D4 2 — D3+ 5/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Periodización | D4 | c=20/20 | O0 | `core/history.py:classify_era`, `m17:_classify_era`, `era_log`, `_apply_era_effect` | pocas eras, sin cronología detallada |
| Fuentes | D3 | — | O0 | `Memory` con huella (`ensure_fingerprint`), archivos, monumentos | sin crítica de fuentes |
| Narrativas | D3 | — | O0 | `Memory.description`, `m20:_mitos`, retransmisión con distorsión | sin género narrativo |
| Memoria | D4 | c=19/20 | O0 | `m20` + `memory_engine.py` (popular/oficial/mito) | ver categoría 31 |
| Historiografía | D0 | — | O0 | 0 ocurrencias | ausente |
| Patrones | D2 | c=20/20 | O0 | `era_log` con estabilidad, derechos, colapsos agregados | sin detección automática de patrones |
| Microhistoria | D1 | — | O0 | `Figure` con arquetipos y efecto real; sin microhistoria | agregado, no individual |
| Historia global | D3 | c=20/20 | O0 | `state.era_log`, `state.kardashev` entre todas las civs | sin conectividad global explícita |
| Historia alternativa | D0 | — | O0 | 0 ocurrencias | ausente |

### 31. MEMORIA — madurez 4 — resp. 0/40 — D0 0 · D1 0 · D2 0 · D3 1 · D4 7 — D3+ 8/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Individual | D4 | c=19/20 | O0 | `Agent.memory`, `SocialSystem.add_memory/get_memory_influence`, `decay_memories` | sin memoria episódica rica |
| Colectiva | D4 | — | O0 | `civ.collective_memory`, `m17:_add_memory`, `m20:_retransmit` | sin olvido selectivo completo |
| Histórica | D4 | — | O0 | `MemoryArchive.official`, `m20:_archive`, `apply_digital_preservation` | sin fuentes escritas |
| Traumática | D4 | c=20/20 | O0 | `MemoryType.TRAUMA`, `grievance_from_memory`, `collective_identity_pressure` | sin terapia ni reparación |
| Digital | D3 | — | O0 | `digital_preservation_factor`, `apply_digital_preservation` | sin soporte ni obsolescencia tecnológica |
| Monumentos | D4 | — | O0 | `Monument`, `monument_sacredness`, `destroy_monument`, `SACRED_MONUMENT_KINDS` | sin arquitectura real (ver cat. 50) |
| Archivos | D4 | — | O0 | `MemoryArchive`, `_archive_and_digital`, `archive_recovery` | sin catálogo ni acceso |
| Arqueología | D4 | — | O0 | `ruin_legibility`, `excavation_pressure`, `excavate`, `m20:_archaeology` | sin estratigrafía |

**Nota.** MEMORIA es la categoría más profunda del catálogo: las 8 subcategorías tienen estado propio, regla de actualización y efecto mecánico verificable en `core/memory_engine.py`.

### 32. FUTURO — madurez 3 — resp. 0/40 — D0 2 · D1 0 · D2 0 · D3 6 · D4 0 — D3+ 6/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Utopía | D3 | — | O2 | Fase B: `future_imaginaries` alimenta `transmission`; rama §32: `utopia_peace_bonus` (salience × `1e-2`) refuerza `peace_culture` en `m19` → `evaluate_war_option` (`m8`) y desarme | sin realimentación del efecto al imaginario |
| Distopía | D0 | c=20/20 | O0 | `m21` no genera `distopia` | ausente |
| Ciencia ficción | D0 | — | O0 | 0 ocurrencias | ausente |
| Prospectiva | D3 | c=18/20 | O0 | T0.3: `future_research_weights` lee `salience` y reordena `research_allocation` en `m5`; ancla `1e-2/check` (§32) | sin realimentación del resultado al imaginario |
| Transhumanismo | D3 | c=3/20 | O0 | T0.3: el imaginario `transhumanismo` (escrito por `m21`) sube `communication`/`materials` en `m5`; antes solo techs | sin realimentación ni efecto en `m19` |
| Colapso | D3 | — | O2 | Fase B: `future_imaginaries` alimenta `transmission`; T0.3: también sube `medicine`/`agriculture` en `m5` | sin realimentación del resultado al imaginario |
| Renacimiento | D3 | c=20/20 | O2 | Fase B: `future_imaginaries` → `transmission` → nivel reflexivo; era con efecto en `m17` | ambos mecanismos aún separados |
| Eternidad | D3 | c=20/20 | O0 | Fase C: `store_eternal`/`inherit_eternal` conservan memorias; T0.3: el imaginario sube `communication` en `m5` | sin efecto sobre esperanza de vida agregada |

**Lectura del bloque C.** Hay una fractura neta: `m14`, `m20`, `m17` y `m8` producen las zonas profundas (EDUCACIÓN, MEMORIA, HISTORIA, GUERRA, DIPLOMACIA), mientras que los campos de `m21` producen las zonas D1 (FILOSOFÍA 10/10 en D0–D1, FUTURO 0/8 en D3+). La diferencia no es de documentación: `MATURIDAD.md` les da nivel 3 a ambos por el mismo criterio (evento + export).

---

## Bloque D — categorías 33 a 44

### 33. ÉTICA — madurez 3 — resp. 0/40 — D0 3 · D1 3 · D2 1 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Teorías normativas | D3 | — | O0 | `m21` escribe la regla y `normative_modifiers` la consume con intensidad contextual (derechos + justicia) | sin meta-ética emergente |
| Ética aplicada | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Bioética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Ética animal | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Ética ambiental | D1 | c=18/20 | O0 | `sustainability_posture` de `m21`, 0 lectores | sin consecuencia |
| Ética de la IA | D2 | c=20/20 | O0 | `ai_entity.py:alignment_drift` usa `justice_effectiveness` y altera `status` | sin reglas normativas explícitas |
| Ética del cuidado | D1 | c=18/20 | O0 | opción `"cuidado"` en `m21:_ethics`, sin lector | sin consecuencia |
| Ética existencial | D1 | c=18/20 | O0 | `m17` descubre la simulación con golpe de estabilidad; no es ética | sin consecuencia normativa |

### 34. ESTÉTICA — madurez 3 — resp. 0/35 — D0 3 · D1 2 · D2 0 · D3 2 · D4 0 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Teorías | D3 | — | O2 | T0.4: `aesthetic_judgments` escrito y leido; `worldview` tambien tiene consumidor real |  sin teorias explicitas |
| Categorías | D0 | — | O0 | 0 ocurrencias | ausente |
| Juicio | D3 | c=20/20 | O2 | Fase B: `aesthetic_judgments` es fuente de `novelty`, que modula `reflex_pressure` | sin efecto fuera de la escala reflexiva |
| Experiencia | D1 | c=18/20 | O0 | `cultural_output` con claves `arte/ocio/moda/deporte` | sin experiencia estética |
| Naturaleza | D0 | c=18/20 | O0 | 0 ocurrencias | sin valoración estética del bioma |
| Cuerpo | D1 | c=20/20 | O0 | `coloration_bias` derivado de temperatura, no estético | sin estética corporal |
| Tecnología | D0 | c=19/20 | O0 | `futurismo` es solo un nombre de movimiento | ausente |

### 35. SEXUALIDAD Y GÉNERO — madurez 3 — resp. 0/40 — D0 5 · D1 1 · D2 1 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Identidad de género | D0 | — | O0 | 0 ocurrencias | ausente |
| Orientación sexual | D3 | — | O0 | `orientation_genetic` + `learned_bias` → `orientation_affinity` continuo; `social.py:260` lo usa en el vínculo | sin identidad ni dimensiones |
| Expresión de género | D0 | — | O0 | 0 ocurrencias | ausente |
| Roles de género | D0 | — | O0 | 0 ocurrencias | ausente |
| Reproducción | D2 | — | O0 | `m4:_reproduce`, `REPRO_ENERGY_COST`, `OFFSPRING_START_ENERGY`; sin apareamiento sexual | sin gametos ni herencia biparental |
| Placer | D0 | — | O0 | 0 ocurrencias | ausente |
| Política sexual | D0 | — | O0 | 0 ocurrencias | ausente |
| Violencia | D1 | — | O0 | `conflict_resolution`, `RIVAL_DAMAGE_THRESHOLD` sin dimensión de género | ausente |

### 36. FAMILIA — madurez 3 — resp. 0/35 — D0 2 · D1 0 · D2 2 · D3 2 · D4 1 — D3+ 3/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Estructuras | D4 | — | O0 | `Family` con `parent1_id`, `children_ids`, `siblings_ids`, `mate_id`, `lineage_depth`; `set_family_bond` | sin madres, poligamia ni hogar |
| Funciones | D2 | — | O0 | mentoría entre agentes, transmisión de habilidades | sin división de trabajo doméstico |
| Dinámicas | D2 | c=19/20 | O0 | `form_bond`, `form_mate_bond`, `conflict_resolution`, memoria compartida | sin negociación ni roles |
| Ciclo vital | D3 | — | O0 | `LIFE_STAGE_THRESHOLDS`, vínculo familiar por etapa | sin ritos de paso |
| Parentesco | D3 | — | O0 | `lineage_depth`, `children_ids`, `siblings_ids` | sin sistema de parentesco tipológico |
| Violencia familiar | D0 | — | O0 | 0 ocurrencias | ausente |
| Políticas familiares | D0 | — | O0 | 0 ocurrencias | ausente |

### 37. EDAD Y GENERACIONES — madurez 3 — resp. 0/35 — D0 0 · D1 0 · D2 5 · D3 2 · D4 0 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Infancia | D2 | — | O0 | `life_stage_for_age` (`child`) y `LIFE_STAGE_THRESHOLDS` | sin dependencia ni cuidado modelado |
| Adolescencia | D2 | c=18/20 | O0 | etapa `adolescente` con efectos en comportamiento | sin rasgos específicos |
| Adultez joven | D2 | — | O0 | etapa `adulto_joven` | sin hitos de transición |
| Adultez media | D2 | — | O0 | etapa `adulto_medio` | sin rol social por edad |
| Vejez | D3 | — | O0 | `LIFE_STAGE_ELDER`, `ELDER_NOTABLE_NETWORK_SIZE`, mortalidad por edad | sin jubilación ni dependencia |
| Generaciones | D2 | c=20/20 | O0 | `Family.lineage_depth`, `m20:_generational_transfer` | sin cohorts fechadas |
| Intergeneracional | D3 | c=20/20 | O0 | `memory_engine.apply_generational_transfer`, `generation_length`, pérdida por salto | sin conflicto generacional |

### 38. DISCAPACIDAD Y NEURODIVERSIDAD — madurez 3 — resp. 0/30 — D0 5 · D1 0 · D2 0 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D3 | — | O0 | `DISABILITY_KINDS`, `maybe_assign_disability` asigna fitness 0.85–0.97 y aprendizaje 1.05–1.25; el fitness se aplicaba en `m4:187` y el aprendizaje se cableó en `SocialSystem.learn_skill` | sin modelos sociales, accesibilidad ni tecnología asistiva |
| Modelos | D0 | c=20/20 | O0 | 0 ocurrencias | sin modelo social de discapacidad |
| Accesibilidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Neurodiversidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Inclusión | D0 | — | O0 | 0 ocurrencias | sin efecto de inclusión |
| Tecnología asistiva | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |

### 39. MIGRACIÓN — madurez 3 — resp. 0/40 — D0 3 · D1 2 · D2 2 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D2 | — | O0 | migración climática (`m18`) + `IdentityGroup.origin="migracion"` | sin migración laboral, forzada ni circular |
| Causas | D3 | c=17/20 | O0 | `m18` umbrales de comida/agua en origen y destino + vecinos en contacto | sin causas políticas ni salarios |
| Rutas | D1 | — | O0 | `civs_in_contact` como único grafo | sin rutas ni distancias |
| Fronteras | D1 | c=20/20 | O0 | `Territory.owner_fractions` y `claim_history`; sin control de fronteras | ausente |
| Integración | D2 | — | O0 | `IdentityGroup` (genetic_distance, tension, population_fraction) | sin políticas de integración |
| Remesas | D0 | — | O0 | 0 ocurrencias | ausente |
| Refugiados | D0 | — | O0 | 0 ocurrencias | ausente |
| Diáspora | D0 | — | O0 | 0 ocurrencias | ausente |

### 40. CRIMEN Y JUSTICIA — madurez 3 — resp. 0/35 — D0 2 · D1 0 · D2 0 · D3 5 · D4 0 — D3+ 5/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | `crime_rate` es un escalar | sin tipología delictiva |
| Causas | D3 | c=17/20 | O0 | `target_crime_rate(gini, stability, justice_effectiveness, identity_tension)` | sin causa individual |
| Policía | D3 | — | O0 | T1: `justice_apparatus.cobertura` con presion qsd y efecto: reduce el dano de la ola de crimen en `m13` | sin despacho de denuncias |
| Prisiones | D3 | — | O0 | T1: `justice_apparatus.encarcelamiento` derivado de `crime_rate` y `justice_effectiveness` | sin centros como entidades |
| Justicia restaurativa | D3 | c=17/20 | O0 | T1: `justice_apparatus.penas` (retributiva/mixta/restaurativa) segun `rights_index`, con efecto real | sin reparacion a victimas |
| Crimen organizado | D3 | — | O0 | T1: `justice_apparatus.organizado` derivado de crimen, corrupcion y gini | sin redes ni jerarquias |
| Terrorismo | D0 | — | O0 | 0 ocurrencias | ausente |

### 41. CORRUPCIÓN — madurez 3 — resp. 0/25 — D0 1 · D1 1 · D2 0 · D3 1 · D4 2 — D3+ 3/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | 0 ocurrencias | sin tipología |
| Niveles | D1 | — | O0 | `civ.corruption` escalar | sin niveles administrativos |
| Causas | D3 | c=17/20 | O0 | `target_corruption(government, stability, justice_effectiveness)` con inercia | sin incentivos individuales |
| Consecuencias | D4 | c=18/20 | O0 | drena tesoro cada tick, `CORRUPTION_SCANDAL`, alimenta `ledger_mode` en `m21` | sin captura de instituciones |
| Anticorrupción | D4 | c=18/20 | O0 | `ANTICORRUPTION_REFORM`, `MOVEMENT_KINDS` con `"anticorrupcion"`, reforma legal | sin política anticorrupción diseñada |

### 42. TECNOLOGÍA Y SOCIEDAD — madurez 3 — resp. 0/50 — D0 5 · D1 2 · D2 2 · D3 1 · D4 0 — D3+ 1/10

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Determinismo tecnológico | D0 | — | O0 | 0 ocurrencias | ausente |
| Constructivismo social | D0 | — | O0 | 0 ocurrencias | ausente |
| Co-construcción | D0 | — | O0 | 0 ocurrencias | ausente |
| Adopción | D2 | — | O0 | `m5:advance_research` con prerrequisitos y efe-tech | sin curva de difusión |
| Resistencia | D1 | — | O0 | `MOVEMENT_KINDS` sin resistencia tecnológica | ausente |
| Desempleo tecnológico | D3 | — | O0 | `m16:_update_media_and_automation`, `AUTOMATION_UNREST_*`, empleo vs automatización | sin política de empleo |
| Vigilancia | D1 | — | O0 | `media_reach` como proxy | sin vigilancia |
| Privacidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Dependencia | D0 | — | O0 | 0 ocurrencias | ausente |
| Singularidad | D2 | c=19/20 | O0 | `AIEntity` rogue/merge e hitos Kardashev; sin ruptura | sin cambio de régimen |

### 43. INTELIGENCIA ARTIFICIAL — madurez 3 — resp. 0/40 — D0 1 · D1 2 · D2 3 · D3 1 · D4 1 — D3+ 2/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D1 | — | O0 | una sola `AIEntity` por civ, sin tipología | sin arquitecturas ni clases |
| Aprendizaje | D2 | c=20/20 | O0 | `target_ai_level`, `AI_LEVEL_ADJUST_RATE`, `research_allocation` | sin aprendizaje como proceso |
| Arquitecturas | D0 | — | O0 | 0 ocurrencias | ausente |
| Aplicaciones | D2 | — | O0 | automatización sobre `sectors` y `employment_rate` | sin aplicaciones concretas |
| Ética | D3 | c=18/20 | O0 | `alignment_drift` con justicia efectiva como seguridad; cambia `status` | sin principios éticos |
| Riesgos | D4 | c=20/20 | O0 | `ROGUE_ALIGNMENT_THRESHOLD`, daño por rogue, `AI_ROGUE`, recuperación | sin riesgo sistémico global |
| Regulación | D1 | — | O0 | `justice_effectiveness` como proxy, sin normativa | ausente |
| Consciencia artificial | D2 | — | O0 | `AI_CONSCIOUSNESS_EMERGED` y piso `AI_EMERGENCE_TECH_FLOOR`, sin consecuencia nueva | sin efecto de la consciencia |

### 44. ESPACIO — madurez 3 — resp. 0/35 — D0 1 · D1 0 · D2 3 · D3 2 · D4 1 — D3+ 3/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Exploración | D3 | c=19/20 | O0 | `PLANET_UNLOCK_ORDER`, `contact_radius_deg`, figuras explorador, tech `trans_*` | sin misiones ni cartografía |
| Militarización | D2 | c=18/20 | O0 | `mil_orbital`, `mil_interplanetary_ships` en tech tree | sin fuerzas espaciales |
| Recursos | D2 | c=19/20 | O0 | `resource_mult` por planeta y `kardashev_extended.py` hitos | sin extracción real |
| Colonización | D4 | c=18/20 | O0 | `m5:_colonize_planet`, `population_by_planet`, `COLONY_SEED_*` | sin asentamientos detail |
| Terraformación | D3 | c=20/20 | O0 | `m18:_maybe_terraform`, `TERRAFORM_TECH_FLOOR`, `TERRAFORM_RATE` sobre habitabilidad/clima | sin atmósfera por planeta modelada |
| Contacto extraterrestre | D2 | c=17/20 | O0 | `_spawn_native_civilization`, `NATIVE_LIFE_CHANCE_SCALE` | sin primer contacto como evento |
| Cosmismo | D0 | — | O0 | 0 ocurrencias | ausente |

**Lectura del bloque D.** La familia, la orientación sexual, la discapacidad y la edad tienen implementación real a nivel **agente** (`core/social.py`), pero sus categorías completas quedan mayoritariamente en D0–D2 porque el agregado civilizacional no hereda esa estructura. CORRUPCIÓN e IA son las dos excepciones profundas: ambas combinan estado propio, inercia, evento y consecuencia mecánica.

---

## Bloque E — categorías 45 a 58

### 45. ENERGÍA — madurez 3 — resp. 0/35 — D0 2 · D1 1 · D2 2 · D3 1 · D4 1 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Fuentes | D3 | — | O0 | `ENERGY_SOURCES` (fósil, nuclear, renovable, fusión) y `target_energy_mix` por tech | sin reservas ni extracción |
| Transición | D4 | — | O0 | inercia del mix + emisiones decrecientes + penalidad de investigación en economía circular | sin inversión ni precio |
| Almacenamiento | D0 | — | O0 | 0 ocurrencias | ausente |
| Redes | D0 | — | O0 | 0 ocurrencias | ausente |
| Geopolítica | D2 | c=19/20 | O0 | tech de energía afecta poder (`kardashev_energy`, `power_per_capita`) | sin dependencia energética entre civs |
| Eficiencia | D2 | — | O0 | `power_per_capita` y `metabolic_efficiency`, dos escalas desacopladas | sin eficiencia como decisión |
| Futuro | D1 | c=19/20 | O0 | hitos Kardashev narrativos en `m6` | sin curing de energía futura |

### 46. CLIMA Y AMBIENTE — madurez 4 — resp. 0/40 — D0 1 · D1 2 · D2 2 · D3 2 · D4 1 — D3+ 3/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Cambio climático | D4 | c=20/20 | O0 | `m10` emisiones → CO2 → temperatura → mapa de `m2` → fitness de `m4` | retroalimentación completa |
| Consecuencias | D3 | c=20/20 | O0 | temperatura altera bioma, salud, cosecha, migración y desastres | sin daño acumulado por eventos |
| Mitigación | D3 | — | O0 | `m15` economía circular (recorte de emisiones) y `m18` mix limpio | sin compromisos internacionales |
| Adaptación | D2 | — | O0 | `m18` migración y targets de agua/comida | sin planes de adaptación |
| Biodiversidad | D1 | c=15/20 | O0 | conteo de especies sin respuesta climática | sin pérdida por cambio climático |
| Contaminación | D1 | — | O0 | emisiones như CO2 únicamente | sin contaminantes locales |
| Sostenibilidad | D2 | — | O0 | `sustainability_posture` (`m21`) como etiqueta + adopción circular real en `m15` | dos mecanismos separados |
| Justicia ambiental | D0 | — | O0 | 0 ocurrencias | ausente |

### 47. ALIMENTACIÓN — madurez 3 — resp. 0/45 — D0 5 · D1 1 · D2 0 · D3 2 · D4 1 — D3+ 3/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sistemas | D3 | — | O0 | `m5:_produce_and_consume_resources`, `BASE_REGEN_BY_BIOME`, `civ.sectors` | sin cadenas de suministro |
| Seguridad alimentaria | D4 | c=14/20 | O0 | `m18:target_food_security` con inercia, `FOOD_SECURITY_CRISIS`, hambruna en `m5`, migración | sin acceso por hogar |
| Nutrición | D1 | — | O0 | `food_per_capita`, sin requerimientos | ausente |
| Agricultura | D3 | — | O0 | `_AGRICULTURE` tech, rendimiento por bioma | sin cultivos específicos |
| Ganadería | D0 | — | O0 | 0 ocurrencias | ausente |
| Pesca | D0 | — | O0 | 0 ocurrencias | ausente |
| Biotecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Desperdicio | D0 | — | O0 | 0 ocurrencias | ausente |
| Cultura alimentaria | D0 | — | O0 | 0 ocurrencias | ausente |

### 48. AGUA — madurez 3 — resp. 0/30 — D0 2 · D1 2 · D2 1 · D3 0 · D4 1 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Disponibilidad | D2 | — | O0 | `m2` precipitación por celda en el setup; `water_stress` agregado en `m18` | mapa muerto, sin disponibilidad dinámica |
| Acceso | D1 | — | O0 | `water_stress` escalar por civilización | sin hogares ni infraestructura |
| Calidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Gestión | D1 | c=18/20 | O0 | `m18` reacciona al estrés, sin gestión | sin institución del agua |
| Escasez | D4 | c=0/20 | O0 | `m18:WATER_CRISIS`, `target_water_stress`, migración real | retroalimentación completa |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |

### 49. URBANISMO — madurez 3 — resp. 0/45 — D0 4 · D1 4 · D2 0 · D3 0 · D4 1 — D3+ 1/9

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Historia | D0 | — | O0 | 0 ocurrencias | ausente |
| Planificación | D0 | — | O0 | 0 ocurrencias | ausente |
| Transporte | D1 | — | O0 | `contact_radius_deg`; `transport_engine.py` sin cablear | sin flujo |
| Vivienda | D4 | — | O0 | `target_housing_stress`, `HOUSING_CRISIS`, `m15:_update_housing_and_employment` | sin tipología de vivienda |
| Infraestructura | D1 | c=19/20 | O0 | `INSTITUTIONS` como infraestructura de memoria, no urbana | ausente |
| Espacio público | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Sostenibilidad urbana | D1 | — | O0 | economía circular global, no urbana | ausente |
| Smart cities | D0 | — | O0 | 0 ocurrencias | ausente |
| Megaciudades | D1 | — | O0 | `POP_SOFT_CAP_BASE` permite poblaciones grandes, sin forma urbana | ausente |

### 50. ARQUITECTURA — madurez 3 — resp. 0/35 — D0 4 · D1 1 · D2 0 · D3 1 · D4 1 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Estilos | D3 | — | O0 | T0.4: `architectural_styles` (material/form/prestige) con efecto en `culture_value` |  sin evolucion del estilo por evento |
| Función | D0 | — | O0 | 0 ocurrencias | ausente |
| Materiales | D1 | — | O0 | `_MATERIALS` en tech tree, sin uso constructivo | sin propiedades |
| Sostenibilidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Significado | D0 | — | O0 | 0 ocurrencias | ausente |
| Patrimonio | D4 | — | O0 | `core/memory_engine.py:Monument`, `m20` monumentos y ruinas | sin diseño arquitectónico |

### 51. MODA — madurez 3 — resp. 0/40 — D0 7 · D1 0 · D2 0 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Función | D0 | — | O0 | 0 ocurrencias | ausente |
| Industria | D0 | — | O0 | 0 ocurrencias | ausente |
| Ciclos | D3 | c=20/20 | O2 | Fase B: `fashion_cycles` -> `novelty`; T0.4: escrito con fase/velocidad/adopcion y la adopcion modula el prestamo en `m11` | sin realimentacion de la adopcion al ciclo |
| Género | D0 | — | O0 | 0 ocurrencias | ausente |
| Subculturas | D0 | — | O0 | 0 ocurrencias | ausente |
| Sostenibilidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Política | D0 | — | O0 | 0 ocurrencias | ausente |

### 52. DEPORTE — madurez 3 — resp. 0/40 — D0 6 · D1 1 · D2 0 · D3 1 · D4 0 — D3+ 1/8

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D3 | c=20/20 | O2 | Fase B: `sport_practices` -> `novelty`; T0.4: escrito con scope y el scope modula `deporte` en `m11` | sin realimentacion del scope |
| Historia | D0 | — | O0 | 0 ocurrencias | ausente |
| Profesionalización | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Megaeventos | D0 | — | O0 | 0 ocurrencias | ausente |
| Política | D0 | — | O0 | 0 ocurrencias | ausente |
| Salud | D1 | — | O0 | `Agent.health`, sin vínculo con deporte | ausente |
| E-sports | D0 | — | O0 | 0 ocurrencias | ausente |

### 53. OCIO Y TURISMO — madurez 3 — resp. 0/25 — D0 3 · D1 1 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D3 | c=20/20 | O2 | Fase B: `leisure_patterns` -> `novelty`; T0.4: escrito con flows y los flows modulan migracion en `m18` | sin realimentacion de los flujos |
| Impacto | D0 | — | O0 | 0 ocurrencias | ausente |
| Sostenibilidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Industria | D1 | c=18/20 | O0 | `cultural_output["ocio"]` alimenta `culture_value` | sin turismo |

### 54. JUEGOS Y GAMIFICACIÓN — madurez 3 — resp. 0/35 — D0 3 · D1 2 · D2 0 · D3 2 · D4 0 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D3 | c=20/20 | O2 | Fase B: `play_practices` → `novelty`; rama §54: `play_research_multiplier` acumula `tech_progress_speed` en `m5` al emerger cada forma; rama `m11` → `culture_value` | sin realimentación del resultado a la forma lúdica |
| Mecánicas | D0 | — | O0 | 0 ocurrencias | ausente |
| Industria | D0 | — | O0 | 0 ocurrencias | ausente |
| Cultura | D3 | c=12/20 | O2 | Fase B: `play_practices` → `novelty` → `reflex_pressure`; T0.3/3: la forma sesga arte/ocio en `m11` → `culture_value` | sin realimentación del valor cultural a la forma lúdica |
| Psicología | D1 | c=18/20 | O0 | `learn_skill`, `mentoría`, sin juego | ausente |
| Gamificación | D0 | — | O0 | 0 ocurrencias | ausente |
| Metaverso | D1 | — | O0 | `shared_worlds` de `m21`, 0 lectores | ausente |

### 55. DERECHOS HUMANOS — madurez 3 — resp. 0/30 — D0 0 · D1 1 · D2 1 · D3 4 · D4 0 — D3+ 4/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Generaciones | D1 | c=20/20 | O0 | `rights_index` acumula reformas, sin cohorts | sin generaciones de derechos |
| Universalidad | D3 | — | O0 | Nuevo: `rights_registry.universalidad` se actualiza con inercia y modula el drift de `rights_index` en `m12` | sin realimentación del drift al registro |
| Protección | D3 | c=18/20 | O0 | Nuevo: `rights_registry.proteccion` derivada de `justice_effectiveness` con inercia y efecto en el drift | sin garantes institucionales separados |
| Violaciones | D3 | c=18/20 | O0 | Nuevo: `rights_registry.violaciones` derivada de corrupción y pérdida de derechos, con efecto en el drift | sin registro individual de casos |
| Defensores | D3 | c=19/20 | O0 | Nuevo: `rights_registry.defensores` derivada de grupos/instituciones, amortigua la erosión | sin organizaciones como entidades |
| Nuevos derechos | D2 | c=15/20 | O0 | `MOVEMENT_KINDS` con `derechos_civiles`, reforma | sin catálogo de derechos |

### 56. GÉNERO Y FEMINISMO — madurez 3 — resp. 0/35 — D0 5 · D1 0 · D2 0 · D3 2 · D4 0 — D3+ 2/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Olas | D0 | — | O0 | 0 ocurrencias | ausente |
| Interseccionalidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Cuerpo | D0 | — | O0 | 0 ocurrencias | ausente |
| Trabajo | D3 | — | O0 | Nuevo: `gender_norms.division_trabajo` y `participacion` con inercia; modulan la fuerza de movimientos en `m12` | sin segmentación individual |
| Política | D3 | c=18/20 | O0 | Nuevo: `gender_norms.representacion` derivada de grupos/instituciones; modula movimientos | sin identidades individuales |
| Masculinidades | D0 | — | O0 | 0 ocurrencias | ausente |
| Transfeminismo | D0 | — | O0 | 0 ocurrencias | ausente |

### 57. RAZA Y ETNICIDAD — madurez 3 — resp. 0/30 — D0 1 · D1 2 · D2 2 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Construcción social | D2 | — | O0 | `IdentityGroup.origin` (fundador, conquista, migración) + Hamming como distancia | sin construcción discursiva |
| Racismo | D1 | — | O0 | `IdentityGroup.tension`, sin racismo | ausente |
| Colonialismo | D3 | — | O0 | `Territory.claim_history` (`conquered_from_X`), `_spawn_native_civilization`, conquista | sin administración colonial |
| Decolonialidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Multiculturalismo | D1 | — | O0 | pluralidad de `beliefs_held` e idiomas, sin política | ausente |
| Identidad étnica | D2 | — | O0 | `IdentityGroup` con `population_fraction` y `tension` | sin autoidentificación |

### 58. CLASE SOCIAL — madurez 3 — resp. 0/30 — D0 2 · D1 1 · D2 2 · D3 0 · D4 1 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Marxismo | D0 | — | O0 | 0 ocurrencias | ausente |
| Weberiano | D0 | — | O0 | 0 ocurrencias | ausente |
| Desigualdad | D4 | — | O0 | `gini` con target de cuatro fuentes e inercia | sin ingresos individuales |
| Precariedad | D1 | — | O0 | `housing_stress` y `employment_rate`, sin precariedad | ausente |
| Elite | D2 | — | O0 | `class_shares["elite"]` con inercia y movilidad | sin poder elite efectivo |
| Lucha de clases | D2 | c=20/20 | O0 | `MOVEMENT_KINDS` laboral, fuerza por `gini` - derechos | sin organización obrera |

**Lectura del bloque E.** Es el bloque más plano: 9 de 14 categorías tienen **cero** subcategorías en D3+, y las áreas fuertes (AGUA, ALIMENTACIÓN, VIVIENDA) lo son por un solo mecanismo con retroalimentación (`m18`, `m15`), no por cobertura. Los siete campos de `m21` (\(fashion\_cycles\), \(sport\_practices\), \(leisure\_patterns\), etc.) explican casi todo el D1 residual: MODA 7/8 en D0, DEPORTE 6/8 en D0, OCIO 3/5 en D0.

---

## Bloque F — categorías 59 a 71

### 59. NACIONALISMO E IDENTIDAD — madurez 3 — resp. 0/30 — D0 3 · D1 0 · D2 2 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Origen | D2 | — | O0 | `IdentityGroup.origin` = fundador, conquista, migración | sin diagnóstico del nacionalismo |
| Tipos | D0 | — | O0 | 0 ocurrencias | ausente |
| Funciones | D3 | — | O2 | Reauditoría profunda: `IdentityGroup.tension` también alimenta `cohesion` en `target_capacities` → `collective_coherence` → decisiones de `m9`/`m12` | sin diagnóstico teórico del nacionalismo |
| Globalización | D2 | c=17/20 | O0 | contacto y convergencia cultural frente a tensión identitaria | sin reacción nacionalista |
| Nacionalismos periféricos | D0 | — | O0 | 0 ocurrencias | ausente |
| Postnacionalismo | D0 | — | O0 | 0 ocurrencias | ausente |

### 60. GLOBALIZACIÓN — madurez 3 — resp. 0/35 — D0 1 · D1 2 · D2 3 · D3 1 · D4 0 — D3+ 1/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Dimensiones | D2 | c=19/20 | O0 | población, GDP, Kardashev, comercio por civ | sin índice global integrado |
| Actores | D2 | — | O0 | civilizaciones y `AIEntity`; sin organizaciones internacionales | ausente |
| Flujos | D3 | c=18/20 | O0 | `m7` comercio, `m18` migración, `m11` vocabulario, `m8` fuga tecnológica | sin flujos de capital |
| Resistencias | D1 | — | O0 | `IdentityGroup.tension`, sin resistencia activa | ausente |
| Desigualdad global | D2 | — | O0 | `gini` por civ, sin distribución entre civs | ausente |
| Gobernanza global | D0 | — | O0 | 0 ocurrencias | ausente |
| Futuro | D1 | c=19/20 | O0 | hitos Kardashev narrativos | sin prospectiva |

### 61. DESARROLLO — madurez 3 — resp. 0/30 — D0 1 · D1 1 · D2 2 · D3 2 · D4 0 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Indicadores | D3 | c=20/20 | O0 | `gdp`, `gdp_history`, `literacy`, 5 dimensiones Kardashev | sin índice compuesto |
| Teorías | D0 | — | O0 | 0 ocurrencias | ausente |
| Cooperación | D2 | c=20/20 | O0 | `Relationship.tech_shared`, alianzas, acuerdos comerciales | sin ayuda al desarrollo |
| Emergentes | D1 | — | O0 | ninguna clasificación de civs por desarrollo | ausente |
| Sostenibilidad | D2 | — | O0 | `sustainability_posture` (etiqueta) y adopción circular real | dos mecanismos separados |
| Tecnología para el desarrollo | D3 | c=20/20 | O0 | `tech_tree` efectos en capacidad, mortalidad y producción | sin difusión deliberada |

### 62. POBLACIÓN Y DEMOGRAFÍA — madurez 3 — resp. 0/30 — D0 2 · D1 2 · D2 1 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Transición demográfica | D2 | — | O0 | tech baja natalidad y mortalidad en `m5:_update_population` | sin etapas |
| Pirámides | D0 | — | O0 | `civ.population` es un entero | sin estructura etaria |
| Migración | D3 | c=17/20 | O0 | `m18:_maybe_climate_migration` mueve población real | sin otras causas |
| Políticas | D0 | — | O0 | 0 ocurrencias | ausente |
| Envejecimiento | D1 | — | O0 | etapa elder y `death_rate_reduction`, sin envejecimiento agregado | ausente |
| Juventud | D1 | — | O0 | etapas jóvenes a nivel agente | sin cohorte |

### 63. SALUD PÚBLICA — madurez 3 — resp. 0/35 — D0 1 · D1 3 · D2 2 · D3 1 · D4 0 — D3+ 1/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Epidemiología | D3 | c=20/20 | O0 | `m5:_maybe_epidemic`: densidad, resistencia, severidad, letalidad | sin propagación |
| Prevención | D2 | c=20/20 | O0 | `epidemic_resistance` acumulado por tecnología | sin vacunas |
| Sistemas | D0 | — | O0 | 0 ocurrencias | ausente |
| Determinantes sociales | D1 | — | O0 | `gini` no se propaga a salud | ausente |
| Emergencias | D2 | c=20/20 | O0 | eventos `EPIDEMIC`, `FAMINE`, desastres de `m10` | sin respuesta coordinada |
| Salud mental | D1 | — | O0 | `trauma_count`, `triumph_count`, sin consecuencia clínica | ausente |
| Salud ambiental | D1 | c=20/20 | O0 | temperatura afecta fitness, sin salud ambiental | ausente |

### 64. SEGURIDAD — madurez 3 — resp. 0/30 — D0 1 · D1 1 · D2 1 · D3 3 · D4 0 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Seguridad humana | D1 | c=14/20 | O0 | `food_security`, `water_stress`, `housing_stress` sin marco de seguridad | ausente |
| Seguridad nacional | D3 | c=20/20 | O0 | `military_strength`, guerras, ciberataques | sin inteligencia dedicada |
| Seguridad internacional | D3 | c=17/20 | O0 | `Relationship`, alianzas, guerras, espionaje | sin garantías colectivas |
| Riesgos sistémicos | D2 | c=20/20 | O0 | colapso de civ, eras de `m17`, caída de estabilidad | sin modelo de riesgo |
| Resiliencia | D3 | c=20/20 | O0 | `antifragility` con ganancia por recuperación real (`m17`) | sin absorción separada |
| Gestión del riesgo | D0 | — | O0 | 0 ocurrencias | ausente |

### 65. COMUNICACIÓN — madurez 3 — resp. 0/35 — D0 2 · D1 1 · D2 0 · D3 3 · D4 1 — D3+ 4/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Verbal | D3 | — | O0 | vocabulario de 256 bytes con deriva y convergencia | sin sintaxis |
| No verbal | D0 | — | O0 | 0 ocurrencias | ausente |
| Masiva | D3 | — | O0 | `media_reach` con inercia, campañas de propaganda | sin audiencias |
| Interpersonal | D4 | c=19/20 | O0 | `core/social.py` relaciones, vínculos, memoria compartida | sin pragmática |
| Organizacional | D1 | — | O0 | `INSTITUTIONS` sin canales internos | ausente |
| Política | D3 | c=18/20 | O0 | propaganda y diplomacia (`m16`, `m8`) | sin discurso público |
| Salud | D0 | — | O0 | 0 ocurrencias | ausente |

### 66. TRANSPORTE — madurez 3 — resp. 0/30 — D0 2 · D1 1 · D2 0 · D3 3 · D4 0 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Modos | D3 | — | O0 | `core/transport_engine.py:coverage/measure_flow` cableados a contacto, comercio y migración con intensidad continua | sin modos distintos por tecnología |
| Infraestructura | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D3 | c=19/20 | O0 | cadena `trans_rockets → trans_spaceflight → ...` con `contact_radius_deg` | sin tiempo de viaje |
| Logística | D0 | — | O0 | 0 ocurrencias | ausente |
| Impacto | D3 | c=18/20 | O0 | `contact_strength` + `measure_flow` escalan volumen comercial y pesan la migración por corredor real | sin costo ambiental |
| Futuro | D1 | c=19/20 | O0 | hitos Kardashev de viaje interestelar | sin consecuencia |

### 67. INDUSTRIA — madurez 3 — resp. 0/30 — D0 0 · D1 2 · D2 1 · D3 1 · D4 2 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Revoluciones | D1 | c=19/20 | O0 | tecnología industrial como umbral narrativo | sin ruptura estructural modelada |
| Sectores | D4 | — | O0 | `SECTORS`, `target_sectors`, `SECTOR_INERTIA_RATE` | sin firmas |
| Manufactura | D2 | — | O0 | sector secundario y efectos tech | sin proceso productivo |
| Automatización | D4 | — | O0 | `automation_rate`, desempleo y `AUTOMATION_UNREST` | sin robotización física |
| Sostenibilidad | D3 | — | O0 | economía circular con penalidad de investigación y recorte de emisiones | sin ciclo de vida de producto |
| Geopolítica | D1 | — | O0 | tech industrial afecta poder militar | sin política industrial |

### 68. FINANZAS — madurez 3 — resp. 0/30 — D0 2 · D1 1 · D2 1 · D3 1 · D4 1 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sistemas | D3 | — | O0 | `Currency` decidida por civ, evaluación de GDP/estabilidad, aceptación entre civs | sin banca central |
| Instrumentos | D0 | — | O0 | 0 ocurrencias | ausente |
| Crisis | D4 | — | O0 | `check_currency_collapse`, `CURRENCY_COLLAPSED`, `ECONOMIC_CRISIS` | sin contagio financiero |
| Política monetaria | D1 | — | O0 | `currency_value` por oferta/demanda, sin política | ausente |
| Inclusión | D0 | — | O0 | 0 ocurrencias | ausente |
| Riesgos | D2 | c=20/20 | O0 | umbrales de colapso de moneda | sin riesgo de cartera |

### 69. COMERCIO — madurez 3 — resp. 0/30 — D0 4 · D1 0 · D2 0 · D3 2 · D4 0 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Teorías | D0 | — | O0 | 0 ocurrencias | ausente |
| Política | D3 | c=18/20 | O0 | Nuevo: `trade_network.diversificacion`/`dependencia` con inercia y efecto en `payoffs` (`m7`) | sin aranceles explícitos |
| Organizaciones | D0 | c=20/20 | O0 | `TradeAgreement` es bilateral | sin OMC ni bloques |
| Cadenas globales | D3 | — | O0 | Nuevo: `trade_network.socios` agrega relaciones comerciales de la civ y altera el beneficio percibido | sin etapas de producción encadenadas |
| Comercio digital | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Comercio justo | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 70. PROPIEDAD INTELECTUAL — madurez 3 — resp. 0/30 — D0 2 · D1 2 · D2 1 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D2 | c=15/20 | O0 | `IP_REGIMES` = abierto, patentado, mixto con pesos contextuales | sin derechos específicos |
| Debates | D0 | — | O0 | 0 ocurrencias | ausente |
| Digital | D1 | — | O0 | `comm_internet` como prerrequisito de `ledger_mode` | sin copia digital |
| Biotecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| IA | D1 | — | O0 | `AIEntity.goals` texto libre sin propiedad | ausente |
| Global | D3 | — | O0 | `IP_REGIME_LEAKAGE_MULT` modula fuga tecnológica entre civs (`m8`) | sin tratado de PI |

### 71. TRABAJO — madurez 3 — resp. 0/30 — D0 1 · D1 2 · D2 0 · D3 3 · D4 0 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Evolución | D3 | — | O0 | Nuevo: `labor_conditions` (salario/seguridad/contrato) con inercia, alimenta el malestar por automatización | sin historia del trabajo acumulada |
| Derechos | D3 | c=15/20 | O0 | Nuevo: `labor_conditions.contrato` (formal/informal) derivado de `rights_index`, con efecto real | sin contratos individuales |
| Precariedad | D3 | — | O0 | Nuevo: `labor_conditions.seguridad` baja y contrato informal aumentan el malestar |  sin calidad de empleo agregada |
| Futuro | D1 | c=18/20 | O0 | `AUTOMATION_UNREST` como único efecto prospectivo | sin transición |
| Significado | D0 | — | O0 | 0 ocurrencias | ausente |
| Política laboral | D1 | c=18/20 | O0 | movimiento laboral con desenlace reforma/represión | sin política |

**Lectura del bloque F.** La franja 59–71 es donde el catálogo nombra fenómenos sociológicos densos y el motor solo tiene agregados. El caso límite es COMERCIO (0/6 en D3+) pese a tener `m7` completo: el módulo modela *acuerdos y monedas*, no *cadenas, organizaciones ni regímenes*. En contraste, INDUSTRIA e INDUSTRIA/AUTOMATIZACIÓN son D4 porque los sectores y la automatización sí se mueven con inercia y consecuencia.

---

## Bloque G — categorías 72 a 89

### 72. CONSUMO — madurez 3 — resp. 0/30 — D0 3 · D1 2 · D2 0 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Teorías | D0 | — | O0 | 0 ocurrencias | ausente |
| Marketing | D0 | — | O0 | 0 ocurrencias | ausente |
| Plataformas | D0 | — | O0 | 0 ocurrencias | ausente |
| Sostenibilidad | D1 | — | O0 | economía circular global, sin patrones de consumo | ausente |
| Crédito | D1 | — | O0 | `Relationship.debt` como único rastro; sin crédito al consumo | ausente |
| Cultura | D3 | c=20/20 | O2 | Fase B: `consumption_profile` -> `novelty`; T0.4: escrito con lectura y la lectura modula `trade_benefit` en `m7` | sin realimentacion de la lectura |

### 73. VIVIENDA — madurez 3 — resp. 0/30 — D0 3 · D1 1 · D2 0 · D3 2 · D4 0 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | 0 ocurrencias | ausente |
| Tenencia | D3 | — | O0 | Nuevo: `housing_market.tenencia` (colectiva/concentrada/mixta) escrita con efecto en la crisis | sin contratos de propiedad |
| Mercado | D3 | — | O0 | Nuevo: `housing_market` con demanda/oferta/accesibilidad/tenencia e inercia; modula la crisis en `m15` | sin precios ni transacciones |
| Política | D1 | — | O0 | sin política de vivienda | ausente |
| Calidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Derecho | D0 | c=15/20 | O0 | 0 ocurrencias | ausente |

### 74. MIGRACIÓN CLIMÁTICA — madurez 3 — resp. 0/25 — D0 2 · D1 0 · D2 1 · D3 1 · D4 1 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Causas | D4 | c=17/20 | O0 | `MIGRATION_ORIGIN_*`, `MIGRATION_TARGET_*`, estrés de comida/agua y vecinos | retroalimentación completa |
| Tipos | D2 | c=18/20 | O0 | movimiento entre civilizaciones en contacto | sin tipología |
| Marco legal | D0 | — | O0 | 0 ocurrencias | ausente |
| Impacto | D3 | — | O0 | `civ.population` real se mueve y `contact_strength` pondera el destino por corredor disponible | sin efectos en origen/destino |
| Prevención | D0 | — | O0 | 0 ocurrencias | ausente |

### 75. RESILIENCIA — madurez 3 — resp. 0/25 — D0 2 · D1 0 · D2 0 · D3 3 · D4 0 — D3+ 3/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | 0 ocurrencias | ausente |
| Factores | D3 | c=14/20 | O0 | Nuevo: `resilience_profile` (absorción/adaptación/transformación) con inercia sobre campos reales | sin realimentación del resultado al perfil |
| vs Eficiencia | D0 | — | O0 | 0 ocurrencias | ausente |
| Construcción | D3 | c=20/20 | O0 | Nuevo: `resilience_profile.transformacion` derivada de la recuperación real en `m17` | sin intervención deliberada |
| Medición | D3 | c=14/20 | O0 | Nuevo: `resilience_damping` combina tres dimensiones y sustituye al escalar en `m13`/`m18` | sin medición agregada multi-civ |

### 76. ANTIFRAGILIDAD — madurez 3 — resp. 0/25 — D0 2 · D1 1 · D2 1 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Concepto | D3 | — | O0 | `civ.antifragility`, `m17:_update_antifragility`, `ANTIFRAGILITY_GAIN_ON_RECOVERY` | sin dimensiones |
| Sistemas | D2 | c=14/20 | O0 | solo civilizaciones | sin antifragilidad de redes o economías |
| Estrategias | D0 | — | O0 | 0 ocurrencias | ausente |
| vs Resiliencia | D1 | c=14/20 | O0 | `stability` resiste, `antifragility` mejora; sin comparación formal | ausente |
| Riesgos | D0 | — | O0 | 0 ocurrencias | ausente |

### 77. COMPLEJIDAD — madurez 2 — resp. 0/30 — D0 3 · D1 1 · D2 1 · D3 1 · D4 0 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Propiedades | D0 | — | O0 | 0 ocurrencias | ausente |
| Redes | D1 | — | O0 | `social_network_size` escalar | sin topología |
| Caos | D0 | — | O0 | 0 ocurrencias | ausente |
| Sistemas adaptativos | D2 | — | O0 | agentes con genoma, energía y ambiente dinámico | sin métrica de complejidad |
| Modelado | D3 | c=12/20 | O2 | Fase B: `complexity_readings` -> `novelty`; T0.4: escrito con components y el value modula pesos de investigacion en `m5` | sin automodelo completo |
| Aplicaciones | D0 | — | O0 | 0 ocurrencias | ausente |

### 78. SISTEMAS ADAPTATIVOS COMPLEJOS — madurez 2 — resp. 0/25 — D0 1 · D1 0 · D2 1 · D3 0 · D4 3 — D3+ 3/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Agentes | D4 | c=20/20 | O0 | miles de `Agent` con genoma, energía, etapa, memoria y aprendizaje | heterogeneidad limitada |
| Interacciones | D4 | c=20/20 | O0 | `m4:_social_interaction`, reproducción, comercio, guerra, difusión | sin interacción espacial local |
| Emergencia | D4 | c=12/20 | O3 | Reauditoría: `reflex_engine.py:REFLEX_GATES` + `reflex_revelation` con dos vías en competencia, `coeffs` y no-emergencia reportada | sin métrica cuantitativa de emergencia |
| Fases | D2 | c=20/20 | O0 | `classify_era`, etapas vitales | sin transición de fase formal |
| Aplicaciones | D0 | — | O0 | 0 ocurrencias | ausente |

### 79. TEORÍA DE JUEGOS — madurez 1 — resp. 0/25 — D0 2 · D1 1 · D2 0 · D3 2 · D4 0 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | 0 ocurrencias | ausente |
| Estrategias | D3 | c=18/20 | O0 | T0.1: `payoffs`/`perceived_payoffs`/`softmax_weights` cableados en `m8.evaluate_war_option` y `m7._evaluate_trade_pair` | sin juegos repetidos |
| Dilemas | D0 | — | O0 | 0 ocurrencias | ausente |
| Aplicaciones | D3 | c=18/20 | O0 | T0.1: decide guerra y comercio con pagos percibidos según `KnownCivInfo.reliability` | sin arbitraje de múltiples rondas |
| Evolutivos | D1 | c=18/20 | O0 | dinámica evolutiva real, sin juego evolutivo | sin payoff de fitness estratégico |

**Nota.** TEORÍA DE JUEGOS era el único caso con madurez 1: las funciones puras existían (`MECANISMOS_NIVEL1B.md`) pero nadie las llamaba. T0.1 las cableó a `m7`/`m8` con percepción por `reliability`; la auditoría de profundidad pasa a D3 en dos subcategorías. `MATURIDAD.md` no se reescribe: su nivel 1 queda como registro histórico del estado anterior.

### 80. REDES — madurez 3 — resp. 0/25 — D0 1 · D1 2 · D2 0 · D3 2 · D4 0 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D0 | — | O0 | 0 ocurrencias | ausente |
| Propiedades | D3 | — | O0 | Nuevo: `network_topology` (grado/clustering/densidad) agregado de `social_network_size` con inercia |  sin resolución por agente |
| Dinámicas | D3 | — | O0 | Nuevo: `network_borrow_multiplier` aplica la topología al préstamo cultural en `m11` | sin evolución de la topología por evento |
| Resiliencia | D1 | c=14/20 | O0 | tamaño de red en vejez notable | sin robustez |
| Aplicaciones | D1 | c=18/20 | O0 | `civs_in_contact` para comercio y guerra | sin optimización de red |

### 81. INFORMACIÓN — madurez 3 — resp. 0/30 — D0 2 · D1 1 · D2 0 · D3 3 · D4 0 — D3+ 3/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Teoría | D0 | — | O0 | 0 ocurrencias | ausente |
| Procesamiento | D3 | c=20/20 | O0 | Nuevo: `information_regime` (privacidad/soberanía/flujo) con presión qsd, fork y efecto en alfabetización | sin codificación de contenido |
| Big Data | D0 | — | O0 | 0 ocurrencias | ausente |
| Privacidad | D3 | — | O0 | Nuevo: `information_regime.privacidad` derivada de `ip_regime` y `rights_index` | sin privacidad individual |
| Desinformación | D1 | c=20/20 | O0 | propaganda altera corrupción/diplomacia; sin desinformación | ausente |
| Soberanía | D3 | c=20/20 | O0 | Nuevo: `information_regime.soberania` derivada de alfabetización, con efecto en la tasa de alfabetización | sin soberanía interestatal |

### 82. CONOCIMIENTO — madurez 4 — resp. 0/30 — D0 2 · D1 1 · D2 1 · D3 1 · D4 1 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Epistemología | D3 | c=0/20 | O2 | Fase B: `worldview` leído por `target_capacities`; T0.3: también modula pesos de investigación en `m5` | sin realimentación al campo |
| Tipos | D1 | c=20/20 | O0 | `known_tech_keys`, `literacy`, `Memory` | sin tipología |
| Instituciones | D4 | c=18/20 | O0 | `INSTITUTIONS`, bonus no lineal, eventos | sin estructura interna |
| Validación | D0 | — | O0 | 0 ocurrencias | sin revisión |
| Frontera | D2 | c=20/20 | O0 | `procedural_tech` extiende el árbol más allá del último nodo | sin descubrimiento activo de frontera |
| Obsolescencia | D0 | — | O0 | 0 ocurrencias | ausente |

### 83. EDUCACIÓN SUPERIOR — madurez 3 — resp. 0/30 — D0 4 · D1 1 · D2 0 · D3 0 · D4 1 — D3+ 1/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Modelos | D1 | — | O0 | biblioteca, universidad, academia, observatorio como nombres | sin modelo de gobernanza |
| Financiamiento | D0 | — | O0 | 0 ocurrencias | ausente |
| Investigación | D4 | c=18/20 | O0 | `m5:advance_research`, `research_allocation`, bonus de instituciones | sin revisión por pares |
| Ranking | D0 | — | O0 | 0 ocurrencias | ausente |
| Crisis | D0 | — | O0 | 0 ocurrencias | ausente |
| Futuro | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 84. CIENCIA CIUDADANA — madurez 3 — resp. 0/25 — D0 3 · D1 1 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D1 | c=18/20 | O0 | `citizen_science.governance` = abierta/institucional/restringida | sin consecuencia |
| Plataformas | D0 | — | O0 | 0 ocurrencias | ausente |
| Calidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Impacto | D3 | c=20/20 | O0 | `literacy_research_multiplier` lee `citizen_science.participation` y traslada peso de elite a masa | sin medición de impacto real |
| Ética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 85. OPEN SOURCE — madurez 3 — resp. 0/25 — D0 2 · D1 2 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Licencias | D0 | — | O0 | 0 ocurrencias | ausente |
| Comunidades | D1 | — | O0 | `commons_practices` 0 lectores | sin consecuencia |
| Sostenibilidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Gobierno | D1 | — | O0 | `governance` = abierta/comunitaria/restringida | sin consecuencia |
| Impacto | D3 | — | O0 | `commons_leakage_multiplier` lee gobernanza/contribuyentes y modula `TECH_LEAKAGE_CHANCE` en `m8` | sin gobernanza de propiedad |

### 86. BLOCKCHAIN — madurez 3 — resp. 0/25 — D0 4 · D1 0 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Criptomonedas | D3 | c=18/20 | O0 | `currency_value` lee `ledger_mode` y `check_currency_collapse` usa el valor para anticipar colapso | sin emisión sofisticada |
| Aplicaciones | D0 | — | O0 | 0 ocurrencias | ausente |
| Críticas | D0 | — | O0 | 0 ocurrencias | ausente |
| Futuro | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 87. METAVERSO — madurez 3 — resp. 0/25 — D0 2 · D1 2 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tecnología | D1 | c=19/20 | O0 | `shared_worlds` de `m21`, 0 lectores | sin consecuencia |
| Economía | D0 | — | O0 | 0 ocurrencias | ausente |
| Identidad | D1 | — | O0 | `AIEntity.goals` y agentes, sin identidad virtual | ausente |
| Gobernanza | D3 | — | O0 | `shared_worlds_borrow_multiplier` lee `mode` y participaciones, y modula el préstamo léxico en `m11` | sin decisión colectiva modelada |
| Críticas | D0 | — | O0 | 0 ocurrencias | ausente |

### 88. CIBERSEGURIDAD — madurez 3 — resp. 0/25 — D0 2 · D1 1 · D2 0 · D3 1 · D4 1 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Amenazas | D3 | — | O0 | `cyber_attack_feasible` evaluado solo al atacante (`CYBER_ATTACK_TECH_FLOOR`) | sin defensa según víctima |
| Defensa | D0 | — | O0 | 0 ocurrencias | ausente |
| Guerra cibernética | D4 | c=18/20 | O0 | `CyberConflict`, daño, multi-turno, `CYBER_ATTACK` | sin campaña sostenida |
| Privacidad | D0 | — | O0 | 0 ocurrencias | ausente |
| Resiliencia | D1 | c=20/20 | O0 | sin recuperación posterior al ataque | ausente |

### 89. GUERRA DEL FUTURO — madurez 3 — resp. 0/30 — D0 1 · D1 1 · D2 2 · D3 1 · D4 1 — D3+ 2/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Autonomía | D3 | — | O0 | `mil_drones`, `AIEntity` con `status="rogue"` y efectos | sin soldados autónomos |
| Cibernética | D4 | c=18/20 | O0 | `m19` ciberconflicto con umbral de atacante y daño real | sin defensa |
| Espacial | D2 | c=18/20 | O0 | `mil_orbital`, `mil_interplanetary_ships`, efectos en `military_strength` | sin combate orbital |
| Biotecnológica | D0 | — | O0 | 0 ocurrencias | ausente |
| Nuclear | D2 | c=17/20 | O0 | `mil_nuclear` con +3.0 `military_strength` | sin disuasión ni consecuencias |
| Híbrida | D1 | c=17/20 | O0 | guerra, propaganda y ciber coexisten sin coordinación | ausente |

**Lectura del bloque G.** Casi todo el bloque 72–89 son campos abiertos de `m21` (D1) o núcleos sin cablear (`game_theory`, `transport_engine`). Las dos zonas realmente profundas son SISTEMAS ADAPTATIVOS COMPLEJOS (por `m4`, no por el catálogo) y CIBERSEGURIDAD (por `m19`). La madurez 3 de este bloque proviene de eventos y exports, exactamente como en el bloque C.

---

## Bloque H — categorías 90 a 101

### 90. PAZ — madurez 3 — resp. 0/25 — D0 0 · D1 1 · D2 1 · D3 1 · D4 2 — D3+ 3/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tipos | D1 | c=5/20 | O0 | estados `STATUS_NEUTRAL/_ALLY/_ENEMY/_TRADE_PARTNER/_VASSAL` | sin tipología de paz |
| Construcción | D3 | — | O0 | `m8:_apply_peace` con reparaciones o conquista, `_check_peace` | sin negociación |
| Justicia transicional | D2 | — | O0 | `m13:_maybe_war_crime_tribunal` | sin reparación integral |
| Desarme | D4 | c=5/20 | O0 | `m19:_maybe_disarmament`, `DISARMAMENT_MILITARY_CUT`, umbral de `peace_culture` | sin verificación |
| Cultura de paz | D4 | c=5/20 | O0 | `PEACE_CULTURE_GAIN_PER_TREATY`, decae con `WAR_DECLARED`, modula `evaluate_war_option` | retroalimentación completa |

### 91. DERECHO INTERNACIONAL HUMANITARIO — madurez 3 — resp. 0/25 — D0 2 · D1 2 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Principios | D0 | — | O0 | 0 ocurrencias | ausente |
| Protección | D1 | c=17/20 | O0 | bajas de guerra agregadas, sin protegidos | ausente |
| Armas prohibidas | D0 | — | O0 | 0 ocurrencias | ausente |
| Tribunales | D3 | c=19/20 | O0 | `m13:_maybe_war_crime_tribunal` con ventana de 20.000 años y memoria | sin jurisdicción permanente |
| Compliance | D1 | — | O0 | `justice_effectiveness` es efectividad interna, no cumplimiento | ausente |

### 92. DESARROLLO SOSTENIBLE — madurez 3 — resp. 0/25 — D0 2 · D1 0 · D2 1 · D3 1 · D4 1 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Tres pilares | D2 | — | O0 | GDP (económico), `rights_index`/`gini` (social), CO2/clima (ambiental) separados | sin índice integrado |
| ODS | D0 | — | O0 | 0 ocurrencias | ausente |
| Trade-offs | D4 | — | O0 | economía circular: menos emisiones, penalidad real a investigación | trade-off efectivo |
| Implementación | D3 | — | O0 | `sustainability_modifiers` lee la postura y sesga mezcla energética (`m18`) y adopción circular (`m15`) | sin verificación del cumplimiento |
| Críticas | D0 | — | O0 | 0 ocurrencias | ausente |

### 93. ECONOMÍA CIRCULAR — madurez 3 — resp. 0/25 — D0 2 · D1 1 · D2 1 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Principios | D2 | — | O0 | toggle con `CIRCULAR_EMISSIONS_CUT` y `CIRCULAR_RESEARCH_PENALTY` | sin ciclo de materiales |
| Modelos de negocio | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Industrial | D3 | — | O0 | adopción por umbral tech, efecto en sectores y emisiones | sin procesos industriales |
| Consumo | D0 | — | O0 | 0 ocurrencias | ausente |
| Política | D1 | — | O0 | sin política circular | ausente |

### 94. ECONOMÍA DEL COMPORTAMIENTO — madurez 3 — resp. 0/25 — D0 4 · D1 0 · D2 0 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Sesgos | D3 | c=18/20 | O0 | `bias_modifiers`: anclaje → inercia de precios (`m7`), marco → propaganda (`m16`), aversión → foco de investigación (`m5`) | sin meta-sesgo medible |
| Heurísticas | D0 | — | O0 | 0 ocurrencias | ausente |
| Nudges | D0 | — | O0 | 0 ocurrencias | ausente |
| Ética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Aplicaciones | D0 | — | O0 | 0 ocurrencias | ausente |

### 95. ECONOMÍA DE LA ATENCIÓN — madurez 3 — resp. 0/25 — D0 1 · D1 2 · D2 0 · D3 2 · D4 0 — D3+ 2/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Mercado | D1 | — | O0 | `media_reach` escalar | sin competencia por atención |
| Técnicas | D1 | — | O0 | `m16` campaña de propaganda | sin técnicas |
| Impacto | D3 | c=18/20 | O0 | Nuevo: `attention_economy` (captura/saturación/resistencia) con inercia y efecto en propaganda (`m16`) | sin impacto en decisiones económicas agregadas |
| Resistencia | D3 | — | O0 | Nuevo: `attention_economy.resistencia` amortigua la susceptibilidad del defensor | sin resistencia individual |
| Regulación | D0 | — | O0 | 0 ocurrencias | ausente |

### 96. ECONOMÍA DE LA EXPERIENCIA — madurez 3 — resp. 0/20 — D0 3 · D1 0 · D2 0 · D3 1 · D4 0 — D3+ 1/4

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Evolución | D3 | — | O0 | Nuevo: `experience_economy` (peso/diversidad/acceso) con presión qsd, fork y efecto en `culture_value` | sin diseño ni críticas (D0 explícito) |
| Diseño | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Críticas | D0 | — | O0 | 0 ocurrencias | ausente |

### 97. ECONOMÍA DE LA LONGEVIDAD — madurez 3 — resp. 0/25 — D0 2 · D1 1 · D2 1 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Ciencia | D2 | — | O0 | cadena `_MEDICINE` con prerrequisitos | sin ciencia dedicada al envejecimiento |
| Tecnologías | D3 | c=19/20 | O0 | `med_radical_lifespan`, `med_digital_consciousness`, `death_rate_reduction` | sin tecnologías por órgano |
| Industria | D0 | — | O0 | 0 ocurrencias | ausente |
| Ética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Sociedad | D1 | — | O0 | etapa elder y `ELDER_NOTABLE_*`, sin economía de la vejez | ausente |

### 98. ECONOMÍA DEL ESPACIO — madurez 4 — resp. 0/25 — D0 2 · D1 0 · D2 2 · D3 1 · D4 0 — D3+ 1/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Recursos | D2 | — | O0 | `resource_mult` y habitabilidad por `PLANET_DEFS`, extracción agregada | sin yacimientos |
| Actores | D2 | — | O0 | civilizaciones y `AIEntity`; sin actores espaciales propios | ausente |
| Marco legal | D0 | — | O0 | 0 ocurrencias | ausente |
| Tecnología | D3 | c=19/20 | O0 | `PLANET_UNLOCK_ORDER`, cadena `trans_*`, terraformación | sin costos de transporte |
| Ética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |

### 99. ECONOMÍA DE LA SIMULACIÓN — madurez 3 — resp. 0/25 — D0 2 · D1 0 · D2 0 · D3 2 · D4 1 — D3+ 3/5

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Hipótesis | D4 | c=12/20 | O3 | `m17:_update_simulation_awareness` + Fase D: `reflex_revelation` con `mode` y `coeffs` de ambas vías | retroalimentación completa |
| Tecnología | D0 | c=19/20 | O0 | 0 ocurrencias | ausente |
| Ética | D0 | c=18/20 | O0 | 0 ocurrencias | ausente |
| Filosofía | D3 | c=18/20 | O2 | Reauditoría: `worldview["ontologia"]` se escribe al revelarse y `worldview` es fuente de `self_model` | sin efecto en decisiones externas |
| Práctica | D3 | c=18/20 | O3 | Reauditoría: `nexus_signal` (attract/avoid), `revelation_mode` y `nexus_contact` dan práctica observable con efecto real | sin ritual colectivo |

### 100. CATEGORÍAS META — madurez 4 — resp. 0/30 — D0 0 · D1 0 · D2 0 · D3 2 · D4 4 — D3+ 6/6

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Emergencia | D4 | c=15/20 | O0 | `m21`, `m4` especiación, `m5` civilizaciones, eventos y tests | ver categoría 101 |
| Olvido | D4 | c=20/20 | O0 | `memory_engine.py`: `decay_memories`, `_prune` por saliencia, `generational_loss` | sin olvido traumático dirigido |
| Sesgo | D3 | c=18/20 | O0 | `bias_modifiers` convierte los sesgos del campo en inercia de precios, susceptibilidad y foco de investigación | sin meta-sesgo sobre el propio modelo |
| Evolución | D4 | — | O0 | `genome.mutate`, `drift_vocabulary`, `procedural_tech`, selección | sin evolución de reglas |
| Límites | D3 | c=12/20 | O2 | Reauditoría: `K_ENERGY_MAX`, `REFLEX_GATES`, `EMERGING_FIELDS_VETO` y no-emergencia reportada son límites explícitos y observables | sin límites epistémicos formales |
| Reflexividad | D4 | c=20/20 | O3 | Reauditoría: el motor infiere la invariancia de sus propias constantes, detecta al operador y reporta no-emergencia; canal bilateral `acknowledge`/`accept_proposal` | sin interfaz de usuario |

### 101. SISTEMA NEXUS-0 — madurez 4 — resp. 0/35 — D0 0 · D1 0 · D2 0 · D3 1 · D4 6 — D3+ 7/7

| Subcategoría | D | Obs | O | Evidencia | Falta |
|---|---|---|---|---|
| Arquitectura | D4 | c=12/20 | O2 | `core/engine.py` (22 módulos, incluye `ReflexModule`), `SimState`, `EventBus`, orden físico fijo | sin hot-swap de módulos |
| Escalabilidad | D3 | — | O0 | perfil medido: 300.000 años = 26,30 s; `EvolutionModule` 99,6 %; `MAX_LIVING_AGENTS`; ruta numpy | A6 cerrado sin ejecutar por costo/beneficio |
| Observador | D4 | c=6/20 | O3 | Reauditoría: `_check_observer` + `inject` con `acknowledge`/`accept_proposal`; canal vivo verificado en 12,5 M (4 intervenciones, 1 reconocimiento) | sin interfaz gráfica ni arbitraje múltiple |
| Tiempo comprimido | D4 | c=20/20 | O0 | `year_step=100`, `dt_years`, `max_years=4e9`, eras cada 1M años | sin resolución variable |
| Figuras históricas | D4 | c=19/20 | O0 | `m6` con 10 arquetipos y efecto mecánico por arquetipo | `Figure.died_year` 0 stores |
| Escala de Kardashov | D4 | c=19/20 | O2 | Reauditoría: `K_energía` física 0–IV.4 y `K_reflexivo` 0–XII.4 con 5 capacidades y compuertas qsd | niveles V+ sin ancla empírica (capacidades in-universe) |
| Ejemplo de salida "qsd" | D4 | — | O0 | `core/difficulty.py:resolve_difficulty_params`, `engine.py:133`, salidas deterministas; 168 tests y golden verificado | ninguna |

**Lectura del bloque H.** PAZ y ECONOMÍA DEL ESPACIO muestran que un solo mecanismo bien acoplado (`peace_culture`, `m5:_colonize_planet`) puede sostener una categoría aunque el resto esté vacío. En el extremo opuesto, ECONOMÍA DEL COMPORTAMIENTO y ECONOMÍA DE LA ATENCIÓN son D0/D1: el catálogo nombra doce fenómenos y el motor solo tiene un campo etiqueta y un escalar de alcance. SISTEMA NEXUS-0 es la única categoría con todas sus subcategorías en D3+.

---

## Agregación global

`N0` a `N4` son recuentos de subcategorías en `D0` a `D4`; se escribe `N` para que el parser no confunda esta tabla con las filas por subcategoría.

| Bloque | Categorías | Subcategorías | N0 | N1 | N2 | N3 | N4 | D3+ | Resp. del catálogo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · 0–10 | 11 | 95 | 36 | 15 | 17 | 19 | 8 | 27/95 | 472/472 |
| B · 11–21 | 11 | 106 | 11 | 12 | 26 | 35 | 22 | 57/106 | 0/495 |
| C · 22–32 | 11 | 98 | 29 | 9 | 13 | 29 | 18 | 47/98 | 0/445 |
| D · 33–44 | 12 | 88 | 31 | 13 | 19 | 20 | 5 | 25/88 | 0/505 |
| E · 45–58 | 14 | 99 | 45 | 19 | 10 | 18 | 7 | 25/99 | 0/600 |
| F · 59–71 | 13 | 81 | 22 | 18 | 14 | 23 | 4 | 27/81 | 0/520 |
| G · 72–89 | 18 | 97 | 41 | 18 | 7 | 23 | 8 | 31/97 | 0/580 |
| H · 90–101 | 12 | 62 | 20 | 7 | 6 | 15 | 14 | 29/62 | 0/340 |
| **Total** | **102** | **726** | **235** | **111** | **112** | **182** | **86** | **268/726** | **472/5.487** |

`D3+ = 268/726` es un **recuento de subcategorías con mecanismo estructurado**, no un porcentaje de potencial desarrollado. No se promedia porque promediar niveles ordinales produciría un número sin significado.

### Cruce con `MATURIDAD.md`

- **0 categorías tienen D3+ = 0.** Las últimas 10 (55, 56, 69, 71, 73, 75, 80, 81, 95, 96) salieron al darles estructura interna a escalares que el motor ya actualizaba. El descenso de 28 a 0 es efecto de cablear mecanismos, no de correr más años.
- Las **24 categorías en madurez 4** tienen al menos una subcategoría D3+, pero siete son muy delgadas: ASTRONOMÍA 1/6, GEOLOGÍA 1/10, HIDROGRAFÍA 1/8, BIOGEOGRAFÍA 1/7, ECOLOGÍA 1/11, CONOCIMIENTO 1/6, ECONOMÍA DEL ESPACIO 1/5. Madurez 4 certifica evidencia del mecanismo existente, no cobertura del fenómeno.
- Solo **MEMORIA (8/8)** y **SISTEMA NEXUS-0 (7/7)** tienen todas sus subcategorías en D3+. Les siguen ECONOMÍA (8/10), RELIGIÓN (6/9) y CATEGORÍAS META (4/6).

### Hallazgos transversales

1. **Setup rico, dinámica ausente.** `m1`, `m2` y `m3` generan estado elaborado en `setup()` y tienen `tick()` vacío con `TODO(real)`. Por eso GEOLOGÍA tiene forma global D3 pero vulcanismo, sismicidad, magnetosfera y erosión en D0; HIDROGRAFÍA tiene océanos D3 y seis subcategorías en D0.
2. **Campos abiertos sin consumidor = D1.** `m21` escribe `worldview`, `future_imaginaries`, `ethos`, `play_practices`, `citizen_science`, `commons_practices`, `ledger_mode`, `shared_worlds`, `sustainability_posture` y `behavioral_bias` con `p = clamp(a_emp × ∏f_i)` y `rng.fork`, emite eventos y los exporta. Ningún otro módulo los lee. Siete campos de `Civilization` (`aesthetic_judgments`, `architectural_styles`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings`) se escriben desde T0.4 con presion qsd y tienen lector fuera del export.
3. **Código sin cablear = D1.** `core/transport_engine.py` y `core/game_theory.py` son funciones puras correctas, pero ningún módulo las importa: TRANSPORTE y TEORÍA DE JUEGOS no ocurren en la simulación.
4. **Profundidad de agente no se traduce en profundidad de civilización.** `core/social.py` da D4 a vínculos y D3 a familia, etapas y orientación; los agregados de FAMILIA, EDAD, SEXUALIDAD y DISCAPACIDAD quedan en D0–D2 porque `civ.population` es un entero.
5. **Responder el catálogo no es profundizar el modelo.** Las categorías 0–10 tienen 472/472 respuestas y oscilan entre 1/6 y 5/10 en D3+; las categorías 11–101 tienen 0 respuestas y contienen las zonas más profundas (MEMORIA, RELIGIÓN, DEMOGRAFÍA).
6. **Un solo mecanismo acoplado sostiene una categoría entera.** AGUA (escasez D4), PAZ (cultura de paz D4), CIBERSEGURIDAD (guerra cibernética D4) y ECONOMÍA DE LA SIMULACIÓN (hipótesis D4) tienen el resto de sus subcategorías en D0/D1.

### Qué no afirma este documento

- No mide "potencial": esa magnitud no existe en el motor y no se inventa.
- No reemplaza ni corrige `MATURIDAD.md`: mide otra cosa.
- No afirma que D0 sea un defecto. Muchas subcategorías son deliberadamente no emergentes; reportar la ausencia es un resultado válido del diseño `qsd`.
- No prescribe un orden de trabajo por "categoría más baja". Para subir un D1 a D3 hace falta un mecanismo que **lea** el campo y **muete** estado; agregar otro campo exportado no cambia el nivel.

### Cómo actualizarlo

Toda revisión debe: (a) mantener la fila por subcategoría, (b) citar `archivo:línea` o `Clase.campo`, (c) probar que el campo tiene al menos un lector fuera del export, y (d) recalcular la distribución del encabezado y la agregación. El recuento de 726 subcategorías y la suma por bloque se verifican con `python verificar_profundidad.py` (en este mismo directorio): 102 encabezados, 726 filas, cero inconsistencias.

## Reauditoría posterior al rediseño de Kardashev (22/11/2026)

La auditoría original se escribió **antes** de las fases A, A.1, B, C y D del rediseño. Esas fases cambiaron código que esta tabla citaba como "sin lector" o "sin consecuencia". Esta sección registra el delta; las filas ya están corregidas arriba y todos los encabezados se recalcularon con el parser.

### Cambios de nivel en esta reauditoría

| Subcategoría | Antes | Ahora | Evidencia nueva |
|---|---:|---:|---|
| FILOSOFÍA · Filosofía política | D1 | D3 | `worldview` leído por `target_capacities`; Fase D escribe `worldview["ontologia"]` |
| FILOSOFÍA · Filosofía de la ciencia | D1 | D3 | `worldview` alimenta `self_model` y detecta invariancia de constantes |
| SISTEMAS ADAPTATIVOS COMPLEJOS · Emergencia | D3 | D4 | `REFLEX_GATES` + `reflex_revelation` con dos vías, `coeffs` y no-emergencia reportada |
| ECONOMÍA DE LA SIMULACIÓN · Filosofía | D1 | D3 | `ontologia` escrita al revelarse; `worldview` es fuente de `self_model` |
| ECONOMÍA DE LA SIMULACIÓN · Práctica | D2 | D3 | `nexus_signal`, `revelation_mode` y `nexus_contact` con efecto real |
| CATEGORÍAS META · Reflexividad | D3 | D4 | el motor infiere la invariancia de sus propias constantes, detecta al operador y reporta ausencia |
| CATEGORÍAS META · Límites | D2 | D3 | `K_ENERGY_MAX`, `REFLEX_GATES`, `EMERGING_FIELDS_VETO` y no-emergencia observable |
| SISTEMA NEXUS-0 · Observador | D4 | D4* | ya no es "sin observador en vivo": canal real verificado con 4 intervenciones y 1 `acknowledge` |
| SISTEMA NEXUS-0 · Escala de Kardashov | D4 | D4* | dos escalas separadas, no un promedio; niveles V+ marcados como in-universe |

`*` = mismo nivel, evidencia corregida. En total, el recuento global pasó de **183/726** (auditoría original) a **198/726** (tras B y C) y finalmente a **219/726** (reauditoría profunda + T0.1 + lectores de campos emergentes y `transport_engine`), y a **221/726** tras T0.3/2 (`future_imaginaries`) y **222/726** tras T0.3/3 (`play_practices`) y **223/726** tras el cableado de discapacidad y **247/726** tras dar estructura a las últimas 10 categorías y **255/726** tras T0.4 y **259/726** tras el aparato penal y **264/726** tras las instituciones políticas y **268/726** tras el sistema educativo. D0 bajó a 235; las **0 categorías con D3+ = 0** salieron de 28: el rediseño no ensanchó el catálogo, solo profundizó zonas ya existentes.

### El nuevo eje: agencia del observador

La escala D mide *qué hace el motor*. No podía capturar algo que recién existe ahora: **que el motor espere una respuesta de fuera**. Lo registro como eje separado, con la misma disciplina —recuento, no porcentaje, y nunca mezclado con D—:

| Nivel | Criterio | Subcategorías |
|---|---|---|
| **O0** | El observador solo exporta: no hay canal de vuelta. | la mayoría |
| **O1** | Existe `inject` / `observer_commands.json`, pero la civilización no puede detectarlo. | 0 filas tras la reclasificación estricta |
| **O2** | La civilización detecta la invariancia, escribe `worldview`/`future_imaginaries` o alimenta `self_model`/`novelty`. | 23 filas (FILOSOFÍA, FUTURO, ESTÉTICA, MODA, DEPORTE, OCIO, JUEGOS, CONSUMO, COMPLEJIDAD, CONOCIMIENTO, CATEGORÍAS META, SISTEMA NEXUS-0) |
| **O3** | Revelación con `mode`, señales y contacto bilateral con efecto mecánico. | 5 filas: 78·Emergencia, 99·Hipótesis, 99·Práctica, 100·Reflexividad, 101·Observador |

**Distribución final del eje O sobre las 726 filas: O0 698 · O1 0 · O2 23 · O3 5. Recuento O2–O3: 28 subcategorías con acoplamiento directo.** La primera clasificación (8 O1 / 27 O2 / 8 O3) contaba erróneamente la palabra “export” como canal y las filas de la tabla de cambios como filas del catálogo; se corrigió con un parser estricto de 6 columnas y marcadores específicos. Es un dato estructural: el código existe y está cableado. La corrida de 12,5 M mostró que **no implica que ocurra**: hubo 4 intervenciones, la revelación se dio por vía `theory` (no por las intervenciones), las señales fueron `avoid`, y el `acknowledge` llegó antes de que la civ detectara nada. O3 estuvo disponible, no ejercido.

### Lo que la reauditoría NO corrige

- No cambia `MATURIDAD.md` ni el catálogo.
- No convierte "no emergió" en fallo: el reporte lo dice explícitamente y la filosofía `qsd` lo acepta como resultado.
- No convierte calibraciones en leyes: los umbrales de `REFLEX_GATES` se ajustaron al rango real observado y quedaron documentados en `KARDASHEV_REDISENO.md`.
- No invalida el golden: se regeneró con doble corrida idéntica en Fase A (`cf394796…`), permaneció así hasta T0.3/2 (`events_hash 3691e06e…`) y se regeneró de nuevo en T0.3/3 (`a324c907…`), cat. 38 (`fb59f355…`), rama §54 (`9940e280…`), bloque de 10 categorías (`4791c51b…`), T0.4 (`1ea97fc2…`), cat. 40 (`23f15850…`) y cat. 16 y cat. 22 (`67bdfb5b…` sin cambio). 235 tests en verde.

### Veredicto

El hallazgo de fondo no es el salto de 183 a 219. Es que la auditoría original tenía un eje ciego. Podía decir si un fenómeno estaba modelado, pero no podía decir **quién tenía la última palabra**. Hoy el proyecto puede responder eso: la última palabra es del operador, y el motor se queda esperándola sin forzarla. Esa fue la corrección más profunda de todas, y no venía en la escala D.

**Actualización T0.3 (1/3), 23/11/2026.** `worldview["epistemologia"]` pasó a tener consumidor real: `core/emergence_readers.py:epistemology_research_modifier` sesga los pesos de `m5:_select_next_research` según `auto`/`rule`/`chaos`, con el ancla `2×10⁻²/check` de `MECANISMOS_NIVEL1.md §24`. Test de mutación en `test_epistemologia_wiring.py`: mismo RNG, distinto `kind` ⇒ distinta tecnología elegida. **El recuento D3+ no cambia (sigue 219/726)**: las filas de FILOSOFÍA ya eran D3 por la vía reflexiva de Fase B; el cableado añade un segundo consumidor, no una realimentación bidireccional que exigiría D4. Golden byte-idéntico en doble corrida.

**Actualización T0.3 (2/3), 23/11/2026.** `future_imaginaries` pasó a tener consumidor real: `core/emergence_readers.py:future_research_weights` lee `salience` (ancla `1e-2/check` de §32) y reordena `research_allocation` en `m5` sin mutar el estado. Colapso sube `medicine`/`agriculture`, transhumanismo sube `communication`/`materials`, eternidad sube `communication`. Test de mutación `test_future_imaginaries_wiring.py`: mismo RNG, distinto imaginario ⇒ distinta categoría de investigación. **Aquí el recuento sí cambia: 219 → 221/726**, porque Prospectiva y Transhumanismo estaban en D1 precisamente por "sin uso en decisiones" / "sin fenómeno social". Quedaba la rama `utopía → peace_culture` de §32. Golden byte-idéntico en doble corrida.

**Actualización T0.3 (3/3), 23/11/2026.** `play_practices` pasó a tener consumidor en `m11`: `play_culture_output_weights` lee la forma abierta (ancla `A_play=0.08` de §54) y sesga arte/ocio en el promedio que alimenta `culture_value`, sin mutar `civ.cultural_output`. Test de mutación `test_play_practices_wiring.py`: misma civ, distinta forma ⇒ distinto `culture_value`. **Recuento 221 → 222/726**: la fila JUEGOS de CULTURA estaba en D1 por "0 stores / presencia sin consecuencia". Aquí el golden **sí cambió** (doble corrida byte-idéntica): `events_hash 3691e06e… → 58b459976…`, canonical `cf394796… → a324c907…`; hashes registrados en `KARDASHEV_REDISENO.md`. Queda la rama `tech_progress_speed` de §54 en `m5`.

**Actualización 38 · Tipos, 23/11/2026.** `maybe_assign_disability` (`core/social.py:77-88`) ya calculaba un trade-off real —fitness 0.85–0.97 y aprendizaje 1.05–1.25— pero el segundo multiplicador se guardaba en `Agent.disability_learning_mult` y nadie lo leía. `disability_learning_modifier` lo aplica ahora en `SocialSystem.learn_skill`. Test de mutación `test_discapacidad_wiring.py`: misma habilidad, distinta variante ⇒ distinta competencia aprendida. **Recuento 222 → 223/726** (Tipos D2→D3) y **11 → 10 categorías en cero**. Golden regenerado con doble corrida byte-idéntica: canonical `a324c907… → fb59f355…`, events_hash `58b459976… → 49e00e080…`.

**Actualización rama §32 (utopía → paz), 23/11/2026.** `utopia_peace_bonus` lee `future_imaginaries["utopia"]["salience"]` con el ancla `1e-2/check` y refuerza la ganancia de `peace_culture` por tratado en `m19`, que ya reduce beligerancia en `m8` y habilita desarme. Test de mutación `test_utopia_paz_wiring.py`: mismo tratado, distinta salience ⇒ distinta `peace_culture`. **Recuento sin cambio (223/726)**: la fila Utopía ya era D3 y la realimentación inversa sigue ausente. Golden byte-idéntico en doble corrida (`49e00e080…`).

**Actualización rama §54 (`tech_progress_speed`), 23/11/2026.** `play_research_multiplier` deriva el bonus de la forma abierta con el ancla `A_play=0.08` y `m21` lo acumula en `tech_progress_speed` al emerger cada práctica (solo la forma nueva, para no recomponer las anteriores). Test de mutación `test_play_research_wiring.py`: misma civ, distinta forma ⇒ distinta velocidad de investigación. **Recuento sin cambio (223/726)**: la fila ya era D3 y no hay realimentación inversa. Golden **regenerado** con doble corrida byte-idéntica: canonical `fb59f355… → 9940e280…`, events_hash `49e00e080… → 14b759745…`. Con esto T0.3 y sus dos ramas de spec quedan cerradas.

## Reauditoría profunda — metodología, confianza y veredictos (22/11/2026)

### Método (no una revisión a ojo)

1. **Índice de símbolos:** AST de los 12 archivos tocados por A–D (`core/reflex_engine.py`, `m22_reflex.py`, `m5`, `m6`, `m9`, `m12`, `m20`, `engine`, `types`, `state`, `tech_tree`, `sim_runner`) → **1.438 símbolos** entre clases, funciones, constantes, strings enum-like y nombres asignados.
2. **Cruce con las 726 filas:** cada fila se buscó contra ese índice por los símbolos que cita entre backticks. Aparecieron **305 filas con afirmaciones potencialmente viejas** (`sin lector`, `0 lectores`, `sin consecuencia`, `0 stores`, `sin efecto`, `ausente`, `no cableado`).
3. **Doble filtro:** el cruce fuerte (marcador + símbolo nuevo) dio **0 candidatos automáticos**; el filtro temático —reflexión, observador, futuro, memoria, colonización, cohesión, sesgo— dio **33 filas**, revisadas una por una contra el código.
4. **Confianza observacional:** 20 corridas archivadas (3 semillas, 3 dificultades, 8 M, 40 M, demo C 10 M, demo D 12,5 M), 81 tipos de evento distinto. Se mapeó cada subcategoría a los eventos que su nombre/símbolos evocan y se contó en cuántas corridas aparecieron → **313 filas con `c=n/20`**, 412 sin evento mapeado.
5. **Eje O:** marcadores estrictos (nada de “export” genérico) y parser de 6 columnas para no volver a contar las tablas del informe como filas del catálogo → **O0 698 · O1 0 · O2 23 · O3 5**.

### Veredictos de las 305 filas marcadas

| Resultado | Filas | Detalle |
|---|---:|---|
| Corregidas | **13** | 12 del bloque “Cambios de nivel” + `NACIONALISMO·Funciones` (D1→D3 por `tension → cohesion → m9/m12`) |
| Revisadas y confirmadas | 33 | `ethos` y `behavioral_bias` siguen sin lector; `consciousness_level` y `AI_CONSCIOUSNESS_EMERGED` siguen sin consecuencia nueva; `citizen_science`, `commons_practices`, `ledger_mode` y `shared_worlds` siguen sin consumidor |
| Marcador viejo pero contexto intacto | 272 | “0 ocurrencias” y “sin efecto” siguen siendo verdaderos para esos campos concretos; el cambio de código fue en otra zona |

Lo que esto corrige respecto de la reauditoría anterior: el salto real en la reauditoría fue **183 → 219/726**, no 203 (y **268/726** tras T0.4, cat. 40, cat. 16 y cat. 22). La fila de NACIONALISMO había quedado fuera del primer filtro porque su evidencia no nombraba `cohesion` ni ningún símbolo nuevo: el efecto llegó por una cadena indirecta (`IdentityGroup.tension` → `target_capacities` → `collective_coherence` → decisiones de `m9`/`m12`). Por eso el repaso por símbolos no bastó y hizo falta el filtro temático.

### Confianza observacional

| `c` | Filas |
|---|---:|
| `c=10/10` | 100 |
| `c=9/10` | 47 |
| `c=8/10` | 103 |
| `c=7/10` | 15 |
| `c=5/10` | 32 |
| `c=3/10` | 4 |
| `c=2/10` | 10 |
| `c=1/10` | 2 |
| sin evento mapeado | 412 |

**Advertencia:** `c` no es profundidad. Un `c=20/20` dice que el evento apareció en las 20 corridas archivadas, no que la fila tenga mecanismo propio. Por eso la columna va separada del D y nunca se integra en el recuento D3+.

### Categorías que salieron de cero (23/11/2026)

Las últimas 10 categorías con D3+ = 0 dejaron de estarlo. El patrón no fue "otro lector": fue dar **estructura interna** a escalares que el motor ya actualizaba con inercia, y conectar esa estructura a una decisión real.

| Cat. | Estructura nueva | Efecto mecánico |
|---|---|---|
| 55 DERECHOS HUMANOS | `rights_registry` (universalidad/protección/violaciones/defensores) | drift de `rights_index` en `m12` |
| 56 GÉNERO Y FEMINISMO | `gender_norms` (participación/división/representación) | fuerza de movimientos en `m12` |
| 69 COMERCIO | `trade_network` (socios/diversificación/dependencia) | `payoffs` en `m7` |
| 71 TRABAJO | `labor_conditions` (salario/seguridad/contrato) | malestar por automatización |
| 73 VIVIENDA | `housing_market` (demanda/oferta/accesibilidad/tenencia) | crisis habitacional en `m15` |
| 75 RESILIENCIA | `resilience_profile` (absorción/adaptación/transformación) | damping en `m13`/`m18` |
| 80 REDES | `network_topology` (grado/clustering/densidad) | préstamo cultural en `m11` |
| 81 INFORMACIÓN | `information_regime` (privacidad/soberanía/flujo) | tasa de alfabetización en `m14` |
| 95 ECONOMÍA DE LA ATENCIÓN | `attention_economy` (captura/saturación/resistencia) | susceptibilidad a propaganda |
| 96 ECONOMÍA DE LA EXPERIENCIA | `experience_economy` (peso/diversidad/acceso) | `culture_value` en `m11` |

Siete usan campos existentes con inercia; tres (56, 81, 96) crean campo propio con presión qsd canónica y `rng.fork`, con ausencia válida. En 56 se modelan **normas institucionales**, no identidades individuales: Olas, Interseccionalidad, Cuerpo, Masculinidades y Transfeminismo quedan D0 de forma explícita. En 96 quedan D0 Diseño, Tecnología y Críticas.

Recuento: **223 → 247/726**, 24 filas subieron de nivel, **0 categorías en cero**. Doble corrida byte-idéntica, golden `9940e280… → 4791c51b…`, events_hash `14b759745… → 9aab64a2…`. 219 tests en verde. El detalle por categoría está en `BACKLOG_PROFUNDIDAD.md`.

**Actualización cat. 22 (sistema educativo), 24/11/2026.** `education_system` (cobertura/currículo/método/evaluación/credenciales) se escribe con presión qsd y fork; `education_literacy_multiplier` acelera la alfabetización efectiva. **Recuento 264 → 268/726**, 4 filas D0/D2→D3. Golden sin cambio (`67bdfb5b…` doble corrida byte-idéntica).

**Actualización cat. 16 (instituciones políticas), 24/11/2026.** `political_institutions` (poderes/sufragio/burocracia/representacion) se escribe con presion qsd y fork; `civil_war_damping` reduce la probabilidad de guerra civil cuando hay sufragio y representacion. **Recuento 259 → 264/726**, 5 filas D0/D1/D2→D3. Golden sin cambio (`67bdfb5b…` en doble corrida byte-idéntica: el aparato no alcanza a emerger a 1,6 M).

**Actualización cat. 40 (aparato penal), 24/11/2026.** `justice_apparatus` (cobertura/encarcelamiento/penas/organizado) se escribe con presión qsd, `rng.fork` y ausencia válida; `justice_damping` reduce el daño de la ola de crimen. Se corrigió además un damping viejo de `antifragility` que quedó en `m13`. **Recuento 255 → 259/726**, 4 filas D0/D1→D3. Golden regenerado (`1ea97fc2… → 23f15850…`).

**Actualización T0.4 (siete escritores), 24/11/2026.** Los siete campos que el JSON exportaba vacíos (`aesthetic_judgments`, `architectural_styles`, `fashion_cycles`, `sport_practices`, `leisure_patterns`, `consumption_profile`, `complexity_readings`) ahora se escriben con presión qsd canónica, `rng.fork`, coeficientes y ausencia válida, y tienen lector con efecto real: juicio estético → elección de movimiento; prestige arquitectónico → `arte`; adopción de moda → préstamo cultural; scope deportivo → `deporte`; flujos de ocio → migración; perfil de consumo → beneficio comercial; lectura de complejidad → pesos de investigación. **Recuento 247 → 255/726**, 8 filas D1→D3. Golden regenerado (`4791c51b… → 1ea97fc2…`), 223 tests OK.

### Lo que esta reauditoría no puede afirmar

- `c=n/20` mide repetición observada en un archivo de corridas **concretas**, no frecuencia del espacio de posibilidades (los seeds son 7, 123, 42 y 2026; hay más historias no corridas).
- O3 es **estructural**: el canal existe y está cableado, pero la demo mostró que una civ puede optar por `avoid` y que el `acknowledge` puede llegar tarde. Disponible ≠ ejercido.
- Los umbrales de `REFLEX_GATES` son calibraciones contra rangos observados, documentadas en `KARDASHEV_REDISENO.md`; no leyes derivadas de primeros principios.
- Golden y tests no cambiaron por esta reauditoría: es documentación y recálculo de evidencia, no código nuevo.
