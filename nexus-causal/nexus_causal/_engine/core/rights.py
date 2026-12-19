"""Registro de derechos (categoría 55 · DERECHOS HUMANOS).

`rights_index` era un escalar con muchos consumidores pero ninguna de las
dimensiones que nombra el catálogo: universalidad, protección, violaciones
y defensores. Este módulo las deriva de campos que el motor ya calcula,
sin `human_rights_score` ni enum.

Ancla: coeficientes `0.02`/`0.01` del drift de derechos en `m12:105`.
"""
from __future__ import annotations

RIGHTS_ADJUST_RATE = 0.05
RIGHTS_DRIFT_ANCHOR = 0.02


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def rights_registry_targets(rights_index, justice_effectiveness, corruption,
                            institutions, identity_groups, year) -> dict:
    """Cuatro dimensiones derivadas del estado legal y social existente."""
    n_inst = len(institutions or set())
    n_groups = len(identity_groups or [])
    return {
        "universalidad": round(clamp(float(rights_index) * 0.6 + n_inst * 0.05), 6),
        "proteccion": round(clamp(float(justice_effectiveness) * 0.7
                                  + (1.0 - clamp(float(corruption))) * 0.3), 6),
        "violaciones": round(clamp(float(corruption) * 0.6
                                   + (1.0 - float(rights_index)) * 0.4), 6),
        "defensores": round(clamp(n_groups / 8.0 + n_inst / 10.0), 6),
        "year": year,
    }


def update_rights_registry(current, targets, rate=RIGHTS_ADJUST_RATE) -> dict:
    """Inercia por dimensión; devuelve copia."""
    out = dict(current or {})
    for key in ("universalidad", "proteccion", "violaciones", "defensores"):
        target = targets[key]
        value = out.get(key, target)
        out[key] = round(float(value) + (target - float(value)) * rate, 6)
    out["year"] = targets["year"]
    return out


def rights_drift_multiplier(registry) -> float:
    """Defensores y protección amortiguan; violaciones aceleran la erosión."""
    r = registry or {}
    positivo = (clamp(r.get("universalidad", 0.0))
                + clamp(r.get("proteccion", 0.0))
                + clamp(r.get("defensores", 0.0))) / 3.0
    violaciones = clamp(r.get("violaciones", 0.0))
    return round(1.0 + RIGHTS_DRIFT_ANCHOR * (violaciones - positivo), 4)
