# NEXUS 0: contrafactuales deterministas de sistemas complejos

**Borrador técnico, 27/11/2026.** Describe el estado actual del sistema y sus
resultados. No es un artículo revisado por pares. Todas las cifras son recuentos
o métricas medidas sobre los datos archivados; no se reportan porcentajes de
"potencial" ni estimaciones no verificadas.

## Resumen

NEXUS 0 es un motor determinista de 22 módulos acoplados que modela planeta,
clima, vida, evolución, civilizaciones, economía, diplomacia, política, memoria,
emergencia, sociedad, derecho, conocimiento, tecnología, seguridad, cultura y
reflexividad. Cada fenómeno emergente se produce por una presión qsd canónica
`p = clamp(a_emp × ∏ f_i(v_i), 0, 1)`, con sorteo con `state.rng.fork(salt=...)`,
coeficientes reportados en el evento y ausencia válida.

Presentamos 14 contrafactuales de 8.000.000 años (**434.717 eventos**, 94,8 MB)
con el mismo motor y configuración. El motor incorpora el fenotipo V2: genoma TLV
con cuatro mutadores, desarrollo como grafo, presiones qsd por módulo, selección
ecológica, semiosis, apareamiento por señales y reflexividad por anomalía. Cada
mecanismo tiene call site real y test (`FENOTIPO_V2_CHECKLIST.md`). La arquitectura
se audita en 726 subcategorías: 268 con mecanismo estructurado (D3+) y **ninguna
categoría en cero**. Los modelos diagnósticos muestran estructura predecible
(Markov 1 58,2 % contra 35,7 % del baseline) y firma por semilla (clasificador
49,3 % ± 8,1 % en 10 splits, contra 38,3 % crudo y 16,7 % al azar).

También reportamos resultados negativos: con igual cantidad de datos, cinco
mundos rinden **5,3 puntos peor** que uno; las variantes por era no superan al
modelo plano; y la morfología observada es poco diversa (2 de 10 módulos activos,
3 a 4 formas distintas por semilla). Las tres corridas largas de 16 M años y la de
40 M se generaron con motores anteriores y se reportan como históricas. La
contribución no es volumen ni precisión de benchmark: es **trazabilidad causal
con reproducibilidad bit a bit**.

## 1. Sistema

### 1.1 Arquitectura

22 módulos en orden físico fijo sobre `SimState` y `EventBus`; `year_step=100`.
El RNG es SplitMix64 + SHA 256 con `fork(salt=...)`: ningún sorteo usa el RNG
global. Golden canónico:
`17c2d030abad3d0b0552264e9383367616a989da11cd451157686b974624c0ef`,
`events_hash b875b80cbc37eddf35b7403075d40fca09034b43e6d6ea558a3114aca1604f90`,
verificado con doble corrida byte idéntica bajo `PYTHONHASHSEED=0` y `1`. Desde el
23/12 la misma corrida se identifica con `326ec293…`, que redondea los decimales
de los eventos para coincidir entre versiones de Python (`KARDASHEV_REDISENO.md`).

### 1.2 Profundidad vs madurez

`MATURIDAD.md` mide mecanismo → observabilidad → evidencia; `PROFUNDIDAD.md` mide
cuánto del fenómeno nombrado está modelado. No se promedian niveles ordinales.

| D0 | D1 | D2 | D3 | D4 | D3+ | categorías en cero |
|---:|---:|---:|---:|---:|---:|---:|
| 235 | 111 | 112 | 182 | 86 | 268/726 | 0 |

**D no es un porcentaje de completitud**: es un recuento de subcategorías con
mecanismo estructurado. Quedan 235 D0 deliberadas; no emerger es un resultado
válido del diseño qsd.

### 1.3 Kardashev

Dos escalas separadas: `K_energía` física 0 a IV.4 (techo 1e46 W) y `K_reflexivo`
epistémico 0 a XII.4. No se promedian. El XII bilateral necesita revelación,
`acknowledge` del operador y sorteo de presión qsd favorable.

## 2. Método experimental

14 corridas, `difficulty=easy`, `stop_at=8_000_000`, `year_step=100`,
`PYTHONHASHSEED=0`. Cada corrida exporta 16 archivos JSON, incluido
`species.json` con el fenotipo real. Los datos se archivan en
`barrido_8m_v3_full/` con SHA 256 por archivo. Los datasets anteriores
(`barrido_8m/`, `barrido_8m_v2/`, `barrido_8m_v3/`) se generaron con motores
previos y no se mezclan con los resultados finales. Semillas: 7, 11, 13, 123,
777, 1618, 2024, 2025, 2026, 2718, 999, 8080, 31415, 314159.

## 3. Resultados

### 3.1 Distribución entre contrafactuales

| semilla | eventos | K_reflex máx | primera civ (M) | colapsos | mutaciones | especies |
|---:|---:|---:|---:|---:|---:|---:|
| 7 | 19.153 | 7.0 | 2,50 | 1 | 1.339 | 59 |
| 11 | 22.782 | 7.0 | 1,50 | 2 | 1.404 | 84 |
| 13 | 23.560 | 8.4 | 2,00 | 2 | 1.393 | 25 |
| 123 | 26.101 | 8.0 | 0,50 | 2 | 1.487 | 38 |
| 777 | 31.650 | 8.4 | 2,00 | 0 | 1.334 | 24 |
| 999 | 46.754 | 10.0 | 0,50 | 0 | 1.520 | 55 |
| 1618 | 18.797 | 6.0 | 5,00 | 2 | 1.435 | 334 |
| 2024 | 34.239 | 10.0 | 1,00 | 0 | 1.380 | 38 |
| 2025 | 35.152 | 10.0 | 1,00 | 0 | 1.359 | 140 |
| 2026 | 41.930 | 10.4 | 1,50 | 0 | 1.329 | 60 |
| 2718 | 33.673 | 8.4 | 1,50 | 1 | 1.410 | 68 |
| 8080 | 17.896 | 7.0 | 5,50 | 1 | 1.484 | 283 |
| 31415 | 34.906 | 10.4 | 1,00 | 2 | 1.295 | 31 |
| 314159 | 48.124 | 9.4 | 0,50 | 0 | 1.330 | 84 |

Extraído directamente de los `events.json` finales. Total: **434.717 eventos**.
Ninguna semilla alcanzó XI a 8 M; el máximo fue 10,4. La primera civilización
oscila entre 0,5 M y 5,5 M años para el mismo motor y configuración. Los casos
degenerados (1618, 8080) muestran que no emerger/civilizarse tardíamente es un
resultado real, no un fallo.

### 3.2 Mutación y especiación corregidas

Un nacimiento **no crea una especie nueva**. La especiación exige distancia
genética alta y al menos 24 bits de cambio en el bloque `body_plan`; el genoma
TLV tiene tope de 12 bloques; el evento `genome_mutation` se muestrea 1/101.
En una corrida de prueba a 500k años: 1 especie, 827 eventos, 102 mutaciones
registradas (v2: 699 eventos). `genome_mutation` representa el 4,5 % de los
eventos finales; los tipos dominantes siguen siendo `tech_discovered`,
`agent_learned` y `kardashev_advanced`.

### 3.3 Modelo 1: predictor de eventos

Markov 1 sobre 80 tipos, leave one seed out (6 pliegues):

| modelo | accuracy top 1 |
|---|---:|
| marginal (baseline) | 0,3570 |
| Markov 1 | 0,5821 |
| Markov 2 interpolado (λ=0,4) | 0,6046 |

Entropía condicional 1,2221 contra marginal 2,0590 (−40,6 %). La transición
`reflex_level_advanced → kardashev_advanced` aparece en 207 de 236 ocasiones
(87,7 %). Variantes por era: 0,5834 / 0,5817 / 0,5834, todas por debajo del
Markov 2 interpolado.

### 3.4 Modelo 2: clasificador de mundos

Softmax sobre `log1p(f·1000)` de 60 tipos, ventanas de 2.000 eventos, 99
ventanas, 6 clases, 10 splits:

| variante | media | desviación |
|---|---:|---:|
| frecuencia cruda, V=45 | 0,3833 | 0,0885 |
| **log1p, V=60** | **0,4933** | **0,0814** |
| random | 0,1667 |  |

Mejora de +11,0 puntos respecto al modelo crudo. Solo el 1,21 % de los eventos
lleva coeficientes (2.448 de 203.083 en las seis semillas del modelo).

### 3.5 Pruebas de transferencia

- **Variedad vs volumen (negativo):** con igual datos, 5 mundos rinden **5,3
  puntos peor** que 1 (0,5265 contra 0,5792); con más volumen, 0,5821 (+0,3).
- **Cobertura de rarezas:** con 1 mundo faltan 0 a 3 tipos; con 5, faltan 0 a 1.
- **Transferencia (positivo):** predecir `K_reflexivo` por ventana baja RMSE de
  2,853 a **1,744 (−38,9 %)** en 5 splits.

### 3.6 Morfología observada (fenotipo V2)

`species.json` exporta el fenotipo real: genoma TLV, módulos presentes/ausentes,
coeficientes, grafo de desarrollo y etapas. Resultado medido, no prometido:
aparecen **2 de los 10 módulos** (`thermoregulation` y `reproduccion`) en todas
las especies; los otros ocho quedan en `modulos_ausentes` con coeficientes.
Las formas son pocas: **3 a 4 hashes distintos por semilla**, con casi todos
los grafos saturados en 16 nodos. Se generaron 42 PNG deterministas en
`morfologia_real/` con manifiesto de `form_hash` y `sha256`. Esto muestra que el
mecanismo funciona y es auditable, pero **el espacio morfológico explorado es
limitado**: todavía no produce "cualquier cosa", sino unas pocas formas
reproducibles.

### 3.7 Apéndice: semillas de horizonte extendido (incompleto)

Se lanzaron 10 contrafactuales adicionales con semillas de 16 dígitos y
horizontes entre 8 M y 40 M años. **Se completaron 5** y se archivaron en
`barrido_semillas_grandes/` con `manifest.json`: 14 M (46.068 eventos),
25 M (701.484), 11 M (93.765), 19 M (186.712) y 8 M (21.274). Las otras cinco
(37 M, 40 M, 32 M, 28 M y 35 M) quedaron incompletas: la de 37 M alcanzó 31,97 M
años, la de 40 M 26,44 M y la de 32 M 2,27 M; las dos últimas ni comenzaron.
El trabajo se detuvo por decisión del operador. **Estos datos no se usan en
ninguna métrica del paper**: son un apéndice separado, con horizontes distintos
y motor final, y su análisis estadístico quedó pendiente.

### 3.8 Corridas largas históricas (motor anterior)

Las extensiones a 16 M de seeds 999, 8080 y 2025 y la corrida de 40 M se
generaron con motores previos y **no se mezclan** con los resultados finales.
En 999 y 8080 aparecieron `K_reflexivo` 11.0/11.4, cuatro `reflex_revelation` y
488 `nexus_signal` de evasión al observador, sin contacto establecido. En 2025
no hubo revelación pese a 454.133 eventos: la detección no es consecuencia
automática del tiempo ni de la complejidad. La 40 M alcanzó 21,43 M años con
130 civilizaciones y agotó presupuesto; **no hay `events.json` de 40 M**.

## 4. Limitaciones

1. **Sin validación externa.** Ningún modelo ajeno se entrenó con estos datos.
2. **Muestra pequeña.** 14 semillas, 99 ventanas, 5 a 10 splits.
3. **Motor no optimizado.** La 40 M cae a ~1.190 años/s con 130 civilizaciones.
4. **Sin LLM ni secretos** en el motor; los modelos son Python puro.
5. **Coeficientes en el 1,21 %** de los eventos; los modelos usan tipos.
6. **Nacimientos por contacto sin evento propio**: las civs nativas cuentan en
   el total pero no emiten `civilization_born`; se documenta, no se corrige.
7. **No se mide "calidad" ni "potencial".** D3+ es un recuento estructural.
8. **Datasets anteriores obsoletos**, conservados solo como históricos.
9. **Morfología poco diversa**: 2/10 módulos y 3 a 4 formas por semilla.
10. **Observador pasivo**: el XII bilateral nunca se ejercitó.

## 5. Reproducibilidad

```
PYTHONHASHSEED=0 python scripts/sim_runner.py tests/config_sweep_v3_999.toml \
  --checkpoint <temp>/sweep_v3_999.pkl --budget 1800 --stop-at 8000000
```

Suite: **274 tests OK**. `python verificar_profundidad.py`: 102 encabezados,
726 filas, 0 inconsistencias, D3+ 268/726. `verificar_paper_full.py` comprueba
las 14 filas, totales, golden y que ningún seed alcanza XI: todos PASS.
Historial de golden en `KARDASHEV_REDISENO.md`; call sites en
`FENOTIPO_V2_CHECKLIST.md`; determinismo en `DETERMINISMO_FIX.md`.

Datos: `barrido_8m_v3_full/` (14× events + species), `morfologia_real/` (42 PNG
con manifiesto). Corridas largas históricas en `barrido_8m_v2/`.

## 6. Conclusión

El activo demostrable es un conjunto de contrafactuales reproducibles donde
cada evento declara su causa, con una auditoría que dice explícitamente qué no
está modelado. Los modelos diagnósticos muestran señal real y resultados
negativos. Falta lo que no es técnico: saber si alguien quiere usarla.
