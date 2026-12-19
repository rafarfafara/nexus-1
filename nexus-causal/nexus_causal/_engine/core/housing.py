"""Estructura interna del mercado habitacional (categoría 73 · VIVIENDA).

`civ.housing_stress` ya era un escalar con inercia y un efecto real
(crisis habitacional, `m15`). Este módulo le da la estructura que el
catálogo nombra: demanda, oferta, accesibilidad y tenencia, derivadas de
los mismos insumos que el escalar, sin `housing_quality_index` ni enum.

Anclas: `HOUSING_ADJUST_RATE=0.05` (`m15:30`) y
`housing_crisis_chance≈0.15` (`difficulty.py:106`).
"""
from __future__ import annotations

import math

HOUSING_ADJUST_RATE = 0.05
HOUSING_CRISIS_ANCHOR = 0.15


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(x)))


def housing_market_targets(gini, population, employment_rate, sectors,
                           rights_index, year) -> dict:
    """Targets del mercado a partir de campos que el motor ya calcula."""
    demanda = min(1.0, math.log10(max(10, population)) / 6.0)
    oferta = clamp(float((sectors or {}).get("terciario", 0.08)) / 0.45)
    accesibilidad = clamp(float(employment_rate) * (1.0 - clamp(float(gini) - 0.4)))
    if float(rights_index) >= 0.6:
        tenencia = "colectiva"
    elif float(gini) >= 0.55:
        tenencia = "concentrada"
    else:
        tenencia = "mixta"
    return {
        "demanda": round(demanda, 6),
        "oferta": round(oferta, 6),
        "accesibilidad": round(accesibilidad, 6),
        "tenencia": tenencia,
        "year": year,
    }


def update_housing_market(market: dict, targets: dict, rate=HOUSING_ADJUST_RATE) -> dict:
    """Actualiza con la misma inercia del escalar. Devuelve copia."""
    out = dict(market or {})
    for key in ("demanda", "oferta", "accesibilidad"):
        target = targets[key]
        current = out.get(key, target)
        out[key] = round(float(current) + (target - float(current)) * rate, 6)
    out["tenencia"] = targets["tenencia"]
    out["year"] = targets["year"]
    return out


def housing_crisis_multiplier(market: dict) -> float:
    """Desequilibrio oferta/demanda y baja accesibilidad ⇒ más crisis."""
    m = market or {}
    presion = clamp(float(m.get("demanda", 0.0)) - float(m.get("oferta", 0.0)))
    acceso = clamp(float(m.get("accesibilidad", 0.5)))
    return round(1.0 + HOUSING_CRISIS_ANCHOR * presion * (1.0 - acceso), 4)
