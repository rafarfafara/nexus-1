"""Red comercial (categoría 69 · COMERCIO).

Los acuerdos y `tech_shared` existían como listas, pero no había una
estructura de red: socios, diversificación y dependencia. Este módulo la
deriva de los agregados que el motor ya calcula, sin `trade_index` ni enum.

Ancla: `conversion_rate_via_trade≈0.03` (`difficulty.py:75`).
"""
from __future__ import annotations

TRADE_ADJUST_RATE = 0.05
TRADE_BENEFIT_ANCHOR = 0.03


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def trade_network_targets(n_socios, n_recursos, n_tech_shared, year) -> dict:
    """Tres dimensiones derivadas del estado comercial existente."""
    return {
        "socios": int(n_socios),
        "diversificacion": round(clamp(float(n_recursos) / 5.0), 6),
        "dependencia": round(clamp(float(n_tech_shared) / 10.0), 6),
        "year": year,
    }


def update_trade_network(current, targets, rate=TRADE_ADJUST_RATE) -> dict:
    """Inercia en los escalares; devuelve copia."""
    out = dict(current or {})
    for key in ("diversificacion", "dependencia"):
        target = targets[key]
        value = out.get(key, target)
        out[key] = round(float(value) + (target - float(value)) * rate, 6)
    out["socios"] = targets["socios"]
    out["year"] = targets["year"]
    return out


def trade_benefit_multiplier(network) -> float:
    """Más diversificación y menos dependencia ⇒ mejor beneficio percibido."""
    n = network or {}
    diversificacion = clamp(n.get("diversificacion", 0.0))
    dependencia = clamp(n.get("dependencia", 0.0))
    return round(1.0 + TRADE_BENEFIT_ANCHOR * (diversificacion - dependencia), 4)
