"""
Modulo 17: Historia y reflexividad.

Estrato 10 (ultimo) de "Modo Genesis". Reactivo via EventBus.on() (mismo
mecanismo que modules/m19_security.py): guerras civiles, revoluciones y
crisis economicas dejan memoria colectiva REAL (reusa la dataclass Memory
de Estrato 1), hitos Kardashev y tratados de paz dejan triunfos. La
antifragilidad sube cuando una civilizacion se recupera de una caida real
de estabilidad -- no solo resiste, se fortalece. La hipotesis de
simulacion es descubrible in-universo: ciencia muy avanzada + probabilidad
baja, con consecuencia mecanica real (golpe de estabilidad + bonus de
investigacion), guardado contra repetirse para la misma civilizacion.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType, Memory, MemoryType
from core.history import (
    ANTIFRAGILITY_GAIN_ON_RECOVERY,
    ANTIFRAGILITY_RECOVERY_STABILITY_FLOOR, ANTIFRAGILITY_RECOVERY_JUMP,
    SIMULATION_AWARENESS_ADJUST_RATE, SIMULATION_HYPOTHESIS_THRESHOLD,
    SIMULATION_HYPOTHESIS_STABILITY_HIT, SIMULATION_HYPOTHESIS_RESEARCH_BONUS,
    target_simulation_awareness, classify_era,
)
from core.memory_engine import ensure_fingerprint
from core.resilience import resilience_targets, update_resilience_profile
from modules.m5_civilization import accumulate_mult_effect
from modules.base import Module

ANTIFRAGILITY_CHECK_YEARS = 20_000
SIMULATION_AWARENESS_CHECK_YEARS = 20_000
ERA_CHECK_YEARS = 1_000_000  # meta-analisis de la corrida completa, espaciado a proposito
ERA_EFFECT_CHECK_YEARS = 20_000  # mas frecuente: la era clasificada retroalimenta entre clasificaciones

# era_log se acumulaba y era puramente descriptivo -- ahora la era vigente
# (guardada entre clasificaciones) empuja/frena a las civs mientras dure.
ERA_STABILITY_DRAG = 0.01
ERA_GOLDEN_BONUS = 0.005


class HistoryModule(Module):
    def setup(self, state: SimState) -> None:
        self._state = state  # los callbacks de EventBus solo reciben el Event, no el state
        self._last_stability: dict[int, float] = {}
        self._last_era_totals = {"total": 0, "living": 0}
        self._current_era = "transicion"
        self._discovered_civs: set[int] = set()
        self.simulation_hypothesis_chance = self.config.tuned.get("simulation_hypothesis_chance", 0.05)

        self.bus.on(EventType.CIVIL_WAR, self._on_crisis_event)
        self.bus.on(EventType.REVOLUTION, self._on_crisis_event)
        self.bus.on(EventType.ECONOMIC_CRISIS, self._on_crisis_event)
        self.bus.on(EventType.KARDASHEV_MILESTONE, self._on_triumph_event)
        self.bus.on(EventType.PEACE_TREATY, self._on_peace_memory)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % ANTIFRAGILITY_CHECK_YEARS == 0:
            self._update_antifragility(state)

        if state.year > 0 and state.year % SIMULATION_AWARENESS_CHECK_YEARS == 0:
            self._update_simulation_awareness(state)

        if state.year > 0 and state.year % ERA_CHECK_YEARS == 0:
            self._classify_era(state)

        if state.year > 0 and state.year % ERA_EFFECT_CHECK_YEARS == 0:
            self._apply_era_effect(state)

    # -- memoria colectiva (reactiva, via EventBus.on) --------------------------

    def _add_memory(self, civ, mem_type: MemoryType, event: Event, intensity: float) -> None:
        memory = Memory(type=mem_type, year=event.year, description=event.description, intensity=intensity)
        # Toda memoria colectiva debe tener huella verificable. m20 lo hace en
        # su propio _remember (m20:104); este registro crudo de Estrato 10
        # llegaba sin huella (hallazgo R-022). Mismo salt determinista, fork
        # propio: no consume el stream global ni altera la historia fisica.
        ensure_fingerprint(
            memory,
            self._state.rng.fork(
                salt=f"mem_fp:{civ.id}:{event.year}:{event.description[:40]}"
            ),
        )
        civ.collective_memory.append(memory)
        # Estrato 11 (modules/m20_memory.py): la poda ya no es FIFO por
        # llegada — m20 _prune() recorta por SALIENCIA (una memoria vieja
        # mitificada sobrevive a una reciente intrascendente). Este modulo
        # solo alimenta el registro crudo.

    def _on_crisis_event(self, event: Event) -> None:
        civ = self._state.civilizations.get(event.data.get("civ_id"))
        if civ is not None:
            self._add_memory(civ, MemoryType.TRAUMA, event, 0.7)

    def _on_triumph_event(self, event: Event) -> None:
        civ = self._state.civilizations.get(event.data.get("civ_id"))
        if civ is not None:
            self._add_memory(civ, MemoryType.TRIUMPH, event, 0.6)

    def _on_peace_memory(self, event: Event) -> None:
        winner = self._state.civilizations.get(event.data.get("winner"))
        if winner is not None:
            self._add_memory(winner, MemoryType.TRIUMPH, event, 0.5)
        loser = self._state.civilizations.get(event.data.get("loser"))
        if loser is not None:
            self._add_memory(loser, MemoryType.TRAUMA, event, 0.5)

    # -- antifragilidad (recuperacion real, no solo resistencia) ----------------

    def _update_antifragility(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            last = self._last_stability.get(civ.id, civ.stability)
            if last < ANTIFRAGILITY_RECOVERY_STABILITY_FLOOR and civ.stability > last + ANTIFRAGILITY_RECOVERY_JUMP:
                civ.antifragility = min(1.0, civ.antifragility + ANTIFRAGILITY_GAIN_ON_RECOVERY)
                self.bus.emit(Event(
                    type=EventType.ANTIFRAGILITY_GAIN,
                    year=state.year,
                    description=f"{civ.name}: se fortalece tras una crisis (antifragilidad={civ.antifragility:.2f})",
                    data={"civ_id": civ.id, "antifragility": civ.antifragility},
                ))
            civ.resilience_profile = update_resilience_profile(
                civ.resilience_profile,
                resilience_targets(civ.antifragility, civ.food_security,
                                   civ.stability, civ.gini, state.year))
            self._last_stability[civ.id] = civ.stability

    # -- hipotesis de simulacion (descubrible in-universo) ----------------------

    def _update_simulation_awareness(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.id in self._discovered_civs:
                continue
            target = target_simulation_awareness(civ.tech_level, civ.research_allocation)
            civ.simulation_awareness = max(0.0, min(1.0, civ.simulation_awareness + (target - civ.simulation_awareness) * SIMULATION_AWARENESS_ADJUST_RATE))

            if civ.simulation_awareness > SIMULATION_HYPOTHESIS_THRESHOLD and state.rng.chance(self.simulation_hypothesis_chance):
                self._discovered_civs.add(civ.id)
                civ.stability = max(0.0, civ.stability - SIMULATION_HYPOTHESIS_STABILITY_HIT)
                accumulate_mult_effect(civ, "tech_progress_speed", SIMULATION_HYPOTHESIS_RESEARCH_BONUS)
                self.bus.emit(Event(
                    type=EventType.SIMULATION_HYPOTHESIS_DISCOVERED,
                    year=state.year,
                    description=f"{civ.name} plantea la hipotesis de simulacion (vertigo existencial + nueva perspectiva cientifica)",
                    data={"civ_id": civ.id, "tech_level": civ.tech_level},
                ))

    # -- clasificacion de era (meta-analisis, categoria 100 del documento) ------

    def _classify_era(self, state: SimState) -> None:
        living = state.living_civilizations()
        prev_total = self._last_era_totals["total"]
        prev_living = self._last_era_totals["living"]
        recent_civs_born = state.total_civilizations - prev_total
        recent_collapses = max(0, (prev_living + recent_civs_born) - len(living))
        avg_stability = (sum(c.stability for c in living) / len(living)) if living else 0.0
        avg_rights = (sum(c.rights_index for c in living) / len(living)) if living else 0.0

        era = classify_era(recent_collapses, recent_civs_born, avg_stability, avg_rights)
        state.era_log.append({
            "year": state.year, "era": era,
            "avg_stability": round(avg_stability, 3), "avg_rights": round(avg_rights, 3),
            "civs_born": recent_civs_born, "collapses": recent_collapses,
        })
        self.bus.emit(Event(
            type=EventType.ERA_CLASSIFIED,
            year=state.year,
            description=f"Era clasificada: '{era}' (estabilidad prom.={avg_stability:.2f}, derechos prom.={avg_rights:.2f})",
            data={"era": era, "avg_stability": avg_stability, "avg_rights": avg_rights},
        ))
        self._last_era_totals = {"total": state.total_civilizations, "living": len(living)}
        self._current_era = era

    def _apply_era_effect(self, state: SimState) -> None:
        """era_log se acumulaba y era puramente descriptivo -- la era
        vigente (entre clasificaciones de _classify_era) ahora empuja o
        frena a las civs mientras dure, no solo queda de reporte."""
        if self._current_era == "colapsos_en_cascada":
            for civ in state.living_civilizations():
                civ.stability = max(0.0, civ.stability - ERA_STABILITY_DRAG)
        elif self._current_era == "edad_de_oro":
            for civ in state.living_civilizations():
                civ.stability = min(1.0, civ.stability + ERA_GOLDEN_BONUS)
                civ.rights_index = min(1.0, civ.rights_index + ERA_GOLDEN_BONUS)
