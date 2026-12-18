"""
NEXUS-0: Estrato 10 -- Historia y reflexividad.

collective_memory reusa la dataclass Memory ya creada para agentes
(core/types.py, Estrato 1 de esta misma expansion) -- misma logica de
decaimiento, ahora a escala civilizacion: una guerra o crisis pasada
sigue pesando por generaciones. antifragility (a diferencia de
stability, que solo resiste) SUBE cuando una civilizacion se RECUPERA de
una caida real -- distingue quien se fortalece de quien solo aguanta.

La hipotesis de simulacion es DESCUBRIBLE in-universo -- pedido explicito
del operador, no solo documentacion del motor: una civilizacion con
ciencia muy avanzada puede cruzar un umbral y disparar una consecuencia
mecanica real (vertigo existencial: golpe de estabilidad; y una vez
asumido, una perspectiva unica que acelera investigacion), no solo un
evento de log.
"""

from __future__ import annotations

COLLECTIVE_MEMORY_MAX = 30

ANTIFRAGILITY_GAIN_ON_RECOVERY = 0.05
ANTIFRAGILITY_RECOVERY_STABILITY_FLOOR = 0.35
ANTIFRAGILITY_RECOVERY_JUMP = 0.15

# Piso alto a proposito (aprox. "Colonizacion lunar" en
# modules/m6_figures.py:KARDASHEV_MILESTONES) -- la hipotesis de
# simulacion es un hito de final de partida, no algo que civs tempranas
# puedan alcanzar.
SIMULATION_AWARENESS_TECH_FLOOR = 2.0
SIMULATION_AWARENESS_ADJUST_RATE = 0.05
SIMULATION_HYPOTHESIS_THRESHOLD = 0.8
SIMULATION_HYPOTHESIS_STABILITY_HIT = 0.10
SIMULATION_HYPOTHESIS_RESEARCH_BONUS = 1.15


def target_simulation_awareness(tech_level: float, research_allocation: dict) -> float:
    """Que tan cerca esta una civilizacion de plantearse la hipotesis de
    simulacion -- ciencia muy avanzada + enfoque en comunicacion/
    informacion (proxy de introspeccion cientifica), nunca antes de un
    piso tecnologico alto."""
    if tech_level < SIMULATION_AWARENESS_TECH_FLOOR:
        return 0.0
    info_focus = research_allocation.get("communication", 10.0) / 100.0
    return max(0.0, min(1.0, (tech_level - SIMULATION_AWARENESS_TECH_FLOOR) * 0.3 + info_focus * 0.2))


def classify_era(recent_collapses: int, recent_civs_born: int, avg_stability: float, avg_rights: float) -> str:
    """Clasificacion periodica de la corrida en curso -- metadato de
    reporte (categoria 100 del documento, 'reflexividad'), no afecta la
    simulacion."""
    if recent_collapses > recent_civs_born * 1.5 and avg_stability < 0.4:
        return "colapsos_en_cascada"
    if avg_stability > 0.7 and avg_rights > 0.6 and recent_civs_born > 0:
        return "edad_de_oro"
    if recent_civs_born == 0 and recent_collapses == 0:
        return "estancamiento"
    return "transicion"
