"""
NEXUS-0: Estrato 7 -- Ciberguerra, cultura de paz y desarme.

Pedido explicito del operador: la ciberguerra evalua el umbral
tecnologico SOLO del lado atacante -- a diferencia de
core/contact.py:civs_in_contact (que exige que AMBAS partes esten en
rango), una civilizacion con infraestructura digital puede atacar a
cualquier otra sin importar la tecnologia de la victima.

peace_culture es un acumulador lento: sube con cada tratado de paz
exitoso, decae cuando la MISMA civilizacion vuelve a declarar guerra --
ver el multiplicador en evaluate_war_option (modules/m8_diplomacy.py) y
las suscripciones a PEACE_TREATY/WAR_DECLARED en modules/m19_security.py.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

CYBER_ATTACK_TECH_FLOOR = 0.7  # aprox. comm_internet (tier 0.9) en core/tech_tree.py

PEACE_CULTURE_GAIN_PER_TREATY = 0.08
PEACE_CULTURE_DECAY_PER_WAR = 0.25
DISARMAMENT_MILITARY_CUT = 0.30


@dataclass
class CyberConflict:
    """Paralelo liviano de core/diplomacy.py:Conflict -- no requiere
    ejercitos en contacto geografico, solo infraestructura digital de la
    atacante."""
    id: int
    year_started: int
    attacker: int
    defender: int
    damage_done: float = 0.0
    end_year: Optional[int] = None


def cyber_attack_feasible(attacker_tech_level: float) -> bool:
    """Solo importa la tecnologia de la ATACANTE -- pedido explicito del
    operador, a diferencia de toda guerra convencional en este motor."""
    return attacker_tech_level >= CYBER_ATTACK_TECH_FLOOR


def cyber_attack_damage(attacker_tech_level: float, attacker_media_reach: float, rng) -> float:
    """Daño (0-3 aprox.) proporcional a cuanto supera la atacante el piso
    tecnologico y a su alcance mediatico (Estrato 8: misma infraestructura
    digital que habilita propaganda)."""
    tech_factor = min(2.0, max(0.1, attacker_tech_level - CYBER_ATTACK_TECH_FLOOR + 0.3))
    media_factor = 0.5 + attacker_media_reach * 0.5
    return tech_factor * media_factor * rng.uniform(0.5, 1.5)
