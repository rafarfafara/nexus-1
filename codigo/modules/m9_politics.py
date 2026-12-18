"""
Modulo 9: Politica interna — dinastias, sucesion, facciones, guerra civil.

Simplificacion deliberada por escala temporal: con pasos de simulacion de
miles de años, un solo reinado humano (~20-40 años) es una fraccion
minuscula de un tick. Simular cada sucesion individualmente (un objeto
Ruler por reinado, cientos de miles de ellos a lo largo de 500M de años
por civilizacion) es a la vez innecesario para el nivel de detalle que
importa (que dinastia gobierna, como llegan al poder, si hay crisis) y
carisimo en Python puro. Por eso, cuando el intervalo de chequeo abarca
muchas generaciones, se resuelve la sucesion en bloque (bounded a
MAX_SUCCESSIONS_PER_CHECK) en vez de objeto-por-objeto: el arbol
genealogico se mantiene (parent_id/children_ids reales), pero no cada
generacion queda registrada individualmente mas alla de eso.

La revolucion (cambio de gobierno por inestabilidad, distinto de la
transicion por poblacion que ya vive en Modulo 5) y la guerra civil entre
facciones internas si son eventos con efecto real: cambian gobierno,
gobernante, y cuestan poblacion/estabilidad.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.dynasty import new_ruler, spawn_faction, death_chance_for_age, FACTION_IDEOLOGIES
from core.reflex_engine import collective_coherence
from core.political_institutions import (
    political_pressure, political_record, civil_war_damping,
)
from modules.base import Module

RULER_CHECK_YEARS = 5_000
FACTION_CHECK_YEARS = 20_000
REVOLUTION_CHECK_YEARS = 10_000

AVG_REIGN_YEARS_BASE = 25.0
MAX_SUCCESSIONS_PER_CHECK = 50
MAX_FACTIONS_PER_CIV = 4


class PoliticsModule(Module):
    def setup(self, state: SimState) -> None:
        self.stability_decay_per_war = self.config.tuned.get("stability_decay_per_war", 0.10)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % RULER_CHECK_YEARS == 0:
            self._process_successions(state, RULER_CHECK_YEARS)

        if state.year > 0 and state.year % FACTION_CHECK_YEARS == 0:
            self._maybe_spawn_factions(state)
            self._maybe_political_institutions(state)
            self._maybe_civil_war(state)

        if state.year > 0 and state.year % REVOLUTION_CHECK_YEARS == 0:
            self._maybe_revolution(state)

    # -- sucesion dinastica ---------------------------------------------------

    def _process_successions(self, state: SimState, dt_years: int) -> None:
        for civ in state.living_civilizations():
            ruler = state.rulers.get(civ.ruler_id)
            if ruler is None:
                ruler = new_ruler(state, civ.id, state.year, dynasty_name=civ.dynasty_name)
                state.rulers[ruler.id] = ruler
                civ.ruler_id = ruler.id
                continue

            death_reduction = civ.tech_effects_accum.get("death_rate_reduction", 0.0)
            avg_reign = AVG_REIGN_YEARS_BASE * (1.0 + min(4.0, death_reduction * 0.15))
            expected_successions = dt_years / avg_reign

            if expected_successions < 1.0:
                ruler.age += dt_years
                if state.rng.chance(death_chance_for_age(ruler.age)):
                    self._succeed_ruler(state, civ, ruler)
                continue

            # Muchas generaciones pasaron en este intervalo (tick grueso: ver
            # docstring del modulo). NO se instancia un Ruler por cada una —
            # eso acumularia millones de objetos permanentes en state.rulers
            # a lo largo de una corrida de cientos de millones de años (bug
            # de memoria real detectado probando 2M años: 8272 gobernantes
            # para UNA sola civilizacion en solo 1M de años de existencia).
            # Se resuelve en bloque: un unico Ruler final representa "quien
            # gobierna al termino del periodo", el contador de dinastia
            # seguro registra cuantas generaciones hubo.
            n = min(MAX_SUCCESSIONS_PER_CHECK, max(1, int(expected_successions)))
            ruler.death_year = state.year
            heir = new_ruler(state, civ.id, state.year, dynasty_name=ruler.dynasty_name, parent=ruler)
            state.rulers[heir.id] = heir
            del state.rulers[ruler.id]  # el intermedio ya no es referenciable ni relevante
            civ.ruler_id = heir.id
            civ.total_rulers_in_dynasty += n

    def _succeed_ruler(self, state: SimState, civ, old_ruler, silent: bool = False):
        old_ruler.death_year = state.year
        heir = None
        if old_ruler.succession_order:
            heir_id = old_ruler.succession_order[0]
            heir = state.rulers.get(heir_id)

        if heir is None:
            heir = new_ruler(state, civ.id, state.year, dynasty_name=old_ruler.dynasty_name, parent=old_ruler)
            state.rulers[heir.id] = heir
            if not silent and state.rng.chance(0.15):
                self.bus.emit(Event(
                    type=EventType.SUCCESSION_CRISIS,
                    year=state.year,
                    description=f"{civ.name}: crisis de sucesion tras la muerte de {old_ruler.name}",
                    data={"civ_id": civ.id, "old_ruler": old_ruler.id},
                ))
                civ.stability = max(0.0, civ.stability - 0.05)

        civ.ruler_id = heir.id
        civ.total_rulers_in_dynasty += 1
        if not silent:
            self.bus.emit(Event(
                type=EventType.RULER_DIED,
                year=state.year,
                description=f"{old_ruler.name} muere, sucede {heir.name} ({civ.name})",
                data={"civ_id": civ.id, "old_ruler": old_ruler.id, "new_ruler": heir.id},
            ))
        return heir

    # -- facciones y guerra civil ----------------------------------------------

    def _maybe_spawn_factions(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if len(civ.faction_ids) >= MAX_FACTIONS_PER_CIV:
                continue
            if civ.stability > 0.8 and state.rng.chance(0.7):
                continue  # civs muy estables raramente generan nuevas facciones
            if not state.rng.chance(0.15):
                continue
            ideology = state.rng.choice(FACTION_IDEOLOGIES)
            faction = spawn_faction(state, civ.id, ideology, state.year)
            state.factions[faction.id] = faction
            civ.faction_ids.append(faction.id)

    def _maybe_political_institutions(self, state: SimState) -> None:
        """Cat. 16: aparato político con presión qsd y fork propio."""
        for civ in state.living_civilizations():
            if getattr(civ, "political_institutions", {}):
                continue
            p, coeffs = political_pressure(civ, state)
            rng = state.rng.fork(salt=f"political:{civ.id}:{state.year}")
            if not rng.chance(p):
                continue
            civ.political_institutions = political_record(civ, state, state.year)
            self.bus.emit(Event(
                type=EventType.POLITICAL_INSTITUTIONS_FORMED,
                year=state.year,
                description=f"{civ.name}: instituciones políticas articuladas",
                data={"civ_id": civ.id, "coeffs": coeffs},
            ))

    def _maybe_civil_war(self, state: SimState) -> None:
        revolution_chance = self.config.tuned.get("revolution_chance_if_unstable", 0.3)
        for civ in state.living_civilizations():
            if civ.stability >= 0.3 or len(civ.faction_ids) < 2:
                continue
            factions = [state.factions[fid] for fid in civ.faction_ids if fid in state.factions]
            contenders = [f for f in factions if f.population_support > 0.15]
            if len(contenders) < 2:
                continue
            # Fase C (VII): la mente compartida amortigua la guerra civil.
            coherence = collective_coherence(civ)
            canalizacion = civil_war_damping(
                getattr(civ, "political_institutions", {}))
            if not state.rng.chance(
                    revolution_chance * (1.0 - 0.6 * coherence) * canalizacion):
                continue

            contenders.sort(key=lambda f: f.population_support * (1.0 + f.military_strength), reverse=True)
            winner_faction = contenders[0]

            pop_loss_frac = state.rng.uniform(0.05, 0.2) * (1.0 - 0.5 * coherence)
            civ.population = max(1, int(civ.population * (1.0 - pop_loss_frac)))
            civ.stability = min(1.0, civ.stability + 0.2)  # la resolucion trae alivio, aunque costoso

            new_ruler_obj = new_ruler(state, civ.id, state.year, dynasty_name=f"dinastia-{winner_faction.name}")
            state.rulers[new_ruler_obj.id] = new_ruler_obj
            civ.ruler_id = new_ruler_obj.id
            civ.dynasty_name = new_ruler_obj.dynasty_name
            civ.faction_ids = []

            self.bus.emit(Event(
                type=EventType.CIVIL_WAR,
                year=state.year,
                description=(
                    f"{civ.name}: guerra civil — faccion '{winner_faction.ideology}' toma el poder "
                    f"({pop_loss_frac*100:.0f}% de la poblacion perdida)"
                ),
                data={"civ_id": civ.id, "winner_ideology": winner_faction.ideology,
                      "population_loss_frac": pop_loss_frac,
                      "reflex_coherence": round(coherence, 4)},
            ))

    # -- revolucion (inestabilidad sin faccion consolidada) --------------------

    def _maybe_revolution(self, state: SimState) -> None:
        revolution_chance = self.config.tuned.get("revolution_chance_if_unstable", 0.3)
        for civ in state.living_civilizations():
            if civ.stability >= 0.25:
                continue
            coherence = collective_coherence(civ)
            if not state.rng.chance(revolution_chance * 0.3 * (1.0 - 0.6 * coherence)):
                continue

            old_gov = civ.government
            pv_after = None
            if __import__("os").environ.get("NEXUS_POWER_VECTOR") == "1":
                # NEXUS-1 (A): la revolución reconfigura el vector/grafo de poder
                # en vez de elegir otra etiqueta de gobierno de una lista fija.
                from core import power_vector as _pv
                rec = _pv.ensure_archive(civ, state)
                before_hash = rec["hash"]
                rng_pv = state.rng.fork(salt=f"instvec:rev:{civ.id}:{state.year}")
                vec, graph, rep = _pv.mutate_power_state(rec["vector"], rec["graph"], rng_pv)
                h = _pv.structural_hash(vec, graph)
                reg = _pv.ensure_registry(state)
                novel = h not in reg
                if novel:
                    reg[h] = {"year": state.year, "civ_id": civ.id,
                              "source": f"revolucion:{rep['op']}", "leap": False}
                rec["vector"] = vec
                rec["graph"] = graph
                rec["hash"] = h
                rec["tlv_hex"] = _pv.encode_power_tlv(vec, graph).hex()
                rec["last_mutation_year"] = state.year
                if novel:
                    rec["novel_count"] = rec.get("novel_count", 0) + 1
                rec["history"].append({
                    "year": state.year, "op": "revolucion:" + rep["op"], "leap": False,
                    "before_hash": before_hash, "after_hash": h, "novel": novel,
                    "detail": rep,
                })
                pv_after = {"before": before_hash, "after": h, "op": rep["op"],
                            "novel": novel, "detail": rep}
            else:
                alternatives = [g for g in ("tribal", "chiefdom", "estado", "imperio") if g != old_gov]
                civ.government = state.rng.choice(alternatives)
            civ.stability = min(1.0, civ.stability + 0.25)

            new_ruler_obj = new_ruler(state, civ.id, state.year, dynasty_name=f"dinastia-revolucion-{civ.name}")
            state.rulers[new_ruler_obj.id] = new_ruler_obj
            civ.ruler_id = new_ruler_obj.id
            civ.dynasty_name = new_ruler_obj.dynasty_name

            if pv_after is not None:
                desc = (f"{civ.name}: revolucion reconfigura la estructura de poder "
                        f"({pv_after['before'][:8]}→{pv_after['after'][:8]}, {pv_after['op']})")
                data = {"civ_id": civ.id, "from": pv_after["before"], "to": pv_after["after"],
                        "op": pv_after["op"], "novel": pv_after["novel"], "detail": pv_after["detail"],
                        "reflex_coherence": round(coherence, 4)}
            else:
                desc = f"{civ.name}: revolucion derroca '{old_gov}', se instaura '{civ.government}'"
                data = {"civ_id": civ.id, "from": old_gov, "to": civ.government,
                        "reflex_coherence": round(coherence, 4)}
            self.bus.emit(Event(type=EventType.REVOLUTION, year=state.year,
                                description=desc, data=data))
