# Fix de determinismo en corridas largas (25/11/2026)

## Síntoma

Tres corridas del seed 999 con la misma configuración nominal produjeron
trayectorias distintas:

| corrida | eventos a 8 M | primer mismatch |
|---|---:|---|
| contrafactual archivado (v1) | 18.660 | año 4.200.000: terraforma `alpha_centauri` |
| repetición con el motor actual | 18.660 | año 4.200.000: terraforma `mars` |
| prefix ≤8 M de la corrida a 16 M | 18.678 | año 4.200.000: terraforma `mars` |

Comparación por multiconjunto: 57 eventos solo en v1 y 57 solo en la repetición;
43/61 entre repetición y prefix de 16 M. El golden de 1,6 M años seguía dando
`23f15850…`, así que la red de seguridad existente no detectaba el problema.

## Causa raíz

El orden de iteración de un `set` de strings depende de `PYTHONHASHSEED`, que
Python aleatoriza por proceso. Dos puntos del motor consumen RNG dentro de ese
orden:

- `modules/m18_planet_ecology.py:138` — `for planet_key in civ.unlocked_planets:`
  (un `set`), con `state.rng.chance(...)` dentro. Aquí empezaba la divergencia:
  mientras solo existe `"earth"` no hay diferencia; al desbloquearse varios
  planetas, el orden cambia y el sorteo recae sobre otro planeta.
- `modules/m8_diplomacy.py:450-453` — `missing` se construye desde
  `b.known_tech_keys` (otro `set`) y se elige con `state.rng.choice(missing)`.

Además, `core/engine.py:469` exportaba `list(c.unlocked_planets)`, haciendo que
el JSON de export dependiera del hash seed aunque la simulación no cambiara.

Demostración mínima del mecanismo, mismo `set`, dos procesos:

```
PYTHONHASHSEED=0 → ['alpha_centauri', 'earth', 'galactic_core', 'belt', 'mars', 'jupiter_moons']
PYTHONHASHSEED=1 → ['alpha_centauri', 'jupiter_moons', 'mars', 'earth', 'belt', 'galactic_core']
```

## Fix

Tres cambios, sin alterar firmas ni esquemas:

1. `m18_planet_ecology.py:138` → `for planet_key in sorted(civ.unlocked_planets):`
2. `m8_diplomacy.py:450` → `missing = [k for k in sorted(b.known_tech_keys) ...]`
3. `core/engine.py:469` → `"unlocked_planets": sorted(c.unlocked_planets)`

Auditoría del resto: los otros `rng.choice` usan constantes o listas derivadas
de dicts (orden de inserción, determinista). Los demás `set` del estado
(`alive_civilization_ids`, `active_conflict_ids`, `institutions`, `_converged_pairs`)
se usan para pertenencia, longitud o `max`, no para ordenar sorteos.

## Verificación

Doble corrida canónica (`scripts/determinism_check.py`, seed 42, stop 1,6 M)
con `PYTHONHASHSEED=0` y `PYTHONHASHSEED=1`:

- `events_hash` idéntico en ambas: `67bdfb5bc79a9810791f5dfac4306a325957c2bdc41b6034075b5ce925cd0c3d`
- hash del snapshot idéntico en ambas
- golden sin cambios: `23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9`

El golden no se regeneró: no había ninguna diferencia que registrar.

## Consecuencia para el dataset

Los 14 contrafactuales de `barrido_8m/` se generaron con el motor anterior al
fix y **no son exactamente reproducibles** con el código actual (difieren en
~0,3–0,4 % de los eventos). Se regeneran como `barrido_8m_v2/`, con semillas y
configuración idénticas y `PYTHONHASHSEED=0` fijo. El v1 se conserva como
dataset histórico, no se mezcla con el v2 en ninguna métrica.

**Prueba cerrada.** La corrida de seed 999 a 16 M con `PYTHONHASHSEED=1` terminó
(163.685 eventos). Sus primeros 18.660 eventos con `year < 8_000_000` son
byte-idénticos a `barrido_8m_v2/events_seed_999.json` (generado con
`PYTHONHASHSEED=0`). Esto demuestra a la vez independencia del hash seed e
independencia del horizonte. Nota de método: el filtro debe ser estricto
(`< 8_000_000`), porque la corrida de 8 M emite su último evento en 7.999.900
y la de 16 M emite 18 eventos adicionales en el año exacto 8.000.000; usar
`<=` daba un falso mismatch de 18 eventos.

Suite completa tras el fix: **240 tests OK**. Los dos puntos ordenados tienen
test de mutación propio en `tests/test_determinismo_sets.py`. Golden sin cambios.
