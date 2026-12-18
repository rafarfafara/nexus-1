"""
NEXUS-0: Diplomacia, memoria y guerra.

Relationship es PERMANENTE por par de civilizaciones (nunca se borra,
solo se actualiza) — asi una civ "recuerda" una guerra de hace 1M de
anios y eso pesa en la decision de atacar de nuevo (revenge_factor).

CivMemory modela que sabe cada civilizacion del resto del mundo, con
`reliability` que decae con el tiempo desde el ultimo contacto — permite
que una civ ataque en base a inteligencia vieja y se lleve una sorpresa.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

STATUS_NEUTRAL = "neutral"
STATUS_ALLY = "ally"
STATUS_ENEMY = "enemy"
STATUS_TRADE_PARTNER = "trading_partner"
STATUS_VASSAL = "vassal"


@dataclass
class Relationship:
    civ_a: int
    civ_b: int
    status: str = STATUS_NEUTRAL
    since_year: int = 0
    reason: str = "primer_contacto"
    trust: float = 0.5
    tech_shared: list = field(default_factory=list)
    last_contact_year: int = 0
    debt: float = 0.0  # positivo: civ_a le debe a civ_b
    war_count: int = 0
    war_history: list = field(default_factory=list)  # [{year, outcome, casualties}]


def relationship_key(civ_a: int, civ_b: int) -> tuple:
    return (min(civ_a, civ_b), max(civ_a, civ_b))


@dataclass
class KnownCivInfo:
    discovered_year: int
    known_location: tuple = (0.0, 0.0, "earth")
    known_tech_level: float = 0.0
    known_military_strength: float = 0.0
    reliability: float = 0.9


@dataclass
class CivMemory:
    civ_id: int
    known_civs: dict = field(default_factory=dict)          # civ_id -> KnownCivInfo
    known_techs: set = field(default_factory=set)
    stolen_techs: dict = field(default_factory=dict)         # tech_key -> year
    commodity_prices: dict = field(default_factory=dict)
    enemies_defeated: list = field(default_factory=list)
    enemies_who_defeated_us: list = field(default_factory=list)


def reliability_at(known_info: KnownCivInfo, current_year: int) -> float:
    """Decae con el tiempo desde el descubrimiento/ultimo contacto."""
    years_since = max(0, current_year - known_info.discovered_year)
    decay = min(0.6, years_since / 2_000_000)  # hasta -0.6 en 2M+ anios sin contacto
    return max(0.2, known_info.reliability - decay)


@dataclass
class Conflict:
    id: int
    year_started: int
    attacker: int
    defender: int
    reason: str
    contested_tiles: list = field(default_factory=list)
    attacker_casualties: int = 0
    defender_casualties: int = 0
    resource_spent: float = 0.0
    phase: str = "active"  # active | ceasefire | peace
    end_year: Optional[int] = None
    battles: int = 0


GOVERNMENT_AGGRESSION = {
    "tribal": 1.0, "chiefdom": 1.1, "estado": 0.85, "imperio": 1.3,
    "democracia": 0.7, "oligarquia": 1.0, "anarquia": 1.4, "teocracia": 1.2,
}

BELIEF_WAR_TOLERANCE = {
    "animismo": 0.3, "politeismo": 0.8, "monoteismo": 1.2,
    "ateismo": 0.6, "pantheismo": 0.2,
}

BELIEF_DIPLOMACY_PENALTY = {
    "animismo": 0.2, "politeismo": 0.15, "monoteismo": 0.4,
    "ateismo": 0.1, "pantheismo": 0.05,
}


def base_contact_radius_deg(kardashev_level: float, tech_contact_bonus: float) -> float:
    """Radio de contacto base: crece con Kardashev (mas alcance = "el mismo
    planeta entero" cuando K>=1, sistema solar cuando K>=2, etc) y con
    tecnologia de transporte/comunicacion (tech_tree.py effects)."""
    base = 20.0 + tech_contact_bonus
    if kardashev_level >= 4.0:
        return float("inf")  # control universal: contacto no es geografico
    elif kardashev_level >= 3.0:
        return 100_000.0  # escala galactica: "distancia" ya es entre sistemas
    elif kardashev_level >= 2.0:
        return 3600.0  # escala estelar: todo el sistema solar
    elif kardashev_level >= 1.0:
        return min(360.0, base * 3.0)  # planeta entero
    return min(360.0, base)
