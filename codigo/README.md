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
- **Humedad**: proxy simple precipitación/capacidad-por-temperatura — texto
  del código aclara que **no** es humedad relativa meteorológica real.
- **Bioma**: árbol de decisión Köppen-simplificado, **exhaustivo** (todo
  combo temp/precip/elevación cae en algo, sin categoría "unknown").
  El umbral de "montaña" es un **percentil sobre la tierra** (top 20%), no
  un valor fijo: un corte absoluto (`h > 0.55`) clasificaba 2 de cada 3
  celdas de tierra como montaña porque la distribución post sea-level +
  boundary stress queda concentrada arriba — bug real encontrado y
  corregido durante la implementación, no hipotético.
- **Promedios ponderados por área** (`cos(lat)`): una celda cerca del polo
  representa mucha menos superficie real que una en el ecuador; promediar
  sin ponderar sobre-pesa los polos.

Verificado en un run de referencia (seed=42, 14 placas): 10.3°C promedio,
578mm/año promedio, los 11 biomas del árbol aparecen (ninguno vacío ni sin
mapear), montaña ≈ 20% de la tierra como target, determinismo intacto.

## Módulo 3 (Vida inicial) — implementación real

Antes: agentes esparcidos con `lat/lon` uniformes al azar por todo el
planeta y profundidad elegida de una lista fija, sin relación con el
terreno real (podía "flotar" a -1000m sobre una celda de 200m de fondo).

Ahora (`core/life_math.py`, funciones puras):

- **Un solo punto de origen**, elegido según la hipótesis en
  `life.origin`, las tres en oscuridad total (por eso el metabolismo
  inicial es siempre quimiosintético — no hay luz para fotosíntesis):
  - `ocean_deep`: cualquier celda del 25% más profundo del océano.
  - `hydrothermal`: además exige estar sobre un borde de placas — los
    respiraderos hidrotermales reales se forman en dorsales oceánicas
    (hipótesis científica real de origen de la vida, Martin & Russell 2007).
  - `mantle`: variante especulativa; como no modelamos geología bajo la
    corteza, se aproxima como el punto oceánico más profundo del planeta
    (documentado como simplificación, no una posición real del manto).
- **Siembra por dispersión**, no uniforme: los agentes se muestrean en un
  disco angular (radio 6°) alrededor del origen — con rechazo si el punto
  cae en tierra — reflejando que la vida nace en un lugar y se esparce,
  no que aparece repartida por todo el planeta a la vez.
- **Profundidad coherente con el terreno**: cada agente se ubica entre la
  superficie y el fondo real de su celda oceánica (`elevación × escala`,
  la misma `ELEV_SCALE_M` que usa el Módulo 2), nunca por debajo del fondo.

Verificado (seed=42, origen `ocean_deep` en 46.8°/-132.5°): 0 de 2000
agentes cayó en tierra, profundidades entre -1m y -2264m, distancia
angular al origen entre 0.2° y 6.1° (el radio configurado) — antes estaban
literalmente por todo el planeta. Confirmado también que `hydrothermal` y
`mantle` producen orígenes geográficamente distintos entre sí.

## Módulo 4 (Evolución) — implementación real

Antes: especiación y extinción eran un sorteo plano cada cierto número de
años, sin relación con ningún genoma ni ambiente real.

Ahora (`core/genome.py` + `modules/m4_evolution.py`):

- **Genoma → fenotipo determinista**: sub-rangos de bytes del genoma (256
  bytes) se decodifican a rasgos (temperatura óptima, tolerancia térmica,
  eficiencia metabólica, umbral de reproducción, dispersión). Mismo
  genoma, mismo fenotipo, siempre.
- **Fitness real**: se mide contra la temperatura **real** de la celda del
  agente (`climate.temperature_map` del Módulo 2), no un número inventado.
- **Energía con consecuencias**: sube con fitness, baja con costo
  metabólico base; si llega a 0, el agente muere. Si supera su umbral de
  reproducción, se reproduce — el hijo hereda el genoma con mutación
  (`config.evolution.mutation_rate_pct`) y se ubica cerca del padre según
  su propio rasgo de dispersión (no salta al azar por el planeta).
- **Especiación real por distancia de Hamming**: si el genoma del hijo se
  aleja del genoma representativo de su especie más que
  `config.evolution.speciation_threshold` bits, funda una especie nueva.
- **Poblaciones contadas, no declaradas**: `Species.population` se
  recalcula contando agentes vivos reales; una especie con 0 agentes vivos
  se marca extinta ese mismo momento (evento `species_extinct`).

**Dos bugs reales encontrados y corregidos durante la implementación** (no
hipotéticos, aparecieron al correrlo):

1. *Fundador desadaptado*: un genoma inicial 100% al azar puede tener una
   temperatura óptima sin ninguna relación con el lugar donde nace. Como
   los 2000 agentes iniciales son casi clones del mismo fundador, ese
   desajuste mataba a **toda la población de una** en el primer paso de
   evolución (LUCA se extinguía a los 19.000 años). Fix: el fundador nace
   sesgado hacia la temperatura real de su punto de origen — biológicamente
   coherente (si algo sobrevive en un lugar, es porque encaja ahí).
2. *Población congelada*: sin mortalidad de fondo, un agente bien adaptado
   nunca muere de hambre. En cuanto la población tocaba el límite de
   reproducción (`MAX_LIVING_AGENTS`), dejaban de nacer agentes nuevos —
   pero tampoco morían los viejos, así que la población se congelaba para
   siempre: cero mutación nueva, cero especiación posible. Fix: mortalidad
   de fondo (`NATURAL_DEATH_PROB`, envejecimiento/depredación/accidente)
   independiente del balance energético, para que haya recambio
   generacional continuo incluso en equilibrio.

**Verificado en una corrida extendida a 15M años** (`stop_at` override,
fuera del demo rápido por defecto): decenas de miles de eventos de
reproducción real acumulados, distancia de Hamming al fundador subiendo de
forma continua, y a partir de ~10.5M años la especiación empieza a
dispararse de verdad — **74 especies emergieron**, con extinciones reales
por population=0 (no un guión), 14 especies vivas al final. Con la config
por defecto (5M años, demo rápido de ~20s) el mundo **no** llega a ese
punto — está documentado así en vez de forzar el default a tardar más;
`stop_at` es la perilla para quien quiera ver la especiación disparar.

**Costo:** con agentes individuales en Python puro, el costo es
`O(pasos_de_evolución × población)`. Un primer intento con 20.000 agentes
y evolución cada 1000 años se colgó (~100M iteraciones). Se ajustó a
`MAX_LIVING_AGENTS=4000` y paso cada 5000 años para que el demo por
defecto siga siendo rápido; `TODO(perf)` marcado en el módulo para
vectorizar con numpy o modelar densidad por celda a escala real (100M
agentes, mismo dilema que el Módulo 1).

## Módulo 5 (Civilizaciones) — implementación real

Antes: la inteligencia emergía con un sorteo plano (15% por especie cada
1M años, sin importar población ni nada más), la población de la
civilización era un número al azar, el gobierno quedaba fijo en "tribal"
para siempre, y nunca se generaba ninguna tecnología (el Kardashev del
Módulo 6 quedaba en 0 por construcción, sin nada que sumar jamás).

Ahora:

- **Elegibilidad real para "despertar"**: una especie puede fundar
  civilización solo si tiene población suficiente
  (`MIN_POP_FOR_INTELLIGENCE=50`) Y existe hace suficiente tiempo
  (`MIN_AGE_FOR_INTELLIGENCE_YEARS=500.000` años) y no está ya ligada a una
  civilización viva.
- **Sorteo ponderado por complejidad cognitiva**: agregué
  `cognitive_complexity` al genoma decodificado (`core/genome.py`, mismo
  mecanismo validado en el Módulo 4 — deriva de un segmento de bytes, muta
  igual que los demás rasgos). Entre las especies elegibles, más
  complejidad = más chance de ser la elegida, pero no está garantizado
  (contingencia histórica real, no determinismo puro).
- **Población inicial derivada de la especie real**: una fracción de la
  población viva de la especie se "organiza", no un número inventado sin
  relación con nada.
- **Crecimiento poblacional y transición de gobierno real**: crecimiento
  logístico con tope blando, y el gobierno cambia según umbrales de
  población reales (tribal → chiefdom → estado → imperio, Tabla H del
  documento de especificación original) — no queda fijo para siempre.
- **Tecnología mínima real**: cada civilización acumula progreso
  tecnológico proporcional a `log(población)` ("cerebro colectivo": más
  gente, más combinaciones de ideas posibles — un proxy real, no un
  incremento fijo), y cada tier desbloqueado genera un registro
  `Technology` con `power_watts` real que el Módulo 6 puede sumar.

**Bug real encontrado y corregido al probarlo**: la primera versión hacía
que la potencia se **duplicara** en cada tier (`2**tier`). A los 556 tiers
alcanzados en la corrida de 5M años por defecto, eso daba ~10²⁷⁶ W — más
energía que la del universo observable — y saturaba el Kardashev casi al
máximo (6.81 de 7.0) casi de inmediato. Fix: crecimiento compuesto suave
(`1.03` por tier, no `2`), que a la misma cantidad de tiers da ~2.7×10¹⁶ W
(del orden de una civilización industrial planetaria real) y un Kardashev
de 0.69 — mucho más creíble, aunque la calibración fina de la fórmula de
Kardashev en sí sigue siendo tarea del Módulo 6.

**Verificado** (config por defecto, 5M años): intelligence emerge en LUCA
a los 500.000 años (población 3990, edad exactamente el mínimo), la
civilización nace como "chiefdom" (815 hab.) y transiciona a "estado"
(5.028 hab., +95.000 años) y luego a "imperio" (100.071 hab., +101.000
años más) — más lento que la historia real (Neolítico → primeros imperios
tomó ~7.700 años), razonable dado que el motor comprime sobre todo los
tiempos evolutivos, no los culturales. 556 tecnologías descubiertas,
Kardashev terminando en 0.69. Determinismo intacto, `render_planet.py`
sigue funcionando sin cambios (no depende de `tick()`).

## Diseño

- **Un solo estado compartido** (`SimState`), mutado por los módulos en
  orden físico: planeta → clima → vida → evolución → civ → figuras.
- **Comunicación desacoplada** vía `EventBus`. Los módulos no se llaman
  entre sí; publican hitos y reaccionan a eventos.
- **RNG determinista** enhebrado por el estado — reproducibilidad real,
  requisito del proyecto.
- **Campos abiertos** (texto libre / dict) para todo lo emergente
  (gobierno, creencia, arquetipo): no encerramos en enums lo que debe surgir.

## Módulo 6 (Figuras y Kardashev) — implementación real

Antes: la detección de figuras era un `TODO(real)` sin implementar (nunca
se creaba ningún `Figure`), y el Kardashev usaba `log10(W)/26` — una
fórmula inventada antes de que ningún módulo generara potencia real, nunca
puesta a prueba con datos reales hasta que el Módulo 5 empezó a alimentarla.

- **Kardashev recalibrado a la escala estándar (Sagan)**: `K = (log10(W) -
  6) / 10` — K=0 en ~1MW (una tribu con fuego), K=1 en ~10¹⁶W (civilización
  industrial planetaria, "Tipo I"), K=2 en ~10²⁶W (potencia estelar
  completa, "Tipo II"). La fórmula anterior daba K≈0.23 con una sola tribu
  de 1000 personas recién empezando — mal calibrada desde el vamos.
- **Figuras derivadas de eventos reales**, no de genoma individual: no
  existen "agentes ciudadanos" de una civilización (la población es un
  número agregado, no una lista de `Agent`), así que a diferencia de los
  Módulos 4 y 5 no hay información genética de la que derivar un
  arquetipo. Primer uso real de `EventBus.on()` en el proyecto (hasta
  ahora solo se emitían eventos, nunca se escuchaban):
  - `CIVILIZATION_BORN` → **fundador**
  - `GOVERNMENT_CHANGED` a imperio → **tirano**; a estado → **legislador**
  - `TECH_DISCOVERED` (3% de probabilidad — no toda mejora incremental
    produce una figura memorable) → **profeta**
  - Chequeo periódico (cada 50.000 años): tecnología alta relativa a la
    población → **sabio**; población grande + gobierno imperio →
    **explorador**
- **Impacto**: proxy real (población o tier del evento que disparó la
  figura), **no** el método de simulación contrafactual (correr dos veces,
  con y sin la figura, y diferenciar) que describe el documento de
  especificación original — eso es un motor de simulación aparte, queda
  `TODO(real)`.

**Verificado** (config por defecto, 5M años): Kardashev termina en **1.20**
(civilización de Tipo I, industrial planetaria) — resultado mucho más
interesante y creíble que el estancamiento cerca del máximo de la fórmula
anterior. 32 figuras emergieron: 1 fundador, 1 legislador, 1 tirano, 19
profetas, 5 sabios, 5 exploradores — los 6 arquetipos aparecen, todos
ligados a transiciones reales de la simulación (no un guión). Determinismo
intacto, `render_planet.py` sigue funcionando.

## Módulo 5 (Civilizaciones) — guerra, colapso y alianza entre civilizaciones

`_civilization_events` estaba vacío (`TODO(real)`). Ahora, cada
`CONFLICT_CHECK_YEARS` (10.000 años, más espaciado que el crecimiento
poblacional que corre cada 1000), compara cada par de civilizaciones vivas:

- **Distancia**: si están a más de `CONTACT_RADIUS_DEG` (40°) de distancia
  angular real (`core/geo.py:angular_distance`, la misma función validada
  en el Módulo 1 para bordes de placa), no interactúan — sin transporte
  avanzado modelado, son mundos que no se tocan.
- **Compatibilidad** (0 a 1): misma creencia pesa la mitad, cercanía de
  nivel tecnológico la otra mitad.
- **Guerra**: probabilidad = `config.civilization.war_probability_pct ×
  (1 − compatibilidad)` — cerca + incompatibles = más riesgo. La más débil
  (población × tecnología) pierde 15-35% de su población, la ganadora
  también paga un costo (3-10%). Si la perdedora cae bajo
  `COLLAPSE_POPULATION_THRESHOLD` (10), colapsa (`CIVILIZATION_COLLAPSED`).
- **Alianza**: probabilidad = `compatibilidad × 0.30` — cerca + compatibles
  = intercambio. Se registran como aliadas mutuas y ambas reciben un
  empujón chico de tecnología (intercambio de conocimiento, no fusión).

**Cómo se validó**: en el demo por defecto (5M años) solo emerge **una**
civilización de forma orgánica — no hay con quién guerrear ni aliarse, así
que el mecanismo es un no-op ahí (confirmado: mismo hash, mismo resultado
que antes de este cambio). Conseguir dos civilizaciones simultáneas de
forma orgánica es raro y caro de forzar en una corrida barata. Se validó
en cambio construyendo escenarios directos (dos `Civilization` armadas a
mano en un `SimState`, llamando `_civilization_events` directo): confirmado
el camino de guerra (población débil cae, evento `conflict` emitido),
colapso (población bajo el umbral marca `extinct_year`, evento
`civilization_collapsed`), alianza (ambas ganan tech, se registran como
aliadas), y que civilizaciones a >40° de distancia angular no generan
ningún evento. TODO(real) que sigue faltando: comercio sin conflicto ni
alianza formal, y colapso por causas internas (catástrofe, inestabilidad
política) sin relación con otra civilización.

## Rendimiento: numpy opcional + eliminar trabajo redundante

Perfilando (no adivinando) dónde se iba el tiempo:

- **Módulo 1 (Planeta)**: el ruido de Perlin escalar explicaba 9.8 de 11.7
  segundos del setup completo (84%) — el cuello de botella real, no la
  búsqueda de placa más cercana como se sospechaba en el `TODO(perf)`
  original. Se agregó `core/noise_np.py`: mismo algoritmo Perlin clásico,
  vectorizado con numpy, usado **solo si numpy está disponible**
  (`try/except ImportError` al importar) — la ruta stdlib pura sigue
  intacta como respaldo, sin cambios. El proyecto sigue arrancando en
  cualquier sesión nueva sin depender de que numpy esté preinstalado.
  **Resultado: 11.7s → 0.97s (~12x), con hash de eventos idéntico** a la
  ruta pura Python (ambas rutas derivan la tabla de permutación del mismo
  algoritmo sobre el mismo `Rng`, así que para esta semilla no solo son
  ambas deterministas — coincidieron bit a bit en las decisiones que
  importan).
- **Módulo 4 (Evolución)**: perfilando el loop de evolución, `decode_traits`
  se llamaba **780.708 veces** en una corrida de 1M años — una vez por
  agente por tick, cuando el genoma de un agente nunca cambia en su vida.
  Fix: `Agent` ahora cachea sus rasgos decodificados al nacer (`Agent.traits`,
  calculado en el Módulo 3 y en `_reproduce` del Módulo 4), no se
  recalculan nunca más. **Resultado: corrida completa de 5M años, 24s →
  11.7s (~2x)**, mismo resultado exacto (Kardashev 1.20, 1151 eventos).
- Extra menor: `hamming_distance_bits` usaba `bin(x).count("1")`
  (conversión a string) por cada byte comparado — reemplazado por una
  tabla de popcount precalculada (256 valores). Mejora marginal en este
  caso (la función solo corre en momentos de reproducción elegible, no en
  cada tick), pero sin downside.

**Verificado en cada paso**: hash de eventos idéntico antes/después de
cada optimización (`0dcd881c220ebbb5caf39c7fe031d2d9`, la config por
defecto), confirmando que son optimizaciones puras — mismo comportamiento,
menos trabajo. La ruta sin numpy se probó explícitamente bloqueando el
import (no solo "no lo instalamos en esta prueba") para confirmar que el
fallback sigue funcionando de verdad, no solo en teoría.

## Próximo paso

**Los 6 módulos tienen lógica real**, incluyendo guerra/alianza/colapso
entre civilizaciones, y el camino más caro (Módulos 1 y 4) ya no es
puro Python sin optimizar. Para acercarse a la escala real (100M agentes
en vez de miles) todavía haría falta repensar el Módulo 4 como un modelo
de densidad poblacional por celda en vez de un objeto `Agent` por
individuo — el caché de rasgos y la tabla de popcount ayudan, pero no
alcanzan para saltar 4-5 órdenes de magnitud de población.
