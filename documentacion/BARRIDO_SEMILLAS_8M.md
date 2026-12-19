# Barrido de semillas, 6 corridas a 8 M años (24/11/2026)

> **Documento histórico (dataset v1).** Generado antes del fix de determinismo. El
> barrido vigente es `barrido_8m_v2/` (14 semillas, 512.791 eventos) y sus cifras
> están en `PAPER_NEXUS0.md` §3.1. Este archivo se conserva como registro.

Corridas del motor **actual** (con T0.4, cat. 40, cat. 16 y cat. 22), `difficulty=easy`,
`stop_at=8_000_000`, `year_step=100`. Se lanzaron 8 semillas en tandas de un proceso;
sobrevivieron 6 completas. Las dos restantes (12345 y 77) se perdieron por espacio en
disco, al igual que el export de la corrida larga de 40 M (ver abajo).

## Distribución observada

| seed | eventos | campos nuevos (7) | cultural_field | aparatos (6) | K_reflex máx | colapsos |
|---:|---:|---:|---:|---:|---:|---:|
| 123 | 46.373 | 39 | 21 | 3 | 10.4 | 0 |
| 2024 | 36.019 | 26 | 14 | 2 | 10.0 | 0 |
| 2026 | 47.257 | 51 | 27 | 4 | 10.4 | 0 |
| 31415 | 50.280 | 52 | 28 | 4 | 9.4 | 0 |
| 7 | 33.684 | 26 | 14 | 2 | 7.4 | 0 |
| 999 | 18.660 | 15 | 8 | 1 | 6.0 | 2 |

Los siete campos culturales (`cultural_field_formed`) y los seis aparatos
(`justice_apparatus`, `political_institutions`, `education_system`,
`information_regime`, `gender_norms`, `experience_economy`) aparecen en **las 6 semillas**.

## Hallazgos

1. **Los mecanismos nuevos emergen siempre, y su frecuencia no es arbitraria.**
   Cada aparato se articula exactamente **una vez por civilización** (3 civs → 3 eventos
   en seed 123; 4 civs → 4 en 2026 y 31415; 1 civ → 1 en 999). Los campos culturales
   escalan a ~7 por civilización. No es ruido de logging: es estado por civ con
   inercia y sorteo con `rng.fork`.

2. **`K_reflexivo` sigue sin alcanzar XI a 8 M.** Rango observado 6.0 a 10.4,
   mediana ~9.7. Confirma el informe de la campaña de sueño anterior (máx 10.4 a 8 M).
   El XI sigue siendo fenómeno de horizonte largo.

3. **El observador bilateral no se activa a 8 M en ninguna semilla.**
   Cero `reflex_revelation`, `nexus_signal`, `nexus_contact_established` o propuestas.
   Disponible ≠ ejercido, igual que en la demo de 12,5 M.

4. **La semilla 999 es el caso degenerado:** 1 sola civilización viva, 2 colapsos,
   K_reflex 6.0, la mitad de eventos que la media. Es la prueba de que "no emerge"
   es un resultado real del espacio de posibilidades, no un fallo.

5. **Los contrafactuales son reproducibles y están trazados.** Cada corrida exporta
   `events.json` con coeficientes y `salt` en los campos emergentes. Esto es lo que
   el negocio de datos contrafactuales vendería: no volumen (18k a 50k eventos), sino
   distribución entre semillas con procedencia.

## Corrida larga de 40 M (seed 42), incompleta por disco

Alcanzó **19.600.100 años** en 11.030 s antes de agotar el espacio al escribir el
checkpoint. No exportó `events.json`, así que **no hay datos analizables de esa corrida**;
solo el progreso del log:

| año | civilizaciones | año | civilizaciones |
|---:|---:|---:|---:|
| 2 M | 3 | 12 M | 23 |
| 8 M | 8 | 16 M | 65 |
| 10 M | 17 | 19,6 M | 107 (80 vivas) |

Velocidad: 1.777 años/s de media, pero cayó a ~180 años/s al final. El motor se
degrada sobrelinealmente con el número de civilizaciones. Para llegar a 40 M harían falta
varias horas más y ~1 GB de disco para el checkpoint. **Aclarado: no se llegó a 40 M.**

Los `events.json` están archivados en `barrido_8m/events_seed_<seed>.json`,
dentro de esta misma carpeta de documentación, para que no dependan de archivos
temporales.

## Ampliación: 8 semillas nuevas (24/11/2026)

Segunda tanda, 8 M años cada una, mismos `save_dir` separados y config estándar:

| semilla | eventos | K_reflex máx | civs vivas | colapsos | campos emergentes |
|---:|---:|---:|---:|---:|---:|
| 11 | 30.696 | 7.4 | 1 | 1 | 69 |
| 13 | 28.880 | 9.0 | 0 | 1 | 44 |
| 1618 | 25.471 | 9.4 | −1 | 2 | 27 |
| 2025 | 17.347 | 4.4 | 1 | 1 | 29 |
| 2718 | 37.226 | 9.4 | 1 | 1 | 79 |
| 314159 | 48.677 | 9.4 | 2 | 0 | 115 |
| 777 | 29.775 | 8.4 | 1 | 0 | 64 |
| 8080 | 48.801 | 9.4 | 6 | 1 | 141 |

**Total nuevo: 266.873 eventos, 55 MB.** El dataset completo queda en 14 semillas.

Hallazgos:
- **Ninguna alcanzó XI** (rango 4.4 a 9.4). Refuerza lo observado: el XII es horizonte largo.
- **Seed 2025 es otro caso degenerado**: K 4.4, 1 civilización viva, la mitad de eventos que la media. Se suma a 999 como prueba de que "no emerger" es resultado real.
- **Seed 8080 es el polo opuesto**: 8 civilizaciones, CO₂ 419,9 ppm, 141 campos emergentes.
- **Seed 1618 reporta −1 civilizaciones vivas** (más colapsos que nacimientos en el export). Es una inconsistencia de contabilización a corregir, no un mecanismo nuevo; se documenta sin disfrazar.

## Aclaración de velocidad

Los logs de la tanda dan 8.000.000 años en 1.213,8 s = **6.591 años/s**.
Entonces 100 años tardan **0,015 s**, y a 5× **0,003 s**. El número de "12 minutos
cada 100 años a 5×" no coincide con ninguna medición del motor; queda descartado.

## Limpieza hecha

Se borraron temporalmente 8 instaladores `.exe` ya usados de `Downloads` (1.347 MB,
con aprobación) y el checkpoint fallido `long40m.pkl` (265 MB). No se borró ningún
`events.json` ni dato del proyecto. Estado final de disco: ~573 MB libres.
