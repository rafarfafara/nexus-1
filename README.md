# NEXUS 0 / NEXUS 1, copia de trabajo aislada

Este README es una **copia** del original. El original no fue modificado.
Generado: 2026-12-18 17:16:00

---

# NEXUS 0

Motor de simulación determinista de sistemas complejos. 22 módulos acoplados
sobre `SimState` y `EventBus`: planeta, clima, vida, evolución, civilizaciones,
economía, diplomacia, política, memoria, emergencia, sociedad, derecho,
conocimiento, tecnología, seguridad, cultura y reflexividad.

Cada fenómeno emerge de una presión qsd canónica

```
p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
```

con sorteo con `state.rng.fork(salt=...)`, coeficientes reportados en el evento
y **ausencia válida** (no emerger también es un resultado).

**Sin LLM, sin secretos, sin dependencias externas** en el motor. Python 3.11+
(stdlib). Los modelos diagnósticos son scripts externos en Python puro.

## Resultado principal

- 14 contrafactuales de 8.000.000 años: **434.717 eventos**, 94,8 MB en
  `barrido_8m_v3_full/`, con `events.json` + `species.json` y SHA 256 por archivo.
- Fenotipo V2 integrado: genoma TLV, desarrollo como grafo, presiones qsd,
  selección ecológica, semiosis y reflexividad por anomalía, con 42 imágenes
  deterministas de morfología real en `morfologia_real/`. Resultado medido:
  2 de 10 módulos activos y 3 a 4 formas por semilla.
- Corridas largas de 16 M y 40 M: **históricas** (motor anterior), no mezcladas
  con el dataset final. En dos de tres largas apareció la evasión al observador,
  sin contacto establecido.
- Auditoría de profundidad: 726 subcategorías, D3+ 268/726, 0 categorías en cero.
- Golden `17c2d030…` byte idéntico con doble corrida (`PYTHONHASHSEED=0` y `1`).
- Suite: **274 tests OK**.

Paper técnico: **[`PAPER_NEXUS0.md`](PAPER_NEXUS0.md)**. Demo interactiva
autocontenida: [`demo/index.html`](demo/index.html) (datos finales).

## Reproducir una corrida

```bash
PYTHONHASHSEED=0 python scripts/sim_runner.py tests/config_sweep_v3sp_999.toml \
  --checkpoint <temp>/sweep_v3sp_999.pkl --budget 1800 --stop-at 8000000
```

`Config.load` falla con `FileNotFoundError` si la config no existe: no cae a
defaults (eso causó dos corridas inválidas con seed 42, ya documentadas).

Verificación de profundidad y determinismo:

```bash
python verificar_profundidad.py          # 102 headers / 726 filas / 0 inconsistencias
python verificar_paper_full.py           # 19 chequeos: tablas, total, golden
python scripts/determinism_check.py out.json --stop-at 1600000
python -m unittest discover -s tests -q  # 274 tests
```

## Estructura del motor

```
nexus0_memoria/
├── core/        # config, engine, state, RNG, eventos, tipos, módulos de cálculo
├── modules/     # m1…m22, uno por subsistema, setup()/tick()
├── scripts/     # sim_runner, determinism_check, operator_agent, laboratorios
├── tests/       # 238 tests, incluidos golden y tests de mutación
└── run_mega.py
```

La documentación (este directorio) contiene:

| Archivo | Contenido |
|---|---|
| `PAPER_NEXUS0.md` | Paper técnico con todas las cifras vigentes (v2) |
| `ESTADO.md` | Estado autoritativo del proyecto |
| `PROFUNDIDAD.md` | Auditoría D0 a D4 de 726 subcategorías |
| `DETERMINISMO_FIX.md` | Bug de `PYTHONHASHSEED`, fix y prueba cruzada |
| `BARRIDO_SEMILLAS_8M.md` | Barrido v1 (histórico) |
| `MODELO_EVENTOS.md`, `VALIDACION_TRANSFER.md` | Modelos v1 (históricos) |
| `BACKLOG_PROFUNDIDAD.md` | Inventario priorizado de trabajo pendiente |
| `MUESTRA_CONTRAFACTUALES.md` | Muestra showable con datos v2 |
| `demo/index.html` | Explorador + clasificador + n gram en el browser |

## Límites honestos

- Sin validación externa: ningún modelo ajeno se entrenó con estos datos.
- Muestra pequeña: 14 semillas, 112 ventanas, 5 a 10 splits.
- Motor no optimizado: ~5.000 años/s; una corrida de 40 M murió por disco.
- El observador es pasivo: hay evasión, pero nunca hubo contacto establecido.
- `barrido_8m/` y `modelo_final.json` son v1 y **no se usan en ninguna cifra**.

No se publicó, subió ni envió nada a servicios externos. Licencia: **Apache License 2.0** (archivo `LICENSE` en la raíz del repositorio NEXUS 1).
