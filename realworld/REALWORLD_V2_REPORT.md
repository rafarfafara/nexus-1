# NEXUS RealWorld v2 — auditable stress tests on live open data

> **SIMULATION / STRESS TEST — NOT A FORECAST. Assumptions are explicit and auditable; not causal identification.**

Built at 2026-12-19T23:05:05Z (UTC). Sources cached under `realworld/data/v2/` with SHA-256 provenance.

## 1. Live snapshot (real observations)

| Series | Latest year / slot | Value | Source |
|---|---|---:|---|
| GDP (current US$) | 2025 | 6.852e+11 | World Bank WDI |
| Inflation, consumer prices (annual %) | 2024 | 219.9 | World Bank WDI |
| Oil rents (% of GDP) | 2021 | 1.544 | World Bank WDI |
| Energy imports, net (% of energy use) | 2024 | -13.92 | World Bank WDI |
| Energy use per capita (kg oil eq) | 2024 | 1737 | World Bank WDI |
| Exports (% of GDP) | 2025 | 15.53 | World Bank WDI |
| Manufacturing VA (% of GDP) | 2025 | 13.43 | World Bank WDI |
| UK grid carbon intensity (latest half-hour) | 2026-12-19T17:30Z | 189 gCO2/kWh (high) | UK National Grid Carbon Intensity API |
| UK grid intensity, day mean / min / max | 36 slots | 96.64 / 37 / 192 gCO2/kWh | same |
| NOAA global land-ocean temperature departure | 2026 | 1.08 °C (mean last 10 y: 1.01) | NOAA NCEI (1901-2000) |

## 2. Counterfactual stress tests (sensitivity grids, not forecasts)

### Scenario 1 — Strait of Hormuz closure / energy price shock

- Formula: `delta_inflation_pp = pass_through * price_shock_pct * max(0, exports_pct_gdp)/100`
- Exposure proxy: max(0, exports % GDP)/100 (trade openness; direct net-energy-import exposure = -13.92% in 2024, i.e. net exporter)
- **Band of additive inflation impact: [0.3883, 4.6595] pp** across shock [50, 100, 150] % × pass-through [0.05, 0.1, 0.2].
- Additive sensitivity band, NOT a forecast; compounding on a 219.9% baseline is not modelled.

| Price shock % | Pass-through | Δ inflation (pp) |
|---:|---:|---:|
| 50 | 0.05 | 0.3883 |
| 50 | 0.1 | 0.7766 |
| 50 | 0.2 | 1.5532 |
| 100 | 0.05 | 0.7766 |
| 100 | 0.1 | 1.5532 |
| 100 | 0.2 | 3.1063 |
| 150 | 0.05 | 1.1649 |
| 150 | 0.1 | 2.3297 |
| 150 | 0.2 | 4.6595 |

### Scenario 2 — Taiwan semiconductor supply disruption

- Formula: `delta_gdp_pct = -(shortfall_pct/100) * pass_through * manufacturing_share`
- **Band of GDP impact: [-0.0269, -0.0013] % (≈ USD 919971788.24 to 18399435764.71 at risk)** across shortfall [10, 25, 50] % × pass-through [0.1, 0.2, 0.4].
- Illustrative exposure arithmetic; no input-output model or causal estimate is claimed.

| Input shortfall % | Pass-through | Δ GDP % | GDP at risk (USD) |
|---:|---:|---:|---:|
| 10 | 0.1 | -0.0013 | 919971788.24 |
| 10 | 0.2 | -0.0027 | 1839943576.47 |
| 10 | 0.4 | -0.0054 | 3679887152.94 |
| 25 | 0.1 | -0.0034 | 2299929470.59 |
| 25 | 0.2 | -0.0067 | 4599858941.18 |
| 25 | 0.4 | -0.0134 | 9199717882.36 |
| 50 | 0.1 | -0.0067 | 4599858941.18 |
| 50 | 0.2 | -0.0134 | 9199717882.36 |
| 50 | 0.4 | -0.0269 | 18399435764.71 |

### Scenario 3 — Grid demand and carbon-intensity stress

- Formula: `carbon_load_index = (intensity_multiplier * demand_multiplier); effective_intensity_gco2_kwh = latest_intensity * intensity_multiplier`
- Latest UK grid intensity: 189 gCO2/kWh at 2026-12-19T17:30Z (high); day mean 96.64 gCO2/kWh.
- Arithmetic what-if on the latest half-hourly UK grid intensity; not a grid dispatch model.

| Intensity multiplier | Demand multiplier | Carbon load multiplier | Effective intensity (gCO2/kWh) |
|---:|---:|---:|---:|
| 0.8 | 1.0 | 0.8 | 151.2 |
| 0.8 | 1.1 | 0.88 | 151.2 |
| 0.8 | 1.25 | 1.0 | 151.2 |
| 1.0 | 1.0 | 1.0 | 189.0 |
| 1.0 | 1.1 | 1.1 | 189.0 |
| 1.0 | 1.25 | 1.25 | 189.0 |
| 1.25 | 1.0 | 1.25 | 236.25 |
| 1.25 | 1.1 | 1.375 | 236.25 |
| 1.25 | 1.25 | 1.5625 | 236.25 |

### Climate guardrail (observed, no projection)

- Latest NOAA departure: **1.08 °C** (2026); mean last 10 years: 1.01 °C.
- Arithmetic distance to thresholds (from the latest observed value): 0.42 °C to 1.5 °C; 0.92 °C to 2.0 °C.
- Observed NOAA anomaly and arithmetic distance to thresholds; no climate projection.

## 3. Provenance (SHA-256)

| File | Source | Bytes | SHA-256 |
|---|---|---:|---|
| `wb_NY.GDP.MKTP.CD.json` | World Bank WDI | 12594 | `f59815cc82684c18bf78969872e4628ac2f46b0ef10b0d96b14242c21fa6d911` |
| `wb_FP.CPI.TOTL.ZG.json` | World Bank WDI | 13194 | `ddf566baa003bace3e6ff54eaa1ab24e208c8164e282b7e8a1766dc41ebbe25d` |
| `wb_NY.GDP.PETR.RT.ZS.json` | World Bank WDI | 12906 | `1057b2032be16b7d4e73e3f034e18939cd4abcd003df5bc2be541c1c3a68f590` |
| `wb_EG.IMP.CONS.ZS.json` | World Bank WDI | 13551 | `95bcc850417a04a8fcb3060e0c963b95a0be2cbd5873e00474024862692555ed` |
| `wb_EG.USE.PCAP.KG.OE.json` | World Bank WDI | 14128 | `0fee80aac502b18953f0019b2db659138da4c59954c6ff7b7c7a34c0a7158be6` |
| `wb_NE.EXP.GNFS.ZS.json` | World Bank WDI | 14003 | `8144bd182a0e0d508ec8c9f89617e988f64983e3b95e719874a4458e9848a5aa` |
| `wb_NV.IND.MANF.ZS.json` | World Bank WDI | 13821 | `d54db98369b06c8cb874fa94babed2916568c58decb06f8758dde46b9149fcc1` |
| `noaa_temp_anomaly.json` | NOAA NCEI Climate at a Glance | 4811 | `4c60ed23e650e1e84534d619013e962ff4ee5f01a331cf278546d8e59cc3efeb` |
| `uk_carbon_intensity_day.json` | UK National Grid Carbon Intensity API | 6270 | `f53a8fda4582e6e2816e55c2bef5d999605122960c28da0f8a9971beaf618ad8` |

## 4. Honest limits

- These are **arithmetic sensitivity grids over stated assumptions**, not econometric estimates, causal effects or forecasts.
- World Bank series have different latest years (GDP/exports/manufacturing 2025; inflation/energy 2024; oil rents 2021). They are shown with their years and not interpolated.
- Argentina is a net energy exporter in the 2024 net-energy-imports observation; Scenario 1 therefore uses a trade-openness exposure proxy and says so explicitly.
- UK grid carbon intensity is a national half-hourly series; it is not a dispatch or capacity model.
- Recompute any cell with `python realworld/realworld_v2.py --run` using only the cached files and formulas above.

