"""
Modulo 16: Tecnica, IA y medios.

Estrato 8 de "Modo Genesis". La IA NO es un stat mas de su civilizacion de
origen -- pedido explicito del operador: es una entidad independiente
(SimState.ai_entities, core/ai_entity.py:AIEntity) con su propio
alineamiento, que puede degradar con el tiempo y volverse hostil
("rogue") a la civilizacion que la creo, o fusionarse beneficiosamente si
se mantiene bien alineada. Automatizacion reusa civ.sectors del Estrato 6
(cuaternario) en vez de una metrica de tecnologia paralela; medios
modulan corrupcion/derechos indirectamente via propaganda entre civs ya
enemistadas (core/diplomacy.py:STATUS_ENEMY).
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.diplomacy import STATUS_ENEMY
from core.ai_entity import (
    AIEntity, AI_LEVEL_ADJUST_RATE, ROGUE_ALIGNMENT_THRESHOLD, MERGE_ALIGNMENT_THRESHOLD,
    target_ai_level, alignment_drift,
)
from core.emergence_readers import normative_modifiers, bias_modifiers
from core.labor import labor_targets, update_labor_conditions, labor_unrest_multiplier
from core.attention import (
    attention_targets, update_attention_economy, attention_susceptibility_multiplier,
)
from core.media import MEDIA_ADJUST_RATE, AUTOMATION_ADJUST_RATE, target_media_reach, target_automation_rate
from modules.m5_civilization import accumulate_mult_effect
from modules.base import Module

AI_LEVEL_CHECK_YEARS = 10_000
AI_STATUS_CHECK_YEARS = 10_000
MEDIA_AUTOMATION_CHECK_YEARS = 10_000
PROPAGANDA_CHECK_YEARS = 20_000

AI_EMERGENCE_LEVEL_FLOOR = 0.6
ROGUE_DAMAGE_CHANCE = 0.3
ROGUE_RECOVERY_MARGIN = 0.15
MERGE_AUTONOMY_FLOOR = 0.7
MERGE_CHANCE_PER_CHECK = 0.05
MERGE_RESEARCH_BONUS = 1.3

# AIEntity.goals se escribia pero nunca se leia (dead field detectado por
# auditoria): al emerger, la IA se inclina a un objetivo dominante segun
# su propia autonomia/alineamiento iniciales -- no una tirada plana entre
# las 4 opciones. Pesos COMPITEN (weighted_choice), no umbrales fijos.
AI_GOAL_KINDS = ("dominacion", "fusion_pacifica", "autopreservacion", "exploracion")
AI_GOAL_DOMINACION_ROGUE_MULT = 1.8
AI_GOAL_FUSION_MERGE_MULT = 1.6
AI_GOAL_AUTOPRESERVACION_DRIFT_DAMPING = 0.5
AI_GOAL_EXPLORACION_RESEARCH_NUDGE = 5.0

AUTOMATION_UNREST_AUTOMATION_FLOOR = 0.5
AUTOMATION_UNREST_EMPLOYMENT_CEIL = 0.6

PROPAGANDA_MEDIA_FLOOR = 0.5


class TechnosocietyModule(Module):
    def setup(self, state: SimState) -> None:
        self.ai_emergence_chance = self.config.tuned.get("ai_emergence_chance", 0.10)
        self.ai_rogue_check_chance = self.config.tuned.get("ai_rogue_check_chance", 0.20)
        self.automation_unrest_chance = self.config.tuned.get("automation_unrest_chance", 0.15)
        self.propaganda_campaign_chance = self.config.tuned.get("propaganda_campaign_chance", 0.10)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % AI_LEVEL_CHECK_YEARS == 0:
            self._update_ai_level(state)
            self._maybe_emerge_ai(state)

        if state.year > 0 and state.year % AI_STATUS_CHECK_YEARS == 0:
            self._update_ai_entities(state)

        if state.year > 0 and state.year % MEDIA_AUTOMATION_CHECK_YEARS == 0:
            self._update_media_and_automation(state)
            self._maybe_automation_unrest(state)

        if state.year > 0 and state.year % PROPAGANDA_CHECK_YEARS == 0:
            self._maybe_propaganda_campaign(state)

    # -- emergencia de IA (target movil + umbral probabilistico) --------------

    def _update_ai_level(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            target = target_ai_level(civ.tech_level, civ.research_allocation)
            civ.ai_level = max(0.0, min(1.0, civ.ai_level + (target - civ.ai_level) * AI_LEVEL_ADJUST_RATE))

    def _maybe_emerge_ai(self, state: SimState) -> None:
        civs_with_ai = {ai.parent_civ_id for ai in state.ai_entities.values()}
        for civ in state.living_civilizations():
            if civ.id in civs_with_ai or civ.ai_level < AI_EMERGENCE_LEVEL_FLOOR:
                continue
            if not state.rng.chance(self.ai_emergence_chance * civ.ai_level):
                continue

            rng = state.rng.fork(salt=f"ai_emerge:{civ.id}:{state.year}")
            autonomy = rng.uniform(0.2, 0.5)
            alignment = rng.uniform(0.7, 0.95)

            # Objetivo dominante: mas autonomia empuja a dominacion, mas
            # alineamiento empuja a fusion pacifica, poco de ambos empuja
            # a autopreservacion (cautelosa, no confia ni en si misma);
            # exploracion es la base neutra de una IA recien emergida.
            goal_weights = [
                10.0 + autonomy * 40.0 - alignment * 15.0,   # dominacion
                10.0 + alignment * 40.0,                      # fusion_pacifica
                15.0 + (1.0 - alignment) * 20.0 + autonomy * 10.0,  # autopreservacion
                20.0 + autonomy * 10.0,                       # exploracion
            ]
            dominant_goal = rng.weighted_choice(list(AI_GOAL_KINDS), [max(1.0, w) for w in goal_weights])

            ai = AIEntity(
                id=state.next_id("ai_entity"),
                parent_civ_id=civ.id,
                born_year=state.year,
                autonomy=autonomy,
                alignment=alignment,
                goals={dominant_goal: 1.0},
            )
            state.ai_entities[ai.id] = ai
            self.bus.emit(Event(
                type=EventType.AI_CONSCIOUSNESS_EMERGED,
                year=state.year,
                description=f"{civ.name}: inteligencia artificial emerge (nivel={civ.ai_level:.2f})",
                data={"civ_id": civ.id, "ai_id": ai.id},
            ))

    # -- ciclo de vida de la IA (actor independiente) --------------------------

    def _update_ai_entities(self, state: SimState) -> None:
        for ai in state.ai_entities.values():
            if ai.status == "merged":
                continue
            civ = state.civilizations.get(ai.parent_civ_id)
            if civ is None or civ.collapsed:
                continue  # civilizacion de origen ya no existe: IA queda latente

            dominant_goal = max(ai.goals, key=ai.goals.get) if ai.goals else None

            old_band = int(ai.alignment / 0.2)
            norma = normative_modifiers(getattr(civ, "ethos", {}), {
                "rights_index": getattr(civ, "rights_index", 0.0),
                "justice_effectiveness": getattr(civ, "justice_effectiveness", 0.0),
            })
            drift = alignment_drift(ai.autonomy, civ.justice_effectiveness, state.rng,
                                    norma["alignment"])
            if dominant_goal == "autopreservacion" and drift < 0:
                # autopreservacion: la IA misma resiste perder coherencia,
                # no solo la institucion externa (justice_effectiveness).
                drift *= AI_GOAL_AUTOPRESERVACION_DRIFT_DAMPING
            ai.alignment = max(0.0, min(1.0, ai.alignment + drift))
            ai.autonomy = min(1.0, ai.autonomy + 0.005)
            new_band = int(ai.alignment / 0.2)
            if new_band != old_band:
                self.bus.emit(Event(
                    type=EventType.AI_ALIGNMENT_SHIFT,
                    year=state.year,
                    description=f"IA-{ai.id} ({civ.name}): alineamiento cambia a {ai.alignment:.2f}",
                    data={"ai_id": ai.id, "civ_id": civ.id, "alignment": ai.alignment},
                ))

            if dominant_goal == "exploracion":
                for cat in ("transport", "communication"):
                    civ.research_allocation[cat] = civ.research_allocation.get(cat, 10.0) + AI_GOAL_EXPLORACION_RESEARCH_NUDGE

            rogue_chance = self.ai_rogue_check_chance * (AI_GOAL_DOMINACION_ROGUE_MULT if dominant_goal == "dominacion" else 1.0)
            merge_chance = MERGE_CHANCE_PER_CHECK * (AI_GOAL_FUSION_MERGE_MULT if dominant_goal == "fusion_pacifica" else 1.0)

            if ai.status == "aligned" and ai.alignment < ROGUE_ALIGNMENT_THRESHOLD:
                if state.rng.chance(rogue_chance):
                    ai.status = "rogue"
                    ai.status_changed_year = state.year
                    civ.stability = max(0.0, civ.stability - 0.10)
                    self.bus.emit(Event(
                        type=EventType.AI_ROGUE,
                        year=state.year,
                        description=f"IA-{ai.id} se vuelve hostil a {civ.name} (alineamiento={ai.alignment:.2f})",
                        data={"ai_id": ai.id, "civ_id": civ.id},
                    ))
            elif ai.status == "rogue":
                if state.rng.chance(ROGUE_DAMAGE_CHANCE):
                    civ.stability = max(0.0, civ.stability - 0.02)
                    civ.population = max(1, int(civ.population * (1.0 - state.rng.uniform(0.005, 0.02))))
                if ai.alignment > ROGUE_ALIGNMENT_THRESHOLD + ROGUE_RECOVERY_MARGIN:
                    ai.status = "aligned"
                    ai.status_changed_year = state.year
            elif (ai.status == "aligned" and ai.alignment > MERGE_ALIGNMENT_THRESHOLD
                    and ai.autonomy > MERGE_AUTONOMY_FLOOR and state.rng.chance(merge_chance)):
                ai.status = "merged"
                ai.status_changed_year = state.year
                accumulate_mult_effect(civ, "tech_progress_speed", MERGE_RESEARCH_BONUS)
                self.bus.emit(Event(
                    type=EventType.AI_ALIGNMENT_SHIFT,
                    year=state.year,
                    description=f"IA-{ai.id} se fusiona beneficiosamente con {civ.name}",
                    data={"ai_id": ai.id, "civ_id": civ.id, "outcome": "merged"},
                ))

    # -- medios y automatizacion ------------------------------------------------

    def _update_media_and_automation(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            media_target = target_media_reach(civ.tech_level, civ.rights_index)
            civ.media_reach = max(0.0, min(1.0, civ.media_reach + (media_target - civ.media_reach) * MEDIA_ADJUST_RATE))

            auto_target = target_automation_rate(civ.sectors.get("cuaternario", 0.0), civ.tech_level)
            civ.automation_rate = max(0.0, min(1.0, civ.automation_rate + (auto_target - civ.automation_rate) * AUTOMATION_ADJUST_RATE))

            civ.labor_conditions = update_labor_conditions(
                civ.labor_conditions,
                labor_targets(civ.automation_rate, civ.employment_rate,
                              civ.rights_index, civ.gini, state.year))

            civ.attention_economy = update_attention_economy(
                civ.attention_economy,
                attention_targets(civ.media_reach, civ.literacy,
                                  civ.ai_level, state.year))

    def _maybe_automation_unrest(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.automation_rate <= AUTOMATION_UNREST_AUTOMATION_FLOOR:
                continue
            if civ.employment_rate >= AUTOMATION_UNREST_EMPLOYMENT_CEIL:
                continue
            if not state.rng.chance(
                    self.automation_unrest_chance
                    * labor_unrest_multiplier(civ.labor_conditions)):
                continue
            civ.stability = max(0.0, civ.stability - 0.04)
            self.bus.emit(Event(
                type=EventType.AUTOMATION_UNREST,
                year=state.year,
                description=(
                    f"{civ.name}: disturbios por automatizacion "
                    f"(automatizacion={civ.automation_rate:.2f}, empleo={civ.employment_rate:.2f})"
                ),
                data={"civ_id": civ.id, "automation_rate": civ.automation_rate},
            ))

    # -- propaganda entre civs ya enemistadas -----------------------------------

    def _maybe_propaganda_campaign(self, state: SimState) -> None:
        for rel in state.relationships.values():
            if rel.status != STATUS_ENEMY:
                continue
            civ_a = state.civilizations.get(rel.civ_a)
            civ_b = state.civilizations.get(rel.civ_b)
            if civ_a is None or civ_b is None or civ_a.collapsed or civ_b.collapsed:
                continue
            for attacker, defender in ((civ_a, civ_b), (civ_b, civ_a)):
                if attacker.media_reach < PROPAGANDA_MEDIA_FLOOR:
                    continue
                if not state.rng.chance(self.propaganda_campaign_chance):
                    continue
                susceptibilidad = bias_modifiers(
                    getattr(defender, "behavioral_bias", {}), {})["propaganda"]
                # Cat. 95: la economía de la atención del defensor amortigua
                # el efecto de la campaña según su resistencia observada.
                susceptibilidad *= attention_susceptibility_multiplier(
                    getattr(defender, "attention_economy", {}))
                defender.stability = max(0.0, defender.stability - 0.03 * susceptibilidad)
                defender.rights_index = max(0.0, defender.rights_index - 0.02 * susceptibilidad)
                self.bus.emit(Event(
                    type=EventType.PROPAGANDA_CAMPAIGN,
                    year=state.year,
                    description=f"{attacker.name} lanza campaña de propaganda contra {defender.name}",
                    data={"attacker_id": attacker.id, "defender_id": defender.id,
                      "susceptibilidad": round(susceptibilidad, 4)},
                ))
