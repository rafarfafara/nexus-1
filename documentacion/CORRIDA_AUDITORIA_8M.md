# Corrida de auditoría, 8.345.100 años, configuración por defecto

**Propósito:** contrastar con datos reales las conclusiones de `PROFUNDIDAD.md` y verificar si el "máximo de Kardashev" es gradual o un artefacto.

## Condiciones

| Parámetro | Valor |
|---|---|
| Config | `config.toml` del proyecto, **sin modificaciones de régimen** |
| Dificultad | `qsd` (no `easy`) |
| Seed | 42 (no 7) |
| `tech_speed` | `normal` (no `fast`) |
| Mutación | 0,1 % (no 0,5 %) |
| Horizonte | 8.345.100 años |
| Tiempo real | **1.698,7 s = 28,3 min** |
| Tasa | **4.913 años/s** |
| Aislamiento | `save_dir` y checkpoint en `AppData\Local\Temp\opencode\nexus_audit_8m\`; no tocó `data/`, `data_lab*` ni el golden |

Nota sobre la tasa: en esta corrida el número que imprime `sim_runner.py` es correcto porque arrancó en año 0. El error (dividir el año acumulado por el tiempo de la tanda) aparece **solo al reanudar desde checkpoint**; ahí hay que calcular con deltas.

## Resultado principal: Kardashev

|    | Corrida defaults (esta) | Laboratorio (`easy`/`fast`/seed 7) |
|---|---:|---:|
| Primera civilización | **4.500.000** | ~1.500.000 |
| Hito 0.5 / 1.0 | 4.538.000 | 1.522.000 |
| Hitos 2.4 → 12.0 | **4.570.000** | 1.569.000 a 1.571.000 |
| `kardashev_energy` | 12.4 ("Nexus absoluto") | 12.4 |
| Compuesto reportado | **3,01** | 3,00 |
| Tiempo de reloj hasta el salto | ~16 min | ~5 a 13 min |

**El salto no es gradual.** Los 14 hitos (0.5, 1.0, 1.2, … 11.0 "Detección de NEXUS 0", 12.0 "Contacto con el Creador") se emiten en **32.000 años simulados** (4.538.000 → 4.570.000). Causa confirmada en código: `procedural_tech` escala `power_per_capita` por `10^(2·(tier−max_tier))` y `energy_to_kardashev` devuelve 12.4 cuando `power_w > 1e50`. Es un techo de potencia, no una progresión física.

El **compuesto sigue estancado en ~3.0** aunque la energía sea 12.4. Civ con mayor energía: energía 12.4, militar 0,501, ciencia 0,3606, cultura 0,0148, economía 1,6753 → compuesto 2,9903. Las cuatro dimensiones no energía son `log10(x)/10`: más años no las mueven.

## Tecnología

| Hito | Año |
|---|---:|
| primer tech | 4.500.000 |
| tier ≥ 5 | 4.601.000 |
| tier ≥ 10 | 4.932.000 |
| tier ≥ 20 | 5.578.000 |
| tier ≥ 40 | 6.854.000 |
| tier ≥ 80 | nunca en 8,3 M |

6.363 descubrimientos, repartidos 904 / 2.000 / 1.961 / 1.147 / 351 por millón de años (4M a 8M). El pico está en 5M a 6M; después cae. `civ-1` termina en tier 49,2 con población 19.999.999.999 (tope de capacidad).

## Primeras apariciones (año simulado)

| Fenómeno | n | Primero |
|---|---:|---:|
| inteligencia / civilización | 1 | 4.500.000 |
| colapso de civilización | 1 | 4.592.000 |
| moneda creada | 2 | 4.550.000 |
| tratado comercial | 2 | 4.590.000 |
| institución fundada | 8 | 4.520.000 |
| economía circular adoptada | 2 | 4.660.000 |
| guerra declarada / paz | 1 / 1 | 4.716.000 / 4.737.000 |
| 22 batallas | 22 | 4.716.000 |
| consciencia IA | 2 | 4.830.000 |
| ciberataque | 16 | 4.900.000 |
| hipótesis de simulación | 2 | 5.320.000 |
| cisma religioso | 12 | 5.860.000 |
| guerra civil | 4 | 5.800.000 |
| IA rogue | 2 | 6.200.000 |
| derechos expandidos / restringidos | 6 / 11 | 6.320.000 / 6.560.000 |
| nueva religión | 105 | 4.780.000 |
| revolución | 2 | 8.080.000 |
| epidemia | 1 | 8.294.000 |
| eras clasificadas | 8 | 1.000.000 |

## No emergencia observada (resultado válido, no ausencia de código)

`language_diverged`, `civil_religion`, `disarmament`, `war_crime_tribunal`, `famine`, `currency_collapsed`, `open_commons_formed` = **0 eventos** en 8,3 M años.

- `language_diverged` sí ocurrió en el laboratorio (1 vez): es dependiente de semilla/config, no inexistente.
- Los demás son coherentes con los niveles asignados en `PROFUNDIDAD.md`: mecanismo presente, desenlace no alcanzado o solo detectado.

## Confirmación de los campos abiertos de `m21`

Sí emiten y se exportan, pero siguen sin lector fuera del export:

| Evento | n | Primero | Campo escrito (ejemplo `civ-1`) |
|---|---:|---:|---|
| `worldview_articulated` | 35 | 4.980.000 | `epistemologia.kind = auto` (8.320.000) |
| `ethos_codified` | 15 | 4.720.000 | `normativa.rule = consecuencialista` (7.660.000) |
| `future_imaginary_formed` | 8 | 5.080.000 | `renacimiento`, `utopia` con salience ~0,91 |
| `game_practice_emerged` | 47 | 4.680.000 | `emergente`, `institucional`, `importada` |
| `citizen_science_emerged` | 56 | 4.740.000 | `participation 0,8298`, gobernanza institucional |
| `behavioral_bias_acted` | 8 | 4.680.000 | `anclaje`, `marco`, `_aversion`, intensidad ~0,017 |
| `open_commons_formed` | 0 |  | sin commons |

Esto **confirma D1** para FILOSOFÍA, FUTURO, ÉTICA, JUEGOS, CIENCIA CIUDADANA y ECONOMÍA DEL COMPORTAMIENTO: hay evento y campo, cero consecuencia mecánica.

## Lo que cambia y lo que no

**Cambia:**
- Mis estimaciones anteriores: venían del laboratorio acelerado. En defaults la civilización aparece a 4,5 M, no a 1,5 M. El horizonte útil es 8,3 M, no 3,5 M.
- La velocidad real es ~4.900 años/s, el doble de mi estimación conservadora (2.500 a 3.000), porque hay 3 civs y 11k agentes en vez de 17 civs.
- Con 28 min se cubre todo lo que importa: no hace falta 100 M ni 4.000 M.

**No cambia:**
- Ningún nivel D de `PROFUNDIDAD.md`. La corrida confirma lo que el código ya decía; no agrega lectores nuevos a los campos de `m21`.
- El compuesto de Kardashev no escala por más tiempo: es un límite de la fórmula, no del horizonte.

## Datos del export

`events.json` 27.761 eventos · `world.json` · `civilizations.json` (3 civs, 2 vivas) · `figures.json` 232 · 16 especies (7 vivas) · 7 planetas alcanzados · 13 colonizaciones · 76 terraformaciones · CO2 401 ppm · gini 0,461 · corrupción 0,312 · 51 movimientos sociales · 9 gobernantes · 2 monedas.

Informe detallado: `AppData\Local\Temp\opencode\nexus_audit_8m\informe.txt`.
