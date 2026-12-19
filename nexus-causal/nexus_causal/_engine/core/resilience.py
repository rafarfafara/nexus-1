"""Perfil de resiliencia (categoría 75 · RESILIENCIA).

`civ.antifragility` ya crecía tras recuperaciones y amortiguaba crisis,
pero era un escalar: una sola dimensión para absorción, adaptación y
transformación. Este módulo le da estructura sin `resilience_index` ni enum.

Ancla: `damping = max(0.5, 1.0 - antifragility*0.4)` de `m18:110` y
`m13:129`, conservada como forma funcional sobre las tres dimensiones.
"""
from __future__ import annotations

RESILIENCE_ADJUST_RATE = 0.05
RESILIENCE_DAMPING_COEF = 0.4
RESILIENCE_DAMPING_FLOOR = 0.5


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def resilience_targets(antifragility, food_security, stability, gini, year) -> dict:
    """Tres capacidades derivadas de campos que el motor ya actualiza."""
    return {
        "absorcion": round(clamp(antifragility * 0.6 + food_security * 0.4), 6),
        "adaptacion": round(clamp(stability * 0.7 + (1.0 - clamp(gini)) * 0.3), 6),
        "transformacion": round(clamp(antifragility * 0.8 + (1.0 - stability) * 0.2), 6),
        "year": year,
    }


def update_resilience_profile(profile, targets, rate=RESILIENCE_ADJUST_RATE) -> dict:
    """Inercia por dimensión. Devuelve copia, no muta el perfil anterior."""
    out = dict(profile or {})
    for key in ("absorcion", "adaptacion", "transformacion"):
        target = targets[key]
        current = out.get(key, target)
        out[key] = round(float(current) + (target - float(current)) * rate, 6)
    out["year"] = targets["year"]
    return out


def resilience_damping(profile) -> float:
    """Amortiguación combinada, acotada al piso observado en el motor."""
    p = profile or {}
    capacidad = (0.5 * clamp(p.get("absorcion", 0.0))
                 + 0.3 * clamp(p.get("adaptacion", 0.0))
                 + 0.2 * clamp(p.get("transformacion", 0.0)))
    return round(max(RESILIENCE_DAMPING_FLOOR,
                     1.0 - capacidad * RESILIENCE_DAMPING_COEF), 4)
