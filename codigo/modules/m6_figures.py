"""
Modulo 6: Figuras historicas y escala de Kardashev multidimensional.

v2: dos cambios centrales sobre v1.

  - KARDASHEV MULTIDIMENSIONAL: v1 media una sola cosa (energia). Ahora
    cada civilizacion tiene 5 dimensiones (energia, militar, ciencia,
    cultura, economia) y un compuesto (promedio) — asi una civilizacion
    puede ser "Tipo II energetico" pero cientificamente atrasada, o
    culturalmente dominante sin ser la mas poderosa militarmente. El
    Kardashev GLOBAL de la simulacion (state.kardashev, usado por
    reportes/graficos existentes) queda como el maximo compuesto entre
    todas las civilizaciones vivas.

  - FIGURAS CON EFECTO REAL: v1 solo las registraba (logging). Ahora cada
    arquetipo tiene un efecto mecanico real sobre su civilizacion,
    proporcional al impacto:
      * fundador   -> estabilidad inicial (+)
      * tirano     -> fuerza militar (+), estabilidad (-) (el poder
        concentrado es fuerte pero fragil)
      * legislador -> estabilidad permanente (+)
      * profeta    -> creencia mas atractiva/diplomacia (+)
      * sabio      -> velocidad de investigacion (+)
      * explorador -> radio de contacto (+, contacto con otras civs antes)
"""

from __future__ import annotations
import math

from core.state import SimState
from core.types import Figure, Civilization, Event, EventType
from core.kardashev_extended import (
    energy_to_kardashev, format_kardashev, K_ENERGY_MAX,
)
from modules.m5_civilization import accumulate_mult_effect
from modules.base import Module

TECH_FIGURE_CHANCE = 0.03  # no toda mejora tecnologica produce una figura memorable

PERIODIC_CHECK_YEARS = 50_000
SAGE_TECH_PER_LOG_POP = 0.08
SAGE_CHANCE = 0.05
EXPLORER_MIN_POPULATION = 50_000
EXPLORER_CHANCE = 0.05

# Fase A.1 (revision 2): sin piso de tiempo fijo. El reconocimiento de un
# hito es una presion qsd: el ancla crece con el nivel (la segunda vez es
# mas facil), asi que los intervalos se comprimen como en el crecimiento
# exponencial real. K_MILESTONE_MIN_TICKS solo evita un destello de un tick.
K_MILESTONE_ANCHOR = 0.02
K_MILESTONE_MIN_TICKS = 3

KARDASHEV_MILESTONES = {
    0.5: "Fuego y agricultura dominados",
    1.0: "Industrializacion planetaria",
    1.2: "Era de la informacion digital",
    1.4: "Planeta plenamente gestionado",
    2.0: "Colonizacion lunar",
    2.4: "Esfera de Dyson completa",
    3.0: "Sondas interestelares",
    3.4: "Dominio galactico",
    4.0: "Colonizacion de cumulos",
    4.4: "Control universal pleno",
    5.0: "Deteccion de membranas multiversales",
    6.0: "Deteccion del codigo de la simulacion",
    11.0: "Deteccion de NEXUS-0",
    12.0: "Contacto con el Creador",
}

# Orden de concesion: solo la parte fisica (<= IV.4), de menor a mayor.
K_PHYSICAL_MILESTONES = tuple(sorted(
    t for t in KARDASHEV_MILESTONES if t <= K_ENERGY_MAX
))


def milestone_pressure(civ, idx: int) -> tuple[float, float, dict]:
    """Presion qsd de reconocimiento de un hito Kardashev.

    `a_emp` crece con el indice: reconocer el primer escalon es difícil;
    una vez que la civ sabe que existe la electricidad, formalizar los
    siguientes es progresivamente más fácil. Los factores son estado que
    el motor YA calcula (sin campos nuevos).
    """
    a = K_MILESTONE_ANCHOR * (1.0 + idx)
    tech = max(1.0, civ.tech_effects_accum.get("tech_progress_speed", 1.0))
    inst = 1.0 + len(civ.institutions) * 0.1
    literacy = 1.0 + sum(civ.literacy.values()) / max(1, len(civ.literacy))
    factors = {"tech": round(tech, 4), "inst": round(inst, 4),
               "literacy": round(literacy, 4)}
    p = max(0.0, min(1.0, a * tech * inst * literacy))
    return a, p, factors


class FiguresModule(Module):
    def setup(self, state: SimState) -> None:
        self._state = state
        self._notified_milestones: dict[int, set] = {}
        # Fase A.1: concesion secuencial por presion qsd (sin dwell fijo).
        self._next_milestone: dict[int, int] = {}
        self._capability_ticks: dict[int, int] = {}
        self.bus.on(EventType.CIVILIZATION_BORN, self._on_civilization_born)
        self.bus.on(EventType.GOVERNMENT_CHANGED, self._on_government_changed)
        self.bus.on(EventType.TECH_DISCOVERED, self._on_tech_discovered)
        # Los 10 estratos de "Modo Genesis" no conectaban con ninguna
        # Figura -- 4 arquetipos nuevos, mismo patron (deteccion reactiva
        # via EventBus.on + efecto mecanico real) que fundador/tirano/
        # legislador/profeta/sabio/explorador ya tienen.
        self.bus.on(EventType.SIMULATION_HYPOTHESIS_DISCOVERED, self._on_simulation_hypothesis)
        # el desenlace "reforma" de un SocialMovement (modules/m12_society.py
        # :_resolve_movement) emite RIGHTS_EXPANDED, no SOCIAL_MOVEMENT_RESOLVED
        # (ese solo lo emiten represion/fracaso) -- mismo dato (outcome=
        # "reforma"), evento distinto.
        self.bus.on(EventType.RIGHTS_EXPANDED, self._on_social_movement_resolved)
        self.bus.on(EventType.AI_ALIGNMENT_SHIFT, self._on_ai_alignment_shift)
        self.bus.on(EventType.SCHISM_RELIGIOUS, self._on_schism_religious)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % PERIODIC_CHECK_YEARS == 0:
            self._check_periodic_figures(state)
        self._update_kardashev(state)

    # -- figuras disparadas por eventos, con efecto real ---------------------

    def _make_figure(self, state: SimState, civ_id: int, archetype: str,
                      impact: float, context: dict) -> Figure:
        fig = Figure(
            id=state.next_id("figure"),
            name=f"{archetype}-{state.next_id('figure_name')}",
            civ_id=civ_id,
            born_year=state.year,
            archetype=archetype,
            impact=round(impact, 1),
            context=context,
        )
        state.figures[fig.id] = fig
        self._apply_figure_effect(state, fig)
        self.bus.emit(Event(
            type=EventType.FIGURE_EMERGED,
            year=state.year,
            description=f"Figura historica: {fig.name} (impacto {fig.impact})",
            data={"figure_id": fig.id, "civ_id": civ_id, "archetype": archetype},
        ))
        return fig

    def _apply_figure_effect(self, state: SimState, fig: Figure) -> None:
        civ = state.civilizations.get(fig.civ_id)
        if civ is None or civ.collapsed:
            return
        scale = min(1.0, fig.impact / 100.0)  # normaliza impacto a [0,1]
        accum = civ.tech_effects_accum

        if fig.archetype == "fundador":
            civ.stability = min(1.0, civ.stability + 0.05 * scale)
        elif fig.archetype == "tirano":
            accum["military_strength"] = accum.get("military_strength", 0.0) + 0.3 * scale
            civ.stability = max(0.0, civ.stability - 0.1 * scale)
        elif fig.archetype == "legislador":
            civ.stability = min(1.0, civ.stability + 0.1 * scale)
        elif fig.archetype == "profeta":
            accum["diplomacy_bonus"] = accum.get("diplomacy_bonus", 0.0) + 0.05 * scale
            civ.culture_value += 0.05 * scale
        elif fig.archetype == "sabio":
            # tech_progress_speed normalmente se acumula SUMANDO (ver
            # apply_tech_effects) — aca se multiplica porque un "sabio" es
            # un salto cualitativo, no un tick mas de investigacion, pero
            # con el mismo tope que cualquier otro efecto multiplicativo
            # para no reabrir el mismo bug de crecimiento sin freno.
            accumulate_mult_effect(civ, "tech_progress_speed", 1.0 + 0.1 * scale)
        elif fig.archetype == "explorador":
            accum["contact_radius_deg"] = accum.get("contact_radius_deg", 0.0) + 10.0 * scale
        elif fig.archetype == "filosofo-simulacionista":
            # kardashev_science se recalcula entero cada tick desde
            # len(known_tech_keys) en _update_kardashev -- un bonus directo
            # se perderia al proximo tick, asi que se acumula aca y se lee
            # alli (mismo patron que cualquier "*_bonus" no-"_mult" en
            # tech_effects_accum).
            accum["kardashev_science_bonus"] = accum.get("kardashev_science_bonus", 0.0) + 0.02 * scale
        elif fig.archetype == "activista":
            civ.rights_index = min(1.0, civ.rights_index + 0.05 * scale)
        elif fig.archetype == "magnate-ia":
            accumulate_mult_effect(civ, "tech_progress_speed", 1.0 + 0.05 * scale)
        elif fig.archetype == "profeta-cismatico":
            civ.culture_value += 0.08 * scale

    def _on_civilization_born(self, event: Event) -> None:
        state = self._state
        civ_id = event.data.get("civ_id")
        population = event.data.get("population", 1)
        impact = math.log10(max(population, 10)) * 10.0
        self._make_figure(state, civ_id, "fundador", impact, {"population": population})

    def _on_government_changed(self, event: Event) -> None:
        state = self._state
        civ_id = event.data.get("civ_id")
        new_gov = event.data.get("to")
        civ = state.civilizations.get(civ_id)
        population = civ.population if civ else 1

        archetype = {"imperio": "tirano", "estado": "legislador"}.get(new_gov)
        if archetype is None:
            return

        impact = math.log10(max(population, 10)) * 12.0
        self._make_figure(state, civ_id, archetype, impact,
                           {"government": new_gov, "population": population})

    def _on_tech_discovered(self, event: Event) -> None:
        state = self._state
        if not state.rng.chance(TECH_FIGURE_CHANCE):
            return
        civ_id = event.data.get("civ_id")
        tier = event.data.get("tier", 0)
        impact = min(100.0, (tier + 1) * 1.5)
        self._make_figure(state, civ_id, "profeta", impact, {"tier": tier})

    def _on_simulation_hypothesis(self, event: Event) -> None:
        state = self._state
        civ_id = event.data.get("civ_id")
        tech_level = event.data.get("tech_level", 0.0)
        impact = min(100.0, tech_level * 3.0)
        self._make_figure(state, civ_id, "filosofo-simulacionista", impact, {"tech_level": round(tech_level, 2)})

    def _on_social_movement_resolved(self, event: Event) -> None:
        if event.data.get("outcome") != "reforma":
            return
        state = self._state
        civ_id = event.data.get("civ_id")
        civ = state.civilizations.get(civ_id)
        population = civ.population if civ else 1
        impact = math.log10(max(population, 10)) * 10.0
        self._make_figure(state, civ_id, "activista", impact,
                           {"movement_id": event.data.get("movement_id")})

    def _on_ai_alignment_shift(self, event: Event) -> None:
        if event.data.get("outcome") != "merged":
            return
        state = self._state
        civ_id = event.data.get("civ_id")
        civ = state.civilizations.get(civ_id)
        tech_level = civ.tech_level if civ else 0.0
        impact = min(100.0, tech_level * 2.0)
        self._make_figure(state, civ_id, "magnate-ia", impact, {"ai_id": event.data.get("ai_id")})

    def _on_schism_religious(self, event: Event) -> None:
        state = self._state
        civ_id = event.data.get("civ_id")
        fraction = event.data.get("fraction", 0.1)
        impact = min(100.0, fraction * 200.0)
        if state.rng.chance(0.25):
            self._make_figure(state, civ_id, "profeta-cismatico", impact,
                               {"new_belief_id": event.data.get("new_belief_id")})

    # -- figuras chequeadas periodicamente ------------------------------------

    def _check_periodic_figures(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.population <= 1:
                continue
            log_pop = math.log10(civ.population)

            if log_pop > 0 and civ.tech_level / log_pop > SAGE_TECH_PER_LOG_POP:
                if state.rng.chance(SAGE_CHANCE):
                    impact = min(100.0, civ.tech_level * 2.0)
                    self._make_figure(state, civ.id, "sabio", impact,
                                       {"tech_level": round(civ.tech_level, 2)})

            if civ.government == "imperio" and civ.population >= EXPLORER_MIN_POPULATION:
                if state.rng.chance(EXPLORER_CHANCE):
                    impact = log_pop * 8.0
                    self._make_figure(state, civ.id, "explorador", impact,
                                       {"population": civ.population})

    # -- Kardashev multidimensional -------------------------------------------

    def _update_kardashev(self, state: SimState) -> None:
        global_max_composite = -1.0
        global_max_energy_level = 0.0
        global_max_energy_name = "Nada"

        for civ in state.living_civilizations():
            power = sum(
                state.technologies[t].power_watts
                for t in civ.tech_ids
                if t in state.technologies
            )
            energy_level, name, desc = energy_to_kardashev(power) if power > 0 else (0.0, "Nada", "")

            military_level = math.log10(max(civ.military_strength, 1.0)) / 10.0
            science_level = (math.log10(max(len(civ.known_tech_keys), 1)) / 10.0
                              + civ.tech_effects_accum.get("kardashev_science_bonus", 0.0))
            culture_level = math.log10(max(civ.culture_value + 1.0, 1.0)) / 10.0
            economic_level = math.log10(max(civ.gdp + 1.0, 1.0)) / 10.0

            composite = (energy_level + military_level + science_level + culture_level + economic_level) / 5.0

            civ.kardashev_energy = energy_level
            civ.kardashev_military = military_level
            civ.kardashev_science = science_level
            civ.kardashev_culture = culture_level
            civ.kardashev_economic = economic_level
            civ.kardashev_composite = composite
            civ.tech_level = max(civ.tech_level, energy_level)

            self._check_milestones(state, civ, energy_level)
            if composite > global_max_composite:
                global_max_composite = composite
                global_max_energy_level = energy_level
                global_max_energy_name = name

        # Fase A: dos numeros separados. `state.kardashev` se mantiene por
        # compatibilidad (es el indice de desarrollo, NO Kardashev); el nivel
        # fisico va a `state.kardashev_energy` y el reflexivo queda en 0 hasta
        # la Fase B. Ver KARDASHEV_REDISENO.md.
        if global_max_energy_level > state.kardashev_energy + 1e-9:
            state.kardashev_energy = global_max_energy_level
        if global_max_composite > state.kardashev + 1e-9:
            state.kardashev = global_max_composite
            formatted = format_kardashev(global_max_energy_level)
            self.bus.emit(Event(
                type=EventType.KARDASHEV_ADVANCED,
                year=state.year,
                description=f"Indice de desarrollo (ex compuesto, no es Kardashev): {global_max_composite:.3f} (K_energia {formatted} / {global_max_energy_name})",
                data={"level": global_max_composite, "energy_level": global_max_energy_level, "name": global_max_energy_name},
            ))

    def _check_milestones(self, state: SimState, civ: Civilization, energy_level: float) -> None:
        """Fase A.1 revision 2: reconocimiento qsd, intervalos decrecientes.

        No hay piso de tiempo: cada hito resuelve
        p = clamp(a_emp(N) × ∏f_i) con un fork propio. Como `a_emp` crece
        con N, los primeros hitos cuestan y los ultimos se conceden rapido
        — la aceleracion exponencial del crecimiento energetico real.
        La secuencia es monotone: si la energia cae, no se pierde lo ganado.
        """
        idx = self._next_milestone.get(civ.id, 0)
        if idx >= len(K_PHYSICAL_MILESTONES):
            return
        threshold = K_PHYSICAL_MILESTONES[idx]
        if energy_level < threshold:
            self._capability_ticks[civ.id] = 0
            return
        ticks = self._capability_ticks.get(civ.id, 0) + 1
        self._capability_ticks[civ.id] = ticks
        if ticks < K_MILESTONE_MIN_TICKS:
            return
        a, p, factors = milestone_pressure(civ, idx)
        rng = state.rng.fork(salt=f"kmilestone:{civ.id}:{threshold}:{state.year}")
        if not rng.chance(p):
            return
        description = KARDASHEV_MILESTONES[threshold]
        self.bus.emit(Event(
            type=EventType.KARDASHEV_MILESTONE,
            year=state.year,
            description=f"{civ.name} alcanza hito Kardashev {threshold}: {description}",
            data={"civ_id": civ.id, "level": threshold, "description": description,
                  "coeffs": {"a": a, "p": round(p, 6), "ticks": ticks, **factors}},
        ))
        self._next_milestone[civ.id] = idx + 1
        self._capability_ticks[civ.id] = 0
