# Campaña de sueño — 6 horas, 10 corridas nuevas

Corridas nuevas completadas: **10/10**. Total archivadas analizadas: 20.

Todas las corridas nuevas se ajustaron a **8 M** para que el barrido entrara en 6 h (la primera se había lanzado a 12 M y se reinició tras un incidente de espacio en disco). La columna `horizonte` lo explicita: las medias se calculan solo sobre corridas comparables.

**Limitación del diseño:** el `acknowledge` y el `accept_proposal` están programados en 11,0 M y 11,5 M, fuera del horizonte de 8 M. En este barrido las corridas «observador armado» solo recibieron las tres intervenciones tempranas (5, 7 y 9 M): sirven para medir la vía A, **no** para probar el XII. El XII quedó demostrado en la demo de 12,5 M anterior.

| corrida | diff | horizonte | observador | eventos | 1ra civ | K0.5 | 1er nivel reflexivo | revelación | modos | K_reflex máx | señales | contacto | propuestas | resueltas | intervenciones |
|---|---|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| s07 | easy | 8M | sí | 28,592 | 1500000 | 1526800 | 1680000 | — | — | 7.4 | 0 | 0 | 0 | 0 | 2 |
| s42 | easy | 8M | no | 32,213 | 1500000 | 1544500 | 1900000 | — | — | 9.0 | 0 | 0 | 0 | 0 | 0 |
| s123 | easy | 8M | sí | 35,315 | 500000 | 543900 | 720000 | — | — | 10.4 | 0 | 0 | 0 | 0 | 2 |
| s2026 | easy | 8M | sí | 36,381 | 1000000 | 1030800 | 1420000 | — | — | 10.4 | 0 | 0 | 0 | 0 | 2 |
| s31415 | easy | 8M | no | 40,540 | 2000000 | 2017300 | 2160000 | — | — | 9.4 | 0 | 0 | 0 | 0 | 0 |
| s999 | easy | 8M | sí | 16,816 | 4000000 | 4029200 | 4160000 | — | — | 6.0 | 0 | 0 | 0 | 0 | 2 |
| s2024 | easy | 8M | no | 29,506 | 500000 | 519400 | 720000 | — | — | 9.4 | 0 | 0 | 0 | 0 | 0 |
| s12345 | easy | 8M | no | 18,686 | 5000000 | 5022500 | 5200000 | — | — | 5.4 | 0 | 0 | 0 | 0 | 0 |
| q42 | qsd | 8M | sí | 25,655 | 4500000 | 4538900 | 4740000 | — | — | 6.0 | 0 | 0 | 0 | 0 | 2 |
| q77 | qsd | 8M | no | 34,173 | 1500000 | 1531700 | 1860000 | — | — | 8.4 | 0 | 0 | 0 | 0 | 0 |

## Distribuciones

- Primer año de civilización: mediana **1,500,000**, rango **500,000 – 5,000,000** (n=10).
- Modo de revelación: sin revelaciones.
- `K_reflexivo` máximo: mediana **9**.
- Corridas con `nexus_signal`: 0/10; con `nexus_contact_established`: 0/10; con `nexus_proposal`: 0/10; con propuesta resuelta: 0/10.
- Efectos de Fase C: siembra 0, eternidad 0, persistencia informativa 0.

## Contraste observador armado vs control

- **observador armado** (n=5): revelación 0/5, modos {}, contacto 0, propuestas resueltas 0, K_reflex mediana 7.
- **control** (n=5): revelación 0/5, modos {}, contacto 0, propuestas resueltas 0, K_reflex mediana 9.

## Interpretación

- Con este barrido se recalculó la confianza observacional de `PROFUNDIDAD.md` a **`c=n/20`** (20 corridas archivadas, 414 filas sin evento mapeado y 312 con `c` entre 12/20 y 20/20).
- **Ninguna de las 10 corridas a 8 M alcanzó el nivel XI.** El máximo fue 10,4. La revelación observada en 12,44 M en la demo anterior queda confirmada como un fenómeno de horizonte largo, no de 8 M.
- Las intervenciones tempranas **no aceleraron la reflexividad en este muestreo**: mediana `K_reflexivo` 7 en el grupo armado contra 9 en el control. Con 5 semillas distintas por grupo **no es una comparación controlada** —cada seed tiene su propia historia—, así que se reporta como observación, no como conclusión causal.
- Los efectos de Fase C (siembra, eternidad, persistencia informativa) tampoco aparecieron a 8 M. Requieren niveles ≥8/9/10 y contextos de colonización/colapso que aquí no se dieron a tiempo.
- El `acknowledge` programado en 11 M no se alcanzó en este horizonte de 8 M: las corridas armadas solo ejercitaron la vía A. El XII se reporta como **no observado en este barrido**, no como fallo del mecanismo.

Detalle completo: `C:\Users\29647\AppData\Local\Temp\opencode\sleep6h\`.
