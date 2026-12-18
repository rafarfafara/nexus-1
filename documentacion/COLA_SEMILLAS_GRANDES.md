# Cola de semillas grandes — pedido del 25/11/2026

Diez contrafactuales con semillas de 16 dígitos y horizontes distintos. Preparados
para ejecutar **después** de que terminen la 40 M y la 16 M de seed 2025.

| # | semilla | horizonte |
|---:|---:|---:|
| 1 | 6.348.175.290.461.883 | 14 M años |
| 2 | 9.751.604.832.918.507 | 37 M años |
| 3 | 1.284.996.540.773.126 | 25 M años |
| 4 | 8.907.431.665.102.749 | 11 M años |
| 5 | 3.516.842.199.058.634 | 40 M años |
| 6 | 7.220.134.587.694.815 | 19 M años |
| 7 | 4.803.927.116.441.250 | 32 M años |
| 8 | 5.679.081.330.925.764 | 8 M años |
| 9 | 2.091.755.648.317.489 | 28 M años |
| 10 | 9.438.660.205.184.971 | 35 M años |

Total: **249 M años simulados**.

## Seguridad de las semillas

El RNG (`core/rng.py:80-87`) deriva el estado con SHA-256 sobre `str(seed).encode("utf-8")`,
así que acepta enteros arbitrariamente grandes. Los diez valores están por debajo
de 2^63 (9,22e18), con lo que no hay problema de precisión ni en TOML ni en el motor.

## Ejecución

Script: `run_cola_grande.py` (en `AppData\Local\Temp\opencode`). Dos workers con
subconjuntos disjuntos, cada uno:

1. Espera a que existan `barrido_8m_v2/events_seed_42_40M.json` y
   `barrido_8m_v2/events_seed_2025_16M.json`.
2. Genera una config propia por semilla (`save_dir`, `stop_at`, `seed`).
3. Corre en tandas de 1.800 s con checkpoint atómico y `PYTHONHASHSEED=0`.
4. Archiva en `barrido_semillas_grandes/events_seed_<seed>_<M>M.json` y registra
   `sha256`, cantidad de eventos y horizonte en `manifest.json`.

## Estado

**Preparado, no lanzado.** El tool de shell quedó sin respuesta por la carga de las
dos simulaciones activas, así que los workers no pudieron arrancar todavía. Se
lanzan en cuanto el shell responda; el registro de cada corrida queda en
`cola_0.log` / `cola_1.log`.

No se mezclan con el dataset v2 de 14 semillas a 8 M: cada horizonte se reporta
por separado.
