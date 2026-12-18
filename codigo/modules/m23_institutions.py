"""Módulo 23: primitivas de poder (política/economía/IA) y Meta-QSD.

Se instancia sólo si al menos uno de los flags está encendido:
  - NEXUS_POWER_VECTOR=1: vectores estructurales + grafo TLV y novedad.
  - NEXUS_META_QSD=1: genomas de reglas qsd que se reescriben a sí mismos.

Con ambos flags OFF el módulo no existe en Engine.modules y el motor es
byte-idéntico a v3.
"""
from __future__ import annotations

from core import meta_qsd, power_vector
from core.state import SimState
from core.types import Event, EventType
from modules.base import Module

EXTREME_EVENTS = (
    EventType.WAR_DECLARED,
    EventType.CIVIL_WAR,
    EventType.REVOLUTION,
    EventType.CIVILIZATION_COLLAPSED,
    EventType.MASS_EXTINCTION,
    EventType.FOOD_SECURITY_CRISIS,
    EventType.WATER_CRISIS,
)


def module_enabled() -> bool:
    return power_vector.enabled() or meta_qsd.enabled()


class MetaInstitutionsModule(Module):
    name = "Primitivas de poder y meta-QSD"

    def setup(self, state: SimState) -> None:
        self._state = state
        if power_vector.enabled():
            power_vector.ensure_registry(state)
        if meta_qsd.enabled():
            if getattr(state, "meta_qsd_archives", None) is None:
                state.meta_qsd_archives = {}
            for et in EXTREME_EVENTS:
                self.bus.on(et, self._on_extreme)
        self.ready = True

    # -- tick ---------------------------------------------------------------

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year <= 0 or state.year % power_vector.CHECK_YEARS != 0:
            return
        pv_on = power_vector.enabled()
        mq_on = meta_qsd.enabled()
        for civ in state.living_civilizations():
            if mq_on:
                rules = meta_qsd.ensure_rules(civ, state)
                # Evaluación periódica con factores reales (siempre actualizada).
                rules["last_report"] = meta_qsd.evaluate(
                    rules["rules"], meta_qsd.state_factors(civ, state))
                mut = meta_qsd.maybe_mutate(civ, state)
                if mut:
                    self._emit_meta(civ, state, mut)
            if pv_on:
                rec = power_vector.ensure_archive(civ, state)
                if rec.get("created_year") != state.year:
                    extra_p = 0.0
                    if mq_on:
                        mq_rec = (getattr(state, "meta_qsd_archives", {}) or {}).get(civ.id)
                        if mq_rec and mq_rec.get("last_report"):
                            extra_p = float(mq_rec["last_report"].get("p", 0.0))
                    step = power_vector.evolution_step(civ, state, extra_p=extra_p)
                    if step:
                        self._emit_power(civ, state, step)

    # -- eventos ------------------------------------------------------------

    def _emit_power(self, civ, state, step: dict) -> None:
        is_novel = bool(step.get("novel"))
        etype = (EventType.INSTITUTIONAL_NOVELTY_EMERGED if (is_novel and step.get("leap"))
                 else EventType.INSTITUTIONAL_VECTOR_MUTATED)
        if step.get("leap"):
            desc = (f"{civ.name}: configuración institucional inédita "
                    f"{step['after_hash'][:8]} (decisión distribuida archivo/agente autónomo)")
        else:
            desc = (f"{civ.name}: vector de poder mutado por {step['op']} "
                    f"→ {step['after_hash'][:8]} (novel={is_novel})")
        data = {
            "civ_id": civ.id, "op": step["op"], "leap": bool(step.get("leap")),
            "before_hash": step["before_hash"], "after_hash": step["after_hash"],
            "novel": is_novel, "enabling_score": step.get("enabling_score"),
            "enabling": step.get("enabling"), "detail": step.get("detail"),
            "vector": step.get("vector"), "graph": step.get("graph"),
            "tlv_hex": step.get("tlv_hex"),
        }
        self.bus.emit(Event(type=etype, year=state.year, description=desc, data=data))

    def _emit_meta(self, civ, state, mut: dict, trigger_event: str = "tick") -> None:
        desc = (f"{civ.name}: ley social reescrita por {mut['op']} "
                f"({mut['before_hash'][:8]}→{mut['after_hash'][:8]})")
        data = {
            "civ_id": civ.id, "op": mut["op"], "extreme": mut.get("extreme", False),
            "trigger_event": trigger_event,
            "k_reflexivo": mut.get("k_reflexivo"), "pressure": mut.get("pressure"),
            "before_hash": mut["before_hash"], "after_hash": mut["after_hash"],
            "equation_before": mut["equation_before"],
            "equation_after": mut["equation_after"],
            "terms": mut["terms"], "detail": mut.get("detail"),
            "evaluation": mut.get("evaluation"), "tlv_hex": mut.get("tlv_hex"),
        }
        self.bus.emit(Event(type=EventType.META_QSD_MUTATED, year=state.year,
                            description=desc, data=data))

    def _on_extreme(self, event: Event) -> None:
        if not meta_qsd.enabled():
            return
        state = getattr(self, "_state", None)
        if state is None:
            return
        data = event.data or {}
        ids = set()
        for key in ("civ_id", "attacker", "defender"):
            val = data.get(key)
            if isinstance(val, int):
                ids.add(val)
        for cid in sorted(ids):
            civ = state.civilizations.get(cid)
            if civ is None or getattr(civ, "extinct_year", None) is not None:
                continue
            mut = meta_qsd.apply_extreme_event(civ, state, event.type.value)
            if mut:
                self._emit_meta(civ, state, mut, trigger_event=event.type.value)
