"""Economía de la experiencia (categoría 96 · ECONOMÍA DE LA EXPERIENCIA).

El motor ya produce `cultural_output` (arte/moda/deporte/ocio) y un sector
terciario, pero nunca mide cuánto del valor cultural proviene de experiencias
frente a bienes. Este módulo crea ese registro con presión qsd canónica y
sorteo con `rng.fork`. No modela "diseño de experiencia", "críticas" ni
credenciales: las deja como D0 explícito.

Ancla: `institution_founding_chance=0.05` (`difficulty.py:109`).
"""
from __future__ import annotations

EXPERIENCE_ANCHOR = 0.05


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def experience_pressure(cultural_output, terciario, media_reach, culture_value) -> tuple:
    """p = clamp(a × ∏f_i), con coeficientes reportables."""
    output = cultural_output or {}
    ocio = clamp(float(output.get("ocio", 0.0)))
    arte = clamp(float(output.get("arte", 0.0)))
    factors = {
        "a": EXPERIENCE_ANCHOR,
        "f_ocio": round(0.3 + 2.0 * ocio, 6),
        "f_terciario": round(0.6 + float(terciario), 6),
        "f_media": round(0.6 + float(media_reach), 6),
        "f_cultura": round(0.8 + clamp(float(culture_value)), 6),
        "f_arte": round(0.9 + arte, 6),
    }
    p = clamp(EXPERIENCE_ANCHOR * factors["f_ocio"] * factors["f_terciario"]
              * factors["f_media"] * factors["f_cultura"] * factors["f_arte"])
    return p, factors


def experience_record(cultural_output, terciario, media_reach, year) -> dict:
    """Tres dimensiones derivadas del output cultural observado."""
    output = cultural_output or {}
    return {
        "peso_experiencia": round(clamp(
            0.4 * clamp(output.get("ocio", 0.0))
            + 0.3 * clamp(output.get("deporte", 0.0))
            + 0.3 * clamp(float(terciario))), 6),
        "diversidad": round(sum(1 for v in output.values()
                                if float(v) > 0.1) / max(1, len(output)), 6),
        "acceso": round(clamp(0.5 * float(media_reach)
                              + 0.5 * clamp(output.get("arte", 0.0))), 6),
        "year": year,
    }


def experience_culture_multiplier(record) -> float:
    """Más peso de experiencia y diversidad ⇒ más valor cultural."""
    r = record or {}
    return round(1.0 + EXPERIENCE_ANCHOR * (
        clamp(r.get("peso_experiencia", 0.0))
        + clamp(r.get("diversidad", 0.0))), 4)
