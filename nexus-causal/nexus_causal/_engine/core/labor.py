"""Condiciones laborales (categoría 71 · TRABAJO).

`automation_rate` y `employment_rate` eran escalares: movían el malestar
pero no representaban salario, seguridad ni forma de contrato. Este módulo
da estructura derivada de campos que el motor ya calcula, sin
`labor_quality_index` ni enum.

Ancla: `automation_unrest_chance≈0.15` (`difficulty.py:120`).
"""
from __future__ import annotations

LABOR_ADJUST_RATE = 0.05
LABOR_UNREST_ANCHOR = 0.15


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def labor_targets(automation_rate, employment_rate, rights_index, gini, year) -> dict:
    """Tres dimensiones de la relación laboral."""
    return {
        "salario": round(clamp(employment_rate * (0.5 + 0.5 * float(rights_index))), 6),
        "seguridad": round(clamp(1.0 - float(automation_rate) * 0.7 - float(gini) * 0.3), 6),
        "contrato": "formal" if float(rights_index) >= 0.5 else "informal",
        "year": year,
    }


def update_labor_conditions(conditions, targets, rate=LABOR_ADJUST_RATE) -> dict:
    """Inercia por dimensión; devuelve copia."""
    out = dict(conditions or {})
    for key in ("salario", "seguridad"):
        target = targets[key]
        current = out.get(key, target)
        out[key] = round(float(current) + (target - float(current)) * rate, 6)
    out["contrato"] = targets["contrato"]
    out["year"] = targets["year"]
    return out


def labor_unrest_multiplier(conditions) -> float:
    """Peores condiciones ⇒ más probabilidad de disturbios."""
    c = conditions or {}
    salario = clamp(c.get("salario", 0.5))
    seguridad = clamp(c.get("seguridad", 0.5))
    deficit = (1.0 - salario) * 0.6 + (1.0 - seguridad) * 0.4
    return round(1.0 + LABOR_UNREST_ANCHOR * deficit, 4)
