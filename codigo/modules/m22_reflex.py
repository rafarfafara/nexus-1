"""Modulo 22: escala reflexiva (Fases B, C y D del rediseno de Kardashev).

B: cinco capacidades con inercia + novelty.
C: efecto mecanico de VII-X.
D: dos vias rivales al XI (intervencion del Observador / teoria de la
invariancia) y contacto XII bilateral: la civ senala, el operador decide.

Nada se fuerza: cada escalon resuelve p = clamp(a_emp × ∏f_i) con fork
propio; si no emerge, no se emite nada y se reporta como ausencia.
"""
from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.reflex_engine import (
    REFLEX_CHECK_YEARS, CAPACITY_KEYS, REFLEX_XI, REFLEX_XII, REFLEX_XII_4,
    adjust_capacities, contact_record, intervention_pressure,
    make_proposal, next_gate, novelty_value, reflex_pressure, signal_intent,
    target_capacities, theory_pressure,
)
from modules.base import Module


class ReflexModule(Module):
    name = "Reflexividad"

    def setup(self, state: SimState) -> None:
        self._state = state
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year <= 0 or state.year % REFLEX_CHECK_YEARS != 0:
            return
        max_reflexive = state.kardashev_reflexive
        for civ in state.living_civilizations():
            targets = target_capacities(civ, state)
            targets["novelty"] = novelty_value(civ)
            caps = adjust_capacities(civ.reflex_capacities, targets)
            caps["novelty"] = targets["novelty"]
            civ.reflex_capacities = caps

            gate = next_gate(civ.kardashev_reflexive)
            if gate is None:
                self._post_contact(state, civ)
                continue

            level = gate[0]
            if level == REFLEX_XI:
                self._try_revelation(state, civ, caps)
            elif level == REFLEX_XII:
                rec = contact_record(state, civ.id)
                if rec.get("acknowledged_year") is not None:
                    avanzo = self._advance(state, civ, gate, caps)
                    if avanzo:
                        rec["status"] = "acknowledged"
                        self.bus.emit(Event(
                            type=EventType.NEXUS_CONTACT_ESTABLISHED,
                            year=state.year,
                            description=(f"{civ.name} entra en contacto con el "
                                         f"Observador tras reconocer la simulacion"),
                            data={"civ_id": civ.id, "mode": civ.revelation_mode},
                        ))
            elif level == REFLEX_XII_4:
                rec = contact_record(state, civ.id)
                if rec.get("status") == "co_creating":
                    self._advance(state, civ, gate, caps)
            else:
                self._advance(state, civ, gate, caps)

            if civ.kardashev_reflexive > max_reflexive:
                max_reflexive = civ.kardashev_reflexive
            self._post_contact(state, civ)

        state.kardashev_reflexive = max_reflexive

    # -- escalones normales ---------------------------------------------------

    def _advance(self, state, civ, gate, caps) -> bool:
        anchor, p, factors = reflex_pressure(caps, gate)
        rng = state.rng.fork(salt=f"reflex:{civ.id}:{gate[0]}:{state.year}")
        if not rng.chance(p):
            return False
        civ.kardashev_reflexive = gate[0]
        self.bus.emit(Event(
            type=EventType.REFLEX_LEVEL_ADVANCED,
            year=state.year,
            description=(f"{civ.name}: nivel reflexivo {gate[0]:.1f} "
                         f"(self_model={caps['self_model']:.2f}, "
                         f"anomaly={caps['anomaly']:.2f}, "
                         f"cohesion={caps['cohesion']:.2f})"),
            data={
                "civ_id": civ.id,
                "level": gate[0],
                "capacities": {k: caps[k] for k in CAPACITY_KEYS},
                "novelty": round(caps["novelty"], 6),
                "coeffs": {"a": anchor, "p": round(p, 6), **factors},
            },
        ))
        return True

    # -- XI: dos vias que compiten --------------------------------------------

    def _try_revelation(self, state, civ, caps) -> None:
        a_a, p_a, f_a = intervention_pressure(civ, state)
        a_b, p_b, f_b = theory_pressure(civ, state)
        rng_a = state.rng.fork(salt=f"revel:interv:{civ.id}:{state.year}")
        rng_b = state.rng.fork(salt=f"revel:theory:{civ.id}:{state.year}")
        ok_a = rng_a.chance(p_a)
        ok_b = rng_b.chance(p_b)
        # Fenotipo V2: tercera vía, detección de anomalía por cualquier sustrato.
        from core.reflexivity import build_model, detection_pressure
        _sp = (getattr(state, "species", {}) or {}).get(getattr(civ, "species_id", None))
        _neuro = ((getattr(_sp, "phenotype", {}) or {}).get("modulos", {})
                  .get("neurologia", {})) if _sp is not None else {}
        ok_c = False
        rep_c = None
        if _neuro:
            obs = [e.type.value for e in self.bus.log[-30:]]
            if len(obs) >= 3:
                rep_c = detection_pressure(build_model(obs[:-1]), obs[-1],
                                           memory=_neuro.get("memoria", 0.5),
                                           integration=_neuro.get("integracion", 0.5))
                rng_c = state.rng.fork(salt=f"revel:anomaly:{civ.id}:{state.year}")
                ok_c = rng_c.chance(rep_c["p"])
        if not ok_a and not ok_b and not ok_c:
            return
        if ok_c and not ok_a and not ok_b:
            mode = "anomaly"
        else:
            mode = "both" if ok_a and ok_b else ("intervention" if ok_a else "theory")
        from core.reflexivity import choose_response
        _rng_resp = state.rng.fork(salt=f"revel:response:{civ.id}:{state.year}")
        _rep_resp = rep_c or {"emerged": True, "p": max(p_a, p_b)}
        civ.observer_response = choose_response(_rep_resp, _rng_resp,
                                                 salt=f"response:{civ.id}:{state.year}")
        civ.revelation_mode = mode
        civ.kardashev_reflexive = REFLEX_XI
        self.bus.emit(Event(
            type=EventType.REFLEX_REVELATION,
            year=state.year,
            description=f"{civ.name}: se revela que la realidad es una simulacion (via {mode})",
            data={
                "civ_id": civ.id,
                "mode": mode,
                "response": civ.observer_response,
                "intervention": {"a": a_a, "p": round(p_a, 6), **f_a},
                "theory": {"a": a_b, "p": round(p_b, 6), **f_b},
                "anomaly": ({"a": rep_c.get("a"), "p": round(rep_c["p"], 6),
                             **rep_c["factors"]} if rep_c else None),
            },
        ))
        # Efecto real distinto segun la via que gano.
        worldview = getattr(civ, "worldview", None)
        if worldview is None:
            worldview = {}
            civ.worldview = worldview
        worldview["ontologia"] = {"kind": "simulacion", "mode": mode, "year": state.year}
        if mode in ("intervention", "both"):
            civ.tech_effects_accum["tech_progress_speed"] = min(
                2.0, max(0.05, civ.tech_effects_accum.get("tech_progress_speed", 1.0) * 1.05))
        if mode in ("theory", "both"):
            civ.stability = max(0.0, float(civ.stability) - 0.02)

    # -- XII: senales y propuestas, siempre bilaterales -----------------------

    def _post_contact(self, state, civ) -> None:
        if civ.kardashev_reflexive < REFLEX_XI:
            return
        rec = contact_record(state, civ.id)
        intent = signal_intent(civ)
        # La respuesta elegida por qsd en la revelación gobierna la señal.
        _resp = getattr(civ, "observer_response", "")
        if _resp in ("avoid", "hide", "attack", "mimic"):
            intent = "avoid"
        elif _resp in ("accept", "merge", "signal"):
            intent = "attract"
        self.bus.emit(Event(
            type=EventType.NEXUS_SIGNAL,
            year=state.year,
            description=(f"{civ.name}: senal al Observador "
                         f"({'acercarse' if intent == 'attract' else 'evitar'})"),
            data={"civ_id": civ.id, "intent": intent, "mode": civ.revelation_mode},
        ))
        if intent == "attract":
            civ.rights_index = min(1.0, float(civ.rights_index) + 0.002)
        else:
            civ.military_strength = float(civ.military_strength) + 0.01

        if civ.kardashev_reflexive >= REFLEX_XII:
            proposal = make_proposal(civ, state, state.year)
            rec["proposals"].append(proposal)
            if len(rec["proposals"]) > 5:
                rec["proposals"] = rec["proposals"][-5:]
            self.bus.emit(Event(
                type=EventType.NEXUS_PROPOSAL,
                year=state.year,
                description=f"{civ.name}: {proposal['description']}",
                data={"civ_id": civ.id, "proposal": proposal},
            ))
