"""Aparato de justicia penal (categoría 40 · CRIMEN Y JUSTICIA).

`crime_rate` era un escalar con una ola de crimen que reducía población,
pero no existía policía, prisiones, régimen de penas ni crimen organizado.
Este módulo crea el aparato con presión qsd canónica, fork propio y un
lector que reduce el daño real de la ola. Sin enum ni índice compuesto.

Ancla: `crime_wave_chance=0.15` (`difficulty.py:103`).
"""
from __future__ import annotations

JUSTICE_ANCHOR = 0.15


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def justice_targets(civ) -> dict:
    """Estructura derivada de campos que el motor ya actualiza."""
    justicia = clamp(getattr(civ, "justice_effectiveness", 0.0))
    crimen = clamp(getattr(civ, "crime_rate", 0.0))
    derechos = clamp(getattr(civ, "rights_index", 0.0))
    corrupcion = clamp(getattr(civ, "corruption", 0.0))
    gini = clamp(getattr(civ, "gini", 0.0))
    inst = len(getattr(civ, "institutions", ()) or ())
    return {
        "cobertura": round(clamp(justicia * 0.5 + inst * 0.05
                                  + (1.0 - corrupcion) * 0.2), 6),
        "encarcelamiento": round(clamp(crimen * 0.7 + justicia * 0.3), 6),
        "organizado": round(clamp(crimen * 0.4 + corrupcion * 0.4 + gini * 0.2), 6),
        "penas": "restaurativa" if derechos >= 0.6 else (
            "retributiva" if derechos < 0.3 else "mixta"),
    }


def justice_pressure(civ):
    """p = clamp(a × ∏f_i), con coeficientes reportables."""
    f = {
        "a": JUSTICE_ANCHOR,
        "f_crimen": round(0.3 + 2.0 * clamp(getattr(civ, "crime_rate", 0.0)), 6),
        "f_justicia": round(0.5 + clamp(getattr(civ, "justice_effectiveness", 0.0)), 6),
        "f_inst": round(0.8 + 0.05 * len(getattr(civ, "institutions", ()) or ()), 6),
    }
    return clamp(JUSTICE_ANCHOR * f["f_crimen"] * f["f_justicia"] * f["f_inst"]), f


def justice_record(civ, year) -> dict:
    rec = justice_targets(civ)
    rec["year"] = year
    return rec


def justice_damping(apparatus) -> float:
    """Cobertura policial alta y penas restaurativas reducen el daño."""
    a = apparatus or {}
    cobertura = clamp(a.get("cobertura", 0.0))
    penas = {"retributiva": 0.9, "mixta": 1.0, "restaurativa": 1.1}.get(
        a.get("penas", ""), 1.0)
    return round(max(0.3, 1.0 - JUSTICE_ANCHOR * cobertura * penas), 4)
