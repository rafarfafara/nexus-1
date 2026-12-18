"""
Modulo 12: Sociedad -- desigualdad, movimientos sociales, grupos identitarios.

Estrato 3 de la expansion "Modo Genesis". Gini se mueve gradualmente hacia
un target derivado de tech+gobierno+cultura+guerra (core/society.py); no
salta de un tick a otro (path-dependency real). Cuando la brecha entre
gini y rights_index crece demasiado, emergen movimientos sociales reales
que se resuelven con efecto mecanico (reforma o represion), no solo
logging. Los grupos identitarios nacen cuando una civilizacion incorpora
territorio conquistado (core/geography.py:Territory.claim_history ya
registra 'conquered_from_X').
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType, MemoryType
from core.genome import hamming_distance_bits
from core.society import (
    GOVERNMENT_GINI_BIAS, MOVEMENT_KINDS, GINI_ADJUST_RATE,
    CLASS_SHARES_ADJUST_RATE, SocialMovement, IdentityGroup,
    target_gini, target_class_shares, movement_strength_delta,
)
from core.reflex_engine import collective_coherence
from core.rights import (
    rights_registry_targets, update_rights_registry, rights_drift_multiplier,
)
from core.gender import gender_movement_multiplier
from modules.base import Module

SOCIETY_CHECK_YEARS = 5_000
MOVEMENT_CHECK_YEARS = 20_000
IDENTITY_CHECK_YEARS = 50_000

MAX_MOVEMENTS_PER_CIV = 3
MAX_IDENTITY_GROUPS_PER_CIV = 5

# Cerrar circulos (post "Modo Genesis"): collective_memory e
# identity_groups.tension se escribian pero nunca influian en nada.
COLLECTIVE_TRAUMA_GRIEVANCE_WEIGHT = 0.15
IDENTITY_TENSION_GRIEVANCE_WEIGHT = 0.20
COLLECTIVE_IDENTITY_GRIEVANCE_WEIGHT = 0.10
REFORM_TENSION_RELIEF = 0.30


def _collective_trauma_pressure(civ, current_year: int) -> float:
    """Cuanta presion aporta la memoria colectiva de traumas recientes --
    antes se acumulaba (modules/m17_history.py) y nadie la leia."""
    total = 0.0
    for memory in civ.collective_memory:
        memory.is_fresh(current_year)  # refresca decay antes de leer
        if memory.type == MemoryType.TRAUMA:
            total += memory.recall_strength()
    return total


def _max_identity_tension(civ) -> float:
    return max((g.tension for g in civ.identity_groups), default=0.0)


def _apply_reform_effect(civ, kind: str) -> None:
    """El 'kind' del movimiento dejaba de importar apenas se resolvia --
    ahora cada tipo tiene un efecto propio ademas del bonus generico de
    rights_index/gini que ya aplicaba _resolve_movement."""
    if kind == "laboral":
        civ.employment_rate = min(1.0, civ.employment_rate + 0.05)
    elif kind == "ambiental":
        civ.emissions_rate = max(0.0, civ.emissions_rate * 0.85)
    elif kind == "anticorrupcion":
        civ.corruption = max(0.0, civ.corruption - 0.15)
    elif kind == "pacifista":
        civ.peace_culture = min(1.0, civ.peace_culture + 0.10)
    elif kind in ("autonomista", "nacionalista") and civ.identity_groups:
        most_tense = max(civ.identity_groups, key=lambda g: g.tension)
        most_tense.tension = max(0.0, most_tense.tension - REFORM_TENSION_RELIEF)
IDENTITY_RECENT_WINDOW_YEARS = 200_000


class SocietyModule(Module):
    def setup(self, state: SimState) -> None:
        self.movement_spawn_chance = self.config.tuned.get("social_movement_spawn_chance", 0.12)
        self.movement_resolution_chance = self.config.tuned.get("social_movement_resolution_chance", 0.20)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % SOCIETY_CHECK_YEARS == 0:
            self._update_gini_and_rights(state)
            self._update_class_shares(state)

        if state.year > 0 and state.year % MOVEMENT_CHECK_YEARS == 0:
            self._update_movements(state)
            self._maybe_spawn_movement(state)

        if state.year > 0 and state.year % IDENTITY_CHECK_YEARS == 0:
            self._update_identity_groups(state)

    # -- desigualdad y derechos --------------------------------------------

    def _update_gini_and_rights(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            target = target_gini(civ.tech_level, civ.government, civ.culture_value, civ.wars)
            civ.gini += (target - civ.gini) * GINI_ADJUST_RATE
            civ.gini = max(0.05, min(0.95, civ.gini))

            # Derechos: se erosionan con desigualdad alta sostenida, se
            # recuperan lento con estabilidad -- movimiento propio, no
            # atado 1:1 a gini (una sociedad puede ser desigual con
            # derechos formales altos, y viceversa).
            civ.rights_registry = update_rights_registry(
                civ.rights_registry,
                rights_registry_targets(
                    civ.rights_index, civ.justice_effectiveness, civ.corruption,
                    civ.institutions, civ.identity_groups, state.year))
            rights_drift = ((0.5 - civ.gini) * 0.02 + (civ.stability - 0.5) * 0.01)
            rights_drift *= rights_drift_multiplier(civ.rights_registry)
            civ.rights_index = max(0.0, min(1.0, civ.rights_index + rights_drift))

    # -- clases sociales (fraccion de poblacion, no solo alfabetizacion) ------

    def _update_class_shares(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            education = sum(civ.literacy.values()) / len(civ.literacy) if civ.literacy else 0.0
            target = target_class_shares(civ.gini, education, civ.rights_index)
            for key in ("elite", "media", "masa"):
                civ.class_shares[key] += (target[key] - civ.class_shares.get(key, 0.0)) * CLASS_SHARES_ADJUST_RATE
            total = sum(civ.class_shares.values())
            if total > 0:
                for key in ("elite", "media", "masa"):
                    civ.class_shares[key] /= total

    # -- movimientos sociales ------------------------------------------------

    def _maybe_spawn_movement(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            active = [m for m in civ.social_movements if m.active]
            if len(active) >= MAX_MOVEMENTS_PER_CIV:
                continue
            grievance = max(0.0, civ.gini - 0.45) + max(0.0, 0.5 - civ.rights_index)
            grievance += _collective_trauma_pressure(civ, state.year) * COLLECTIVE_TRAUMA_GRIEVANCE_WEIGHT
            grievance += _max_identity_tension(civ) * IDENTITY_TENSION_GRIEVANCE_WEIGHT
            # Estrato 11 (core/memory_engine.py): la identidad colectiva
            # como SUPERPOSICION de memorias — una civ con mucho recuerdo
            # coherente (y mitificado) moviliza mas: el pasado compartido
            # es combustible politico, no solo trauma puntual.
            from core.memory_engine import collective_identity_pressure
            grievance += collective_identity_pressure(civ, state.year) * COLLECTIVE_IDENTITY_GRIEVANCE_WEIGHT
            if grievance <= 0.0:
                continue
            spawn_chance = min(0.6, self.movement_spawn_chance * (1.0 + grievance * 2.0))
            if not state.rng.chance(spawn_chance):
                continue

            kind = state.rng.choice(MOVEMENT_KINDS)

            # De que clase nace el movimiento (Fase 6: clases como
            # entidades, no la civ entera reclamando de forma abstracta):
            # pesa por tamaño de la clase, pero la masa pesa extra cuando
            # la desigualdad es alta (la grievance real se concentra
            # abajo, no se reparte parejo).
            classes = ("elite", "media", "masa")
            class_weights = [
                max(0.01, civ.class_shares.get(c, 0.0)) * (1.0 + civ.gini if c == "masa" else 1.0)
                for c in classes
            ]
            origin_class = state.rng.weighted_choice(classes, class_weights)

            movement = SocialMovement(
                id=state.next_id("social_movement"),
                civ_id=civ.id,
                kind=kind,
                born_year=state.year,
                demand=min(1.0, grievance),
                origin_class=origin_class,
            )
            civ.social_movements.append(movement)
            self.bus.emit(Event(
                type=EventType.SOCIAL_MOVEMENT_EMERGED,
                year=state.year,
                description=(
                    f"{civ.name}: movimiento '{kind}' de clase '{origin_class}' emerge "
                    f"(gini={civ.gini:.2f}, derechos={civ.rights_index:.2f})"
                ),
                data={"civ_id": civ.id, "movement_id": movement.id, "kind": kind, "origin_class": origin_class},
            ))

    def _update_movements(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            for movement in civ.social_movements:
                if not movement.active:
                    continue
                delta = (movement_strength_delta(
                    civ.gini, civ.rights_index, civ.stability)
                    * gender_movement_multiplier(
                        getattr(civ, "gender_norms", {})))
                movement.strength = max(0.0, min(1.0, movement.strength + delta))

                if movement.strength <= 0.02:
                    movement.resolved_year = state.year
                    movement.outcome = "fracaso"
                    self.bus.emit(Event(
                        type=EventType.SOCIAL_MOVEMENT_RESOLVED,
                        year=state.year,
                        description=f"{civ.name}: movimiento '{movement.kind}' se disuelve sin exito",
                        data={"civ_id": civ.id, "movement_id": movement.id, "outcome": "fracaso"},
                    ))
                    continue

                if movement.strength > 0.7 and state.rng.chance(self.movement_resolution_chance):
                    self._resolve_movement(state, civ, movement)

            if len(civ.social_movements) > 40:
                # Olvido acotado (mismo patron que Agent.memories en
                # core/social.py): no arrastrar el historial completo de
                # movimientos resueltos por cientos de millones de años.
                resolved = [m for m in civ.social_movements if not m.active][-20:]
                active_ones = [m for m in civ.social_movements if m.active]
                civ.social_movements = resolved + active_ones

    def _resolve_movement(self, state: SimState, civ, movement: "SocialMovement") -> None:
        # Gobiernos con mayor concentracion de poder (GOVERNMENT_GINI_BIAS
        # alto) reprimen en vez de reformar con mas frecuencia.
        repress_bias = GOVERNMENT_GINI_BIAS.get(civ.government, 0.4)
        # Fase C (VII): la coherencia colectiva inclina la resolucion a reforma.
        coherence = collective_coherence(civ)
        repress_bias *= (1.0 - 0.7 * coherence)
        if state.rng.chance(repress_bias):
            movement.outcome = "represion"
            movement.resolved_year = state.year
            civ.stability = min(1.0, civ.stability + 0.05)
            civ.rights_index = max(0.0, civ.rights_index - 0.1)
            civ.population = max(1, int(civ.population * (1.0 - movement.demand * 0.02)))
            self.bus.emit(Event(
                type=EventType.SOCIAL_MOVEMENT_RESOLVED,
                year=state.year,
                description=f"{civ.name}: movimiento '{movement.kind}' reprimido",
                data={"civ_id": civ.id, "movement_id": movement.id, "outcome": "represion",
                      "reflex_coherence": round(coherence, 4)},
            ))
            self.bus.emit(Event(
                type=EventType.RIGHTS_RESTRICTED,
                year=state.year,
                description=f"{civ.name}: derechos restringidos tras represion (derechos={civ.rights_index:.2f})",
                data={"civ_id": civ.id, "rights_index": civ.rights_index},
            ))
        else:
            movement.outcome = "reforma"
            movement.resolved_year = state.year
            civ.rights_index = min(1.0, civ.rights_index + movement.demand * 0.2)
            civ.gini = max(0.05, civ.gini - movement.demand * 0.1)
            _apply_reform_effect(civ, movement.kind)
            self.bus.emit(Event(
                type=EventType.RIGHTS_EXPANDED,
                year=state.year,
                description=(
                    f"{civ.name}: movimiento '{movement.kind}' logra reforma "
                    f"(derechos={civ.rights_index:.2f})"
                ),
                data={"civ_id": civ.id, "movement_id": movement.id, "outcome": "reforma",
                      "reflex_coherence": round(coherence, 4)},
            ))

    # -- grupos identitarios --------------------------------------------------

    def _update_identity_groups(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if len(civ.identity_groups) >= MAX_IDENTITY_GROUPS_PER_CIV:
                continue
            known_sources = {g.source_civ_id for g in civ.identity_groups if g.source_civ_id is not None}

            for planet_key, tile_id, owner_civ_id, year, action in state.territory.claim_history[-200:]:
                if owner_civ_id != civ.id or not action.startswith("conquered_from_"):
                    continue
                if state.year - year > IDENTITY_RECENT_WINDOW_YEARS:
                    continue
                try:
                    source_civ_id = int(action.rsplit("_", 1)[-1])
                except ValueError:
                    continue
                if source_civ_id in known_sources:
                    continue

                genetic_distance = self._genetic_distance(state, civ, source_civ_id)
                group = IdentityGroup(
                    id=state.next_id("identity_group"),
                    civ_id=civ.id,
                    origin="conquista",
                    formed_year=state.year,
                    population_fraction=state.rng.uniform(0.05, 0.3),
                    genetic_distance=genetic_distance,
                    tension=state.rng.uniform(0.2, 0.6),
                    source_civ_id=source_civ_id,
                )
                civ.identity_groups.append(group)
                known_sources.add(source_civ_id)
                self.bus.emit(Event(
                    type=EventType.IDENTITY_TENSION,
                    year=state.year,
                    description=(
                        f"{civ.name}: nuevo grupo identitario por conquista "
                        f"(distancia genetica {genetic_distance} bits)"
                    ),
                    data={"civ_id": civ.id, "group_id": group.id, "source_civ_id": source_civ_id},
                ))
                if len(civ.identity_groups) >= MAX_IDENTITY_GROUPS_PER_CIV:
                    break

    def _genetic_distance(self, state: SimState, civ, source_civ_id: int) -> int:
        source_civ = state.civilizations.get(source_civ_id)
        if source_civ is None:
            return 0
        source_sp = state.species.get(source_civ.species_id)
        own_sp = state.species.get(civ.species_id)
        if not source_sp or not own_sp:
            return 0
        if not source_sp.representative_genome or not own_sp.representative_genome:
            return 0
        return hamming_distance_bits(source_sp.representative_genome, own_sp.representative_genome)
