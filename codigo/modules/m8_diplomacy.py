"""
Modulo 8: Diplomacia, territorio, guerra y espionaje.

Cubre lo que en v1 no existia: territorio disputado, causas reales de
guerra (no un sorteo plano "50% conflicto"), guerra multi-turno con
batallas y bajas, tratados de paz con reparaciones o conquista de
territorio, alianzas, y espionaje/robo/difusion tecnologica. El radio de
contacto (que tan lejos "se ven" dos civilizaciones) crece con el nivel
Kardashev y con tecnologia de transporte/comunicacion — a nivel
Kardashev III+ el contacto deja de ser geografico (core/diplomacy.py:
base_contact_radius_deg).

Relationship es PERMANENTE (core/diplomacy.py): una guerra de hace 1M de
años sigue pesando en la decision de atacar de nuevo (revenge_factor).
"""

from __future__ import annotations
import math

from core.state import SimState
from core.types import Event, EventType
from core.contact import civs_in_contact, effective_contact_radius_deg
from core.diplomacy import (
    Conflict, GOVERNMENT_AGGRESSION, BELIEF_WAR_TOLERANCE, BELIEF_DIPLOMACY_PENALTY,
    STATUS_ALLY, STATUS_ENEMY, STATUS_NEUTRAL, STATUS_TRADE_PARTNER,
)
from core.tech_tree import TECH_DEFS, get_tech
from core.grid import latlon_to_cell
from core.knowledge import ip_regime_leakage_multiplier
from core.game_theory import payoffs, perceived_payoffs, softmax_weights
from core.diplomacy import reliability_at
from core.emergence_readers import (
    normative_modifiers, commons_leakage_multiplier,
)
from modules.base import Module

CONTACT_CHECK_YEARS = 5_000
BATTLE_STEP_YEARS = 1_000
ALLIANCE_CHECK_YEARS = 20_000
ESPIONAGE_CHECK_YEARS = 20_000
TERRITORY_EXPANSION_YEARS = 10_000

MAX_PAIRS_PER_CHECK = 400

WAR_POPULATION_LOSS_LOSER = (0.10, 0.30)
WAR_POPULATION_LOSS_WINNER = (0.02, 0.10)
PEACE_STABILITY_THRESHOLD = 0.25

TECH_LEAKAGE_CHANCE = 0.02
ESPIONAGE_BASE_CHANCE = 0.15


def _belief_kind(state: SimState, civ) -> str:
    belief = state.beliefs.get(civ.belief_id)
    return belief.kind if belief else "undefined"


def evaluate_war_option(state: SimState, attacker, defender, rel) -> float:
    """Valor esperado de declarar la guerra. > war_threshold => se declara."""
    military_advantage = attacker.military_strength / max(0.1, defender.military_strength)
    military_term = min(2.0, military_advantage) / 2.0

    contested = state.territory.contested_tiles_between(attacker.id, defender.id)
    territory_term = min(1.0, len(contested) * 0.2)

    revenge_term = min(1.0, rel.war_count * 0.25)

    # Estrato 11 (core/memory_engine.py): la venganza real no sale del
    # contador crudo de guerras, sale de LO QUE SE RECUERDA — memorias
    # colectivas distorsionadas contra esta civ. Un agravio deformado por
    # siglos de retransmision pesa mas que el acta original.
    from core.memory_engine import grievance_from_memory
    memory_term = grievance_from_memory(attacker, defender.id, state.year)

    # Estrato 21 (core/belief_engine.py): la guerra santa. El fundamentalismo
    # del atacante encuentra un blanco piadoso: destruir una sociedad sagrada
    # es la profanacion maxima. Pesa como la memoria — la fe mueve ejercitos.
    from core.belief_engine import holy_war_pressure
    holy_term = holy_war_pressure(attacker, defender, state.beliefs,
                                  state.memory_archives.get(attacker.id))

    stability_term = 0.3 if defender.stability < 0.35 else 0.0

    gov_kind = attacker.government
    aggression = GOVERNMENT_AGGRESSION.get(gov_kind, 1.0)
    belief_kind = _belief_kind(state, attacker)
    war_tolerance = BELIEF_WAR_TOLERANCE.get(belief_kind, 0.7)

    base = (military_term * 0.30 + territory_term * 0.20 + revenge_term * 0.10
            + stability_term * 0.15 + memory_term * 0.25 + holy_term * 0.25)
    expected_value = base * aggression * (0.5 + war_tolerance)
    expected_value *= state.rng.uniform(0.8, 1.2)
    # Estrato 7 (core/security.py): peace_culture acumulada por tratados
    # de paz exitosos hace que la MISMA civilizacion reincida menos.
    expected_value *= max(0.3, 1.0 - attacker.peace_culture * 0.5)

    # ethos (campo abierto de m21): la normativa codificada modera la
    # agresión según derechos y eficacia judicial del propio atacante.
    norma = normative_modifiers(getattr(attacker, "ethos", {}), {
        "rights_index": getattr(attacker, "rights_index", 0.0),
        "justice_effectiveness": getattr(attacker, "justice_effectiveness", 0.0),
    })
    expected_value *= norma["aggression"]

    # Teoria de juegos (T0.1): la decision no compara solo el poder, sino
    # lo que el atacador PERCIBE que gana con cada opcion. La percepcion
    # mezcla el pago real con el historial segun la confianza en lo que
    # sabe del otro (KnownCivInfo.reliability, que decae sin contacto).
    real = payoffs(
        war_value=expected_value,
        trade_benefit=0.1 * getattr(rel, "trust", 0.5)
                       + 0.05 * len(getattr(attacker, "trade_agreement_ids", ()) or ()),
        alliance_value=0.2 if getattr(rel, "status", "") == STATUS_ALLY else 0.0,
    )
    historical = {
        "war": rel.war_count * 0.1,
        "trade": getattr(rel, "trust", 0.5) * 0.1,
        "alliance": 0.1 if getattr(rel, "status", "") == STATUS_ALLY else 0.0,
        "defect": rel.war_count * 0.05,
    }
    mem = (getattr(state, "civ_memories", {}) or {}).get(attacker.id)
    info = mem.known_civs.get(defender.id) if mem else None
    reliability = reliability_at(info, state.year) if info else 0.5
    perceived = perceived_payoffs(real, reliability, historical)
    weights = softmax_weights(perceived, 2.0)
    expected_value *= (0.5 + weights["war"])
    return max(0.0, expected_value)


def find_war_justification(state: SimState, attacker, defender, rel) -> str:
    contested = state.territory.contested_tiles_between(attacker.id, defender.id)
    if contested:
        return "disputa_territorial"
    if rel.war_count > 0:
        return "venganza_ancestral"
    if defender.stability < 0.35:
        return "oportunismo"
    if defender.military_strength > 0.8 * attacker.military_strength:
        return "ataque_preventivo"
    if _belief_kind(state, attacker) != _belief_kind(state, defender):
        return "conversion_religiosa"
    return "conquista"


class DiplomacyModule(Module):
    def setup(self, state: SimState) -> None:
        self.espionage_base_success_rate = self.config.tuned.get("espionage_base_success_rate", 0.25)
        self.conversion_rate_via_trade = self.config.tuned.get("conversion_rate_via_trade", 0.03)
        self.contact_radius_base_deg = self.config.tuned.get("contact_radius_base_deg", 30.0)
        self.alliance_trust_decay = self.config.tuned.get("alliance_trust_decay", 0.05)
        self.casualty_rate_per_war = self.config.tuned.get("casualty_rate_per_war", 0.10)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % CONTACT_CHECK_YEARS == 0:
            self._discover_contacts(state)

        war_check_years = self.config.tuned.get("war_check_years", 10_000)
        if state.year > 0 and state.year % war_check_years == 0:
            self._maybe_declare_wars(state)

        if state.year > 0 and state.year % BATTLE_STEP_YEARS == 0:
            self._resolve_conflicts(state)

        if state.year > 0 and state.year % ALLIANCE_CHECK_YEARS == 0:
            self._maybe_form_alliances(state)
            self._maybe_break_alliances(state)

        if state.year > 0 and state.year % ESPIONAGE_CHECK_YEARS == 0:
            self._espionage_and_leakage(state)

        if state.year > 0 and state.year % TERRITORY_EXPANSION_YEARS == 0:
            self._expand_territory(state)

    # -- contacto ---------------------------------------------------------

    def _discover_contacts(self, state: SimState) -> None:
        civs = state.living_civilizations()
        n = len(civs)
        checked = 0
        for i in range(n):
            if checked >= MAX_PAIRS_PER_CHECK:
                break
            for j in range(i + 1, n):
                if checked >= MAX_PAIRS_PER_CHECK:
                    break
                checked += 1
                a, b = civs[i], civs[j]
                if not civs_in_contact(a, b):
                    continue
                rel = state.get_relationship(a.id, b.id)
                if rel.last_contact_year == 0:
                    rel.last_contact_year = state.year
                mem_a = state.get_memory(a.id)
                mem_b = state.get_memory(b.id)
                if b.id not in mem_a.known_civs:
                    from core.diplomacy import KnownCivInfo
                    mem_a.known_civs[b.id] = KnownCivInfo(
                        discovered_year=state.year, known_location=(b.lat, b.lon, b.planet),
                        known_tech_level=b.tech_level, known_military_strength=b.military_strength,
                    )
                if a.id not in mem_b.known_civs:
                    from core.diplomacy import KnownCivInfo
                    mem_b.known_civs[a.id] = KnownCivInfo(
                        discovered_year=state.year, known_location=(a.lat, a.lon, a.planet),
                        known_tech_level=a.tech_level, known_military_strength=a.military_strength,
                    )

    # -- guerra -------------------------------------------------------------

    def _maybe_declare_wars(self, state: SimState) -> None:
        war_threshold = self.config.tuned.get("war_threshold", 0.4)
        civs = state.living_civilizations()
        n = len(civs)
        checked = 0
        for i in range(n):
            if checked >= MAX_PAIRS_PER_CHECK:
                break
            for j in range(n):
                if i == j:
                    continue
                if checked >= MAX_PAIRS_PER_CHECK:
                    break
                checked += 1
                attacker, defender = civs[i], civs[j]
                if not civs_in_contact(attacker, defender):
                    continue
                rel = state.get_relationship(attacker.id, defender.id)
                if rel.status in (STATUS_ALLY, STATUS_ENEMY):
                    continue
                if any(c.attacker == attacker.id and c.defender == defender.id and c.phase == "active"
                       for c in state.conflicts.values() if c.id in state.active_conflict_ids):
                    continue
                ev = evaluate_war_option(state, attacker, defender, rel)
                if ev > war_threshold:
                    self._declare_war(state, attacker, defender, rel)

    def _declare_war(self, state: SimState, attacker, defender, rel) -> None:
        reason = find_war_justification(state, attacker, defender, rel)
        contested = state.territory.contested_tiles_between(attacker.id, defender.id)
        conflict = Conflict(
            id=state.next_id("conflict"),
            year_started=state.year,
            attacker=attacker.id, defender=defender.id,
            reason=reason, contested_tiles=contested,
        )
        state.conflicts[conflict.id] = conflict
        state.active_conflict_ids.add(conflict.id)
        attacker.active_conflict_ids.append(conflict.id)
        defender.active_conflict_ids.append(conflict.id)
        attacker.wars += 1
        defender.wars += 1

        rel.status = STATUS_ENEMY
        rel.trust = 0.0
        rel.war_count += 1

        self.bus.emit(Event(
            type=EventType.WAR_DECLARED,
            year=state.year,
            description=f"{attacker.name} declara guerra a {defender.name} (motivo: {reason})",
            data={"attacker": attacker.id, "defender": defender.id, "reason": reason, "conflict_id": conflict.id},
        ))

    def _resolve_conflicts(self, state: SimState) -> None:
        for conflict_id in list(state.active_conflict_ids):
            conflict = state.conflicts.get(conflict_id)
            if conflict is None:
                state.active_conflict_ids.discard(conflict_id)
                continue
            attacker = state.civilizations.get(conflict.attacker)
            defender = state.civilizations.get(conflict.defender)
            if attacker is None or defender is None or attacker.collapsed or defender.collapsed:
                self._end_conflict(state, conflict, "un bando dejo de existir")
                continue

            self._resolve_battle(state, conflict, attacker, defender)
            if self._check_peace(state, conflict, attacker, defender):
                continue

    def _resolve_battle(self, state: SimState, conflict, attacker, defender) -> None:
        rng = state.rng
        attacker_power = attacker.military_strength * rng.uniform(0.8, 1.2)
        defender_power = defender.military_strength * 1.2 * rng.uniform(0.8, 1.2)  # bonus defensivo
        total = attacker_power + defender_power
        if total <= 0:
            return
        attacker_wins = rng.chance(attacker_power / total)

        casualty_variance = self.casualty_rate_per_war * 2.5
        if attacker_wins:
            atk_loss_frac = rng.uniform(self.casualty_rate_per_war * 0.2, self.casualty_rate_per_war * 1.0)
            def_loss_frac = rng.uniform(self.casualty_rate_per_war * 1.5, self.casualty_rate_per_war * 3.0)
        else:
            atk_loss_frac = rng.uniform(self.casualty_rate_per_war * 1.5, self.casualty_rate_per_war * 3.0)
            def_loss_frac = rng.uniform(self.casualty_rate_per_war * 0.2, self.casualty_rate_per_war * 1.0)

        atk_casualties = int(attacker.population * atk_loss_frac * 0.1)
        def_casualties = int(defender.population * def_loss_frac * 0.1)
        attacker.population = max(0, attacker.population - atk_casualties)
        defender.population = max(0, defender.population - def_casualties)

        conflict.attacker_casualties += atk_casualties
        conflict.defender_casualties += def_casualties
        conflict.resource_spent += (atk_casualties + def_casualties) * 0.01
        conflict.battles += 1

        attacker.stability = max(0.0, attacker.stability - 0.01)
        defender.stability = max(0.0, defender.stability - 0.015)

        # El evento que m20 ya consumia (trauma de batalla + destruccion de
        # monumentos) no tenia emisor en el motor: solo lo emitían los tests.
        # Sin esto, los handlers de m20 eran cableado muerto en toda corrida real.
        self.bus.emit(Event(
            type=EventType.BATTLE,
            year=state.year,
            description=(f"Batalla #{conflict.battles}: {attacker.name} vs {defender.name}"
                         f" ({'victoria atacante' if attacker_wins else 'resistencia defensora'})"),
            data={
                "attacker": attacker.id,
                "defender": defender.id,
                "attacker_wins": attacker_wins,
                "attacker_casualties": atk_casualties,
                "defender_casualties": def_casualties,
                "battles": conflict.battles,
            },
        ))

    def _check_peace(self, state: SimState, conflict, attacker, defender) -> bool:
        if attacker.stability < PEACE_STABILITY_THRESHOLD or defender.stability < PEACE_STABILITY_THRESHOLD:
            loser, winner = (attacker, defender) if attacker.stability < defender.stability else (defender, attacker)
            self._apply_peace(state, conflict, winner, loser)
            return True
        # tambien puede terminar por desgaste tras muchas batallas
        if conflict.battles > 20 and state.rng.chance(0.3):
            winner, loser = (attacker, defender) if attacker.military_strength >= defender.military_strength else (defender, attacker)
            self._apply_peace(state, conflict, winner, loser)
            return True
        return False

    def _apply_peace(self, state: SimState, conflict, winner, loser) -> None:
        reparations = min(loser.treasury.get("energy", 0.0) * 0.3, conflict.resource_spent * 10.0)
        loser.treasury["energy"] = max(0.0, loser.treasury.get("energy", 0.0) - reparations)
        winner.treasury["energy"] = winner.treasury.get("energy", 0.0) + reparations

        transferred = 0
        for tile_key in conflict.contested_tiles:
            planet_key, tile_id = tile_key
            state.territory.transfer(planet_key, tile_id, loser.id, winner.id, state.year)
            transferred += 1

        conflict.phase = "peace"
        conflict.end_year = state.year
        state.active_conflict_ids.discard(conflict.id)
        winner.active_conflict_ids = [c for c in winner.active_conflict_ids if c != conflict.id]
        loser.active_conflict_ids = [c for c in loser.active_conflict_ids if c != conflict.id]

        rel = state.get_relationship(winner.id, loser.id)
        rel.war_history.append({
            "year": state.year, "winner": winner.id, "loser": loser.id,
            "attacker_casualties": conflict.attacker_casualties,
            "defender_casualties": conflict.defender_casualties,
        })
        rel.debt = reparations

        self.bus.emit(Event(
            type=EventType.PEACE_TREATY,
            year=state.year,
            description=(
                f"Paz entre {winner.name} y {loser.name}: "
                f"{transferred} territorio(s) transferido(s), reparaciones {reparations:.1f}"
            ),
            data={"winner": winner.id, "loser": loser.id, "territories_transferred": transferred,
                  "reparations": reparations, "conflict_id": conflict.id},
        ))

    def _end_conflict(self, state: SimState, conflict, reason: str) -> None:
        conflict.phase = "peace"
        conflict.end_year = state.year
        state.active_conflict_ids.discard(conflict.id)

    # -- alianzas -------------------------------------------------------------

    def _maybe_form_alliances(self, state: SimState) -> None:
        civs = state.living_civilizations()
        n = len(civs)
        checked = 0
        for i in range(n):
            if checked >= MAX_PAIRS_PER_CHECK:
                break
            for j in range(i + 1, n):
                if checked >= MAX_PAIRS_PER_CHECK:
                    break
                checked += 1
                a, b = civs[i], civs[j]
                if not civs_in_contact(a, b):
                    continue
                rel = state.get_relationship(a.id, b.id)
                if rel.status == STATUS_ALLY or rel.status == STATUS_ENEMY:
                    continue
                if rel.trust < 0.6:
                    continue
                belief_penalty = 0.0
                if _belief_kind(state, a) != _belief_kind(state, b):
                    belief_penalty = BELIEF_DIPLOMACY_PENALTY.get(_belief_kind(state, a), 0.2)
                chance = 0.1 * rel.trust * (1.0 - belief_penalty)
                if state.rng.chance(chance):
                    rel.status = STATUS_ALLY
                    self.bus.emit(Event(
                        type=EventType.ALLIANCE_FORMED,
                        year=state.year,
                        description=f"{a.name} y {b.name} forman una alianza",
                        data={"civ_a": a.id, "civ_b": b.id},
                    ))

    def _maybe_break_alliances(self, state: SimState) -> None:
        for key, rel in list(state.relationships.items()):
            if rel.status != STATUS_ALLY:
                continue
            rel.trust = max(0.0, rel.trust - 0.01)
            if rel.trust < 0.2 and state.rng.chance(0.1):
                rel.status = STATUS_NEUTRAL
                self.bus.emit(Event(
                    type=EventType.ALLIANCE_BROKEN,
                    year=state.year,
                    description=f"Alianza entre civ-{rel.civ_a} y civ-{rel.civ_b} se rompe (confianza baja)",
                    data={"civ_a": rel.civ_a, "civ_b": rel.civ_b},
                ))

    # -- espionaje y difusion tecnologica --------------------------------------

    def _espionage_and_leakage(self, state: SimState) -> None:
        civs = state.living_civilizations()
        n = len(civs)
        checked = 0
        for i in range(n):
            if checked >= MAX_PAIRS_PER_CHECK:
                break
            for j in range(n):
                if i == j:
                    continue
                if checked >= MAX_PAIRS_PER_CHECK:
                    break
                checked += 1
                a, b = civs[i], civs[j]  # a intenta contra b
                if not civs_in_contact(a, b):
                    continue
                rel = state.get_relationship(a.id, b.id)

                missing = [k for k in sorted(b.known_tech_keys) if k not in a.known_tech_keys and get_tech(k)]
                if not missing:
                    continue
                target_key = state.rng.choice(missing)
                td = get_tech(target_key)

                # Estrato 5 (core/knowledge.py): el regimen de PI de quien
                # TIENE la tecnologia (b, la fuente) modula que tan rapido
                # se difunde -- abierto la difunde mas, patentado la frena.
                leakage_chance = TECH_LEAKAGE_CHANCE * commons_leakage_multiplier(
        ip_regime_leakage_multiplier(b.ip_regime),
        getattr(b, "commons_practices", {}),
    )
                if rel.status in (STATUS_ALLY, STATUS_TRADE_PARTNER) and state.rng.chance(leakage_chance):
                    a.known_tech_keys.add(target_key)
                    from modules.m5_civilization import apply_tech_effects
                    apply_tech_effects(state, a, td.effects, self.bus)
                    rel.tech_shared.append(target_key)
                    self.bus.emit(Event(
                        type=EventType.TECHNOLOGY_TRANSFER,
                        year=state.year,
                        description=f"{b.name} comparte '{td.name}' con {a.name} (difusion cultural)",
                        data={"from": b.id, "to": a.id, "tech_key": target_key},
                    ))
                    continue

                if rel.status == STATUS_ENEMY or state.rng.chance(0.3):
                    # espionage_level/counterintelligence_level crecen con
                    # la tecnologia conocida (mas ciencia -> mejores espias
                    # Y mejor contrainteligencia) en vez de quedar fijos en
                    # 0.1 para siempre — con valores fijos, la tasa de
                    # exito nunca mejoraba y el 97% de los intentos
                    # terminaba en "descubierto" sin importar cuanto
                    # avanzara la civilizacion (ruido: 40.799 eventos
                    # identicos en una prueba de 30M años).
                    a.espionage_level = 0.1 + len(a.known_tech_keys) * 0.002
                    b.counterintelligence_level = 0.1 + len(b.known_tech_keys) * 0.002
                    difficulty = max(0.1, td.knowledge_requirement + 0.5)
                    success_chance = self.espionage_base_success_rate * a.espionage_level / (
                        (1.0 + b.counterintelligence_level) * difficulty
                    )
                    if state.rng.chance(min(0.6, success_chance)):
                        a.known_tech_keys.add(target_key)
                        from modules.m5_civilization import apply_tech_effects
                        apply_tech_effects(state, a, td.effects, self.bus)
                        mem_a = state.get_memory(a.id)
                        mem_a.stolen_techs[target_key] = state.year
                        self.bus.emit(Event(
                            type=EventType.ESPIONAGE_SUCCESS,
                            year=state.year,
                            description=f"{a.name} roba '{td.name}' de {b.name}",
                            data={"spy": a.id, "target": b.id, "tech_key": target_key},
                        ))
                    else:
                        rel.trust = max(0.0, rel.trust - 0.2)
                        if state.rng.chance(0.15):  # loguear una muestra, no cada intento fallido
                            self.bus.emit(Event(
                                type=EventType.ESPIONAGE_CAUGHT,
                                year=state.year,
                                description=f"{a.name} es descubierto espiando a {b.name}",
                                data={"spy": a.id, "target": b.id, "tech_key": target_key},
                            ))

    # -- territorio -----------------------------------------------------------

    def _expand_territory(self, state: SimState) -> None:
        gw, gh = state.world.grid_w, state.world.grid_h
        for civ in state.living_civilizations():
            if civ.population < 100:
                continue
            col, row = latlon_to_cell(civ.lat, civ.lon, gw, gh)
            radius_cells = max(1, int(math.log10(max(civ.population, 10))))
            for dr in range(-radius_cells, radius_cells + 1):
                for dc in range(-radius_cells, radius_cells + 1):
                    if dr == 0 and dc == 0:
                        continue
                    r2, c2 = row + dr, (col + dc) % gw
                    if not (0 <= r2 < gh):
                        continue
                    tile_id = r2 * gw + c2
                    owners = state.territory.owner_fractions("earth", tile_id)
                    if civ.id in owners:
                        continue
                    if owners and state.rng.chance(0.7):
                        continue  # ya ocupado por otra civ, no siempre se disputa
                    if state.rng.chance(0.02):
                        state.territory.claim("earth", tile_id, civ.id, state.year, fraction=1.0 if not owners else 0.5)
                        if owners:
                            self.bus.emit(Event(
                                type=EventType.TERRITORY_CLAIMED,
                                year=state.year,
                                description=f"{civ.name} disputa territorio ocupado",
                                data={"civ_id": civ.id, "tile_id": tile_id},
                            ))
