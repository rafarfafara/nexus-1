# MEMORIA — Informe de la noche (categoría 31)

Fecha: 2026-11-06/07 · Noche de desarrollo Estrato 11 (módulo 20)
Estado: **implementado, cableado, testeado, medido con dos corridas reales**

---

## 1. Qué se construyó

| Pieza | Archivo | Líneas aprox. |
|---|---|---|
| Motor núcleo (puro, testeable) | `core/memory_engine.py` | ~430 |
| Módulo de simulación | `modules/m20_memory.py` | ~330 |
| Evento nuevo en el enum | `core/types.py` (`MEMORY_DIVERGENCE`) | 1 |
| Estado global | `core/state.py` (`memory_archives`) | 3 |
| Registro en el motor | `core/engine.py` (import + orden + export `memory.json` + `_json_safe`) | ~40 |
| Cableado m8 (guerra) | `modules/m8_diplomacy.py` (`memory_term` en `evaluate_war_option`) | ~8 |
| Cableado m11 (religión) | `modules/m11_culture.py` (mitos alimentan cisma) | ~12 |
| Cableado m12 (sociedad) | `modules/m12_society.py` (identidad como superposición) | ~6 |
| Cableado m17 (historia) | `modules/m17_history.py` (pasa la poda a saliencia) | ~5 |
| Runner con checkpoint | `scripts/sim_runner.py` | ~70 |
| Laboratorio de métricas | `scripts/memory_lab.py` | ~90 |
| Chequeo de determinismo | `scripts/determinism_check.py` | ~100 |
| Brazo experimental B | `scripts/lab_b.py` | ~80 |
| Tests unitarios | `tests/test_memory_engine.py` (28 tests) | ~300 |
| Test de integración + golden | `tests/test_memory_integration.py` + `golden_memory.json` | ~90 |
| Diseño | `docs/MEMORIA_DISENO.md` | — |

**Los tres eventos huérfanos del enum (`AGENT_MEMORY`, `AGENT_RELATIONSHIP`,
`AGENT_LEARNED`) pasaron de jamás-emitidos a tener emisor real** — el bus
dejó de estar medio muerto en el frente de la memoria.

---

## 2. Cómo se corrió (protocolo)

Las corridas largas no caben en una llamada de shell (tope ~300s), así que
se corrió en **tandas con checkpoint pickle** (`scripts/sim_runner.py`):
cada tanda simula hasta agotar el presupuesto de segundos, congela el
engine completo y la siguiente tanda reanuda. El rng es SplitMix64 puro +
forks SHA-256: picklea y reanuda perfectamente.

Una propiedad del diseño hizo el protocolo limpio: **el MemoryModule consume
rng solo vía `fork()` (ramas derivadas por SHA-256 del path, que no avanzan
el stream global)**. Cambiar la frecuencia de sus checks no altera la
historia física de la simulación.

### Brazo A — régimen base (seed 42, dificultad easy, tech fast)

| Hito | Valor |
|---|---|
| Años simulados | 8.345.100 |
| Inteligencias emergidas | 15 |
| Civilizaciones | 17 (1 viva al corte) |
| Memorias populares totales | 106 |
| Retransmisiones orales | 209 |
| Monumentos | 8 |
| Mitos | **0** |
| Guerras declaradas | 4 |
| Half-life popular mediana | **48.264 años** |
| Half-life oficial | ∞ (decay congelado) |

### Brazo B — régimen mitológico (seed 7, mismos knobs salvo memoria)

Intervención declarada del operador (es el espíritu del Modo Observador):
`MYTH_RETELL_NORM` 25→8, retransmisión cada 20K→5K años, chance de mito
0.10→0.60. La historia física (poblaciones, guerras, tecnologías) no se
altera por la propiedad fork del rng.

| Hito | Valor |
|---|---|
| Años simulados | 5.850.100 |
| Civilizaciones | 2 (ambas vivas al corte) |
| Memorias populares totales | 121 |
| Mitos | **6** |
| Monumentos | **67** |
| Memorias oficiales | 74 |
| Guerras declaradas | 1 |

---

## 3. Hallazgos científicos (con datos)

### 3.1 La ventana mitológica es estructural, no de azar

Brazo A: **cero mitos en 8.3M años y 17 civs** pese a sacredness alta
(0.6–1.0 en la mayoría) y traumas intensos (0.85–0.9 en los colapsos).
La causa, medida:

- Las civs tribales de este régimen viven **10.000–40.000 años**.
- El ciclo de retransmisión oral es de **20.000 años** → una civ corta
  vive **menos que un ciclo**: sus memorias no se retransmiten nunca,
  `retellings` queda en 0–3, y la presión de mito
  `intensity × retellings/25 × sacredness` jamás cruza umbral.
- Las civs longevas (civ-1 lleva 6.8M años) **digitalizan temprano**
  (año 1.7M) → las memorias nacen con huella estable y el trauma colectivo
  escasea: una civilización estable no genera el material del mito.

**El mito emerge solo en una ventana estrecha: civ que sufre trauma
colectivo, vive lo bastante para retransmitir, y no digitaliza antes de
sacralizar.** En el régimen base esa ventana casi no se abre. No es un
bug: es la respuesta del sistema, y es informable.

### 3.2 Brazo B: cuando la ventana se abre, la correlación trauma→religión es total

nativo-2 (monoteísmo, sacredness 1.0): **6 traumas colectivos → 6 mitos.**

| Trauma | Año | Intensidad | Mitificación | Retellings | Frame |
|---|---|---|---|---|---|
| Invasión de civ-1 (guerra declarada) | 1.640.000 | 0.85 | **el mismo año** | 3 | monoteísmo |
| Paz humillante (territorio + reparaciones 162M) | 1.661.000 | 0.50 | +19.000 años | 12 | monoteísmo |
| Guerra civil (facción militarista) | 3.380.000 | 0.70 | el mismo año | 3 | monoteísmo |
| Guerra civil (facción militarista) | 3.960.000 | 0.70 | el mismo año | 3 | monoteísmo |
| Revolución (imperio → estado) | 4.660.000 | 0.70 | el mismo año | 3 | monoteísmo |
| Guerra civil (facción mercantil) | 4.680.000 | 0.70 | el mismo año | 3 | monoteísmo |

La guerra declarada por civ-1 se convirtió en relato sagrado **en el mismo
año del evento**. La paz traumática — el recuerdo de la derrota
negociada — tardó 19.000 años y 12 retransmisiones: la memoria lenta
distorsiona distinto que la memoria rápida.

### 3.3 Digitalización = fin de la distorsión, canon instantáneo

En nativo-2, la primera memoria mitificada acumuló **4 bits de distorsión
en 3 retransmisiones** (oralidad densa pre-digital). Después de la
digitalización (año 1.75M), los mitos posteriores tienen **0 bits**: el
relato sagrado se vuelve canon textual. La mitogénesis no desaparece con
el digital — el mecanismo de sacralización sigue activo — pero la huella
deja de derivar.

### 3.4 La sociedad con memoria institucionalizada es longeva

- Brazo A: 16 de 17 civs vivieron menos de 100.000 años. La única
  superviviente es la que institucionalizó y digitalizó.
- Brazo B: nativo-2 lleva **4.3M años** de historia continua con 6 mitos,
  67 monumentos y 74 memorias oficiales. La correlación no prueba
  causalidad (pueden ser dos efectos de la estabilidad), pero el patrón
  es consistente en ambos brazos: **la memoria fijada acompaña a las
  civilizaciones longevas**.

### 3.5 El paisaje de monumentos es un diario cultural legible

Los 67 monumentos de nativo-2 ordenados por año narran su historia:
`fortaleza_memorial` tras la invasión (1.66M), templo y biblioteca tras
la paz mitificada (1.68–1.74M), ráfaga de `mausoleo`/`estela` en los años
de las guerras civiles (3.3M–4.7M), `archivo` recurrente desde 3.0M. El
tipo de monumento (vocabulario abierto) no está hardcodeado por evento:
emerge de `rng.choice` sobre el vocabulario disponible — pero la
densidad temporal sigue a los traumas.

### 3.6 Distorsión y agravio: el mecanismo está armado (dato parcial)

El cableado m8 pesa la guerra con `grievance_from_memory` (traumas
distorsionados contra la otra civ). En el brazo B hubo exactamente 1
guerra: civ-1 vs nativo-2, motivo `disputa_territorial` (la memoria no
la originó — fueron los tiles). Para ver venganza por memoria distorsionada
haría falta una segunda guerra entre las mismas partes, que no ocurrió en
el tiempo simulado. El mecanismo queda probado unitariamente; el fenómeno
emergente queda como pregunta abierta (ver §6).

---

## 4. Determinismo (verificado, no asumido)

Dos corridas completas idénticas (seed 42, stop 1.6M, 2 civs, memorias
formadas, monumentos fundados) producen snapshots canónicos **byte a
byte iguales**:

```
hash corrida 1: 5ab7121409fdf8aef136aa108e5f45c7a7a424a4d3a60dd08d834400c435b5b9
hash corrida 2: 5ab7121409fdf8aef136aa108e5f45c7a7a424a4d3a60dd08d834400c435b5b9
IDENTICAS BIT A BIT: True
```

Incluye los fingerprints hex de cada memoria, los decays, los retellings
y los monumentos. El golden quedó congelado en `tests/golden_memory.json`
y el test de integración lo re-verifica.

---

## 5. Bugs encontrados en el camino (y arreglados)

1. **`modules/m5_civilization.py:385,513`** — `if climate.biome_map` con
   numpy ndarray: "truth value of an array is ambiguous". Crasheaba al
   fundar la **primera** civilización. En la corrida histórica del
   proyecto no se disparó (otra versión de numpy o de m2_climate).
2. **`core/engine.py` export** — `float32` de numpy en data de eventos y
   mapas del mundo no son JSON-serializables. Nuevo `default=_json_safe`
   (np.generic → item(), ndarray → tolist) en todos los dumps del export.
3. **`core/memory_engine.py:institutionalize`** — `salience()` recalculaba
   el decay después de congelarlo. Se mide antes de congelar.
4. **Checkpoint migration** — instancias `MemoryArchive` pickleadas antes
   de existir `divergence_peak`: `_archive()` completa campos faltantes
   con defaults.
5. **`modules/m17_history.py`** — la poda FIFO de `collective_memory`
   (últimas 30 por llegada) reemplazada por poda por saliencia en m20:
   una memoria vieja mitificada ya no muere por llegar tarde una memoria
   intrascendente.

## 6. Preguntas nuevas que la simulación devolvió

1. ¿La mitogénesis post-digital produce "canon instantáneo" — mitos sin
   variación textual? ¿Se aceleran los cismas cuando el relato sagrado no
   puede derivar?
2. ~~¿Los mitos de una civ colapsada deberían sobrevivir como arqueología
   (fosiles de memoria) que las siguientes civs pueden excavar? Hoy mueren
   con el archive.~~ **RESUELTA en la iteración nocturna**: implementado
   como mecanismo completo (sección 6b). El registro material de la muerta
   (monumentos) sobrevive; la viva del mismo planeta puede excavarlo.
3. ¿El monumento es fase previa del mito o competidor? En B coexisten;
   no se observó una memoria que sea las dos cosas en orden medible.
4. ¿`grievance_from_memory` puede iniciar una guerra que el contador crudo
   de guerras no explica? Falta observar una segunda guerra entre
   mismas partes (t > 6M de historia compartida hostil).
5. ¿Una memoria puede mitificarse DESPUÉS de institucionalizada? El código
   actual lo permite; no se observó en ningún brazo.

---

## 6b. Iteración nocturna: arqueología (capacidad sin ejercicio)

Mecanismo agregado después de cerrar los 7 frentes (respuesta a la
pregunta 2 de la sección 6). Una civ muerta no se lleva sus monumentos:
quedan en el planeta, y una viva del mismo planeta con capacidad puede
excavarlos y traducir el pasado ajeno a su propia memoria.

**Mecánica** (`core/memory_engine.py` + `modules/m20_memory.py:_archaeology`,
mismo ciclo del archivo vivo, 50K años):

- Presión = capacidad de la viva (literacy/tech/cultura/instituciones)
  × legibilidad de las ruinas (saliencia de fundación desgastada por
  decaimiento no lineal, vida media de evidencia material 200K años)
  × llamado de los mitos ajenos (×1 + sacredness/2 si la muerta sacralizó).
- Lo excavado = las memorias materializadas de la muerta (oficiales +
  mitos, deduplicadas). Entra con huella heredada + un paso de deriva
  cultural (0.35%/byte, más alto que la oral: es traducción, no recuento),
  intensidad atenuada (×0.6; ×0.8 si se adopta como mito) y los retellings
  acumulados del muerto viajando con el relato — la presión mitológica
  llega puesta. Si era sagrado para la muerta y la viva es religiosa,
  entra como `myth_adopted` y de ahí en adelante puede mitificarse por los
  caminos normales del motor.

**Resultado en datos reales: 0 excavaciones en ambos bancos.** Y las
causas, medidas, son distintas — cada una dice algo distinto:

- **Banco A** (8.34M años, 17 civs): 16 civs muertas, 14 del mismo planeta
  que la superviviente (civ-1, capacidad de excavación 1.0 — lista, con
  instituciones, tech 54). Pero ninguna muerta dejó monumentos: eran
  tribus de 10–40K años que nunca institucionalizaron nada. El cuello de
  botella es MATERIAL, no cultural. Sin estelas no hay qué leer.
- **Banco B** (5.85M años): las dos civs SIGUEN VIVAS. No hay muertas.
  Dato lateral valioso: longevidad de millones de años en el régimen
  mitológico-denso vs decenas de miles en el régimen base.

**La ventana arqueológica** (concepto emergente): la cadena necesaria es
(1) una civ institucionaliza memoria en piedra, (2) ESA civ colapsa,
(3) otra nace alfabetizada en el mismo planeta. Cada eslabón tarda
cientos de miles de años y los bancos de una noche no cierran la cadena.
La arqueología existe como potencia; el mundo aún no la ejercitó. Que un
mecanismo completo, testeado y cableado no dispare en 14M años de
historia combinada es un resultado qsd legítimo — y predice dónde
aparecerá: en la siguiente línea temporal donde una civ arquiva mucho y
muere.

**Verificación de determinismo preservado**: la corrida golden (1.6M,
seed 42) con el mecanismo incluido produjo snapshot BIT A BIT idéntico al
golden congelado pre-arqueología (sha256 37f08851...). El fork path-based
no consume el stream global; sin ruinas no hay forks nuevos ni memorias
nuevas. Cambio puro aditivo: historia intacta, capacidad nueva.

**Tests**: 10 nuevos (38 totales, todos OK) — capacidad contextual,
presión con/sin ruinas y con/sin mitos, legibilidad decreciente,
traducción determinística, mito adoptado condicionado a sacredness de
AMBAS, y cableo end-to-end del módulo (estado montado, tick real,
evento en el bus).

---

## 6c. Segunda iteración: destrucción de monumentos en guerra

El contra-mecanismo que cierra el circuito de la arqueología: la guerra
también se hace contra la memoria del otro. `destruction_pressure`
(odio acumulado × sacredness del atacante) sortea por batalla; si cae
un monumento del defensor, el registro oficial que sostenía pierde la
congelación (el canon digital resiste: los bits no arden) y el atacante
FORMA memoria del acto — el vandalismo es memorable. Lo destruido no
se excava.

**Datos**: 0 destrucciones en los bancos congelados (miden el régimen
anterior al mecanismo; la observación en caliente queda para la próxima
corrida larga). Golden re-verificado con el mecanismo incluido: snapshot
bit a bit idéntico (sha256 37f08851...) — en 1.6M años las civs jóvenes
aún no tienen monumentos que destruir. Aditivo puro, de nuevo.

**Tests**: 7 nuevos (45 totales, todos OK) — presión derivada de odio y
sacralidad, sagrados como blanco preferido, destrucción libera el decay
oficial, canon digital resiste, batalla end-to-end forma memoria del
acto en el atacante, determinismo del cableo.

---

## 7. Reproducir

```bash
# unitarios (rápido)
python -m unittest tests.test_memory_engine -v

# integración + golden (lento, ~5-8 min)
python -m unittest tests.test_memory_integration -v

# determinismo (dos corridas completas, ~15 min)
python scripts/determinism_check.py det1.json --stop-at 1600000
python scripts/determinism_check.py det2.json --stop-at 1600000
sha256sum det1.json det2.json   # deben coincidir

# laboratorio sobre corrida larga (tandas)
python scripts/sim_runner.py tests/config_memory_test.toml --checkpoint ckpt.pkl --budget 240
# ...repetir hasta stop_at; luego:
python scripts/memory_lab.py ckpt.pkl data_lab
```

Los datos crudos de las dos corridas de esta noche están en `data_lab/`
y `data_lab_b/` (incluidos `memory.json` y `memory_lab_report.json`).
