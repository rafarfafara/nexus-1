"""Economía de la atención (categoría 95 · ECONOMÍA DE LA ATENCIÓN).

`media_reach` era un escalar: medía alcance, no captura, saturación ni
resistencia. Este módulo deriva esas tres dimensiones de campos que el
motor ya calcula, sin `attention_index` ni enum.

Ancla: `propaganda_campaign_chance≈0.10` (`difficulty.py:121`).
"""
from __future__ import annotations

ATTENTION_ADJUST_RATE = 0.05
ATTENTION_RESISTANCE_ANCHOR = 0.10


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def attention_targets(media_reach, literacy, ai_level, year) -> dict:
    """Captura, saturación y resistencia derivadas del alcance y del saber."""
    lit = sum(float(v) for v in literacy.values()) / max(1, len(literacy))
    return {
        "captura": round(clamp(float(media_reach) * (0.7 + 0.3 * lit)), 6),
        "saturacion": round(clamp(float(media_reach) * 0.6 + float(ai_level) * 0.4), 6),
        "resistencia": round(clamp(lit * 0.7 + (1.0 - float(media_reach)) * 0.3), 6),
        "year": year,
    }


def update_attention_economy(current, targets, rate=ATTENTION_ADJUST_RATE) -> dict:
    """Inercia por dimensión; devuelve copia."""
    out = dict(current or {})
    for key in ("captura", "saturacion", "resistencia"):
        target = targets[key]
        value = out.get(key, target)
        out[key] = round(float(value) + (target - float(value)) * rate, 6)
    out["year"] = targets["year"]
    return out


def attention_susceptibility_multiplier(economy) -> float:
    """Más resistencia y menos captura ⇒ menor susceptibilidad."""
    e = economy or {}
    resistencia = clamp(e.get("resistencia", 0.0))
    captura = clamp(e.get("captura", 0.0))
    return round(max(0.5, 1.0 - ATTENTION_RESISTANCE_ANCHOR * (
        resistencia - captura)), 4)
