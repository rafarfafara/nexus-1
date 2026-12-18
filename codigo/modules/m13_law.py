"""
Modulo 13: Ley, crimen y corrupcion.

Estrato 4 de "Modo Genesis". El sistema legal de una civilizacion no se
elige a mano: emerge de su creencia y su gobierno (weighted_choice, mismo
patron que _pick_belief en modules/m5_civilization.py:294). crime_rate y
corruption se mueven gradualmente hacia un target (core/law.py), igual
que gini en modules/m12_society.py -- pedido explicito del operador:
corruption ademas de drenar tesoro EN SILENCIO cada tick, genera sus
propios hitos narrativos (CORRUPTION_SCANDAL / ANTICORRUPTION_REFORM), no
es solo un multiplicador oculto.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.economy import RESOURCES
from core.law import (
    legal_system_weights, JUSTICE_EFFECTIVENESS_BY_SYSTEM,
    target_crime_rate, target_corruption, LAW_ADJUST_RATE,
)
from core.emergence_readers import normative_modifiers
from core.resilience import resilience_damping
from core.justice_apparatus import (
    justice_pressure, justice_record, justice_damping,
)
from modules.base import Module

LAW_CHECK_YEARS = 5_000
SCANDAL_CHECK_YEARS = 20_000

CORRUPTION_DRAIN_RATE = 0.015
CORRUPTION_SCANDAL_THRESHOLD = 0.55
CRIME_WAVE_THRESHOLD = 0.5

# Ventana para calificar un conflicto ya en paz como posible crimen de
# guerra: pasado esto sin cumplir criterios, se descarta (no se revisa
# para siempre un conflicto viejo cada vez que este modulo corre).
WAR_CRIME_REVIEW_WINDOW_YEARS = 20_000

LEGAL_SYSTEM_REFORM_CHANCE = 0.04
LEGAL_SYSTEM_REFORM_GAP = 0.3  # cuanto debe moverse gini desde que se fijo el sistema legal


class LawModule(Module):
    def setup(self, state: SimState) -> None:
        self.anticorruption_base_chance = self.config.tuned.get("anticorruption_reform_chance", 0.10)
        self.crime_wave_chance = self.config.tuned.get("crime_wave_chance", 0.15)
        self._tribunaled_conflict_ids: set[int] = set()
        self._legal_system_context: dict[int, float] = {}
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % LAW_CHECK_YEARS == 0:
            self._ensure_legal_system(state)
            self._update_crime_and_corruption(state)
            self._maybe_justice_apparatus(state)

        if state.year > 0 and state.year % SCANDAL_CHECK_YEARS == 0:
            self._maybe_corruption_events(state)
            self._maybe_crime_wave(state)
            self._maybe_war_crime_tribunal(state)

    # -- sistema legal ---------------------------------------------------------

    def _ensure_legal_system(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            belief = state.beliefs.get(civ.belief_id)
            belief_kind = belief.kind if belief else "undefined"

            if not civ.legal_system:
                systems, weights = legal_system_weights(civ.government, belief_kind)
                civ.legal_system = state.rng.weighted_choice(systems, weights)
                civ.justice_effectiveness = JUSTICE_EFFECTIVENESS_BY_SYSTEM.get(civ.legal_system, 0.4)
                self._legal_system_context[civ.id] = civ.gini
                self.bus.emit(Event(
                    type=EventType.LEGAL_SYSTEM_ESTABLISHED,
                    year=state.year,
                    description=f"{civ.name}: sistema legal '{civ.legal_system}' establecido",
                    data={"civ_id": civ.id, "legal_system": civ.legal_system},
                ))
                continue

            # legal_system se fijaba una vez y nunca cambiaba -- si gini
            # se movio mucho desde entonces, cabe una reforma (baja
            # probabilidad, no automatica).
            baseline = self._legal_system_context.get(civ.id, civ.gini)
            if abs(civ.gini - baseline) > LEGAL_SYSTEM_REFORM_GAP and state.rng.chance(LEGAL_SYSTEM_REFORM_CHANCE):
                systems, weights = legal_system_weights(civ.government, belief_kind)
                new_system = state.rng.weighted_choice(systems, weights)
                self._legal_system_context[civ.id] = civ.gini
                if new_system != civ.legal_system:
                    old_system = civ.legal_system
                    civ.legal_system = new_system
                    civ.justice_effectiveness = JUSTICE_EFFECTIVENESS_BY_SYSTEM.get(new_system, 0.4)
                    self.bus.emit(Event(
                        type=EventType.LEGAL_SYSTEM_ESTABLISHED,
                        year=state.year,
                        description=f"{civ.name}: reforma su sistema legal de '{old_system}' a '{new_system}'",
                        data={"civ_id": civ.id, "legal_system": new_system, "from": old_system},
                    ))

    # -- crimen y corrupcion (path-dependency, mismo patron que gini) ---------

    def _update_crime_and_corruption(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            justice = civ.justice_effectiveness
            identity_tension = max((g.tension for g in civ.identity_groups), default=0.0)

            crime_target = target_crime_rate(civ.gini, civ.stability, justice, identity_tension)
            civ.crime_rate += (crime_target - civ.crime_rate) * LAW_ADJUST_RATE
            civ.crime_rate = max(0.0, min(1.0, civ.crime_rate))

            norma = normative_modifiers(getattr(civ, "ethos", {}), {
                "rights_index": getattr(civ, "rights_index", 0.0),
                "justice_effectiveness": justice,
            })
            corruption_target = target_corruption(
                civ.government, civ.stability, justice, norma["corruption"])
            civ.corruption += (corruption_target - civ.corruption) * LAW_ADJUST_RATE
            civ.corruption = max(0.0, min(1.0, civ.corruption))

            if civ.corruption > 0.0:
                drain = civ.corruption * CORRUPTION_DRAIN_RATE
                for r in RESOURCES:
                    civ.treasury[r] = civ.treasury.get(r, 0.0) * (1.0 - drain)

    # -- eventos de corrupcion (silencioso + narrativo, ambos) ----------------

    def _maybe_corruption_events(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.corruption > CORRUPTION_SCANDAL_THRESHOLD and state.rng.chance(0.2):
                damping = resilience_damping(getattr(civ, "resilience_profile", {}))
                civ.stability = max(0.0, civ.stability - 0.05 * damping)
                civ.rights_index = max(0.0, civ.rights_index - 0.05 * damping)
                self.bus.emit(Event(
                    type=EventType.CORRUPTION_SCANDAL,
                    year=state.year,
                    description=(
                        f"{civ.name}: escandalo de corrupcion sacude al gobierno "
                        f"(corrupcion={civ.corruption:.2f})"
                    ),
                    data={"civ_id": civ.id, "corruption": civ.corruption},
                ))

            has_legislador = any(
                f.civ_id == civ.id and f.archetype == "legislador"
                for f in state.figures.values()
            )
            reform_chance = self.anticorruption_base_chance * (1.5 if has_legislador else 1.0) * max(0.1, civ.rights_index)
            if civ.corruption > 0.3 and state.rng.chance(reform_chance):
                civ.corruption = max(0.02, civ.corruption - 0.25)
                self.bus.emit(Event(
                    type=EventType.ANTICORRUPTION_REFORM,
                    year=state.year,
                    description=f"{civ.name}: reforma anticorrupcion reduce corrupcion a {civ.corruption:.2f}",
                    data={"civ_id": civ.id, "corruption": civ.corruption},
                ))

    def _maybe_justice_apparatus(self, state: SimState) -> None:
        """Cat. 40: aparato penal con presion qsd y fork propio."""
        for civ in state.living_civilizations():
            if getattr(civ, "justice_apparatus", {}):
                continue
            p, coeffs = justice_pressure(civ)
            rng = state.rng.fork(salt=f"justice:{civ.id}:{state.year}")
            if not rng.chance(p):
                continue
            civ.justice_apparatus = justice_record(civ, state.year)
            self.bus.emit(Event(
                type=EventType.JUSTICE_APPARATUS_FORMED,
                year=state.year,
                description=f"{civ.name}: aparato de justicia penal articulado",
                data={"civ_id": civ.id, "coeffs": coeffs},
            ))

    def _maybe_crime_wave(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.crime_rate <= CRIME_WAVE_THRESHOLD:
                continue
            if not state.rng.chance(self.crime_wave_chance):
                continue
            # Cat. 40: cobertura policial y regimen de penas amortiguan
            # el dano; cat. 75: el perfil de resiliencia tambien.
            damping = (resilience_damping(getattr(civ, "resilience_profile", {}))
                       * justice_damping(getattr(civ, "justice_apparatus", {})))
            loss = state.rng.uniform(0.01, 0.05) * damping
            civ.population = max(1, int(civ.population * (1.0 - loss)))
            civ.stability = max(0.0, civ.stability - 0.03 * damping)
            self.bus.emit(Event(
                type=EventType.CRIME_WAVE,
                year=state.year,
                description=f"{civ.name}: ola de crimen (tasa={civ.crime_rate:.2f})",
                data={"civ_id": civ.id, "crime_rate": civ.crime_rate, "population_loss_frac": loss},
            ))

    # -- tribunales de guerra --------------------------------------------------

    def _maybe_war_crime_tribunal(self, state: SimState) -> None:
        for conflict in state.conflicts.values():
            if conflict.id in self._tribunaled_conflict_ids:
                continue
            if conflict.phase != "peace" or conflict.end_year is None:
                continue
            if state.year - conflict.end_year > WAR_CRIME_REVIEW_WINDOW_YEARS:
                self._tribunaled_conflict_ids.add(conflict.id)  # ventana vencida, no calificado
                continue

            total_casualties = conflict.attacker_casualties + conflict.defender_casualties
            if total_casualties < 1000 or conflict.battles < 2:
                continue
            atrocity_ratio = max(conflict.attacker_casualties, conflict.defender_casualties) / max(1, total_casualties)
            if atrocity_ratio < 0.75 or not state.rng.chance(0.25):
                continue

            self._tribunaled_conflict_ids.add(conflict.id)
            accused_id = (
                conflict.attacker if conflict.attacker_casualties >= conflict.defender_casualties
                else conflict.defender
            )
            accused = state.civilizations.get(accused_id)
            if accused is None:
                continue
            accused.stability = max(0.0, accused.stability - 0.08)
            accused.rights_index = max(0.0, accused.rights_index - 0.1)
            self.bus.emit(Event(
                type=EventType.WAR_CRIME_TRIBUNAL,
                year=state.year,
                description=f"Tribunal internacional juzga a {accused.name} por crimenes de guerra (conflicto {conflict.id})",
                data={"civ_id": accused.id, "conflict_id": conflict.id},
            ))
