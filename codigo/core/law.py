"""
NEXUS-0: Estrato 4 -- Ley, crimen y corrupcion.

legal_system emerge de creencia + gobierno (weighted_choice, mismo patron
que _pick_belief en modules/m5_civilization.py:294) en vez de asignarse a
mano. crime_rate depende de la desigualdad (core/society.py:gini) y la
estabilidad; corruption drena tesoro EN SILENCIO cada tick Y ADEMAS
dispara eventos narrativos propios (CORRUPTION_SCANDAL /
ANTICORRUPTION_REFORM) -- las dos cosas a la vez, pedido explicito del
operador: no es solo un multiplicador oculto.
"""

from __future__ import annotations

LEGAL_SYSTEMS = ("consuetudinario", "codificado", "religioso", "hibrido")

LEGAL_SYSTEM_BASE_WEIGHTS = {
    "consuetudinario": 30.0, "codificado": 25.0, "religioso": 20.0, "hibrido": 25.0,
}

# Sesgo multiplicativo por tipo de gobierno -- una tribu tiende a derecho
# consuetudinario, una democracia moderna a codificado, una teocracia a
# religioso; el resto queda mas hibrido.
GOVERNMENT_LEGAL_BIAS = {
    "tribal":     {"consuetudinario": 3.0},
    "chiefdom":   {"consuetudinario": 2.0, "hibrido": 1.3},
    "estado":     {"codificado": 2.0, "hibrido": 1.3},
    "imperio":    {"codificado": 1.5, "hibrido": 1.5},
    "democracia": {"codificado": 2.5},
    "oligarquia": {"codificado": 1.5, "hibrido": 1.2},
    "teocracia":  {"religioso": 3.0},
    "anarquia":   {"consuetudinario": 1.5},
}

BELIEF_LEGAL_BIAS = {
    "monoteismo": {"religioso": 2.0},
    "politeismo": {"religioso": 1.3, "hibrido": 1.2},
    "animismo":   {"consuetudinario": 1.5},
    "ateismo":    {"codificado": 1.8},
    "pantheismo": {"consuetudinario": 1.2, "hibrido": 1.2},
}

JUSTICE_EFFECTIVENESS_BY_SYSTEM = {
    "consuetudinario": 0.35, "codificado": 0.60, "religioso": 0.45, "hibrido": 0.50,
}

GOVERNMENT_CORRUPTION_BIAS = {
    "tribal": 0.15, "chiefdom": 0.25, "estado": 0.30, "imperio": 0.45,
    "democracia": 0.20, "oligarquia": 0.55, "anarquia": 0.35, "teocracia": 0.35,
}

LAW_ADJUST_RATE = 0.08  # fraccion de la brecha hacia el target que se cierra por check


def legal_system_weights(government: str, belief_kind: str) -> tuple[list, list]:
    """Pesos que compiten para elegir el sistema legal al fundarse la
    civilizacion (state.rng.weighted_choice) -- nunca un valor fijo."""
    weights = dict(LEGAL_SYSTEM_BASE_WEIGHTS)
    for kind, mult in GOVERNMENT_LEGAL_BIAS.get(government, {}).items():
        weights[kind] *= mult
    for kind, mult in BELIEF_LEGAL_BIAS.get(belief_kind, {}).items():
        weights[kind] *= mult
    return list(weights.keys()), list(weights.values())


def target_crime_rate(gini: float, stability: float, justice_effectiveness: float,
                       identity_tension: float = 0.0) -> float:
    """Tasa de crimen de equilibrio (0-1): sube con desigualdad y caida de
    estabilidad, baja con justicia efectiva. identity_tension (Estrato 3,
    core/society.py:IdentityGroup) suma un termino propio -- un grupo
    identitario oprimido con tension alta deberia ver mas crimen, no solo
    la civ en agregado."""
    base = max(0.0, gini - 0.3) * 0.6 + max(0.0, 0.5 - stability) * 0.5 + identity_tension * 0.3
    return max(0.02, min(0.9, base * (1.0 - justice_effectiveness * 0.7)))


def target_corruption(government: str, stability: float, justice_effectiveness: float,
                      ethos_modifier: float = 1.0) -> float:
    """Corrupcion de equilibrio: sube con poder concentrado (sesgo por
    gobierno) e inestabilidad, baja con justicia efectiva y con una
    normativa ética codificada (deontológica/cuidado)."""
    base = GOVERNMENT_CORRUPTION_BIAS.get(government, 0.30) + max(0.0, 0.4 - stability) * 0.3
    value = base * (1.0 - justice_effectiveness * 0.5) * float(ethos_modifier)
    return max(0.02, min(0.85, value))
