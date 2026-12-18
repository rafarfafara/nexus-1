# CONTRATOS — grafo módulo → estado → evento → consumidor

*Generado por `herramientas/grafo_contratos.py` (A8). Análisis estático, solo lectura: no ejecuta la simulación ni modifica el motor.*

- Motor: `C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria`
- Campos de `SimState`: **43**
- Módulos analizados: **21**
- Campos escritos: **40** · leídos: **42** · mutados por método: **1**
- Eventos definidos: **104** · emitidos: **97** · consumidos con `bus.on`: **20**

## 1. Módulos

| Módulo | Escribe estado | Lee estado | Emite | Consume |
|---|---|---|---|---|
| `m10_climate_feedback.py` | `climate`, `co2_ppm`, `global_temperature_anomaly` | `climate`, `co2_ppm`, `global_temperature_anomaly`, `rng`, `year` | `CLIMATE_SHIFT`, `NATURAL_DISASTER` | — |
| `m11_culture.py` | `belief_archives`, `beliefs` | `belief_archives`, `beliefs`, `languages`, `memory_archives`, `rng`, `year` | `ART_MOVEMENT_EMERGED`, `BELIEF_DIFFUSED`, `CIVIL_RELIGION`, `FUNDAMENTALISM_ROSE`, `LANGUAGE_CONVERGED`, `LANGUAGE_DIVERGED`, `NEW_RELIGION_EMERGED`, `SCHISM_RELIGIOUS`, `SECULARIZATION_ADVANCED`, `SYNCRETISM_FORMED` | — |
| `m12_society.py` | — | `civilizations`, `rng`, `species`, `territory`, `year` | `IDENTITY_TENSION`, `RIGHTS_EXPANDED`, `RIGHTS_RESTRICTED`, `SOCIAL_MOVEMENT_EMERGED`, `SOCIAL_MOVEMENT_RESOLVED` | — |
| `m13_law.py` | — | `beliefs`, `civilizations`, `conflicts`, `figures`, `rng`, `year` | `ANTICORRUPTION_REFORM`, `CORRUPTION_SCANDAL`, `CRIME_WAVE`, `LEGAL_SYSTEM_ESTABLISHED`, `WAR_CRIME_TRIBUNAL` | — |
| `m14_knowledge.py` | — | `rng`, `year` | `INSTITUTION_FOUNDED`, `IP_REGIME_CHANGED`, `LITERACY_MILESTONE` | — |
| `m15_economy2.py` | — | `rng`, `year` | `CIRCULAR_ECONOMY_ADOPTED`, `HOUSING_CRISIS`, `SECTOR_SHIFT` | — |
| `m16_technosociety.py` | `ai_entities` | `ai_entities`, `civilizations`, `relationships`, `rng`, `year` | `AI_ALIGNMENT_SHIFT`, `AI_CONSCIOUSNESS_EMERGED`, `AI_ROGUE`, `AUTOMATION_UNREST`, `PROPAGANDA_CAMPAIGN` | — |
| `m17_history.py` | `era_log` | `era_log`, `rng`, `total_civilizations`, `year` | `ANTIFRAGILITY_GAIN`, `ERA_CLASSIFIED`, `SIMULATION_HYPOTHESIS_DISCOVERED` | `CIVIL_WAR`, `ECONOMIC_CRISIS`, `KARDASHEV_MILESTONE`, `PEACE_TREATY`, `REVOLUTION` |
| `m18_planet_ecology.py` | — | `climate`, `global_temperature_anomaly`, `planets`, `rng`, `year` | `CLIMATE_MIGRATION`, `FOOD_SECURITY_CRISIS`, `PLANET_TERRAFORMED`, `WATER_CRISIS` | — |
| `m19_security.py` | `cyber_conflicts` | `civilizations`, `cyber_conflicts`, `rng`, `year` | `CYBER_ATTACK`, `DISARMAMENT`, `PEACE_CULTURE_MILESTONE` | `PEACE_TREATY`, `WAR_DECLARED` |
| `m1_planet.py` | `atmosphere`, `world` | `rng`, `year` | `WORLD_GENERATED` | — |
| `m20_memory.py` | `memory_archives` | `beliefs`, `civilizations`, `memory_archives`, `rng`, `year` | `AGENT_LEARNED`, `AGENT_MEMORY`, `AGENT_RELATIONSHIP`, `MEMORY_DIVERGENCE` | `BATTLE`, `CIVILIZATION_BORN`, `CIVILIZATION_COLLAPSED`, `EPIDEMIC`, `FAMINE`, `FIGURE_EMERGED`, `MASS_EXTINCTION`, `NATURAL_DISASTER`, `WAR_DECLARED` |
| `m21_emergence.py` | `ledger_archives`, `shared_worlds`, `sustainability_archives` | `beliefs`, `ledger_archives`, `relationships`, `rng`, `shared_worlds`, `sustainability_archives`, `year` | `BEHAVIORAL_BIAS_ACTED`, `CITIZEN_SCIENCE_EMERGED`, `ETHOS_CODIFIED`, `FUTURE_IMAGINARY_FORMED`, `GAME_PRACTICE_EMERGED`, `OPEN_COMMONS_FORMED`, `WORLDVIEW_ARTICULATED` | — |
| `m2_climate.py` | `atmosphere`, `climate`, `co2_ppm` | `atmosphere`, `world`, `year` | `CLIMATE_SETTLED` | — |
| `m3_life.py` | `agents`, `alive_species_ids`, `species`, `total_species` | `agents`, `alive_species_ids`, `climate`, `rng`, `species`, `world`, `year` | `LIFE_SEEDED` | — |
| `m4_evolution.py` | `agents`, `alive_species_ids`, `radiative_adaptation_mutation_mult`, `radiative_adaptation_until`, `species`, `total_extinctions`, `total_species` | `agents`, `alive_species_ids`, `climate`, `radiative_adaptation_mutation_mult`, `radiative_adaptation_until`, `rng`, `species`, `world`, `year` | `AGENT_LEARNED`, `AGENT_LIFE_STAGE_CHANGED`, `DISABILITY_EMERGED`, `DISEASE_OUTBREAK_LOCAL`, `MASS_EXTINCTION`, `RADIATIVE_ADAPTATION_END`, `RADIATIVE_ADAPTATION_START`, `SPECIES_EMERGED`, `SPECIES_EXTINCT` | — |
| `m5_civilization.py` | `alive_civilization_ids`, `beliefs`, `civilizations`, `languages`, `rulers`, `species`, `technologies`, `total_civilizations`, `total_species` | `alive_civilization_ids`, `beliefs`, `civilizations`, `climate`, `languages`, `market`, `planets`, `rng`, `rulers`, `species`, `technologies`, `territory`, `world`, `year` | `CIVILIZATION_BORN`, `CIVILIZATION_COLLAPSED`, `EPIDEMIC`, `FAMINE`, `FIRST_CONTACT_NATIVE`, `GOVERNMENT_CHANGED`, `INTELLIGENCE_EMERGED`, `PLANET_COLONIZED`, `TECH_DISCOVERED` | — |
| `m6_figures.py` | `figures`, `kardashev` | `civilizations`, `figures`, `kardashev`, `rng`, `technologies`, `year` | `FIGURE_EMERGED`, `KARDASHEV_ADVANCED`, `KARDASHEV_MILESTONE` | `AI_ALIGNMENT_SHIFT`, `CIVILIZATION_BORN`, `GOVERNMENT_CHANGED`, `RIGHTS_EXPANDED`, `SCHISM_RELIGIOUS`, `SIMULATION_HYPOTHESIS_DISCOVERED`, `TECH_DISCOVERED` |
| `m7_economy.py` | `currencies`, `market`, `trade_agreements` | `beliefs`, `civilizations`, `currencies`, `market`, `relationships`, `rng`, `trade_agreements`, `year` | `CURRENCY_COLLAPSED`, `CURRENCY_CREATED`, `ECONOMIC_CRISIS`, `RELIGIOUS_CONVERSION`, `TRADE_AGREEMENT_BROKEN`, `TRADE_AGREEMENT_SIGNED` | — |
| `m8_diplomacy.py` | `active_conflict_ids`, `conflicts` | `active_conflict_ids`, `beliefs`, `civilizations`, `conflicts`, `memory_archives`, `relationships`, `rng`, `territory`, `world`, `year` | `ALLIANCE_BROKEN`, `ALLIANCE_FORMED`, `BATTLE`, `ESPIONAGE_CAUGHT`, `ESPIONAGE_SUCCESS`, `PEACE_TREATY`, `TECHNOLOGY_TRANSFER`, `TERRITORY_CLAIMED`, `WAR_DECLARED` | — |
| `m9_politics.py` | `factions`, `rulers` | `factions`, `rng`, `rulers`, `year` | `CIVIL_WAR`, `REVOLUTION`, `RULER_DIED`, `SUCCESSION_CRISIS` | — |

## 2. Campos escritos sin lectura estática

Ninguno: todo campo escrito tiene al menos un lector en el motor.

### 2b. Candidatos a cableado muerto (sin lectura y sin método)

Ninguno.

## 3. Campos sin asignación directa

Se inicializan por constructor/default y solo se mutan mediante métodos (`state.territory.claim(...)`): el análisis no los cuenta como escritura directa, pero están vivos.

| Campo | Mutado desde |
|---|---|
| `territory` | m5_civilization.py, m8_diplomacy.py |

**Declarados sin escritura, mutación ni inicialización detectada:**

| Campo |
|---|
| `philosophy_archives` |

Inicializados por constructor (no cuentan como escritura): `rng`.

## 4. Eventos consumidos que nadie emite

Ninguno: todo `bus.on` tiene al menos un emisor estático.

## 5. Eventos definidos que nunca se emiten

Ningún handler está suscrito a ellos: no es cableado muerto. Son enum reservado, o categorías de `m21` que se observan por campo exportado y no por evento. Se listan para no confundir «sin emisor» con «sin observación».

| EventType |
|---|
| `AESTHETIC_JUDGEMENT_FORMED` |
| `ARCHITECTURE_STYLE_EMERGED` |
| `CONFLICT` |
| `FASHION_CYCLE_SHIFTED` |
| `SPORT_PRACTICE_EMERGED` |
| `TERRITORY_CONQUERED` |
| `TOURISM_FLOW_FORMED` |

## 6. Eventos emitidos sin consumidor

**77** eventos se emiten y no tienen `bus.on`. Por diseño son historia/export (el Observador los lee del log), no reactividad. Se listan completos para que la distinción sea explícita, no supuesta.

| Evento | Emitido por |
|---|---|
| `AGENT_LEARNED` | m20_memory.py, m4_evolution.py |
| `AGENT_LIFE_STAGE_CHANGED` | m4_evolution.py |
| `AGENT_MEMORY` | m20_memory.py |
| `AGENT_RELATIONSHIP` | m20_memory.py |
| `AI_CONSCIOUSNESS_EMERGED` | m16_technosociety.py |
| `AI_ROGUE` | m16_technosociety.py |
| `ALLIANCE_BROKEN` | m8_diplomacy.py |
| `ALLIANCE_FORMED` | m8_diplomacy.py |
| `ANTICORRUPTION_REFORM` | m13_law.py |
| `ANTIFRAGILITY_GAIN` | m17_history.py |
| `ART_MOVEMENT_EMERGED` | m11_culture.py |
| `AUTOMATION_UNREST` | m16_technosociety.py |
| `BEHAVIORAL_BIAS_ACTED` | m21_emergence.py |
| `BELIEF_DIFFUSED` | m11_culture.py |
| `CIRCULAR_ECONOMY_ADOPTED` | m15_economy2.py |
| `CITIZEN_SCIENCE_EMERGED` | m21_emergence.py |
| `CIVIL_RELIGION` | m11_culture.py |
| `CLIMATE_MIGRATION` | m18_planet_ecology.py |
| `CLIMATE_SETTLED` | m2_climate.py |
| `CLIMATE_SHIFT` | m10_climate_feedback.py |
| `CORRUPTION_SCANDAL` | m13_law.py |
| `CRIME_WAVE` | m13_law.py |
| `CURRENCY_COLLAPSED` | m7_economy.py |
| `CURRENCY_CREATED` | m7_economy.py |
| `CYBER_ATTACK` | m19_security.py |
| `DISABILITY_EMERGED` | m4_evolution.py |
| `DISARMAMENT` | m19_security.py |
| `DISEASE_OUTBREAK_LOCAL` | m4_evolution.py |
| `ERA_CLASSIFIED` | m17_history.py |
| `ESPIONAGE_CAUGHT` | m8_diplomacy.py |
| `ESPIONAGE_SUCCESS` | m8_diplomacy.py |
| `ETHOS_CODIFIED` | m21_emergence.py |
| `FIRST_CONTACT_NATIVE` | m5_civilization.py |
| `FOOD_SECURITY_CRISIS` | m18_planet_ecology.py |
| `FUNDAMENTALISM_ROSE` | m11_culture.py |
| `FUTURE_IMAGINARY_FORMED` | m21_emergence.py |
| `GAME_PRACTICE_EMERGED` | m21_emergence.py |
| `HOUSING_CRISIS` | m15_economy2.py |
| `IDENTITY_TENSION` | m12_society.py |
| `INSTITUTION_FOUNDED` | m14_knowledge.py |
| `INTELLIGENCE_EMERGED` | m5_civilization.py |
| `IP_REGIME_CHANGED` | m14_knowledge.py |
| `KARDASHEV_ADVANCED` | m6_figures.py |
| `LANGUAGE_CONVERGED` | m11_culture.py |
| `LANGUAGE_DIVERGED` | m11_culture.py |
| `LEGAL_SYSTEM_ESTABLISHED` | m13_law.py |
| `LIFE_SEEDED` | m3_life.py |
| `LITERACY_MILESTONE` | m14_knowledge.py |
| `MEMORY_DIVERGENCE` | m20_memory.py |
| `NEW_RELIGION_EMERGED` | m11_culture.py |
| `OBSERVER_INTERVENTION` | core/engine.py |
| `OPEN_COMMONS_FORMED` | m21_emergence.py |
| `PEACE_CULTURE_MILESTONE` | m19_security.py |
| `PLANET_COLONIZED` | m5_civilization.py |
| `PLANET_TERRAFORMED` | m18_planet_ecology.py |
| `PROPAGANDA_CAMPAIGN` | m16_technosociety.py |
| `RADIATIVE_ADAPTATION_END` | m4_evolution.py |
| `RADIATIVE_ADAPTATION_START` | m4_evolution.py |
| `RELIGIOUS_CONVERSION` | m7_economy.py |
| `RIGHTS_RESTRICTED` | m12_society.py |
| `RULER_DIED` | m9_politics.py |
| `SECTOR_SHIFT` | m15_economy2.py |
| `SECULARIZATION_ADVANCED` | m11_culture.py |
| `SOCIAL_MOVEMENT_EMERGED` | m12_society.py |
| `SOCIAL_MOVEMENT_RESOLVED` | m12_society.py |
| `SPECIES_EMERGED` | m4_evolution.py |
| `SPECIES_EXTINCT` | m4_evolution.py |
| `SUCCESSION_CRISIS` | m9_politics.py |
| `SYNCRETISM_FORMED` | m11_culture.py |
| `TECHNOLOGY_TRANSFER` | m8_diplomacy.py |
| `TERRITORY_CLAIMED` | m8_diplomacy.py |
| `TRADE_AGREEMENT_BROKEN` | m7_economy.py |
| `TRADE_AGREEMENT_SIGNED` | m7_economy.py |
| `WAR_CRIME_TRIBUNAL` | m13_law.py |
| `WATER_CRISIS` | m18_planet_ecology.py |
| `WORLDVIEW_ARTICULATED` | m21_emergence.py |
| `WORLD_GENERATED` | m1_planet.py |

## 7. Módulos sin efecto sobre el estado ni eventos

Ninguno.

## 8. Límites de este análisis

- No resuelve alias (`s = state`), `getattr`, ni tipos de evento calculados.
- Un campo leído solo por el export aparece como «sin lectura»: el script no puede distinguir export de código muerto sin revisar el consumidor final.
- `toca` registra llamadas `state.campo.metodo(...)`: puede mutar, pero el script no verifica que efectivamente mute (métodos de lectura también caen ahí).
- No prueba conducta: prueba **cableado**. La conducta está cubierta por `tests/test_fase3_comportamiento*.py`.
- Emisiones dinámicas no resueltas: **1**; consumos dinámicos: **0**.
