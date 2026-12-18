"""Normas institucionales de género (categoría 56 · GÉNERO Y FEMINISMO).

Este módulo NO modela identidades individuales ni interseccionalidad: esas
subcategorías quedan D0 de forma explícita. Modela únicamente el régimen
social de género que una civilización institucionaliza, a partir de
`rights_index`, empleo, instituciones y grupos identitarios que el motor
ya mantiene. Sin enum y sin dato demográfico inventado.

Ancla: `institution_founding_chance=0.05` (`difficulty.py:109`).
"""
from __future__ import annotations

GENDER_ANCHOR = 0.05


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def gender_pressure(rights_index, employment_rate, institutions, groups) -> tuple:
    """p = clamp(a × ∏f_i), con coeficientes reportables en el evento."""
    n_inst = len(institutions or set())
    n_groups = len(groups or [])
    factors = {
        "a": GENDER_ANCHOR,
        "f_rights": round(0.4 + float(rights_index), 6),
        "f_employment": round(0.6 + float(employment_rate), 6),
        "f_inst": round(0.8 + n_inst * 0.05, 6),
        "f_groups": round(0.8 + n_groups * 0.05, 6),
    }
    p = clamp(GENDER_ANCHOR * factors["f_rights"] * factors["f_employment"]
              * factors["f_inst"] * factors["f_groups"])
    return p, factors


def gender_record(rights_index, employment_rate, institutions, groups, year) -> dict:
    """Tres dimensiones institucionales, no individuales."""
    n_inst = len(institutions or set())
    n_groups = len(groups or [])
    return {
        "participacion": round(clamp(0.5 * float(employment_rate)
                                    + 0.5 * float(rights_index)), 6),
        "division_trabajo": round(clamp(1.0 - float(employment_rate) * 0.6
                                        - float(rights_index) * 0.2), 6),
        "representacion": round(clamp(n_groups / 8.0 + n_inst / 10.0), 6),
        "year": year,
    }


def gender_movement_multiplier(record) -> float:
    """Menor participación y representación ⇒ movimientos más fuertes."""
    r = record or {}
    participacion = clamp(r.get("participacion", 0.0))
    representacion = clamp(r.get("representacion", 0.0))
    return round(1.0 + GENDER_ANCHOR * (
        (1.0 - participacion) + (1.0 - representacion)), 4)
