"""
Modulo 14: Saber e instruccion.

Estrato 5 de "Modo Genesis". La alfabetizacion se trackea por estrato
social (core/knowledge.py:target_literacy), no como un solo float --
ligada a la desigualdad ya existente (Estrato 3). Las instituciones dan
bonus no lineal a investigacion (reusan accumulate_mult_effect, mismo
mecanismo que el arbol tecnologico); el regimen de propiedad intelectual
se elige por weighted_choice (mismo patron que legal_system en
modules/m13_law.py) y modula la fuga tecnologica entre civilizaciones
(modules/m8_diplomacy.py).
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.knowledge import (
    LITERACY_ADJUST_RATE, INSTITUTIONS, INSTITUTION_RESEARCH_BONUS,
    target_literacy, literacy_research_multiplier, institution_unlocked,
    ip_regime_weights,
)
from modules.m5_civilization import accumulate_mult_effect
from core.information import (
    information_pressure, information_regime, information_literacy_multiplier,
)
from core.education_system import (
    education_pressure, education_record, education_literacy_multiplier,
)
from modules.base import Module

LITERACY_CHECK_YEARS = 10_000
INSTITUTION_CHECK_YEARS = 20_000

# Amortiguacion del bonus/penalizacion de progreso de investigacion por
# alfabetizacion -- evita que una sola actualizacion mueva demasiado el
# progreso acumulado de una tecnologia en curso.
LITERACY_RESEARCH_DAMPING = 0.3

IP_REGIME_REFORM_CHANCE = 0.05
IP_REGIME_REFORM_GAP = 0.3  # cuanto debe moverse rights_index desde que se fijo el regimen


class KnowledgeModule(Module):
    def setup(self, state: SimState) -> None:
        self.literacy_milestone_step = self.config.tuned.get("literacy_milestone_step", 0.25)
        self._ip_regime_context: dict[int, float] = {}
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % LITERACY_CHECK_YEARS == 0:
            self._update_literacy(state)
            self._maybe_education_system(state)

        if state.year > 0 and state.year % INSTITUTION_CHECK_YEARS == 0:
            self._ensure_ip_regime(state)
            self._maybe_information_regime(state)
            self._maybe_found_institutions(state)

    # -- alfabetizacion (distribucion, no un solo float) ------------------------

    def _maybe_education_system(self, state: SimState) -> None:
        """Cat. 22: sistema educativo con presión qsd y fork propio."""
        for civ in state.living_civilizations():
            if getattr(civ, "education_system", {}):
                continue
            p, coeffs = education_pressure(civ)
            rng = state.rng.fork(salt=f"education:{civ.id}:{state.year}")
            if not rng.chance(p):
                continue
            civ.education_system = education_record(civ, state.year)
            self.bus.emit(Event(
                type=EventType.EDUCATION_SYSTEM_FORMED,
                year=state.year,
                description=f"{civ.name}: sistema educativo articulado",
                data={"civ_id": civ.id, "coeffs": coeffs},
            ))

    def _update_literacy(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            target = target_literacy(civ.gini, civ.tech_level)
            old_avg = sum(civ.literacy.values()) / 3.0

            for key, value in target.items():
                rate = (LITERACY_ADJUST_RATE
                        * information_literacy_multiplier(
                            getattr(civ, "information_regime", {}))
                        * education_literacy_multiplier(
                            getattr(civ, "education_system", {})))
                civ.literacy[key] = max(0.0, min(1.0, civ.literacy[key] + (value - civ.literacy[key]) * rate))

            new_avg = sum(civ.literacy.values()) / 3.0
            prev_step = int(old_avg / self.literacy_milestone_step)
            new_step = int(new_avg / self.literacy_milestone_step)
            if new_step > prev_step:
                self.bus.emit(Event(
                    type=EventType.LITERACY_MILESTONE,
                    year=state.year,
                    description=f"{civ.name}: alfabetizacion promedio alcanza {new_avg*100:.0f}%",
                    data={"civ_id": civ.id, "literacy": dict(civ.literacy)},
                ))

            # La alfabetizacion no se hornea como un efecto permanente
            # (accumulate_mult_effect compondria un valor que cambia cada
            # check hacia el infinito): se aplica como bonus/penalizacion
            # de progreso directo sobre la investigacion en curso, cada
            # vez que este modulo corre.
            if civ.researching_tech_key:
                mult = literacy_research_multiplier(civ.literacy, getattr(civ, "citizen_science", {}))
                civ.research_progress_years += LITERACY_CHECK_YEARS * (mult - 1.0) * LITERACY_RESEARCH_DAMPING

    # -- regimen de propiedad intelectual ---------------------------------------

    def _ensure_ip_regime(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if not civ.ip_regime:
                systems, weights = ip_regime_weights(civ.legal_system, civ.rights_index)
                civ.ip_regime = state.rng.weighted_choice(systems, weights)
                self._ip_regime_context[civ.id] = civ.rights_index
                self.bus.emit(Event(
                    type=EventType.IP_REGIME_CHANGED,
                    year=state.year,
                    description=f"{civ.name}: regimen de propiedad intelectual '{civ.ip_regime}' establecido",
                    data={"civ_id": civ.id, "ip_regime": civ.ip_regime},
                ))
                continue

            # ip_regime se fijaba una vez y nunca cambiaba -- si el
            # contexto (rights_index) se movio mucho desde entonces, cabe
            # una reforma (baja probabilidad, no automatica).
            baseline = self._ip_regime_context.get(civ.id, civ.rights_index)
            if abs(civ.rights_index - baseline) > IP_REGIME_REFORM_GAP and state.rng.chance(IP_REGIME_REFORM_CHANCE):
                systems, weights = ip_regime_weights(civ.legal_system, civ.rights_index)
                new_regime = state.rng.weighted_choice(systems, weights)
                self._ip_regime_context[civ.id] = civ.rights_index
                if new_regime != civ.ip_regime:
                    old_regime = civ.ip_regime
                    civ.ip_regime = new_regime
                    self.bus.emit(Event(
                        type=EventType.IP_REGIME_CHANGED,
                        year=state.year,
                        description=f"{civ.name}: reforma su regimen de PI de '{old_regime}' a '{new_regime}'",
                        data={"civ_id": civ.id, "ip_regime": new_regime, "from": old_regime},
                    ))

    # -- instituciones (bonus no lineal, no un campo por efecto) ----------------

    def _maybe_information_regime(self, state: SimState) -> None:
        """Cat. 81: régimen de información con presión qsd y fork propio."""
        for civ in state.living_civilizations():
            if civ.information_regime:
                continue
            p, factors = information_pressure(
                civ.ip_regime, civ.literacy, civ.media_reach, civ.rights_index)
            rng = state.rng.fork(salt=f"information:{civ.id}:{state.year}")
            if not rng.chance(p):
                continue
            civ.information_regime = information_regime(
                civ.ip_regime, civ.literacy, civ.media_reach,
                civ.rights_index, state.year)
            self.bus.emit(Event(
                type=EventType.INFORMATION_REGIME_FORMED,
                year=state.year,
                description=f"{civ.name}: regimen de informacion "
                            f"'{civ.ip_regime}' articulado",
                data={"civ_id": civ.id, "ip_regime": civ.ip_regime,
                      "coeffs": factors},
            ))

    def _maybe_found_institutions(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            for institution in INSTITUTIONS:
                if institution in civ.institutions:
                    continue
                if not institution_unlocked(civ, institution):
                    continue
                civ.institutions.add(institution)
                accumulate_mult_effect(civ, "tech_progress_speed", INSTITUTION_RESEARCH_BONUS[institution])
                self.bus.emit(Event(
                    type=EventType.INSTITUTION_FOUNDED,
                    year=state.year,
                    description=f"{civ.name}: funda {institution}",
                    data={"civ_id": civ.id, "institution": institution},
                ))
