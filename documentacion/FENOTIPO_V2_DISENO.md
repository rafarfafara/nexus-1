# Fenotipo V2 — pensar qué puede ser (26/11/2026)

## El problema actual

Hoy una especie es `Species.traits` con **8 escalares** (`core/genome.py:65-77`)
y `derive_morphology()` con **3 claves** (`altura`, `contextura`, `coloración`)
en `core/social.py:57-68`. No hay anatomía: no hay patas, alas, órganos
sensoriales, pigmentos, herramientas ni cultura material. Cualquier imagen que
se dibuje hoy sería una interpretación de 8 números, no una visualización de
estado causal.

## Lo que propongo: fenotipo estructurado con efecto real

No es "más campos para la foto". Cada módulo nuevo se escribe con presión qsd
canónica, `rng.fork(salt=...)`, coeficientes en el evento y **ausencia válida**;
y cada módulo **cambia una decisión que el motor ya toma**. Si no cambia nada,
no cuenta como profundidad.

| Módulo | Estado (dict abierto, no enum rígido) | Decisión que afecta |
|---|---|---|
| `body_plan` | segmentos, simetría, tamaño, esqueleto (str abierto) | requerimiento de comida, capacidad de carga, supervivencia a sequía |
| `locomotion` | modo (str abierto: nadar/volar/cavar/trepar/deslizar…), pares de apéndices, superficie, resistencia | `dispersal_deg`, radio de reclamación territorial, éxito de migración climática |
| `sensory` | visión, olfato, oído, ecolocalización, magnetorrecepción (cada uno con rango y fatiga) | radio de contacto entre civilizaciones, detección de depredadores, éxito de espionaje |
| `thermoregulation` | aislamiento, calor metabólico, hibernación | estrés climático (`m18`), consumo de agua/comida, riesgo de extinción |
| `digestivo` | dieta (str abierto), eficiencia, necesidad de agua | competencia por recursos en `m2`/`m3`, capacidad de carga |
| `reproducción` | estrategia, gestación, crías, cuidado parental | tasa de nacimiento, umbral de especiación (`m4`) |
| `señalización` | bandas de pigmento (dict abierto), estructuras de despliegue, rango vocal | cohesión social, difusión de creencias, alianzas, elección de pareja |
| `manipulación` | destreza de apéndices, capacidad de herramienta | velocidad de investigación (`m5`) y qué categorías de tecnología son alcanzables |
| `neurología` | tamaño cerebral, tipo de cognición (str abierto), memoria | `cognitive_complexity`, `consciousness_level`, novelty reflexiva |
| `simbiosis` | microbioma (dict abierto) | eficiencia metabólica, resistencia a enfermedad |

## Cultura material de la civilización

Derivada de `species.phenotype` + tecnología + bioma, también con efecto:

- **herramientas** → velocidad de investigación,
- **vivienda/abrigo** → mortalidad climática,
- **transporte** → radio de contacto,
- **motivos artísticos** → convergencia cultural (`m11`),
- **vestimenta/pigmento** → señalización diplomática.

## Cómo se vería una imagen (sin inventar)

Cada rasgo visible del dibujo debe corresponder a un campo con efecto:

| En la imagen | Campo que lo produce |
|---|---|
| longitud y número de segmentos | `body_plan.segmentos` |
| forma y número de apéndices | `locomotion.modo` / `pares` |
| ojos, orejas, órganos | `sensory.*` |
| color y patrón | `señalización.bandas_pigmento` |
| contextura | `body_plan.tamaño` + `metabolic_efficiency` |
| herramientas/abrigo al fondo | `cultura_material.*` |
| bioma de fondo | planeta real de la civilización |

Resultado: la imagen es una **visualización de estado causal**, no arte decorativo.
Si un rasgo no existe en el motor, no se dibuja.

## Costo y decisión

Esto cambia decisiones → golden debe regenerarse (doble corrida + hashes viejo/nuevo)
y **todos los datasets han de correrse otra vez**: 14×8 M, tres 16 M, 40 M y las
10 semillas grandes (249 M años). Con el motor actual eso son ~2 días más de CPU.

Dos caminos posibles:

- **A — Integración total:** activar el fenotipo en la config canónica, regenerar
  golden, datasets, modelos, demo y paper. Rigor máximo, entrega final unificada.
- **B — Modo rico opcional:** dejar el golden/canonical actual intacto y añadir un
  flag de config que active el fenotipo V2; correr contrafactuales "ricos"
  separados para imágenes y muestra. Mucho más rápido, pero el paper tendría
  dos modos de motor y habría que explicarlos.

---

# Ampliación (pensamiento segundo)

## 1. El genoma deja de ser una tabla de 8 números

Hoy: 256 bits → 8 segmentos fijos → 8 escalares. Propuesta: **genoma segmentado
de longitud variable**, con bloques independientes y bandera de presencia.

```
[ header: longitud, checksum ] [ bloque A ] [ bloque B ] ... [ bloque N ]
```

- Cada bloque es un módulo (locomoción, sensorial, termorregulación, señalización,
  manipulación, neurología, simbiosis…).
- Un bloque **puede no existir**: eso es "no emerger", un resultado válido.
- Operadores de mutación con `rng.fork(salt=...)` propio: punto, duplicación,
  deleción, recombinación. Cada uno con presión qsd y coeficientes en el evento.
- El `checksum` permite detectar corrupción sin convertirlo en un enum cerrado.
- La distancia de especiación pasa a ser Hamming sobre el genoma completo
  (ya existe `hamming_distance_bits` optimizado con `int.bit_count`).

Riesgo conocido: el genoma actual es de 256 bits y todos los datasets existentes
lo asumen. Habría que conservar el prefijo de 256 bits como "bloque 0" para no
perder continuidad con los contrafactuales v1/v2, y añadir bloques después.

## 2. Desarrollo, no lookup: el cuerpo como programa

En vez de `decode_traits()` → diccionario, un **programa de desarrollo
determinista**: una gramática tipo L-system sobre una celda inicial, con reglas
leídas del genoma y un presupuesto energético.

- Reglas: dividir, alargar, girar, diferenciar, podar.
- El número de iteraciones depende de `metabolic_efficiency` y `repro_threshold`.
- Resultado: una **forma celular** (grid 2D abierto) más rasgos derivados.
- Se calcula **una vez al nacer** y se cachea (el genoma no cambia durante la
  vida), igual que ya se hace con `traits` y `morphology`.

Esto hace que la forma sea *emergente del genoma*, no una etiqueta pegada. Y da
un objeto directamente dibujable: cada celda tiene tipo, pigmento y edad.

## 3. Ajuste ecológico: el ambiente empuja el fenotipo

Hoy la mutación es mayormente ciega al nicho. Propuesta: un vector de
nicho y una presión de selección qsd por tick:

```
nicho = (dieta, temperatura, humedad, bioma, competencia, depredación)
p_adaptacion = clamp(a_sel × ∏ f_i(nicho, fenotipo), 0, 1)
```

Efectos reales, no decorativos:

- desajuste térmico → estrés hídrico/alimentario en `m18`, riesgo de extinción;
- dieta vs recursos disponibles → capacidad de carga en `m2`/`m3`;
- locomoción vs fragmentación del hábitat → éxito de migración y dispersión;
- sensorialidad vs competencia → detección de recursos y de otras civilizaciones.

La adaptación **no garantiza** supervivencia: puede no emerger. Y la presión se
reporta con coeficientes en el evento.

## 4. Coevolución cultura ↔ cuerpo

La tecnología y la cultura deberían **modificar la presión de selección**:

| Cultura material | Presión que reduce |
|---|---|
| abrigo / vivienda | estrés térmico |
| herramientas | demanda de destreza manual |
| transporte | demanda de locomoción propia |
| medicina | susceptibilidad a enfermedad |
| escritura | demanda de memoria biológica |
| vestimenta / pigmento | señalización biológica |

Esto cierra un lazo real: una civilización tecnológica cambia el tipo de
cuerpo que prospera. Hoy no existe ese feedback. Es el salto conceptual más
grande respecto al diseño inicial.

## 5. Selección sexual y apareamiento no aleatorio

`señalización` (pigmentos, despliegue, canto) debería afectar la elección de
pareja con `rng.fork(salt=f"mate:{...}")`. Consecuencia: distribución no uniforme
de alelos y acelera la especiación por divergencia de señales. Afecta directamente
`m4` (reproducción/especiación), no es adorno.

## 6. Ciclo de vida con forma por etapa

`life_stage` ya existe, pero `morphology` es única. Propuesta: Juvenil / Adulto /
Senior con formas derivadas del mismo programa de desarrollo y distinto
presupuesto energético. Efectos: mortalidad infantil, capacidad de trabajo,
cuidado parental, transmisión cultural. La imagen podría mostrar las tres
etapas de la misma especie.

## 7. Inmunidad y microbioma

`simbiosis.microbioma` (dict abierto) modula eficiencia metabólica y resistencia
a `disease_outbreak_local`. Efecto medible en mortalidad y en la composición de
especies tras una epidemia.

## 8. Lo que NO se debe modelar (para no inventar)

- No dermatología real: los pigmentos son un proxy, no un sistema de color.
- No visión real: los órganos sensoriales son rangos/fatiga, no fisiología ocular.
- No "género visible": `orientation_affinity` es continua y psicológica; no debe
  convertirse en un rasgo anatómico ni en un dimorfismo inventado.
- No escalas de "belleza" ni "potencial": solo rasgos con efecto.

## 9. Rendimiento

El módulo de evolución ya domina el runtime. El programa de desarrollo debe
ejecutarse **una vez por agente** (al nacer) y cachearse; el tick solo lee el
resultado. La selección ecológica se evalúa por especie, no por agente. El
genoma segmentado debe usar `int.from_bytes`/`bit_count` como ya se hace.

## 10. Implementación por fases (cada fase = una revisión)

| Fase | Contenido | Golden |
|---:|---|---|
| 1 | Genoma segmentado + bandera de presencia + programa de desarrollo | regenerar |
| 2 | Nicho y selección ecológica con qsd | regenerar |
| 3 | Coevolución cultura ↔ cuerpo | regenerar |
| 4 | Apareamiento no aleatorio + etapas de vida + microbioma | regenerar |
| 5 | Render determinista desde el fenotipo estructurado | sin cambio (fuera del motor) |

Cada fase con test de mutación propio y doble corrida byte-idéntica antes de
mover el golden. Al final, regeneración completa de datasets y modelos.

## 11. Cómo se verá el resultado (después de la fase 5)

- Una lámina por especie: forma celular, etapas de vida, leyenda de módulos
  presentes/ausentes y las decisiones que cada módulo afecta.
- Una lámina por civilización: especie dominante + cultura material + bioma.
- Un "mapa de efecto": qué campo del fenotipo cambió qué decisión en la corrida.

Ninguna imagen se genera hasta que el campo que representa exista y tenga
efecto verificado en el motor.

---

---

# Desarrollo profundo (26/11/2026, segunda pasada)

Esta sección convierte las ideas en una especificación lo suficientemente
concreta como para implementarla sin volver a decidir cosas por el camino.
Nada de esto está implementado todavía: es diseño.

## A. Especificación formal del genoma

### A.1 Formato TLV con prefijo legado

```
HEADER (32 bits):  magic(8) | version(8) | n_bloques(8) | checksum(8)
BLOQUE 0 (256 bits): core_v1 — los 8 rasgos actuales, sin cambiar de sitio
BLOQUE k (variable): tag(8) | longitud(8) | payload(8·L)
```

- `tag` identifica el módulo (locomoción, sensorial, etc.) sin enum cerrado:
  el tag es un `int` abierto y los tags desconocidos se ignoran con ausencia
  válida (no se tira el genoma).
- `checksum` es un XOR de los bytes del payload, no criptografía: detecta
  corrupción de copia, no adversarial.
- El bloque 0 conserva `decode_traits()` actual. Así los contrafactuales
  antiguos siguen siendo legibles y la migración es aditiva.

### A.2 Tabla de bloques (borrador)

| tag | módulo | payload | presente si |
|---:|---|---:|---|
| 0 | `core_v1` | 256 bits | siempre |
| 1 | `body_plan` | 96 bits | presión de complejidad |
| 2 | `locomotion` | 128 bits | presión de dispersión |
| 3 | `sensory` | 160 bits | presión de competencia |
| 4 | `thermoregulation` | 96 bits | presión climática |
| 5 | `digestivo` | 96 bits | presión de escasez |
| 6 | `reproduccion` | 128 bits | siempre (heredado del core) |
| 7 | `senalizacion` | 160 bits | presión social |
| 8 | `manipulacion` | 96 bits | presión tecnológica |
| 9 | `neurologia` | 128 bits | siempre (heredado del core) |
| 10 | `simbiosis` | 64 bits | presión de patógenos |
| 11+ | reservado | — | módulos futuros |

### A.3 Operadores de mutación

Todos con `state.rng.fork(salt=f"genome:{op}:{agent.id}:{state.year}:{tag}")`:
- **punto**: invierte un bit del payload;
- **duplicación**: clona un bloque (aumenta longitud);
- **deleción**: elimina un bloque (puede dejar el módulo ausente);
- **recombinación**: mezcla bloques de los dos padres.

Cada operador tiene presión qsd propia:

```
p_op = clamp(a_op × f_edad × f_estres × f_fidelidad, 0, 1)
```

`a_op` citado de `core/difficulty.py:PARAM_RANGES`. Coeficientes en el evento
`genome_mutation`. No se fuerza que ocurra ningún operador.

## B. Programa de desarrollo embrionario

### B.1 Estado

```
Celda = {x: int, y: int, tipo: str, pigmento: dict, energia: float, edad: int}
Organismo = {celdas: [Celda], bounds: (w,h), etapa: str, hash_forma: str}
```

### B.2 Reglas de reescritura

16 reglas leídas del payload de `dev_rules` (derive del bloque 1). Cada regla:
`(símbolo_entrada, acción, parámetro)`. Acciones: `dividir`, `alargar`, `girar`,
`diferenciar`, `podar`.

```
n_iter = clamp(round(2 + 3·metabolic_efficiency + 2·cognitive_complexity), 2, 12)
for it in range(n_iter):
    for celda in celdas:
        regla = reglas[celda.tipo][hash(celda.x, celda.y, it) % len(reglas)]
        aplicar(regla, celda)   # sin RNG: todo viene del genoma y la posición
```

- Sin `rng` global ni fork dentro: el desarrollo es función pura del genoma.
- Emite `morphogenesis_step` **solo en hitos** (mitad y final) para no inundar
  el log de eventos.
- Cacheado en `Agent.embryo`, recalculado solo si el genoma muta o cambia de
  especie.

### B.3 Forma y etapas

`juvenil → adulto → senior` aplica el mismo programa con distinto presupuesto:
`energia_juvenil = 0.6·adulto`, `energia_senior = 0.8·adulto`. La poda aumenta
con la edad. Efectos reales en mortalidad, capacidad de trabajo y cuidado
parental (ver §G).

## C. Esquema del fenotipo estructurado

```python
phenotype = {
  "body_plan": {"segmentos": int, "simetria": str, "tamano": float,
                "esqueleto": str, "presencia": bool},
  "locomotion": {"modo": str, "pares_apendices": int, "superficie": float,
                 "resistencia": float, "presencia": bool},
  "sensory": {"vision": {"rango": float, "agudeza": float, "fatiga": float},
              "olfato": {...}, "oido": {...}, "ecolocalizacion": {...},
              "magnetorrecepcion": {...}, "presencia": bool},
  "thermoregulation": {"aislamiento": float, "calor_metabolico": float,
                       "hibernacion": float, "presencia": bool},
  "digestivo": {"dieta": str, "eficiencia": float, "agua_necesaria": float,
                "presencia": bool},
  "reproduccion": {"estrategia": str, "gestacion": float, "crias": int,
                   "cuidado_parental": float},
  "senalizacion": {"bandas_pigmento": [{"h": float, "s": float, "v": float}],
                   "despliegue": str, "rango_vocal": float, "presencia": bool},
  "manipulacion": {"destreza": float, "herramienta": float, "presencia": bool},
  "neurologia": {"tamano_cerebral": float, "tipo_cognicion": str,
                 "memoria": float, "presencia": bool},
  "simbiosis": {"microbioma": dict, "resistencia": float, "presencia": bool},
  "embryo": {...},           # §B
  "stages": {"juvenil": {...}, "adulto": {...}, "senior": {...}},
  "modulos_ausentes": [str], # explicita la no-emergencia
  "coeffs": {...}            # presiones que lo generaron
}
```

Reglas: `dict` abierto, `str` abierto, ` ausencia` explícita en
`modulos_ausentes`. Ningún campo es un enum cerrado que obligue a elegir.

## D. Ecuaciones de presión (forma canónica)

Todas con `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, sorteo con fork y coeficientes
en el evento. Factores (borrador, a calibrar con `PARAM_RANGES`):

| módulo | presión | factores |
|---|---|---|
| `body_plan` | `a_bp` | complejidad cognitiva, carga de recursos, fragmentación |
| `locomotion` | `a_l` | dispersión, distancia entre parches, depredación |
| `sensory` | `a_s` | competencia, oscuridad del bioma, sustitución tecnológica |
| `thermoregulation` | `a_t` | desviación térmica, humedad, longitud del invierno |
| `digestivo` | `a_d` | escasez, competencia, eficiencia metabólica actual |
| `senalizacion` | `a_sig` | densidad social, tasa de contacto, cohesión |
| `manipulacion` | `a_man` | technologies alcanzables, escasez de recursos |
| `simbiosis` | `a_sym` | carga patógena, dieta, densidad |

Cada presión se evalúa por especie (no por agente) en el tick de evolución, y
el evento reporta `a`, `p`, cada `f_i` y el `salt` del fork. Si `p` no cruza,
el módulo queda en `modulos_ausentes` y eso se exporta.

## E. Catálogo de efectos (lo que hace que no sea decoración)

| módulo | call site afectado | decisión que cambia | observable para test |
|---|---|---|---|
| `locomotion.modo` | `m18:_maybe_climate_migration` | éxito de migración | mismo estrés, distinto destino |
| `locomotion.resistencia` | `m5` dispersión | distancia de fundación | misma semilla, distinta ciudad |
| `sensory.vision.rango` | `core/contact.py:effective_contact_radius_deg` | contacto entre civs | misma distancia, contacto sí/no |
| `sensory.olfato` | `m4` detección de depredador | mortandad | misma población, distinta supervivencia |
| `thermoregulation.aislamiento` | `m18:_update_food_and_water` | consumo hídrico | mismo clima, distinto estrés |
| `digestivo.dieta` | `m2`/`m3` competencia | capacidad de carga | mismo bioma, distinta población |
| `reproduccion.crias` | `m4:_reproduce` | natalidad | mismo tick, distinta natalidad |
| `senalizacion.bandas` | `m11` difusión de creencia | velocidad de difusión | misma red, distinta difusión |
| `manipulacion.destreza` | `m5:_select_next_research` | categoría alcanzable | misma Tech, distinta rama |
| `neurologia.memoria` | `m20` retención de memoria | tasa de distorsión | mismo archivo, distinta divergencia |
| `simbiosis.resistencia` | `disease_outbreak_local` | mortalidad epidemia | mismo brote, distinta mortandad |

**Criterio de aceptación**: un test de mutación por fila. Si cambiar el campo no
cambia la decisión, el módulo no se cuenta como D3 y se elimina del diseño.

## F. Nicho y selección ecológica

```
nicho = (dieta_disponible, temp_media, humedad, bioma, competencia, depredacion)
p_sel = clamp(a_sel × f_temp × f_agua × f_competencia × f_depredacion, 0, 1)
```

- `p_sel` no es "probabilidad de adaptarse": es probabilidad de que la presión
  **modifique el fenotipo heredado** en la siguiente generación.
- El signo del cambio lo decide el vector de nicho (hacia dónde empuja), no un
  sorteo ciego.
- Efecto medible: distribución de fenotipos después de N generaciones bajo
  climates distintos.
- `no emerger` válido: si todos los factores están en rango, no hay cambio.

## G. Coevolución cultura ↔ cuerpo (lazo cerrado)

| cultura material | factor que modula | efecto en presión |
|---|---|---|
| abrigo/vivienda | `f_temp` | baja presión termorreguladora |
| herramientas | `f_man` | baja presión de destreza manual |
| transporte | `f_disp` | baja presión de locomoción |
| medicina | `f_pat` | baja presión de simbiosis |
| escritura | `f_mem` | baja presión de memoria biológica |
| vestimenta/pigmento | `f_sig` | baja presión de señalización biológica |

Esto es un **feedback real**: tecnología cambia el cuerpo que prospera, y el
cuerpo cambia qué tecnología es alcanzable (§E, `manipulación`). El lazo puede
generar divergencia cultural sin cambio genético y viceversa. Test: dos civs
con misma semilla pero distinta cultura material deben terminar con fenotipos
dominantes distintos.

## H. Selección sexual

- `senalizacion` produce un vector de preferencia.
- Probabilidad de elegir pareja `j`: `softmax(sim(pref_i, signal_j) / T)`,
  con `T` de `PARAM_RANGES` y fork por par.
- Efecto: distribución de alelos de `senalizacion` diverga entre linajes;
  aumenta especiación por señal, no solo por distancia geográfica.
- Límite explícito: no se modela género visible ni dimorfismo inventado.

## I. Microbioma y epidemias

- Adquisición: vertical (padres) + horizontal (bioma/dieta), ambos con fork.
- `resistencia` modula `disease_outbreak_local` en `m13`/`m18`.
- Efecto medible: composición de especies después de un brote; el microbioma
  se hereda y evolve, así que la resistencia es path-dependent.

## J. Render determinista (fase 5, fuera del motor)

### J.1 Lámina por especie
- Cuadrícula del `embryo` (1 píxel por celda, escala ×8).
- Paleta derivada de `bandas_pigmento` (HSV → RGB en Python puro).
- Tira con las tres etapas de vida.
- Leyenda: módulos presentes / ausentes y decisión que afecta (§E).
- `hash_forma` impreso para verificar reproducibilidad.

### J.2 Lámina por civilización
- Especie dominante (por población), cultura material y bioma del planeta.
- Iconografía de herramientas/abrigo solo si el campo existe y tiene efecto.

### J.3 Mapa de efecto
- Tabla visual: campo → decisión → cambio observado en la corrida.
- Ningún rasgo se dibuja si no aparece en `modulos_ausentes` como presente.

### J.4 Output
- PNG via `core/png_writer.py` (ya existe), sin PIL/numpy.
- Un `manifest.json` con hash de cada imagen y el genome hash que la generó.

## K. Verificación y rendimiento

- **Caché**: desarrollo y fenotipo se calculan al nacer; el tick solo lee.
- **Complejidad**: desarrollo O(celdas × iteraciones), acotado a 12 iteraciones
  y a un máximo de celdas por presupuesto energético.
- **Especies vs agentes**: presiones y selección se evalúan por especie; el
  apareamiento y mutación por agente.
- **Tests**: 11 mutations (§E) + 1 por fase + determinismo doble corrida +
  invariantes (ausencia explícita, checksum, rango de campos).
- **Golden**: cada fase que cambia decisiones regenera golden con doble
  corrida byte-idéntica e historial viejo→nuevo. La fase 5 no lo toca.

## L. Riesgos y mitigaciones

| riesgo | mitigación |
|---|---|
| Genoma variable rompe Hamming existente | prefijo `core_v1` de 256 bits + TLV; Hamming sobre bytes completos |
| Runtime de evolución ya es 99,6% | desarrollo cacheado una vez; selección por especie |
| Explosión de módulos | bandera de presencia + límite de celdas + ausencia válida |
| Golden cambia 4 veces | una fase por revisión; nunca mezclarlas |
| Imagen inventa rasgos |cada imagen lleva leyenda de campos reales y hash del genoma |
| Datos v2/v1 quedan obsoletos | se conservan como históricos etiquetados; v3 se genera al final |

## M. Orden de ejecución propuesto

1. Fase 1 (genoma + desarrollo) → tests → golden → corrida corta de humo.
2. Fase 2 (nicho/selección) → tests → golden → corrida corta.
3. Fase 3 (coevolución cultura) → tests → golden → corrida corta.
4. Fase 4 (apareamiento, etapas, microbioma) → tests → golden → corrida corta.
5. Dejar correr las 10 semillas pedidas con el motor final.
6. Regenerar datasets/modelos/demo/paper.
7. Fase 5 (render) → imágenes con manifiesto y hashes.

---

# Espacio morfológico abierto (tercera pasada)

## Principio rector

**No hay cuerpo por defecto.** No hay cabeza, patas, ojos, piel, manos ni
simetría bilateral como primitivos. El motor no sabe qué es un animal. Solo
sabe que hay presiones qsd actuando sobre un grafo en crecimiento, y que de ahí
puede salir **cualquier estructura**: un organismo, una colonia, una red,
un cristal vivo, un enjambre, una simbiosis, un bosque, una mente distribuida.

QSD no es un módulo más: es el **sustrato de toda emergencia**. Cada decisión
morfología, cada salto evolutivo, cada innovación cultural y cada acto reflexivo
pasa por `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, con `rng.fork(salt=...)`,
coeficientes reportados y ausencia válida. QSD permite "cualquier cosa" justamente
porque **no enumera resultados**: solo composiona presiones. El resultado lo
decide el estado del mundo.

## Sustrato: grafo de desarrollo, no cuadrícula de animal

```
Nodo = {id, tipo: str(abierto), estado: dict(abierto), energia: float}
Arista = {a, b, tipo: str(abierto), conductancia: float}
Organismo = {grafo: (nodos, aristas), etapa: str, energia: float, hash_forma: str}

Forma = grafo dirigido de nodos/aristas. La forma visual es un layout de ese
grafo, no una imagen previa.

### Operaciones primitivas (todas qsd-gateadas)

| operación | qué hace | qué puede generar |
|---|---|---|
| `crecer` | añade un nodo adyacente | filamentos, raíces, tubos |
| `ramificar` | duplica una arista con ángulo | árboles, coral, neuronas, vasos |
| `fusionar` | conecta dos nodos | redes, sincicios, puentes |
| `brotar` | crea un subgrafo local | colonias, yemas, hijos |
| `fragmentar` | separa un subgrafo | esporas, enjambres, dispersión |
| `diferenciar` | cambia el tipo de un nodo | tejidos, castas, órganos |
| `contraer` | reduce nodos/aristas | metamorfosis, ahorro energético |
| `cristalizar` | fija geometría y baja energía | caparazones, esqueletos, biomineral |

Ninguna operación es obligatoria. Un organismo puede quedarse en un solo nodo
y ser válido.

## Modalidades abiertas (sin sentidos humanos)

El campo `sensory` deja de ser visión/olfato/oído. Pasa a ser un dict abierto de
**modalidades**, cada una con rango, resolución, fatiga y sustrato:

- gradiente químico, vibración mecánica, campo magnético, corriente eléctrica,
  gradiente térmico, humedad, luz de cualquier rango, presión, eco, tiempo,
  campo gravitatorio, señales de otra especie.
- Una modalidad puede **no existir**; el prefijo `core_v1` solo aporta rasgos
  numéricos, no nombres de sentidos.

Igual para `locomotion`: caminar, nadar, volar, cavar, trepar, deslizar,
crecer hacia el recurso, dejarse arrastrar, lanzar esporas, saltar por
gradientes, extenderse como red, contrarre el cuerpo. Todo como `str` abierto.

Igual para `reproduccion`: fisión, brotación, fragmentación, esporas,
conjugación, parasitismo, fusión, incubación externa, replicación por cristal.

Igual para `procesamiento_de_informacion`: ya no "cerebro". Puede ser red
neuronal, micelio, enjambre, gradiente químico, estructura cristalina, coro,
sistema de señales entre individuos. El campo mide capacidad de integración,
memoria y novelty, no tamaño de cerebro.

## Cultura material sin antropocentrismo

La cultura de una civilización no es herramientas/ropa/ciudad por defecto.
Es un dict abierto de **artefactos y practicas**:

- montículos termiteros, arrecifes construidos, redes de feromonas,
  canales, simbiosis cultivadas, bosques gestionados, cristales crecidos,
  señales químicas, cánticos colectivos, migraciones sincronizadas,
  órganos compartidos, arquitectura de colonia, desechos estructurados.

Cada artefacto se escribe con qsd y tiene efecto: modifica presión térmica,
radio de contacto, carga, difusión o supervivencia. Una civilización puede ser
un superorganismo, un bosque o una red sin "individuos" claros.

## Qué voy a implementar (lista concreta)

1. **Genoma TLV abierto** con bloque 0 legado, tags arbitrarios, mutación por
   punto/duplicación/deleción/recombinación, todo con fork y presión qsd.
2. **Gramática de desarrollo sobre grafo** con las 8 operaciones de arriba,
   presupuesto energético, sin RNG interno, hash de forma y cache al nacer.
3. **Fenotipo estructurado** con modulos presentes/ausentes y coeficientes.
4. **Catalogo de modalidades abiertas** para percepción, movimiento,
   reproducción y procesamiento de información.
5. **Presiones qsd de emergencia** por módulo, con factores del ambiente.
6. **Nicho y selección ecologica** que empuja el grafo en una dirección, sin
   mutación ciega y sin garantía de adaptación.
7. **Coevolución cultura ↔ forma**: artefactos que reducen presiones y formas
   que habilitan artefactos.
8. **Selección no aleatoria por señales** (cualquier modalidad, no solo color).
9. **Etapas de vida con forma distinta** (no infancia/adultez humana: fases
   funcionales del grafo).
10. **Microbioma/simbiosis** con herencia y efecto en epidemias.
11. **Render de grafo** con layout determinista y leyenda de campos reales.

## Qué puede salir de eso (ejemplos, no promesas)

- **Filamentos** que crecen hacia nutrientes y se fragmentan en esporas cuando
  el parche se agota → especiación por dispersión, no por geografía.
- **Redes miceliales** que conectan colonias y comparten memoria → una
  civilización sin individuos, con `K_reflexivo` distribuido.
- **Arrecifes vivientes** que mineralizan su grafo y cambian el clima local →
 ingeniería del planeta sin tecnología "humana".
- **Enjambres** que alternan entre un superorganismo y fragmentos →
  colapsos y refundaciones sin natalidad individual.
- **Parásitos** que fusionan su grafo con el huésped → nuevas especies por
  simbiosis, con microbioma heredado.
- **Cristales que procesan información** por gradientes →inteligencia sin
  cerebro ni órganos sensoriales.
- **Culturas de señales químicas** que se difunden como creencias → cohesión
  y diplomacia sin lenguaje hablado.
- **Simbiosis planeta-organismo** donde el clima y el cuerpo se co-regulan →
 Gaia-like sin diseño previo.
- **Detección del observador** por cualquier modalidad: un cambio en una
  constante, un patron imposible, una anomalía térmica → la señal de evasión
  ya observada en 999 y 8080, pero ahora con sustrato causal explicito.

Nada de esto se fuerza: son puntos del espacio de posibilidades. Si las
presiones no cruzan, no emergen y se registran como `modulos_ausentes`.

## Honestidad sobre las imágenes

El render **no decide** la forma: solo dibuja el grafo que el motor produjo.
Cada arista y cada nodo visible corresponde a un campo con efecto verificado.
Si el grafo es una red informe, la imagen es una red informe. No se suaviza,
no se antropomorfiza, no se rellena con "partes lindas".

---

# Cuarta pasada: formalización profunda

## 1. QSD como cálculo de posibilidad

La forma canónica `p = clamp(a_emp × ∏ f_i(v_i), 0, 1)` se vuelve el único
operador de emergencia** del sistema. No decide qué emerge: decide cuánto
empuja cada presión. El resultado es función del estado.

### 1.1 Álgebra de composición

| composición | fórmula | uso típico |
|---|---|---|
| AND | `∏ f_i` | todas las condiciones deben darse |
| OR | `1 − ∏(1 − f_i)` | cualquiera basta |
| inhibición | `1 − f_j` | un factor frena |
| saturación | `min(1, ∏f_i + s)` | umbral blando |
| histeresis | `f_i(t) = α f_i(t−1) + (1−α) v_i` | memoria de presión |
| deriva | `f_i = |v_i(t) − v_i(t−Δ)|` | cambio, no nivel |

Cada módulo elige su composición y la reporta en el evento. La histeresis es
clave: permite que una presión pasada siga empujando después de que el entorno
cambie (path-dependency real, no narrativa).

### 1.2 Integración temporal

- `instantánea`: evalúa `v_i` en el tick.
- `acumulada`: integra `∫ f_i dt` en un estado `qsd_state`.
- `disparador`: evalúa derivada o cruce de umbral.

Un mismo rasgo puede requerir acumulación (ej. temperatura sostenida) y un
disparador (ej. cambio brusco). Ambos se guardan en `qsd_state` y se exportan.

### 1.3 Fork como dominio causal

`salt = SHA256(path_canónico)`, estado hijo = primeros 64 bits. El path incluye
siempre `tipo:entidad:id:año:módulo`. Dos decisiones distintas nunca comparten
stream, aunque ocurran en el mismo tick. Eso es lo que permite que el espacio de
historias crezca con población × módulos × generaciones, y no con un único RNG.

### 1.4 Reporte y no-emergencia

Cada chequeo escribe un evento con `a`, `p`, cada `f_i`, composición, `salt`,
`qsd_state` y resultado. Si `p` no cruza, el módulo se registra en
`modulos_ausentes`. **La ausencia también tiene coeficientes**: se puede auditar
por qué no emergió.

## 2. Acoplamiento multiescala

| escala | estado | presión que recibe | efecto en la escala superior |
|---|---|---|---|
| bits | genoma TLV | mutación, deriva, recombinación | nuevo fenotipo |
| nodo | grafo de desarrollo | energía, diferenciación | forma del organismo |
| organismo | `phenotype` | nicho, depredación, señales | supervivencia y reproducción |
| población | especie | competencia, patógenos | composición de especies |
| civilización | cultura material | escasez, contacto, clima | modifica presiones biológicas |
| biósfera | clima/planeta | industria, biomineralización | cambia el nicho de todos |

El lazo es **bidireccional**: la biósfera empuja al organismo y el organismo
(modificado por cultura) empuja a la biósfera. No hay nivel "base" privilegiado.

## 3. Gramática de grafos evolutiva

```
G = (N, E, τ: N→str, σ: N→dict, κ: E→str, w: E→float)
r = (patrón, reemplazo, guarda_qsd, prioridad)
```

- El conjunto de reglas `R` vive en el genoma (bloque `dev_rules`).
- La regla aplicable se elige por `hash(nodo_id, regla_id, iteración) % n`,
  determinista, sin RNG.
- `R` muta: duplicación, deleción, reorden de prioridad, cambio de guarda.
- Métricas observables del grafo (sin juicio estético): número de nodos,
  de aristas, grados, diámetro, clustering, ciclos, factor de ramificación,
  simetría aproximada, entropía de tipos. Todas se exportan y se pueden Auditir.

### 3.1 Heterocronía y cicatrices

- Cambiar el número de iteraciones por etapa produce **neotenia** (forma adulta
  parecida a la juvenil) o **hipermorfosis** (exceso de iteraciones).
- Una herida o estrés modifica el tipo de un nodo y deja una **cicatriz** que
  se propaga por el grafo; si hay presión de herencia, se registra como marca
  epigenetic en el genoma (con fork y qsd). El cuerpo recuerda historia.

### 3.2 Presupuesto energético

`E = f(metabolic_efficiency, recursos, etapa)`. El número máximo de nodos es
`E / costo_por_nodo`. La escasez **trunca el desarrollo**: produce formas
menores, no una versión "fea" de la misma forma. La truncación es un estado
válido y se reporta.

## 4. Nicho, construcción y carreras armamentísticas

- El organismo **modifica** el nicho: bioturbación, conchas, gases, sombra,
  canales, feromonas. Esa modificación realimenta las presiones (§2).
- Relaciones depredador/presa acoplan `sensory` y `locomocion`: si el preso
  desarrolla detección, el depredador desarrolla sigilo; si el depredador
  desarrolla velocidad, el preso desarrolla refugio o mineralización.
- Extinción de una especie cambia las presiones de las demás: cascadas.
- Todo esto con qsd; ninguna carrera se declare por guion.

## 5. Procesamiento de información sin sujeto

No se mide "conciencia". Se miden capacidades operacionales:

| capacidad | definición operacional | efecto |
|---|---|---|
| integración | nodos que coordinan respuesta ante un estímulo | resistencia a daño |
| memoria | persistencia de estado tras estímulo | predicción local |
| horizonte | pasos que puede anticipar | eficiencia de forrajeo |
| modelo | estructura interna que predice el entorno | detección de anomalía |
| novelty | cambio en el modelo tras anomalía | reflexividad |

Sustrato abierto: red neuronal, micelio, gradiente químico, enjambre, cristal,
coro. Una civilización puede tener `modelo` sin tener "mente" ni "individuo".

### 5.1 Detección del observador generalizada

Hoy la vía `theory` depende de alfabetización, ciencia, eras, sabios y
constantes invariantes. En el modelo profundo, la anomalía puede detectarse por
**cualquier modalidad**:

- un gradiente químico que no debería existir;
- una constante física que cambia sin causa;
- un patrón de migración imposible;
- una correlación entre eventos que el modelo no explica;
- una interrupción en la señal del enjambre.

Presión: `p_det = clamp(a_det × f_anomalía × f_modelo × f_memoria × f_integración)`.
Si cruza, emite `reflex_revelation` con `mode` abierto (`theory`, `chemical`,
`magnetic`, `swarm`, …) y coeficientes. La respuesta (`avoid`, `mimic`, `signal`,
`attack`, `merge`, `accept`) se elige por qsd, no por un enum fijo. Esto
generaliza los 29/459 `avoid` ya observados: ahora tienen causa estructural.

## 6. Cultura como patrones estabilizados por qsd

| concepto | definición operacional |
|---|---|
| tradición | patrón cuya persistencia supera umbral `θ_t` |
| institución | patrón con mecanismo de enforcement (qsd propio) |
| innovación | patrón con novelty > umbral respecto al anterior |
| lenguaje | señal compartida con tasa de transmisión medible |
| mito | patrón que sobrevive aunque su causa original desapareció |

La transmisión es imperfecta: cada copia usa `rng.fork(salt="copy:...")` y puede
derivar. La cultura evoluciona con las mismas reglas que el genoma, pero en otro
sustrato. La civilización puede ser un superorganismo: no necesita individuos.

## 7. Catálogo ampliado de emergencias posibles

| fenómeno | mecanismo |
|---|---|
| especiación por señal | divergencia de `senalizacion` + selección de pareja |
| especiación por desarrollo | heterocronía + truncación energética |
| simbiosis obligada | fusión de grafos + microbioma heredado |
| superorganismo | `fusionar` + `diferenciar` + señales compartidas |
| inteligencia de enjambre | integración distribuida sin nodo central |
| ingeniería planetaria | biomineralización + construcción de nicho |
| colapso en cascada | extinción → cambio de presiones → extinción |
| neotenia adaptativa | escasez trunca desarrollo, forma adulta juvenil |
| cicatriz heredada | estrés → marca epigenética → forma del descendiente |
| detección del observador | anomalía → modelo → revelación → respuesta qsd |
| cultura sin lenguaje | señales químicas/vibratorias estabilizadas |
| reciprocidad ecológica | dos especies que se proveen mutuamente presiones |

## 8. Arquitectura de implementación (aún sin código)

Nuevos archivos de core (uno por fase):

- `core/qsd_pressure.py` — composición, histeresis, integración, reporte.
- `core/genome_tlv.py` — TLV, tags, mutaciones, Hamming, checksum.
- `core/morphogenesis.py` — gramática de grafos, iteración, métricas.
- `core/phenotype.py` — esquema, módulos presentes/ausentes, cache.
- `core/niche.py` — vector de nicho, selección, construcción.
- `core/semiosis.py` — señales, tradición, institución, copia con fork.
- `core/reflexivity.py` — modelo, anomalía, revelación, respuesta.
- `core/render_graph.py` — layout determinista y PNG (usa `png_writer`).

Eventos nuevos: `genome_mutation`, `morphogenesis_step`, `module_emergence`,
`selection_pressure`, `scar_formed`, `niche_constructed`, `cultural_pattern`,
`signal_emitted`, `observer_detected`, `form_fragmented`, `symbiosis_formed`.

Cada evento lleva `a`, `p`, `f_i`, `salt` y `qsd_state` cuando aplica.

## 9. Invariantes de honestidad

1. Ningún módulo se fuerza: ausencia válida y auditada.
2. Ningún rasgo humano por defecto: todo `str`/`dict` abierto.
3. Ninguna métrica de "potencial", "belleza" o "progreso".
4. Ningún LLM en el motor; la reflexividad es qsd + estado.
5. La imagen es proyección del grafo, nunca una meta de diseño.
6. Un cambio de código = una revisión + test de mutación + golden con doble corrida.

---

---

# Estado de implementación (26/11/2026)

**Fase 1–5 de los módulos core: implementadas como archivos nuevos, sin integrar
en el motor en marcha.** No se tocó ningún archivo existente de `core/` ni de
`modules/`, porque las corridas de 40 M y de las 10 semillas reinician
`sim_runner` en cada tanda y cargarían código nuevo a mitad de una trayectoria.

| archivo nuevo | contiene |
|---|---|
| `core/qsd_pressure.py` | composición and/or/inhibición/saturación, histeresis, acumulación, disparador, `QsdState`, reporte |
| `core/genome_tlv.py` | genoma TLV con prefijo `core_v1`, checksum, 4 mutadores con rng inyectado, Hamming |
| `core/morphogenesis.py` | grafo de desarrollo, 8 operaciones, selección por hash, energía, métricas, `hash_forma` |
| `core/phenotype.py` | 10 módulos abiertos, `modulos_ausentes`, coeficientes qsd, forma cacheable |
| `core/niche.py` | vector de nicho, selección direccional, construcción de nicho |
| `core/semiosis.py` | señales, copia con fork, tradición, institución, innovación |
| `core/reflexivity.py` | modelo predictivo, sorpresa, detección por anomalía, respuesta abierta |
| `core/render_graph.py` | proyección determinista del grafo a PNG con `png_writer` |
| `core/fenotipo_bridge.py` | puente listo para `m4`/`m5`/`m8`/`m18`: nicho desde estado, multiplicadores, mutación por fork |

Tests: `tests/test_fenotipo_v2.py`, `tests/test_fenotipo_v2b.py`,
`tests/test_fenotipo_bridge.py` — **28 tests OK**.

## Integración realizada (26/11/2026)

Se integraron cuatro call sites reales, sin tocar la semántica de los
archivos nuevos:

- `m3_life.py`, `m4_evolution.py`, `m5_civilization.py`: `attach_from_species()`
  al crear cada especie (LUCA, especiación, nativos por contacto).
- `m5_civilization.py`: `attach_mods_to_civ()` al crear cada civilización.
- `m4_evolution.py`: `dispersal_deg × dispersal_mult` en `sample_near()`.
- `m5_civilization.py`: pesos de investigación × `research_mult`.
- `core/contact.py`: radio de contacto × `contact_radius_mult`.
- `m18_planet_ecology.py`: `target_ws × food_need_mult`.

Tests: `tests/test_fenotipo_integrado.py` (2 tests) — radio de contacto y
corrida corta de 100k años con fenotipo adjunto en todas las especies. OK.

El golden se está regenerando con doble corrida; su hash viejo/nuevo se registra
en `KARDASHEV_REDISENO.md` antes de tocar `tests/golden_memory.json`.

## Integración completa (26/11, corrección de secuenciación)

Me puse a regenerar y testear con el motor a medias integrado. Fue un error de
secuenciación: dos semillas v3 (7 y 11) se archivaron con un motor que aún no
tenía conectados todos los módulos, y el golden se regeneró tres veces. Esos
artefactos se conservan como v3 parcial y **no se usan como evidencia final**.

Luego se conectaron los módulos que faltaban:

- `m18` + `core/fenotipo_bridge.culture_effect()`: coevolución cultura ↔ nicho.
- `m4` + `mate_choice()` / `recombine_genomes()`: apareamiento no aleatorio por señales.
- `core/phenotype.stages` + `m4`: etapas de vida con presupuesto energético distinto.
- `m4` + `modifiers()["disease_resistance"]`: microbioma contra brotes.
- `m22` + `core/reflexivity.py`: tercera vía de revelación por anomalía, con
  `mode="anomaly"` y coeficientes en el evento.

Tests unitarios del puente: 31 OK. Tests de integración en corrida real: 3 OK.

Recién ahora, con todo conectado, se regenera el golden y luego los datasets.

## Falta para tener efecto real en el motor

1. Llamar a `fenotipo_bridge.attach_phenotype()` al nacer una especie/agente.
2. Aplicar `modifiers()` en `m4` (dispersión), `m5` (investigación), `m8`
   (contacto/espionaje) y `m18` (migración/estrés).
3. Usar `mutate_for_birth()` en reproducción, con `state.rng.fork`.
4. Regenerar golden con doble corrida e historial de hashes.
5. Regenerar todos los datasets, modelos, demo y paper.

Hasta que eso ocurra, el fenotipo V2 es **código verificado pero aún no ejercido
por ninguna simulación**: no se cuenta como profundidad del motor y no se usa
en ninguna cifra del paper.

## Reglas que no se negocian

1. Un cambio = una revisión; test de mutación (el campo cambiado debe cambiar una decisión).
2. Golden solo con doble corrida idéntica e historial de hashes.
3. `dict`/`str` abiertos; `no emerger` es válido.
4. Ningún LLM dentro del motor.
5. `MEGADOC_B_nexus0.md` y `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md` no se reescriben.
