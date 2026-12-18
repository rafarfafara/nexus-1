"""
NEXUS-0: Estrato 3 -- Estratos sociales.

Antes: una civilizacion era un blob homogeneo (population: int,
government: str) sin estructura interna. Ahora cada civilizacion tiene
desigualdad (gini), movimientos sociales emergentes, y grupos identitarios
heredados de conquista -- nada se fija a mano por civilizacion, se deriva
de tech/gobierno/cultura/guerra ya existentes (mismo dato, nueva lectura),
igual que kardashev_culture ya lee de tech_effects_accum sin campos nuevos
por efecto.

Desigualdad: pedido explicito del operador que dependa de las CUATRO
fuentes simultaneamente (tech + gobierno + cohesion social/cultura +
guerra), no una sola causa -- ver target_gini() abajo. gini nunca salta a
ese valor de un tick a otro (path-dependency real): se mueve gradualmente
hacia el target, mismo patron que se usa en core/law.py para crime_rate y
corruption.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

GOVERNMENT_GINI_BIAS = {
    "tribal": 0.22, "chiefdom": 0.32, "estado": 0.42, "imperio": 0.58,
    "democracia": 0.34, "oligarquia": 0.68, "anarquia": 0.50, "teocracia": 0.46,
}

MOVEMENT_KINDS = (
    "laboral", "derechos_civiles", "nacionalista", "religioso",
    "ambiental", "anticorrupcion", "autonomista", "pacifista",
)

GINI_ADJUST_RATE = 0.05  # fraccion de la brecha hacia el target que se cierra por check


def target_gini(tech_level: float, government: str, culture_value: float, wars: int) -> float:
    """Desigualdad de equilibrio hacia la que gini se mueve gradualmente.
    Combina las cuatro fuentes pedidas explicitamente por el operador:
    tecnologia, gobierno, cohesion cultural, y guerra."""
    gov_component = GOVERNMENT_GINI_BIAS.get(government, 0.40)

    # Industrializacion temprana concentra capital; tech muy alta
    # (automatizacion post-escasez) lo alivia de nuevo -- forma de joroba,
    # no monotonica.
    tech_component = min(0.22, tech_level * 0.045) - min(0.18, max(0.0, tech_level - 8.0) * 0.03)

    # Alta cohesion cultural (culture_value) redistribuye via norma social
    # antes que via ley -- mismo mecanismo informal de cualquier sociedad
    # pequeña/tribal real.
    social_component = -min(0.15, culture_value * 0.6)

    # Economias de guerra concentran riqueza en quien la financia/produce
    # armamento.
    war_component = min(0.20, wars * 0.015)

    return max(0.12, min(0.88, gov_component + tech_component + social_component + war_component))


CLASS_SHARES_ADJUST_RATE = 0.03  # mismo patron de inercia que SECTOR_INERTIA_RATE


def target_class_shares(gini: float, education: float, rights_index: float) -> dict:
    """Clases sociales como entidades reales, no solo alfabetizacion por
    estrato (Estrato 5): fraccion de poblacion por clase, hacia la que
    class_shares se mueve gradualmente (mismo patron de inercia que
    civ.sectors). La movilidad (educacion + derechos) ensancha la clase
    media a costa de la masa; la desigualdad la aprieta de nuevo (la
    elite en si es siempre numericamente chica, gini concentra riqueza,
    no poblacion -- lo que se estrecha es el medio)."""
    mobility = max(0.0, min(1.0, (education + rights_index) / 2.0))
    elite = max(0.01, min(0.15, 0.02 + mobility * 0.05))
    media = max(0.05, min(0.55, 0.10 + mobility * 0.45 - gini * 0.25))
    masa = max(0.20, 1.0 - elite - media)
    total = elite + media + masa
    return {"elite": elite / total, "media": media / total, "masa": masa / total}


def movement_strength_delta(gini: float, rights_index: float, stability: float) -> float:
    """Cuanto crece (o decae) el apoyo de un movimiento social por check.
    Alta desigualdad + derechos bajos alimentan el reclamo; alta
    estabilidad lo enfria (canales institucionales ya lo absorben)."""
    grievance = max(0.0, gini - 0.5) + max(0.0, 0.5 - rights_index)
    cooling = stability * 0.3
    return max(-0.15, min(0.25, grievance * 0.4 - cooling))


@dataclass
class SocialMovement:
    """Movimiento social real: nace de una brecha (desigualdad/derechos),
    crece o se apaga segun contexto, y se resuelve con efecto mecanico
    real (reforma o represion), no solo logging."""
    id: int
    civ_id: int
    kind: str
    born_year: int
    demand: float  # 0-1, cuanto reclama (empuja rights_index/gini al resolverse)
    strength: float = 0.1  # 0-1, apoyo popular actual
    resolved_year: Optional[int] = None
    outcome: Optional[str] = None  # "reforma" | "represion" | "fracaso"
    origin_class: Optional[str] = None  # "elite" | "media" | "masa": de que clase nace

    @property
    def active(self) -> bool:
        return self.resolved_year is None


@dataclass
class IdentityGroup:
    """Sub-poblacion identitaria dentro de una civilizacion, originada en
    conquista (core/geography.py:Territory.claim_history ya registra
    'conquered_from_X'). genetic_distance usa el mismo Hamming que
    especiacion, como proxy de distancia etnica entre el grupo y la
    poblacion fundadora."""
    id: int
    civ_id: int
    origin: str  # "fundador" | "conquista" | "migracion"
    formed_year: int
    population_fraction: float = 0.1
    genetic_distance: int = 0
    tension: float = 0.1  # 0-1, presion identitaria/nacionalista acumulada
    source_civ_id: Optional[int] = None
