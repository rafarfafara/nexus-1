"""
NEXUS-0: Dinastias, gobernantes y facciones internas.

Arbol genealogico real: cada Ruler conoce a sus padres e hijos (ids),
lo que permite reconstruir la dinastia completa. La sucesion sigue el
orden de herederos si existe; si no, hay crisis de sucesion (posible
guerra civil via Faction).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

RULER_DEATH_CHANCE_BY_AGE = (
    (40, 0.001),
    (60, 0.01),
    (80, 0.08),
    (200, 0.4),   # tope generoso; con medicina avanzada la vida se extiende mucho
)


@dataclass
class Ruler:
    id: int
    civ_id: int
    name: str
    birth_year: int
    death_year: Optional[int] = None
    age: int = 0

    # Rasgos (heredados con variacion + ambiente)
    intelligence: float = 5.0
    charisma: float = 5.0
    military_skill: float = 5.0
    wisdom: float = 5.0
    ambition: float = 0.5
    paranoia: float = 0.3
    piety: float = 0.5

    # Genealogia
    parent_id: Optional[int] = None
    children_ids: list = field(default_factory=list)
    spouse_id: Optional[int] = None
    dynasty_name: str = "sin-dinastia"
    succession_order: list = field(default_factory=list)  # ruler_ids

    # Logros
    wars_won: int = 0
    wars_lost: int = 0
    technologies_discovered: int = 0
    territories_conquered: int = 0


def death_chance_for_age(age: int) -> float:
    for threshold, chance in RULER_DEATH_CHANCE_BY_AGE:
        if age <= threshold:
            return chance
    return 0.6


def new_ruler(state, civ_id: int, year: int, dynasty_name: str,
              parent: Optional[Ruler] = None) -> Ruler:
    rng = state.rng
    if parent is not None:
        # Herencia con variacion (no copia exacta)
        intelligence = max(1.0, min(10.0, parent.intelligence + rng.uniform(-2, 2)))
        charisma = max(1.0, min(10.0, parent.charisma + rng.uniform(-2, 2)))
        military_skill = max(1.0, min(10.0, parent.military_skill + rng.uniform(-2, 2)))
        wisdom = max(1.0, min(10.0, parent.wisdom + rng.uniform(-2, 2)))
    else:
        intelligence = rng.uniform(2.0, 9.0)
        charisma = rng.uniform(2.0, 9.0)
        military_skill = rng.uniform(2.0, 9.0)
        wisdom = rng.uniform(2.0, 9.0)

    ruler = Ruler(
        id=state.next_id("ruler"),
        civ_id=civ_id,
        name=f"gobernante-{state.next_id('ruler_name')}",
        birth_year=year,
        age=rng.randint(18, 45),
        intelligence=intelligence,
        charisma=charisma,
        military_skill=military_skill,
        wisdom=wisdom,
        ambition=rng.uniform(0.1, 0.9),
        paranoia=rng.uniform(0.1, 0.7),
        piety=rng.uniform(0.1, 0.9),
        parent_id=parent.id if parent else None,
        dynasty_name=dynasty_name,
    )
    if parent is not None:
        parent.children_ids.append(ruler.id)
    return ruler


@dataclass
class Faction:
    id: int
    civ_id: int
    name: str
    ideology: str  # militarist | merchant | religious | scientific | populist
    population_support: float = 0.1
    military_strength: float = 0.0
    leader_ruler_id: Optional[int] = None
    objectives: list = field(default_factory=list)
    allied_faction_ids: list = field(default_factory=list)
    enemy_faction_ids: list = field(default_factory=list)


FACTION_IDEOLOGIES = ("militarist", "merchant", "religious", "scientific", "populist")


def spawn_faction(state, civ_id: int, ideology: str, year: int) -> Faction:
    faction = Faction(
        id=state.next_id("faction"),
        civ_id=civ_id,
        name=f"faccion-{ideology}-{state.next_id('faction_name')}",
        ideology=ideology,
        population_support=state.rng.uniform(0.05, 0.25),
    )
    return faction
