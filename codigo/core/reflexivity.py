"""
Reflexividad sin sujeto ni cerebro — Fenotipo V2.

Un sistema tiene "modelo" si puede predecir su entorno. La anomalía es
sorpresa estadística. La detección del observador es qsd sobre modelo +
anomalía + memoria + integración, por cualquier modalidad. La respuesta es un
str abierto, no un enum fijo.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib
import math
from collections import Counter
from core.qsd_pressure import pressure, report_dict, clamp

# Respuestas observadas o concebibles. Abiertas: no se fuerza ninguna.
RESPONSES = ("avoid", "mimic", "signal", "attack", "merge", "hide", "accept")


def build_model(observations: list[str]) -> dict:
    """Modelo predictivo mínimo: conteo de transiciones y baseline."""
    counts = Counter(observations)
    transitions: dict[str, Counter] = {}
    for a, b in zip(observations, observations[1:]):
        transitions.setdefault(a, Counter())[b] += 1
    total = max(1, sum(counts.values()))
    return {
        "baseline": {k: v / total for k, v in counts.items()},
        "transitions": transitions,
        "n": len(observations),
    }


def surprise(model: dict, observation: str, previous: str | None = None) -> float:
    """Sorpresa en nats. Nunca infinita: se usa un piso."""
    floor = 1e-6
    if previous is not None and previous in model["transitions"]:
        cnt = model["transitions"][previous]
        tot = max(1, sum(cnt.values()))
        p = (cnt.get(observation, 0) + 0.1) / (tot + 0.1 * max(1, len(model["baseline"])))
    else:
        p = model["baseline"].get(observation, 0.0)
    return -math.log(max(p, floor))


def detection_pressure(model: dict, observation: str, *, previous: str | None = None,
                       memory: float = 0.5, integration: float = 0.5) -> dict:
    """¿La anomalía cruza el umbral de revelación?"""
    s = surprise(model, observation, previous)
    f_anom = clamp(s / math.log(max(2, model.get("n", 2))))
    rep = pressure(0.68, {
        "anomalia": f_anom,
        "modelo": clamp(model.get("n", 0) / 20.0),
        "memoria": clamp(memory),
        "integracion": clamp(integration),
    }, composition="and", mode="history", alpha=0.5)
    rep["surprise_nats"] = round(s, 6)
    return rep


def choose_response(rep: dict, rng, salt: str = "") -> str:
    """Respuesta qsd con fork. `mode` es abierto: se infiere de la presión."""
    if not rep["emerged"]:
        return "none"
    available = list(RESPONSES)
    idx = getattr(rng, "randint", lambda a, b: 0)(0, len(available) - 1)
    return available[idx]


def revelation_event(rep: dict, response: str, substrate: str = "unknown") -> dict:
    """Evento serializable con coeficientes completos."""
    return {
        "type": "reflex_revelation",
        "mode": substrate,
        "response": response,
        "coeffs": report_dict(rep),
        "signature": hashlib.sha256(repr(report_dict(rep)).encode("utf-8")).hexdigest()[:16],
    }
