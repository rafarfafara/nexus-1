"""
NEXUS-0: Estrato 8 -- Medios, alcance y automatizacion.

media_reach y automation_rate son targets moviles (mismo patron de
inercia que gini/crime_rate/sectores en los estratos anteriores), no
campos elegidos a mano. La automatizacion reusa civ.sectors del Estrato 6
(cuaternario = economia de informacion/atencion, la mas automatizable)
en vez de inventar una metrica de tecnologia paralela.
"""

from __future__ import annotations

MEDIA_ADJUST_RATE = 0.04
AUTOMATION_ADJUST_RATE = 0.03


def target_media_reach(tech_level: float, rights_index: float) -> float:
    """Alcance mediatico de equilibrio: tecnologia de comunicacion +
    libertad de prensa/expresion (rights_index, Estrato 3)."""
    return max(0.0, min(1.0, tech_level * 0.25 + rights_index * 0.30))


def target_automation_rate(cuaternario_share: float, tech_level: float) -> float:
    """Automatizacion de equilibrio: una economia cuaternaria (Estrato 6)
    es la mas automatizable; tech muy alta la empuja mas alla incluso en
    otros sectores."""
    return max(0.0, min(1.0, cuaternario_share * 0.6 + max(0.0, tech_level - 0.8) * 0.15))
