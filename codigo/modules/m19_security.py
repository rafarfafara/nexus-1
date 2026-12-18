"""
Modulo 19: Ciberguerra, cultura de paz y desarme.

Estrato 7 de "Modo Genesis". La ciberguerra evalua el umbral tecnologico
SOLO del lado atacante (core/security.py:cyber_attack_feasible) -- a
diferencia de toda guerra convencional en modules/m8_diplomacy.py, no
requiere civs_in_contact ni tecnologia alguna de la victima.

peace_culture se actualiza reactivamente via EventBus.on() (primer uso de
ese mecanismo en el motor: cualquier modulo puede suscribirse a eventos
de OTRO modulo sin acoplarse a el) -- sube con cada PEACE_TREATY exitoso,
decae cuando la misma civilizacion vuelve a declarar guerra
(WAR_DECLARED). El multiplicador real que hace efecto esta en
modules/m8_diplomacy.py:evaluate_war_option.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.economy import RESOURCES
from core.security import (
    CyberConflict, PEACE_CULTURE_GAIN_PER_TREATY, PEACE_CULTURE_DECAY_PER_WAR,
    DISARMAMENT_MILITARY_CUT, cyber_attack_feasible, cyber_attack_damage,
)
from core.diplomacy import STATUS_ALLY
from core.emergence_readers import utopia_peace_bonus
from modules.base import Module

CYBER_CHECK_YEARS = 20_000
DISARMAMENT_CHECK_YEARS = 20_000

PEACE_CULTURE_MILESTONE_STEP = 0.25
DISARMAMENT_PEACE_CULTURE_FLOOR = 0.5


class SecurityModule(Module):
    def setup(self, state: SimState) -> None:
        self._state = state  # los callbacks de EventBus solo reciben el Event, no el state
        self.cyber_attack_chance = self.config.tuned.get("cyber_attack_chance", 0.08)
        self.disarmament_chance = self.config.tuned.get("disarmament_chance", 0.10)
        self.bus.on(EventType.PEACE_TREATY, self._on_peace_treaty)
        self.bus.on(EventType.WAR_DECLARED, self._on_war_declared)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % CYBER_CHECK_YEARS == 0:
            self._maybe_cyber_attack(state)

        if state.year > 0 and state.year % DISARMAMENT_CHECK_YEARS == 0:
            self._maybe_disarmament(state)

    # -- cultura de paz (reactiva, via EventBus.on) -----------------------------

    def _on_peace_treaty(self, event: Event) -> None:
        state = self._state
        for civ_id in (event.data.get("winner"), event.data.get("loser")):
            civ = state.civilizations.get(civ_id)
            if civ is None:
                continue
            old_step = int(civ.peace_culture / PEACE_CULTURE_MILESTONE_STEP)
            # §32: un imaginario utópico con salience alta refuerza el dividendo
            # de paz del tratado, y con él el desarme y la baja beligerancia.
            civ.peace_culture = min(
                1.0,
                civ.peace_culture + PEACE_CULTURE_GAIN_PER_TREATY
                + utopia_peace_bonus(getattr(civ, "future_imaginaries", {}) or {}),
            )
            new_step = int(civ.peace_culture / PEACE_CULTURE_MILESTONE_STEP)
            if new_step > old_step:
                self.bus.emit(Event(
                    type=EventType.PEACE_CULTURE_MILESTONE,
                    year=event.year,
                    description=f"{civ.name}: cultura de paz alcanza {civ.peace_culture:.2f}",
                    data={"civ_id": civ.id, "peace_culture": civ.peace_culture},
                ))

    def _on_war_declared(self, event: Event) -> None:
        state = self._state
        attacker = state.civilizations.get(event.data.get("attacker"))
        if attacker is not None:
            attacker.peace_culture = max(0.0, attacker.peace_culture - PEACE_CULTURE_DECAY_PER_WAR)

    # -- ciberguerra (solo importa la tech de la atacante) ----------------------

    def _maybe_cyber_attack(self, state: SimState) -> None:
        living = state.living_civilizations()
        living_by_id = {c.id: c for c in living}

        # Ciberconflictos activos escalan en vez de crear uno nuevo cada
        # vez -- antes cada ataque era un evento de un solo tick
        # (end_year=state.year en la misma linea que lo creaba), sin
        # duracion ni resolucion real. Ahora persiste hasta que la
        # counterintelligence_level de la defensora (campo YA existente
        # desde la v2 original de diplomacia, sin mecanica detras) supere
        # el espionage_level de la atacante.
        for cyber in state.cyber_conflicts.values():
            if cyber.end_year is not None:
                continue
            attacker = living_by_id.get(cyber.attacker)
            defender = living_by_id.get(cyber.defender)
            if attacker is None or defender is None:
                cyber.end_year = state.year
                continue
            if defender.counterintelligence_level >= attacker.espionage_level and state.rng.chance(0.4):
                cyber.end_year = state.year
                continue
            extra_damage = cyber_attack_damage(attacker.tech_level, attacker.media_reach, state.rng) * 0.5
            cyber.damage_done += extra_damage
            defender.stability = max(0.0, defender.stability - min(0.08, extra_damage * 0.02))
            attacker.espionage_level = min(1.0, attacker.espionage_level + 0.01)
            defender.counterintelligence_level = min(1.0, defender.counterintelligence_level + 0.015)

        active_pairs = {(c.attacker, c.defender) for c in state.cyber_conflicts.values() if c.end_year is None}

        for attacker in living:
            if not cyber_attack_feasible(attacker.tech_level):
                continue
            candidates = [
                other for other in living
                if other.id != attacker.id
                and state.get_relationship(attacker.id, other.id).status != STATUS_ALLY
                and (attacker.id, other.id) not in active_pairs
            ]
            if not candidates or not state.rng.chance(self.cyber_attack_chance):
                continue

            defender = state.rng.choice(candidates)
            damage = cyber_attack_damage(attacker.tech_level, attacker.media_reach, state.rng)

            defender.stability = max(0.0, defender.stability - min(0.15, damage * 0.03))
            for resource in RESOURCES:
                defender.treasury[resource] = max(
                    0.0, defender.treasury.get(resource, 0.0) * (1.0 - min(0.2, damage * 0.02))
                )

            cyber = CyberConflict(
                id=state.next_id("cyber_conflict"), year_started=state.year,
                attacker=attacker.id, defender=defender.id, damage_done=damage,
            )
            state.cyber_conflicts[cyber.id] = cyber
            self.bus.emit(Event(
                type=EventType.CYBER_ATTACK,
                year=state.year,
                description=f"{attacker.name} lanza un ciberataque contra {defender.name} (daño={damage:.2f})",
                data={"attacker_id": attacker.id, "defender_id": defender.id, "damage": damage},
            ))

    # -- desarme (dividendo de paz real: menos musculo militar) -----------------

    def _maybe_disarmament(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.peace_culture <= DISARMAMENT_PEACE_CULTURE_FLOOR or civ.active_conflict_ids:
                continue
            if not state.rng.chance(self.disarmament_chance):
                continue
            civ.military_strength = max(0.1, civ.military_strength * (1.0 - DISARMAMENT_MILITARY_CUT))
            self.bus.emit(Event(
                type=EventType.DISARMAMENT,
                year=state.year,
                description=f"{civ.name}: desarme (cultura de paz={civ.peace_culture:.2f})",
                data={"civ_id": civ.id, "military_strength": civ.military_strength},
            ))
