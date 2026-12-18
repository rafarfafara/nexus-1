"""
NEXUS-0: Estrato 8 -- Inteligencia artificial como actor propio.

Pedido explicito del operador: la IA NO es un simple stat mas de la
civilizacion que la crea -- es una entidad independiente
(SimState.ai_entities), con su propia autonomia y alineamiento, que puede
degradar con el tiempo y volverse hostil a su civilizacion de origen
(status "rogue"). ai_level (en Civilization) es solo el indicador de que
tan cerca esta una civilizacion de que emerja una IA consciente; una vez
emergida, la entidad vive su propia vida.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

AI_LEVEL_ADJUST_RATE = 0.04
AI_EMERGENCE_TECH_FLOOR = 0.9  # aprox. nivel "digital" (comm_internet, tier~0.9) en core/tech_tree.py

ROGUE_ALIGNMENT_THRESHOLD = 0.25
MERGE_ALIGNMENT_THRESHOLD = 0.9  # alineamiento muy alto + autonomia alta: fusion beneficiosa, no fuga


def target_ai_level(tech_level: float, research_allocation: dict) -> float:
    """Que tan cerca esta una civilizacion de que emerja una IA consciente.
    Sube con tech_level (una vez cruzado un piso 'digital') y con cuanto
    de su investigacion se vuelca a comunicacion/materiales (proxy de
    computo e infraestructura)."""
    tech_component = max(0.0, tech_level - AI_EMERGENCE_TECH_FLOOR) * 0.4
    focus_bonus = (research_allocation.get("communication", 10.0) + research_allocation.get("materials", 10.0)) / 200.0
    return max(0.0, min(1.0, tech_component + focus_bonus))


def alignment_drift(autonomy: float, justice_effectiveness: float, rng,
                    ethos_alignment: float = 1.0) -> float:
    """Deriva del alineamiento por check: mas autonomia es mas riesgo de
    desalineacion; justicia efectiva y una normativa ética codificada
    (ethos de `m21`) invierten mejor en seguridad de IA."""
    base_drift = -0.012 * autonomy
    safety_bonus = justice_effectiveness * 0.010 * float(ethos_alignment)
    noise = rng.uniform(-0.01, 0.01)
    return base_drift + safety_bonus + noise


@dataclass
class AIEntity:
    """Inteligencia artificial emergida: actor con agenda propia, no un
    stat de su civilizacion de origen."""
    id: int
    parent_civ_id: int
    born_year: int
    autonomy: float = 0.3
    alignment: float = 0.8  # 0.0 (hostil) a 1.0 (perfectamente alineada)
    goals: dict = field(default_factory=dict)  # texto libre -> peso, emergente
    status: str = "aligned"  # "aligned" | "rogue" | "merged"
    status_changed_year: Optional[int] = None
