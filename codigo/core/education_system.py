"""Sistema educativo (categoría 22 · EDUCACIÓN).

El motor ya tiene alfabetización por estrato e instituciones con bonus a
investigación, pero no escuelas, currículo, método ni evaluación. Este
módulo crea el sistema con presión qsd canónica y lo conecta a la tasa real
de alfabetización en `m14`. Sin enum ni índice de calidad educativa.

Ancla: `literacy_milestone_step=0.25` (`difficulty.py:115`).
"""
from __future__ import annotations

EDUCATION_ANCHOR = 0.05  # institution_founding_chance (m21 default)


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def _lit(civ):
    d = getattr(civ, "literacy", {}) or {}
    return sum(float(v) for v in d.values()) / max(1, len(d))


def education_targets(civ) -> dict:
    inst = getattr(civ, "institutions", ()) or ()
    lit = _lit(civ)
    derechos = clamp(getattr(civ, "rights_index", 0.0))
    alloc = getattr(civ, "research_allocation", {}) or {}
    dominante = max(alloc, key=alloc.get) if alloc else ""
    return {
        "cobertura": round(clamp(lit * 0.5 + len(inst) * 0.05
                                  + (1.0 - clamp(getattr(civ, "gini", 0.3))) * 0.2), 6),
        "curriculo": "tecnico" if dominante in ("energy", "materials", "communication") else (
            "humanistico" if dominante in ("agriculture", "medicine") else "mixto"),
        "metodo": "dialogico" if derechos >= 0.6 else (
            "memoristico" if derechos < 0.3 else "mixto"),
        "evaluacion": "credencial" if "universidad" in inst else (
            "examen" if "academia" in inst else "continua"),
        "credenciales": round(clamp(float((getattr(civ, "literacy", {}) or {}).get("elite", 0.0))
                                     + len(inst) * 0.04), 6),
    }


def education_pressure(civ):
    inst = len(getattr(civ, "institutions", ()) or ())
    f = {"a": EDUCATION_ANCHOR,
         "f_lit": round(0.3 + 2 * _lit(civ), 6),
         "f_inst": round(0.5 + inst * 0.1, 6),
         "f_derechos": round(0.6 + clamp(getattr(civ, "rights_index", 0.0)), 6)}
    return clamp(EDUCATION_ANCHOR * f["f_lit"] * f["f_inst"] * f["f_derechos"]), f


def education_record(civ, year):
    rec = education_targets(civ)
    rec["year"] = year
    return rec


def education_literacy_multiplier(system) -> float:
    """Cobertura y método abierto aceleran la alfabetización efectiva."""
    s = system or {}
    cobertura = clamp(s.get("cobertura", 0.0))
    metodo = {"memoristico": 1.02, "mixto": 1.06, "dialogico": 1.10}.get(
        s.get("metodo", ""), 1.0)
    return round(1.0 + EDUCATION_ANCHOR * cobertura * metodo, 4)
