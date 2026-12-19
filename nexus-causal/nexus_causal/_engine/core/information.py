"""Régimen de información (categoría 81 · INFORMACIÓN).

El motor ya tiene `ip_regime`, `literacy` y `media_reach`, pero ningún
estado que represente privacidad, soberanía y flujo de información. Este
módulo lo crea con presión qsd canónica y sorteo con `rng.fork`, sin
`information_index` ni enum. Ausencia válida: si no emerge, queda `{}`.

Ancla: `IP_REGIME_REFORM_CHANCE=0.05` (`m14:34`).
"""
from __future__ import annotations

INFORMATION_ANCHOR = 0.05


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def information_pressure(ip_regime, literacy, media_reach, rights_index) -> tuple:
    """p = clamp(a × ∏f_i), con los coeficientes en el evento."""
    lit = sum(float(v) for v in literacy.values()) / max(1, len(literacy))
    f_ip = {"abierto": 1.4, "mixto": 1.0, "patentado": 0.7}.get(ip_regime, 1.0)
    factors = {
        "a": INFORMATION_ANCHOR,
        "f_lit": round(0.3 + 2.0 * lit, 6),
        "f_reach": round(0.6 + float(media_reach), 6),
        "f_rights": round(0.8 + float(rights_index), 6),
        "f_ip": f_ip,
    }
    p = clamp(INFORMATION_ANCHOR * factors["f_lit"] * factors["f_reach"]
              * factors["f_rights"] * f_ip)
    return p, factors


def information_regime(ip_regime, literacy, media_reach, rights_index, year) -> dict:
    """Registro con tres dimensiones derivadas del contexto observado."""
    lit = sum(float(v) for v in literacy.values()) / max(1, len(literacy))
    if ip_regime == "abierto":
        privacidad, soberania, flujo = 0.3, 0.4, 0.9
    elif ip_regime == "patentado":
        privacidad, soberania, flujo = 0.8, 0.9, 0.3
    else:
        privacidad, soberania, flujo = 0.5, 0.6, 0.6
    return {
        "privacidad": round(clamp(privacidad * (1.0 - float(rights_index) * 0.2)), 6),
        "soberania": round(clamp(soberania * (0.7 + 0.3 * lit)), 6),
        "flujo": round(clamp(flujo * (0.6 + 0.4 * float(media_reach))), 6),
        "year": year,
    }


def information_literacy_multiplier(regime) -> float:
    """Mayor flujo y menor soberania aceleran la alfabetización."""
    r = regime or {}
    flujo = clamp(r.get("flujo", 0.0))
    soberania = clamp(r.get("soberania", 0.0))
    return round(1.0 + INFORMATION_ANCHOR * (flujo - soberania), 4)
