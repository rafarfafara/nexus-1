"""Instituciones políticas (categoría 16 · POLÍTICA).

El motor ya tiene facciones, formas de gobierno y revoluciones, pero no
separación de poderes, elecciones ni burocracia. Este módulo crea el
aparato con presión qsd canónica y lo conecta a la guerra civil: más
representación electoral ⇒ el conflicto se canaliza antes de las armas.
Sin enum para el régimen, sin índice de democracia.

Ancla: `faction_formation_threshold=0.5` (`difficulty.py:86`).
"""
from __future__ import annotations

POLITICAL_ANCHOR = 0.05  # institution_founding_chance (m21 default)


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def political_targets(civ, state) -> dict:
    gov = str(getattr(civ, "government", ""))
    inst = len(getattr(civ, "institutions", ()) or ())
    derechos = clamp(getattr(civ, "rights_index", 0.0))
    lit = clamp(sum(float(v) for v in (getattr(civ, "literacy", {}) or {}).values())
                / max(1, len(getattr(civ, "literacy", {}) or {})))
    facciones = [state.factions.get(fid) for fid in getattr(civ, "faction_ids", ()) or ()]
    facciones = [f for f in facciones if f is not None]
    apoyo = max((float(getattr(f, "population_support", 0.0)) for f in facciones), default=0.0)
    return {
        "poderes": "separado" if inst >= 4 else ("parcial" if inst >= 2 else "unificado"),
        "sufragio": round(clamp(derechos * 0.6 + lit * 0.4), 6),
        "burocracia": round(clamp(0.2 + inst * 0.05
                                   + min(0.3, __import__("math").log10(
                                       max(10, getattr(civ, "population", 10))) / 10.0)), 6),
        "representacion": round(clamp(apoyo * 0.7 + len(facciones) * 0.05), 6),
        "forma": gov,
    }


def political_pressure(civ, state):
    inst = len(getattr(civ, "institutions", ()) or ())
    f = {"a": POLITICAL_ANCHOR,
         "f_inst": round(0.4 + inst * 0.1, 6),
         "f_derechos": round(0.5 + clamp(getattr(civ, "rights_index", 0.0)), 6),
         "f_facciones": round(0.6 + 0.1 * len(getattr(civ, "faction_ids", ()) or ()), 6)}
    return clamp(POLITICAL_ANCHOR * f["f_inst"] * f["f_derechos"] * f["f_facciones"]), f


def political_record(civ, state, year):
    rec = political_targets(civ, state)
    rec["year"] = year
    return rec


def civil_war_damping(apparatus) -> float:
    """Sufragio y representación altos reducen la probabilidad de guerra civil."""
    a = apparatus or {}
    sufragio = clamp(a.get("sufragio", 0.0))
    representacion = clamp(a.get("representacion", 0.0))
    poderes = {"separado": 0.05, "parcial": 0.02, "unificado": 0.0}.get(
        a.get("poderes", ""), 0.0)
    return round(max(0.5, 1.0 - 0.3 * sufragio - 0.2 * representacion - poderes), 4)
