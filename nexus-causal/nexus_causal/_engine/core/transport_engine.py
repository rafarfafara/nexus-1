"""Medición de flujo de transporte (categoría 66).

Funciones PURAS: no leen ni mutan SimState. El cableado a `contact.py`,
`m8_diplomacy.py`, `m7_economy.py` y `m18_planet_ecology.py` se hace cuando
se implemente el mecanismo completo de MECANISMOS_NIVEL1B.md.

Hoy el motor solo tiene un RADIO tecnológico (`contact_radius_deg`). Este
módulo define la transición a flujo medible: cobertura, peso de acuerdos
y migración real se combinan en una presión acotada [0,1].
"""


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def coverage(contact_radius: float, distance: float) -> float:
    """Cobertura de un corredor dado radio y distancia angular.

    Radio infinito (Kardashev >= 4) da cobertura 1, coherente con
    `core/diplomacy.py` donde radio='inf' ya alcanza cualquier par.
    """
    if contact_radius == float("inf"):
        return 1.0
    if contact_radius <= 0:
        return 0.0
    return clamp(contact_radius / (contact_radius + max(0.0, distance)))


def measure_flow(coverage_value: float, trade_quantity: float,
                 migrants: float, population: int) -> float:
    """Flujo agregado normalizado: acuerdos + migración, sobre población."""
    pop = max(1, population)
    q = clamp(trade_quantity / (pop * 0.01))
    m = clamp(migrants / pop)
    return clamp(0.4 * coverage_value + 0.6 * (q + m))
