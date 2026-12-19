# RealWorld — live open-data modes

## RealWorld v2 (current) — auditable stress tests on live open data

**Files:** `realworld_v2.py` (pipeline + formulas + selftest), `data/v2/` (9 cached real sources, SHA-256 provenance, `report.json`, `provenance.json`), `REALWORLD_V2_REPORT.md` (human-readable report), `tests/verificar_realworld_v2.py`.

**Sources cached 2026-12-19 (UTC) with SHA-256:**
- World Bank WDI for Argentina: GDP (current US$), inflation (annual %), oil rents (% GDP), energy imports net (% energy use), energy use per capita, exports (% GDP), manufacturing value added (% GDP).
- NOAA NCEI: global land-ocean temperature anomaly (June-May average, base 1901-2000); latest 2026: +1.08 °C; last-10-year mean 1.01 °C.
- UK National Grid Carbon Intensity API: half-hourly national carbon intensity for the current day; latest cached slot 189 gCO2/kWh (high), day mean 96.64 gCO2/kWh, 36 slots.

**Scenarios (arithmetic sensitivity grids, NOT forecasts, NOT causal estimates):**
1. Strait of Hormuz energy price shock: additive inflation sensitivity using a trade-openness exposure proxy (Argentina was a net energy exporter in the latest WDI observation, so direct net-import exposure is negative and the proxy is stated explicitly). Band: +0.39 to +4.66 pp over 50-150% shock × 5-20% pass-through.
2. Taiwan semiconductor supply shock: GDP sensitivity using manufacturing VA share (13.43% of GDP) × 10-50% shortfall × 10-40% pass-through. Band: -0.027% to -0.001% of GDP.
3. UK grid demand/intensity what-if grid (0.8-1.25× intensity × 1.0-1.25× demand).

Every cell in the report recomputes from the cached JSON and the formula printed next to it. `python realworld/realworld_v2.py --check` verifies cache hashes and report consistency; `--selftest` recomputes formulas and checks disclaimers. If a cache file is missing the loader raises instead of substituting a synthetic number.

```bash
python realworld/realworld_v2.py --run       # rebuild report from cache (offline, deterministic)
python realworld/realworld_v2.py --selftest
python realworld/realworld_v2.py --check
python tests/verificar_realworld_v2.py
```

**Limits:** series have different latest years (GDP/exports/manufacturing 2025; inflation/energy 2024; oil rents 2021) and are not interpolated; assumptions are hand-set grids, not estimated elasticities; the UK grid series is national half-hourly intensity, not a dispatch model. This module is isolated from the deterministic NEXUS-0 engine and never mutates `SimState`.

## RealWorld v1 pilot (historical, kept for provenance)

**Modelo responsable:** `decision` (Gemini 4 Argon) + `implementer` (DeepSeek V4.1 Flash)

### Diseño del módulo de ingesta

`schema.py` define `WorldState` con campos: `fecha`, `fuente`, `unidad`, `valor`, `confianza`, `licencia`. Toda inicialización debe llevar procedencia verificable; el paso temporal pasa de 100 años a día/mes.

### Escenarios objetivo del piloto (diseño, aún no simulados)

- Escenario A: cierre del Estrecho de Ormuz -> logística, energía, inflación.
- Escenario B: caída de producción de semiconductores en Taiwán -> suministro, precios.

### Estado (piloto cargado)

`cargar_piloto.py` construye un `WorldState` real con **72 observaciones** de **11 variables** para Argentina, desde 4 fuentes con licencia **CC BY 4.0** (OWID Grapher / espejos GitHub `owid/co2-data` y `owid/owid-datasets`). Cada observación lleva fecha, fuente, licencia y SHA-256 del archivo local; para los CSV filtrados se guarda además el SHA-256 del CSV original en `data/procedencia.json`.

No se generan números ficticios ni se etiqueta como calibración lo que es un ejemplo sintético. El módulo es **aislado**: nunca muta `SimState` del motor determinista.

### Compuerta pendiente (v1)

- [x] Fuentes reales con procedencia (OWID / espejos GitHub, CC BY 4.0, hash verificado)
- [ ] Corrida piloto con incertidumbre por parámetro (v1)
- [x] Declaración explícita en cada salida: «simulación, no pronóstico» (v2)
