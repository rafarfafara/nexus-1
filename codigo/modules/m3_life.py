"""
Modulo 3: Vida inicial.

Elige UN punto de origen segun la hipotesis configurada (`life.origin`) y
esparce los agentes iniciales cerca de ahi, no dispersos al azar por todo
el planeta. Cada agente recibe una profundidad coherente con la elevacion
real de su celda (nunca "flota" a -1000m sobre una celda de 200m de fondo).

La escala real serian 100M agentes (`life.initial_population`); este
esqueleto siembra un numero chico para que el costo siga siendo trivial,
documentado abajo.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Agent, Species, Event, EventType, Family, LearningState, RelationshipType
from core.climate_math import ELEV_SCALE_M
from core.life_math import pick_origin, sample_near, depth_for_cell, SPREAD_RADIUS_DEG
from core.genome import (
    founder_population, bias_segment, frac_for_range, decode_traits, THERMAL_OPTIMUM_RANGE,
)
from core.social import SocialSystem, derive_morphology, determine_orientation_affinity, maybe_assign_disability
from modules.base import Module

# TODO(real): la config pide 100_000_000. Ese volumen requiere estructuras
# vectorizadas (numpy) o un modelo de densidad por celda en vez de un
# Agent por individuo; ver TODO(perf) del Modulo 1 para la misma disyuntiva.
# Por ahora se siembra un numero chico que demuestra el comportamiento
# geografico (clustering en el origen) sin pagar el costo real.
SEED_AGENTS = 2000

# Variacion minima entre los fundadores: son (casi) clones del mismo
# ancestro, no genomas independientes al azar. Con genomas totalmente
# independientes, la distancia de Hamming inicial entre agentes ya
# rondaria el 50% (~1024 de 2048 bits) — muy por encima de cualquier
# umbral de especiacion razonable, disparando especies falsas desde el
# dia cero. Un genoma fundador + mutacion minima es lo biologicamente
# coherente con "LUCA" (ancestro comun universal): empiezan casi iguales.
FOUNDING_MUTATION_RATE_PCT = 0.02

# Metabolismo ligado a la hipotesis de origen: las tres opciones son en
# oscuridad total (oceano profundo), por lo que quimiosintesis es la unica
# opcion coherente — no hay luz para fotosintesis en el punto de origen.
_METABOLISM_BY_ORIGIN = {
    "ocean_deep": "chemosynthetic",
    "hydrothermal": "chemosynthetic",
    "mantle": "chemosynthetic",
}


class LifeModule(Module):
    def setup(self, state: SimState) -> None:
        world = state.world
        origin_kind = self.config.life.origin

        initial_pop = self.config.tuned.get("initial_population", self.config.life.initial_population)
        seed_agents = min(SEED_AGENTS, int(initial_pop / 1000)) if initial_pop > 0 else SEED_AGENTS

        center_lat, center_lon, origin_idx = pick_origin(
            state.rng, world.heightmap, world.plate_ids, world.grid_w, world.grid_h, origin_kind,
        )
        # El fundador nace adaptado a la temperatura real de su origen (ver
        # core/genome.py:bias_segment): un genoma sin sesgo puede tener un
        # optimo termico sin relacion con donde nace, y como todos los
        # agentes iniciales son casi clones, ese desajuste mataria a la
        # poblacion entera de una sola vez (sin dar lugar a que la
        # seleccion actue sobre nada).
        origin_temp = state.climate.temperature_map[origin_idx]
        thermal_target = frac_for_range(origin_temp, *THERMAL_OPTIMUM_RANGE)
        founder_genome, agent_genomes = founder_population(
            state.rng, seed_agents, FOUNDING_MUTATION_RATE_PCT,
            bias_fn=lambda g: bias_segment(g, 0, 32, thermal_target),
        )

        luca = Species(
            id=state.next_id("species"),
            name="LUCA",
            parent_id=None,
            born_year=state.year,
            population=seed_agents,
            representative_genome=founder_genome,
            traits={
                "metabolism": _METABOLISM_BY_ORIGIN.get(origin_kind, "chemosynthetic"),
                "origin": origin_kind,
                "origin_lat": center_lat,
                "origin_lon": center_lon,
            },
        )
        state.species[luca.id] = luca
        state.alive_species_ids.add(luca.id)
        state.total_species += 1
        from core.fenotipo_bridge import attach_from_species
        attach_from_species(state, luca)  # fenotipo V2: presión qsd, sin RNG global

        for i, genome in enumerate(agent_genomes):
            lat, lon, idx = sample_near(
                state.rng, center_lat, center_lon, SPREAD_RADIUS_DEG,
                world.heightmap, world.grid_w, world.grid_h,
            )
            depth = depth_for_cell(world.heightmap, idx, ELEV_SCALE_M, state.rng)
            founder_traits = decode_traits(genome)
            disability_kind, disability_fitness_mult, disability_learning_mult = maybe_assign_disability(state.rng)
            a = Agent(
                id=state.next_id("agent"),
                genome=genome,
                lat=lat,
                lon=lon,
                depth_m=depth,
                traits=founder_traits,
                species_id=luca.id,
                family=Family(birth_year=state.year, lineage_depth=0),
                learning=LearningState(
                    curiosity=0.6,  # Los fundadores son exploradores
                    sociability=0.5,
                    aggression=0.2,  # Menos agresivos al inicio
                ),
                morphology=derive_morphology(founder_traits),
                orientation_affinity=determine_orientation_affinity(
                    founder_traits["orientation_genetic"], state.rng.uniform(0.0, 1.0)
                ),
                disability=disability_kind,
                disability_fitness_mult=disability_fitness_mult,
                disability_learning_mult=disability_learning_mult,
            )
            state.agents[a.id] = a

            # Vinculos iniciales cada 10 fundadores: algunas amistades desde
            # el dia cero para que las comunidades no arranquen atomizadas.
            if i > 0 and i % 10 == 0:
                sample_agents = list(state.agents.values())[-10:]
                for other in sample_agents:
                    if other.id != a.id and state.rng.chance(0.1):
                        SocialSystem.form_bond(a, other, RelationshipType.FRIEND, 0.3)

        self.bus.emit(Event(
            type=EventType.LIFE_SEEDED,
            year=state.year,
            description=(
                f"Vida sembrada: {seed_agents} agentes (LUCA) origen "
                f"'{origin_kind}' en ({center_lat:.1f}°, {center_lon:.1f}°)"
            ),
            data={
                "agents": seed_agents,
                "origin": origin_kind,
                "origin_lat": center_lat,
                "origin_lon": center_lon,
            },
        ))
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        # TODO(real): carrying capacity por celda segun bioma/humedad
        # (Modulo 2) y distribucion de nutrientes; hoy la energia de cada
        # agente es un valor fijo (ver Agent.energy default=1.0), sin
        # relacion con su entorno.
        pass
