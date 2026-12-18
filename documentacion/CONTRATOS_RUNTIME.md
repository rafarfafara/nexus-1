# CONTRATOS_RUNTIME — qué se ejercita de verdad

*Generado por `herramientas/contratos_runtime.py` (A8b). Instrumentación de una corrida real: no modifica el motor ni el golden.*

- Motor: `C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria`
- Ventana: seed 42, año 0 → **1,600,000**
- Civilizaciones: **2** · eventos totales: **2444**
- Tipos de evento emitidos: **24** · handlers suscritos: **24**
- Handlers invocados: **6** · nunca invocados: **18**
- Errores de handler: **0**

## 1. Eventos emitidos y handlers invocados

| Evento | Emitido | Handlers invocados | Emitido por |
|---|---|---|---|
| `agent_learned` | 1443 | 0 | `EvolutionModule` |
| `agent_life_stage_changed` | 171 | 0 | `EvolutionModule` |
| `agent_memory` | 7 | 0 | `CivilizationModule`, `MemoryModule` |
| `ai_alignment_shift` | 0 | 0 | — |
| `battle` | 0 | 0 | — |
| `circular_economy_adopted` | 1 | 0 | `Economy2Module` |
| `citizen_science_emerged` | 1 | 0 | `EmergenceModule` |
| `civil_war` | 0 | 0 | — |
| `civilization_born` | 1 | 2 | `CivilizationModule` |
| `civilization_collapsed` | 0 | 0 | — |
| `disability_emerged` | 574 | 0 | `EvolutionModule` |
| `disease_outbreak_local` | 4 | 0 | `EvolutionModule` |
| `economic_crisis` | 0 | 0 | — |
| `epidemic` | 0 | 0 | — |
| `era_classified` | 1 | 0 | `HistoryModule` |
| `famine` | 0 | 0 | — |
| `figure_emerged` | 5 | 5 | `CivilizationModule` |
| `first_contact_native` | 1 | 0 | `CivilizationModule` |
| `game_practice_emerged` | 1 | 0 | `EmergenceModule` |
| `government_changed` | 2 | 2 | `CivilizationModule` |
| `institution_founded` | 4 | 0 | `KnowledgeModule` |
| `intelligence_emerged` | 1 | 0 | `CivilizationModule` |
| `ip_regime_changed` | 1 | 0 | `KnowledgeModule` |
| `kardashev_advanced` | 100 | 0 | `FiguresModule` |
| `kardashev_milestone` | 14 | 14 | `FiguresModule` |
| `legal_system_established` | 1 | 0 | `LawModule` |
| `literacy_milestone` | 1 | 0 | `KnowledgeModule` |
| `mass_extinction` | 0 | 0 | — |
| `natural_disaster` | 0 | 0 | — |
| `peace_treaty` | 0 | 0 | — |
| `planet_colonized` | 3 | 0 | `CivilizationModule` |
| `revolution` | 0 | 0 | — |
| `rights_expanded` | 0 | 0 | — |
| `schism_religious` | 0 | 0 | — |
| `simulation_hypothesis_discovered` | 0 | 0 | — |
| `social_movement_emerged` | 2 | 0 | `SocietyModule` |
| `social_movement_resolved` | 2 | 0 | `SocietyModule` |
| `tech_discovered` | 103 | 103 | `CivilizationModule` |
| `war_declared` | 0 | 0 | — |

## 2. Handlers que nunca se invocaron en la ventana

No prueba que estén muertos: prueba que **esta ventana no los ejercita**. Un evento raro puede necesitar más años o condiciones que el golden no alcanza.

| Evento | Handler |
|---|---|
| `ai_alignment_shift` | `FiguresModule._on_ai_alignment_shift` |
| `battle` | `MemoryModule._on_battle` |
| `battle` | `MemoryModule._on_battle_destruction` |
| `civil_war` | `HistoryModule._on_crisis_event` |
| `civilization_collapsed` | `MemoryModule._on_civ_collapsed` |
| `economic_crisis` | `HistoryModule._on_crisis_event` |
| `epidemic` | `MemoryModule._on_collective_trauma` |
| `famine` | `MemoryModule._on_collective_trauma` |
| `mass_extinction` | `MemoryModule._on_collective_trauma` |
| `natural_disaster` | `MemoryModule._on_collective_trauma` |
| `peace_treaty` | `HistoryModule._on_peace_memory` |
| `peace_treaty` | `SecurityModule._on_peace_treaty` |
| `revolution` | `HistoryModule._on_crisis_event` |
| `rights_expanded` | `FiguresModule._on_social_movement_resolved` |
| `schism_religious` | `FiguresModule._on_schism_religious` |
| `simulation_hypothesis_discovered` | `FiguresModule._on_simulation_hypothesis` |
| `war_declared` | `MemoryModule._on_war_declared` |
| `war_declared` | `SecurityModule._on_war_declared` |

## 3. Eventos consumidos que no se emitieron en la ventana

| Evento |
|---|
| `ai_alignment_shift` |
| `battle` |
| `civil_war` |
| `civilization_collapsed` |
| `economic_crisis` |
| `epidemic` |
| `famine` |
| `mass_extinction` |
| `natural_disaster` |
| `peace_treaty` |
| `revolution` |
| `rights_expanded` |
| `schism_religious` |
| `simulation_hypothesis_discovered` |
| `war_declared` |

## 4. Módulos que no emitieron ningún evento

| Módulo |
|---|
| `ClimateFeedbackModule` |
| `ClimateModule` |
| `CultureModule` |
| `DiplomacyModule` |
| `EconomyModule` |
| `LifeModule` |
| `PlanetEcologyModule` |
| `PlanetModule` |
| `PoliticsModule` |
| `SecurityModule` |
| `TechnosocietyModule` |

## 5. Errores de handler (contados, no silenciados)

Ninguno: todos los handlers corrieron sin excepción.

## 6. Límites

- Una ventana corta no demuestra no-emergencia: solo lista lo no ejercitado.
- La atribución de emisiones es por tick de módulo; los eventos emitidos dentro de un handler se atribuyen al módulo que disparó el tick.
- No se instrumentan escrituras de estado: el grafo estático (`CONTRATOS.md`) cubre esa parte.
