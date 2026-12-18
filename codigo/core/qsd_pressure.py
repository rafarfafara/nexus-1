"""
QSD como cálculo de posibilidad — sustrato de emergencia del Fenotipo V2.

Forma canónica: p = clamp(a_emp × ∏ f_i(v_i), 0, 1)
Todos los factores v_i son adimensionales y se derivan del estado real.
Ninguna función usa RNG global: el sorteo correspondiente se hace afuera,
con state.rng.fork(salt=...).

Este archivo es NUEVO: no es importado por el motor actual, así que no altera
ninguna corrida en marcha. Se integrará cuando terminen.
"""
from __future__ import annotations
import os
from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

# Captura de coeficientes en el tick para NEXUS-CausalBench (flag NEXUS_CAUSAL_DAG=1).
# Con el flag apagado NO se ejecuta nada de esto: el motor es byte-idéntico al v3.
_CAPTURE_ENABLED = os.environ.get("NEXUS_CAUSAL_DAG") == "1"
_CAPTURE: deque = deque(maxlen=256)
_COUNT = [0]   # último seq emitido
_TAKEN = [0]   # último seq consumido por take_reports()


def take_reports() -> list[dict]:
    """Devuelve y consume los reportes capturados desde la última llamada."""
    out = [r for r in _CAPTURE if r["seq"] > _TAKEN[0]]
    if out:
        _TAKEN[0] = out[-1]["seq"]
    return out


def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def compose_and(factors: Iterable[float]) -> float:
    """Todas las condiciones deben darse."""
    out = 1.0
    for f in factors:
        out *= clamp(f)
    return out


def compose_or(factors: Iterable[float]) -> float:
    """Cualquiera basta."""
    out = 1.0
    for f in factors:
        out *= (1.0 - clamp(f))
    return 1.0 - out


def compose_inhib(factor: float) -> float:
    """Un factor frena."""
    return 1.0 - clamp(factor)


def compose_saturation(prod: float, s: float) -> float:
    """Umbral blando: nunca pasa de 1."""
    return min(1.0, clamp(prod) + max(0.0, s))


@dataclass
class QsdState:
    """Memoria de una presión entre ticks."""
    prev: dict[str, float] = field(default_factory=dict)
    integral: dict[str, float] = field(default_factory=dict)

    def copy(self) -> "QsdState":
        return QsdState(dict(self.prev), dict(self.integral))


def pressure(
    a_emp: float,
    factors: dict[str, float],
    *,
    composition: str = "and",
    inhibition: tuple[str, ...] = (),
    saturation: float = 0.0,
    state: QsdState | None = None,
    dt: float = 1.0,
    mode: str = "instant",
    alpha: float = 0.5,
) -> dict:
    """Evalúa una presión y devuelve el reporte completo.

    Modos:
      instant: usa los valores actuales.
      accum:   integra cada factor en `state.integral`.
      trigger: usa la derivada respecto del valor anterior.
      history: suaviza con histeresis.

    El reporte incluye TODO lo necesario para auditar por qué emergió (o no).
    """
    st = state if state is not None else QsdState()
    effective: dict[str, float] = {}
    for name, raw in factors.items():
        v = clamp(float(raw))
        if mode == "history":
            prev = st.prev.get(name, v)
            v = clamp(alpha * prev + (1.0 - alpha) * v)
        elif mode == "accum":
            acc = st.integral.get(name, 0.0) + v * dt
            st.integral[name] = acc
            v = clamp(acc)
        elif mode == "trigger":
            prev = st.prev.get(name, v)
            v = clamp(abs(v - prev))
        st.prev[name] = clamp(float(raw))
        effective[name] = v

    vals = [effective[k] for k in effective if k not in inhibition]
    if composition == "or":
        prod = compose_or(vals)
    elif composition == "and":
        prod = compose_and(vals)
    else:
        raise ValueError("composición desconocida: %s" % composition)

    for k in inhibition:
        if k in effective:
            prod *= compose_inhib(effective[k])
    prod = clamp(prod)
    p = compose_saturation(max(0.0, float(a_emp)) * prod, saturation)

    report = {
        "a": float(a_emp),
        "p": round(p, 10),
        "factors": {k: round(v, 10) for k, v in effective.items()},
        "composition": composition,
        "inhibition": list(inhibition),
        "saturation": float(saturation),
        "mode": mode,
        "alpha": float(alpha),
        "dt": float(dt),
        "emerged": p >= 0.5,
        "state": st,
    }
    if _CAPTURE_ENABLED:
        _COUNT[0] += 1
        saved = {k: v for k, v in report.items() if k != "state"}
        saved["seq"] = _COUNT[0]
        _CAPTURE.append(saved)
    return report


def report_dict(report: dict) -> dict:
    """Versión serializable del reporte (sin el objeto de estado)."""
    return {k: v for k, v in report.items() if k != "state"}
