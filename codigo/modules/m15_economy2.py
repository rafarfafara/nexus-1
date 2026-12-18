"""
Modulo 15: Economia profunda -- sectores, empleo, vivienda, economia circular.

Estrato 6 de "Modo Genesis". Extiende lo que ya vive en
modules/m5_civilization.py (produccion/consumo/GDP) sin tocarlo: los
sectores (primario/secundario/terciario/cuaternario) se mueven
GRADUALMENTE hacia el equilibrio que su tech_level "deberia" dar
(core/economy.py:target_sectors) -- nunca saltan de golpe, asi que una
civilizacion puede quedar rezagada en su propia transicion economica
(path-dependency real, pedido explicito del operador). La economia
circular es un toggle con trade-off autentico: menos emisiones, pero
investigacion mas lenta -- reusa accumulate_mult_effect de
modules/m5_civilization.py (mismo mecanismo de efectos acumulados que ya
usa el arbol tecnologico, no un campo nuevo por efecto).
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.economy import SECTORS, SECTOR_INERTIA_RATE, target_sectors, target_housing_stress, target_employment_rate
from modules.m5_civilization import accumulate_mult_effect
from core.emergence_readers import sustainability_modifiers
from core.housing import (
    housing_market_targets, update_housing_market, housing_crisis_multiplier,
)
from modules.base import Module

SECTOR_CHECK_YEARS = 5_000
HOUSING_CHECK_YEARS = 20_000
CIRCULAR_CHECK_YEARS = 20_000

HOUSING_ADJUST_RATE = 0.05
EMPLOYMENT_ADJUST_RATE = 0.05
HOUSING_CRISIS_THRESHOLD = 0.6

# Umbral de tech_level para poder adoptar economia circular: necesita
# materiales/energia razonablemente avanzados (aprox. nivel industrial
# pleno en core/tech_tree.py, tier ~0.9).
CIRCULAR_ECONOMY_TECH_THRESHOLD = 0.9
CIRCULAR_RESEARCH_PENALTY = 0.85
CIRCULAR_EMISSIONS_CUT = 0.6


class Economy2Module(Module):
    def setup(self, state: SimState) -> None:
        self.housing_crisis_chance = self.config.tuned.get("housing_crisis_chance", 0.15)
        self.circular_adoption_chance = self.config.tuned.get("circular_economy_adoption_chance", 0.15)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % SECTOR_CHECK_YEARS == 0:
            self._update_sectors(state)

        if state.year > 0 and state.year % HOUSING_CHECK_YEARS == 0:
            self._update_housing_and_employment(state)

        if state.year > 0 and state.year % CIRCULAR_CHECK_YEARS == 0:
            self._maybe_adopt_circular_economy(state)

    # -- sectores (path-dependency real) ---------------------------------------

    def _update_sectors(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            dominant_before = max(civ.sectors, key=civ.sectors.get)
            target = target_sectors(civ.tech_level)
            for key in SECTORS:
                civ.sectors[key] += (target[key] - civ.sectors[key]) * SECTOR_INERTIA_RATE
            total = sum(civ.sectors.values())
            if total > 0:
                for key in SECTORS:
                    civ.sectors[key] /= total

            dominant_after = max(civ.sectors, key=civ.sectors.get)
            if dominant_after != dominant_before and civ.sectors[dominant_after] > 0.35:
                self.bus.emit(Event(
                    type=EventType.SECTOR_SHIFT,
                    year=state.year,
                    description=(
                        f"{civ.name}: economia pasa a ser predominantemente "
                        f"'{dominant_after}' (antes '{dominant_before}')"
                    ),
                    data={"civ_id": civ.id, "from": dominant_before, "to": dominant_after},
                ))

    # -- vivienda y empleo -----------------------------------------------------

    def _update_housing_and_employment(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            housing_target = target_housing_stress(civ.gini, civ.population)
            civ.housing_stress += (housing_target - civ.housing_stress) * HOUSING_ADJUST_RATE
            civ.housing_stress = max(0.0, min(1.0, civ.housing_stress))

            # Cat. 73 · Mercado: el escalar se acompaña de estructura con
            # inercia propia y un efecto medible en la crisis habitacional.
            targets = housing_market_targets(
                civ.gini, civ.population, civ.employment_rate, civ.sectors,
                civ.rights_index, state.year)
            civ.housing_market = update_housing_market(civ.housing_market, targets)

            employment_target = target_employment_rate(civ.sectors.get("cuaternario", 0.0), civ.stability)
            civ.employment_rate += (employment_target - civ.employment_rate) * EMPLOYMENT_ADJUST_RATE
            civ.employment_rate = max(0.05, min(1.0, civ.employment_rate))

            crisis_mult = housing_crisis_multiplier(civ.housing_market)
            if (civ.housing_stress > HOUSING_CRISIS_THRESHOLD
                    and state.rng.chance(self.housing_crisis_chance * crisis_mult)):
                civ.stability = max(0.0, civ.stability - 0.04)
                self.bus.emit(Event(
                    type=EventType.HOUSING_CRISIS,
                    year=state.year,
                    description=f"{civ.name}: crisis habitacional (estres={civ.housing_stress:.2f})",
                    data={"civ_id": civ.id, "housing_stress": civ.housing_stress},
                ))

    # -- economia circular (trade-off real) -------------------------------------

    def _maybe_adopt_circular_economy(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.circular_economy or civ.tech_level < CIRCULAR_ECONOMY_TECH_THRESHOLD:
                continue
            posture = sustainability_modifiers(
                getattr(civ, "sustainability_posture", ""))
            adoption_chance = (self.circular_adoption_chance
                               * (0.5 + civ.rights_index) * posture["circular"])
            if not state.rng.chance(adoption_chance):
                continue

            civ.circular_economy = True
            accumulate_mult_effect(civ, "tech_progress_speed", CIRCULAR_RESEARCH_PENALTY)
            civ.emissions_rate = max(0.0, civ.emissions_rate * CIRCULAR_EMISSIONS_CUT)
            self.bus.emit(Event(
                type=EventType.CIRCULAR_ECONOMY_ADOPTED,
                year=state.year,
                description=(
                    f"{civ.name}: adopta economia circular "
                    f"(emisiones -{(1 - CIRCULAR_EMISSIONS_CUT) * 100:.0f}%, "
                    f"investigacion x{CIRCULAR_RESEARCH_PENALTY:.2f})"
                ),
                data={"civ_id": civ.id},
            ))
