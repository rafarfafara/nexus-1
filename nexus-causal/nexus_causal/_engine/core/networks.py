"""Topología de redes (categoría 80 · REDES).

`agent.social_network_size` existía por agente, pero la civilización no
tenía ningún agregado: la difusión cultural ignoraba la estructura de la
red. Este módulo deriva grado medio, clustering y densidad de los agentes
vivos, sin `social_capital_index` ni enum.

Ancla: `contact_borrow_rate_pct≈2.0` (`difficulty.py:111`).
"""
from __future__ import annotations

NETWORK_ADJUST_RATE = 0.05
NETWORK_BORROW_ANCHOR = 0.02


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def network_topology_targets(agents, year) -> dict:
    """Agrega `social_network_size` de los agentes vivos de una civ."""
    sizes = [float(getattr(a, "social_network_size", 0)) for a in agents]
    if not sizes:
        return {"grado_medio": 0.0, "clustering": 0.0,
                "densidad": 0.0, "year": year}
    grado = sum(sizes) / len(sizes)
    clustering = sum(1 for s in sizes if s > 3) / len(sizes)
    densidad = clamp(grado / 10.0)
    return {
        "grado_medio": round(grado, 6),
        "clustering": round(clustering, 6),
        "densidad": round(densidad, 6),
        "year": year,
    }


def update_network_topology(current, targets, rate=NETWORK_ADJUST_RATE) -> dict:
    """Inercia por dimensión; devuelve copia."""
    out = dict(current or {})
    for key in ("grado_medio", "clustering", "densidad"):
        target = targets[key]
        value = out.get(key, target)
        out[key] = round(float(value) + (target - float(value)) * rate, 6)
    out["year"] = targets["year"]
    return out


def network_borrow_multiplier(topology) -> float:
    """Red densa y cohesionada ⇒ mayor préstamo cultural."""
    t = topology or {}
    return round(1.0 + NETWORK_BORROW_ANCHOR * (
        clamp(t.get("densidad", 0.0)) + clamp(t.get("clustering", 0.0))), 4)
