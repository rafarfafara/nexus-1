"""Pagos y percepción para teoría de juegos (categoría 79).

Funciones PURAS: convierten cantidades que el motor YA calcula en pagos
comparables. No inventan matriz de pagos fija ni asumen información
perfecta: `perceived_payoffs` mezcla el pago real con `reliability` de
`KnownCivInfo` (`core/diplomacy.py:49,63-67`).

Cableado en T0.1: `m8_diplomacy.evaluate_war_option` pondera la decision
de atacar por `softmax_weights(perceived_payoffs(...))` y `m7_economy`
exige que el pago percibido de comerciar supere el de incumplir. La
fiabilidad sale de `KnownCivInfo.reliability`. Sin numeros nuevos.
"""

import math


def payoffs(war_value: float, trade_benefit: float, alliance_value: float) -> dict:
    """Pagos reales ya disponibles en el motor, sin números nuevos."""
    return {
        "war": float(war_value),
        "trade": float(trade_benefit),
        "alliance": float(alliance_value),
        "defect": float(war_value) - float(trade_benefit) - float(alliance_value),
    }


def perceived_payoffs(real: dict, reliability: float,
                      historical: dict | None = None) -> dict:
    """Percepción = pago real mezclado con historial, según confianza.

    reliability=1 → se ve el pago real; reliability=0 → se ve el historial
    (o 0 si no hay). Dos civs con el mismo pago pueden decidir distinto.
    """
    hist = historical or {}
    r = max(0.0, min(1.0, reliability))
    return {
        k: r * v + (1.0 - r) * hist.get(k, 0.0)
        for k, v in real.items()
    }


def softmax_weights(values: dict, beta: float) -> dict:
    """Pesos para `rng.weighted_choice`, derivados de los pagos percibidos."""
    if beta <= 0:
        return {k: 1.0 for k in values}
    shifted = {k: beta * v for k, v in values.items()}
    m = max(shifted.values())
    exps = {k: math.exp(v - m) for k, v in shifted.items()}
    total = sum(exps.values()) or 1.0
    return {k: v / total for k, v in exps.items()}
