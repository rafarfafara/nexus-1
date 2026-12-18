# Instalación y reproducción — NEXUS-0 / NEXUS-1

**Modelo responsable:** `volume` (Hy4 flash) · **Verificado:** 18/12/2026 en la copia aislada.

## Requisitos

- Python **3.11+** (probado con CPython 3.12).
- `numpy` — requerido en la práctica: `core/types.py` y `modules/m2_climate.py` lo importan
  sin guarda; `modules/m1_planet.py` tiene ruta opcional (`_HAS_NUMPY`) que cae a stdlib.
- Sin LLM, secretos, APIs externas ni GPU. Sin servicios en red.

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt`:
```
numpy>=1.24
```

## Variables de entorno en Windows

La consola cp1252 no puede imprimir el carácter `✓` que el motor usa en `setup()`.
**Obligatorio** antes de correr:

```powershell
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONHASHSEED   = "0"
```

Sin `PYTHONIOENCODING`, la corrida muere con `UnicodeEncodeError` en
`core/engine.py:145` (fallo de entorno, no del motor).

## Comando canónico (8 millones de años)

```bash
PYTHONHASHSEED=0 python scripts/sim_runner.py tests/config_sweep_v3_999.toml \
  --checkpoint <temp>/sweep_v3_999.pkl --budget 1800 --stop-at 8000000
```

## Smoke test verificado (1.000 años, 3 eventos)

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONIOENCODING = "utf-8"
python scripts/sim_runner.py tests/config_smoke_v3_999.toml \
  --checkpoint <temp>/smoke.pkl --budget 120 --stop-at 1000
```

**Salida real verificada:** `EXIT=0`; 13 archivos JSON exportados
(`events.json`, `species`-equivalentes, `world.json`, etc.); 3 eventos:
`world_generated`, `climate_settled`, `life_seeded`. Tiempo: segundos.

## Suite completa

```bash
python -m unittest discover -s tests -q     # 274 tests
python verificar_profundidad.py             # 102 headers / 726 filas / 0 inconsistencias
```

## Límites de esta verificación

- El smoke test **no** valida el golden de 8 M (ese requiere la corrida completa de 1.800 s).
- La instalación se probó en el entorno local con numpy disponible; **no** se certificó en una
  máquina ajena limpia. La deuda «clonar en <10 min» queda cubierta en documento, no certificada
  por terceros.
- Los checkpoints `.pkl` se escriben de forma atómica (`.tmp` + `os.replace`), pero el smoke test
  terminó antes del primer checkpoint, por lo que no produce archivo `.pkl`.
