"""Modulo 21: emergencia de campos abiertos (Nivel 3 para 16 categorias).

Convierte los mecanismos disenados en MECANISMOS_NIVEL1.md en efectos
observables: escribe campos dict/str abiertos, emite hitos al EventBus y
nunca fuerza resultados. Toda presion es p = clamp(a_emp * prod f_i(v_i)),
se resuelve con state.rng.fork(salt=...) y se reporta en Event.data["coeffs"].
Si no emerge, no se emite nada y se reporta como ausencia.
"""

from __future__ import annotations

from core.types import Event, EventType
from core.memory_engine import sacredness
from core.emergence_readers import play_research_multiplier
from core.experience import experience_pressure, experience_record
from core.gender import gender_pressure, gender_record
from core.cultural_fields import FIELDS, PRESSURES, make_records
from modules.base import Module
from modules.m5_civilization import accumulate_mult_effect

CHECK_YEARS = 20_000


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


class EmergenceModule(Module):
    name = "Emergencia de campos"

    def setup(self, state) -> None:
        self._state = state
        tuned = getattr(getattr(self, "config", None), "tuned", {}) or {}
        self.a = {
            "philosophy": tuned.get("philosophy_articulation_anchor", 0.02),
            "future": tuned.get("foresight_articulation_anchor", 0.01),
            "ethics": tuned.get("ethos_codification_anchor", 0.04),
            "play": tuned.get("art_movement_chance", 0.08),
            "science": tuned.get("institution_founding_chance", 0.05),
            "commons": tuned.get("tech_leakage_chance", 0.02),
            "ledger": tuned.get("currency_collapse_chance", 0.05),
            "worlds": tuned.get("propaganda_campaign_chance", 0.05),
            "sustain": tuned.get("circular_economy_adoption_chance", 0.10),
            "behavior": tuned.get("behavioral_asym_anchor", 0.02),
        }
        self.ready = True

    def tick(self, state, dt_years: int) -> None:
        if state.year <= 0 or state.year % CHECK_YEARS != 0:
            return
        for civ in state.living_civilizations():
            self._philosophy(state, civ)
            self._future(state, civ)
            self._ethics(state, civ)
            self._play(state, civ)
            self._science(state, civ)
            self._commons(state, civ)
            self._ledger(state, civ)
            self._worlds(state, civ)
            self._sustain(state, civ)
            self._behavior(state, civ)
            self._experience(state, civ)
            self._gender_norms(state, civ)
            self._cultural_fields(state, civ)

    def _cultural_fields(self, state, civ):
        """T0.4: siete campos que el JSON exportaba vacíos."""
        for field in FIELDS:
            if getattr(civ, field, {}):
                continue
            p, coeffs = PRESSURES[field](civ)
            rng = state.rng.fork(salt=f"culture:{field}:{civ.id}:{state.year}")
            if not rng.chance(p):
                continue
            record = make_records(civ, rng, state.year)[field]
            setattr(civ, field, record)
            self._emit(EventType.CULTURAL_FIELD_FORMED, civ, state,
                       {"civ_id": civ.id, "field": field, "coeffs": coeffs})

    def _p(self, civ, state, key, kind, fields):
        r = state.rng.fork(salt=f"{kind}:{civ.id}:{state.year}")
        p = clamp(fields)
        if not r.chance(p):
            return None
        return r, {"p": round(p, 6), "anchor": self.a[key], "year": state.year}

    def _emit(self, kind, civ, state, data):
        self.bus.emit(Event(type=kind, year=state.year,
                            description=f"{civ.name}: {kind.value}", data=data))

    def _philosophy(self, state, civ):
        lit = sum(civ.literacy.values()) / max(1, len(civ.literacy))
        inst = len(civ.institutions)
        plural = len(civ.beliefs_held)
        sac = sacredness(civ, state.beliefs) if hasattr(state, "beliefs") else 0.0
        p = self.a["philosophy"] * (0.3 + 2 * lit) * (1 + 0.25 * inst) * (1 + 0.2 * min(1, plural))
        got = self._p(civ, state, "philosophy", "worldview", p)
        if not got:
            return
        r, coeffs = got
        kind = r.weighted_choice(("auto", "rule", "chaos"),
                                 (1 + inst * lit + plural, 1 + sac + (1 - civ.rights_index),
                                  1 + (1 - civ.stability) + civ.gini))
        civ.worldview["epistemologia"] = {"kind": kind, "year": state.year, "source": "contexto"}
        self._emit(EventType.WORLDVIEW_ARTICULATED, civ, state,
                   {"civ_id": civ.id, "kind": kind, "coeffs": coeffs})

    def _future(self, state, civ):
        lit = sum(civ.literacy.values()) / max(1, len(civ.literacy))
        h = max(0.0, 1 - civ.food_security) * max(0.0, civ.water_stress)
        p = self.a["future"] * (0.4 + 2 * lit) * (1 + 0.3 * len(civ.institutions)) * (1 + 0.5 * h)
        got = self._p(civ, state, "future", "imaginary", p)
        if not got:
            return
        r, coeffs = got
        kind = r.weighted_choice(("renacimiento", "colapso", "utopia"),
                                 (1 + civ.antifragility, 1 + h, 1 + civ.stability * civ.rights_index))
        civ.future_imaginaries[kind] = {"salience": round(clamp(lit + h), 4), "year": state.year}
        self._emit(EventType.FUTURE_IMAGINARY_FORMED, civ, state,
                   {"civ_id": civ.id, "kind": kind, "coeffs": coeffs})

    def _ethics(self, state, civ):
        tension = max((g.tension for g in civ.identity_groups), default=0.0)
        p = self.a["ethics"] * (0.5 + 2 * civ.justice_effectiveness) * (1 + tension)
        got = self._p(civ, state, "ethics", "ethos", p)
        if not got:
            return
        r, coeffs = got
        rule = r.weighted_choice(("consecuencialista", "deontologica", "cuidado"),
                                 (1 + civ.employment_rate + civ.food_security,
                                  1 + civ.justice_effectiveness,
                                  1 + civ.rights_index + tension))
        civ.ethos["normativa"] = {"rule": rule, "year": state.year}
        self._emit(EventType.ETHOS_CODIFIED, civ, state,
                   {"civ_id": civ.id, "domain": "normativa", "rule": rule, "coeffs": coeffs})

    def _play(self, state, civ):
        leisure = clamp(0.5 * (1 - civ.employment_rate) + 0.25 * civ.cultural_output.get("ocio", 0))
        reach = clamp(0.5 * civ.media_reach)
        p = self.a["play"] * (0.4 + 1.6 * leisure) * (0.6 + 0.8 * reach)
        got = self._p(civ, state, "play", "play", p)
        if not got:
            return
        r, coeffs = got
        form = r.weighted_choice(("emergente", "institucional", "importada"),
                                 (1 + leisure, 1 + len(civ.institutions), 1 + len(civ.allies)))
        civ.play_practices[form] = {"year": state.year}
        # §54: la práctica lúdica acelera la investigación real. Se aplica
        # solo a la forma nueva para no recomponer las ya acumuladas.
        accumulate_mult_effect(
            civ, "tech_progress_speed", play_research_multiplier({form: {}}))
        self._emit(EventType.GAME_PRACTICE_EMERGED, civ, state,
                   {"civ_id": civ.id, "form": form, "coeffs": coeffs})

    def _experience(self, state, civ):
        """Cat. 96: economía de la experiencia, ausencia válida permitida."""
        if getattr(civ, "experience_economy", {}):
            return
        p, coeffs = experience_pressure(
            getattr(civ, "cultural_output", {}),
            getattr(civ, "sectors", {}).get("terciario", 0.0),
            getattr(civ, "media_reach", 0.0),
            getattr(civ, "culture_value", 0.0))
        rng = state.rng.fork(salt=f"experience:{civ.id}:{state.year}")
        if not rng.chance(p):
            return
        civ.experience_economy = experience_record(
            getattr(civ, "cultural_output", {}),
            getattr(civ, "sectors", {}).get("terciario", 0.0),
            getattr(civ, "media_reach", 0.0), state.year)
        self._emit(EventType.EXPERIENCE_ECONOMY_FORMED, civ, state,
                   {"civ_id": civ.id, "coeffs": coeffs})

    def _gender_norms(self, state, civ):
        """Cat. 56: normas institucionales de género (no identidades)."""
        if getattr(civ, "gender_norms", {}):
            return
        p, coeffs = gender_pressure(
            getattr(civ, "rights_index", 0.0),
            getattr(civ, "employment_rate", 0.0),
            getattr(civ, "institutions", set()),
            getattr(civ, "identity_groups", []))
        rng = state.rng.fork(salt=f"gender:{civ.id}:{state.year}")
        if not rng.chance(p):
            return
        civ.gender_norms = gender_record(
            getattr(civ, "rights_index", 0.0),
            getattr(civ, "employment_rate", 0.0),
            getattr(civ, "institutions", set()),
            getattr(civ, "identity_groups", []), state.year)
        self._emit(EventType.GENDER_NORMS_FORMED, civ, state,
                   {"civ_id": civ.id, "coeffs": coeffs})

    def _science(self, state, civ):
        L = 0.6 * civ.literacy.get("elite", 0) + 0.4 * civ.literacy.get("masa", 0)
        p = self.a["science"] * (0.5 + 2 * L) * (0.6 + 0.8 * civ.media_reach)
        got = self._p(civ, state, "science", "citsci", p)
        if not got:
            return
        r, coeffs = got
        gov = r.weighted_choice(("abierta", "institucional", "restringida"),
                                (1 + civ.rights_index, 1 + len(civ.institutions), 1 + civ.gini))
        civ.citizen_science = {"participation": round(clamp(L), 4), "governance": gov}
        self._emit(EventType.CITIZEN_SCIENCE_EMERGED, civ, state,
                   {"civ_id": civ.id, "governance": gov, "coeffs": coeffs})

    def _commons(self, state, civ):
        shared = sum(1 for rel in state.relationships.values()
                     if civ.id in (rel.civ_a, rel.civ_b) and rel.tech_shared) if hasattr(state, "relationships") else 0
        p = self.a["commons"] * (0.3 + 1.7 * clamp(shared / 3)) * (0.6 + 0.8 * clamp(0.5 * civ.literacy.get("media", 0)))
        got = self._p(civ, state, "commons", "commons", p)
        if not got:
            return
        r, coeffs = got
        gov = r.weighted_choice(("abierta", "comunitaria", "restringida"),
                                (1 + civ.rights_index, 1 + shared, 1 + civ.gini))
        civ.commons_practices = {"governance": gov, "contributors_est": shared}
        self._emit(EventType.OPEN_COMMONS_FORMED, civ, state,
                   {"civ_id": civ.id, "governance": gov, "coeffs": coeffs})

    def _ledger(self, state, civ):
        if "comm_internet" not in civ.known_tech_keys:
            return
        d = 0.5 * (1 - civ.justice_effectiveness) + 0.5 * civ.corruption
        p = self.a["ledger"] * (1 + 2 * d)
        got = self._p(civ, state, "ledger", "ledger", p)
        if not got:
            return
        r, coeffs = got
        mode = r.weighted_choice(("emergente", "institucional", "importada"),
                                 (1 + 4 * d, 1 + 4 * civ.justice_effectiveness, 1 + 3 * len(civ.trade_agreement_ids)))
        civ.ledger_mode = mode
        state.ledger_archives[civ.id] = {"mode": mode, "year": state.year}

    def _worlds(self, state, civ):
        if civ.tech_level < 0.9 or civ.media_reach < 0.5:
            return
        p = self.a["worlds"] * (1 + 2 * civ.media_reach + 2 * civ.ai_level)
        got = self._p(civ, state, "worlds", "shared_world", p)
        if not got:
            return
        r, coeffs = got
        mode = r.weighted_choice(("cohesivo", "fragmentado", "hibrido"),
                                 (1 + civ.culture_value, 1 + civ.gini, 1 + len(civ.languages_spoken)))
        wid = f"world:{civ.id}:{state.year}"
        state.shared_worlds[wid] = {"mode": mode, "participants": {civ.id: 1.0}, "year": state.year}

    def _sustain(self, state, civ):
        tension = sum([
            civ.food_security < 0.25,
            civ.water_stress > 0.75,
            civ.housing_stress > 0.6,
        ])
        p = self.a["sustain"] * (1 + 1.5 * tension + civ.media_reach)
        got = self._p(civ, state, "sustain", "sustain", p)
        if not got:
            return
        r, coeffs = got
        posture = r.weighted_choice(("mitigacion", "adaptacion", "negacion"),
                                    (1 + civ.tech_level, 1 + tension, 1 + civ.corruption))
        civ.sustainability_posture = posture
        state.sustainability_archives[civ.id] = {"posture": posture, "tension": tension, "year": state.year}

    def _behavior(self, state, civ):
        gap = clamp(civ.literacy.get("elite", 0) - civ.literacy.get("masa", 0))
        p = self.a["behavior"] * (0.5 + gap) * (0.6 + 0.4 * civ.media_reach)
        got = self._p(civ, state, "behavior", "behavior", p)
        if not got:
            return
        r, coeffs = got
        kind = r.weighted_choice(("anclaje", "marco", "_aversion"), (1 + gap, 1 + civ.media_reach, 1 + civ.gini))
        civ.behavioral_bias[kind] = {"intensidad": round(clamp(p), 4), "year": state.year}
        self._emit(EventType.BEHAVIORAL_BIAS_ACTED, civ, state,
                   {"civ_id": civ.id, "bias": kind, "coeffs": coeffs})
