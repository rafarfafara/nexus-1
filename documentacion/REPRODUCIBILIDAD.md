# REPRODUCIBILIDAD — Fase 1 (tests RED)

*Cada hallazgo de `MATURIDAD.md` se reproduce como un test que **debe fallar** con el código actual. Un test que pasa aquí es un error de medición. Resultado registrado lote por lote; el pase a verde se documenta en `ESTADO.md` con su `attack-<id>.md`.*

**Motor bajo prueba:** `C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria\`
**Python:** `C:\Program Files\LibreOffice\program\python.exe` (3.12.13)
**Fecha de inicio:** 21/11/2026 · **Modo:** A/B · **git:** no

---

## Resultado Fase 1 (21/11/2026)

**21 tests ejecutados · 21 RED correctos · 0 pasaron mal.**

Comando: `"C:\Program Files\LibreOffice\program\python.exe" herramientas\test_red_nivel1.py -v`
Salida: `Ran 21 tests ... FAILED (failures=21)` — exit 1 (esperado).

Las 21 filas `R-001`…`R-021` quedan confirmadas como RED. La fila `R-022 …` (Nivel 2/3 sin verificación) **no se ejecutó** y sigue pendiente. Los 21 hallazgos tienen su archivo en `hallazgos/hallazgo-R-XXX.md`.

Entorno: hizo falta agregar `pylibs` al `sys.path` del runner (el motor importa `numpy` directamente en `core/types.py:22`); con eso los imports funcionaron y los fallos son de contrato, no de entorno.

---

## 1. Metodología del test RED

1. El test importa `core/types.py`, `core/state.py`, `core/events.py` del motor desde la ruta de verdad.
2. Verifica que exista el **campo abierto**, el **EventType** o el **módulo** que el mecanismo diseñado requiere.
3. Hoy **no existen** → el test falla con `AssertionError` o `ImportError` → es RED correcto.
4. Cuando se cablee el mecanismo, el mismo test pasa a GREEN y se cierra con `attack-<id>.md`.

---

## 2. Hallazgos — Batch 1 (10 mecanismos diseñados)

| ID | Categoría | Campo / Evento / Módulo esperado | Fuente del diseño | Resultado RED |
|---|---|---|---|---|
| R-001 | 24 FILOSOFÍA | `Civilization.worldview: dict` + `SimState.philosophy_archives` + `WORLDVIEW_ARTICULATED` | `MECANISMOS_NIVEL1.md §1` | ⏳ pendiente |
| R-002 | 32 FUTURO | `Civilization.future_imaginaries: dict` + `FUTURE_IMAGINARY_FORMED` | `§2` | ⏳ pendiente |
| R-003 | 33 ÉTICA | `Civilization.ethos: dict` + `ETHOS_CODIFIED` | `§3` | ⏳ pendiente |
| R-004 | 54 JUEGOS | `Civilization.play_practices: dict` + `GAME_PRACTICE_EMERGED` | `§4` | ⏳ pendiente |
| R-005 | 84 CIENCIA CIUDADANA | `citizen_science: dict` + `CITIZEN_SCIENCE_EMERGED` | `§5` | ⏳ pendiente |
| R-006 | 85 OPEN SOURCE | `commons_practices: dict` + `OPEN_COMMONS_FORMED` | `§6` | ⏳ pendiente |
| R-007 | 86 BLOCKCHAIN | `ledger_mode: str` + `SimState.ledger_archives` | `§7` | ⏳ pendiente |
| R-008 | 87 METAVERSO | `SimState.shared_worlds` + `world.mode: str` | `§8` | ⏳ pendiente |
| R-009 | 92 DESARROLLO SOSTENIBLE | `sustainability_posture: str` + `sustainability_archives` (y **no** `sustainability_index`) | `§9` | ⏳ pendiente |
| R-010 | 94 COMPORTAMIENTO | `behavioral_bias: dict` + `BEHAVIORAL_BIAS_ACTED` | `§10` | ⏳ pendiente |

---

## 3. Hallazgos — Batch 1b (11 categorías, congeladas)

*No se consolidaron por orden del usuario. Se registran usando la columna "Falta para el siguiente nivel" de `MATURIDAD.md`, sin diseño nuevo.*

| ID | Categoría | Hallazgo (de MATURIDAD) | Resultado RED |
|---|---|---|---|
| R-011 | 34 ESTÉTICA | Regla de juicio estético (solo `ART_MOVEMENT_EMERGED`) | ⏳ pendiente |
| R-012 | 50 ARQUITECTURA | Estilos/materiales/patrimonio (`PLANET_TERRAFORMED` no equivale) | ⏳ pendiente |
| R-013 | 51 MODA | Ciclos/industria (solo `cultural_output["moda"]`) | ⏳ pendiente |
| R-014 | 52 DEPORTE | Megaeventos/profesionalización | ⏳ pendiente |
| R-015 | 53 OCIO Y TURISMO | Flujos de turismo | ⏳ pendiente |
| R-016 | 66 TRANSPORTE | Métrica de flujo/infraestructura (solo radio tecnológico) | ⏳ pendiente |
| R-017 | 72 CONSUMO | Cultura de consumo como estado (solo oferta/demanda) | ⏳ pendiente |
| R-018 | 77 COMPLEJIDAD | Métrica propia (acoplamiento/diversidad) | ⏳ pendiente |
| R-019 | 79 TEORÍA DE JUEGOS | Código con pagos/estrategias | ⏳ pendiente |
| R-020 | 96 ECONOMÍA DE LA EXPERIENCIA | Emitir `AGENT_LEARNED` y exportar skills | ⏳ pendiente |
| R-021 | 97 ECONOMÍA DE LA LONGEVIDAD | Corrida que alcance la tecnología | ⏳ pendiente |

---

## 4. Hallazgos — Nivel 2/3 sin verificación propia

*Se registran después de los 21 anteriores; no se tocan hasta cerrar Fase 1.*

| ID | Categoría | Hallazgo | Resultado RED |
|---|---|---|---|
| R-022 … | 9, 19, 35, 36, 42, 43, 56, 78, 96/97… | Sin test/golden dedicado; extender `scripts/determinism_check.py` | ⏳ pendiente |

---

## 5. Registro de ejecución

*(Se llena con salida real del runner: fecha, comando, tests fallidos, tests que pasaron incorrectamente.)*

| Fecha | Comando | RED correctos | Pasaron mal | Estado |
|---|---|---:|---:|---|
| 21/11/2026 | `python.exe herramientas\test_red_nivel1.py -v` | 21 | 0 | ✅ RED confirmado |
| 21/11/2026 (cierre) | `python.exe herramientas\test_red_nivel1.py -q` | 0 fallos | — | ✅ 21/21 GREEN |
| 21/11/2026 | `python.exe -m unittest discover -s tests` (69 tests) | — | 2 fallos | golden (resuelto) + fingerprint (preexistente, `R-022`) |
| 21/11/2026 | `test_golden_bit_a_bit` tras regenerar golden | — | 0 | ✅ OK (208 s) |

---

## 6. A8 — grafo de contratos y fix de `BATTLE` (21/11/2026)

**Herramienta:** `herramientas/grafo_contratos.py` (estático, solo lectura).
**Gate:** `--check` → exit 0 solo si todo `bus.on` tiene emisor estático.
**Salida:** `CONTRATOS.md`.

| Comprobación | Resultado |
|---|---|
| Campos `SimState` | 43 |
| Escritos / leídos | 40 / 42 |
| Escritos sin lectura | 0 |
| Candidatos a cableado muerto | 0 |
| `EventType` definidos / emitidos / consumidos | 104 / 97 / 20 |
| Consumidos sin emisor | **0** (antes: `BATTLE`) |
| Definidos sin emisor | 7 (enum reservado o campo exportado de m21, sin handler) |

**Hallazgo:** `BATTLE` era consumido por `m20` (trauma + destrucción de monumentos) y solo
lo emitían los tests. Fix en `m8_diplomacy.py::_resolve_battle`. El evento lleva
`attacker`, `defender`, `attacker_wins`, `attacker_casualties`, `defender_casualties`,
`battles`.

**Determinismo / golden:** `scripts/determinism_check.py det_battle_1.json --stop-at 1600000`
→ SHA-256 `23ADF31A419679A7FF1DF4A6CEAF91012C1377008CC9CFE3436128583963A599`,
**byte-idéntico** al golden vigente. En esa ventana no hay batallas: el golden no se toca.
La ruta nueva se verifica en `tests/test_fase3_comportamiento7.py::test_c26` (mutación:
`BATTLE`→`CONFLICT` → `0 != 1`).

**Suite completa:** `Ran 131 tests in 437.529s — OK` (incluye golden e invariantes).

---

## 7. A8b — contratos en runtime (21/11/2026)

**Herramienta:** `herramientas/contratos_runtime.py` (instrumentación de una corrida real,
no modifica el motor). **Gate:** `--check` → exit 1 si algún handler lanza excepción.
**Salida:** `CONTRATOS_RUNTIME.md`.

Comando: `python contratos_runtime.py <motor> --stop 1600000 --check`

| Comprobación | Resultado |
|---|---|
| Ventana | seed 42, año 0 → 1 600 000 |
| Eventos emitidos / tipos | 2 444 / 24 |
| Handlers suscritos | 24 |
| Handlers invocados | **6** |
| Handlers no invocados en la ventana | **18** |
| Errores de handler | **0** (exit 0) |

**Lectura honesta:** el golden prueba determinismo, no cobertura reactiva. En esa ventana no
hay guerra, batalla, colapso, hambruna, epidemia, desastre natural, cisma, tratado ni
hipótesis de simulación; por eso 18 handlers quedan sin ejercitar y por eso `BATTLE` no movió
el golden. La ruta de batalla queda cubierta por unidad (c26), no por el golden.

Dos fallos del propio instrumento, corregidos antes de dar el número: no inicializaba el
contador de handlers no invocados (reportaba 6 en vez de 24) y colapsaba dos handlers
homónimos de módulos distintos (`_on_war_declared` en m19 y m20). El reporte final cuenta
24/24 con dueño (`Módulo.handler`).

---

## 8. A5 — re-verificación final del audit (21/11/2026)

| Comando | Resultado |
|---|---|
| `herramientas/estado_niveles.py` | `{3: 70, 4: 24}` · **0 por debajo de Nivel 3** |
| `herramientas/cobertura_categorias.py` | 102 categorías · **N0 0 / N1 0 / N2 0 / N3 18 / N4 84** |

El heurístico pasó de 22/80 a 18/84 respecto de la medición anterior. Es monótono: el tool
cuenta cualquier test que nombre la categoría como evidencia de Nivel 4 y solo se agregaron
tests. Ninguna categoría bajó. Ambas mediciones coinciden en 0 por debajo de Nivel 3.
