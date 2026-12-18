"""Causal DAG v1 — enriquecimiento de eventos con procedencia auditable.

Feature flag: NEXUS_CAUSAL_DAG=1. Con el flag apagado, el comportamiento y los hashes
son idénticos a NEXUS-0 v3 (golden byte-idéntico).

Los eventos que ya traen un reporte qsd conservan sus coeficientes originales.
Los demás se marcan explícitamente como `source: reconstructed`: NO se inventa la causa
original, se documenta una reconstrucción determinista a partir del estado observable.
"""
from __future__ import annotations

import hashlib
import os
from typing import Iterable

from core.types import Event
from core.qsd_pressure import take_reports

ENABLED = os.environ.get("NEXUS_CAUSAL_DAG") == "1"


def _event_id(year: int, index: int, event_type: str) -> str:
    raw = f"{year}|{index}|{event_type}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _parents(history: Iterable[Event], year: int, event_type: str, limit: int = 3) -> list[str]:
    """Padres = últimos eventos de tipos distintos anteriores al actual.
    Garantiza anterioridad temporal y aciclicidad por construcción."""
    seen: set[str] = set()
    out: list[str] = []
    for e in reversed(list(history)):
        t = e.type.value
        if t == event_type or t in seen or e.year > year:
            continue
        seen.add(t)
        eid = getattr(e, "event_id", "") or _event_id(e.year, 0, t)
        out.append(eid)
        if len(out) >= limit:
            break
    return out


def enrich(event: Event, history: list[Event], index: int) -> None:
    """Añade los siete campos del DAG. No muta `data` salvo para marcar la procedencia."""
    t = event.type.value
    event.event_id = _event_id(event.year, index, t)
    event.parent_event_ids = _parents(history, event.year, t)

    # Reportes qsd reales calculados en este tick (capturados en pressure()).
    reports = take_reports()
    if reports and isinstance(event.data, dict):
        event.data["qsd_reports"] = reports
    qsd = event.data.get("qsd") if isinstance(event.data, dict) else None
    if qsd is None and reports:
        qsd = max(reports, key=lambda r: len(r.get("factors", {})))
        if isinstance(event.data, dict):
            event.data["qsd"] = qsd
    if isinstance(qsd, dict):
        event.equation = qsd.get("equation", "p=clamp(a_emp*prod(f_i),0,1)")
        event.weights = {
            "a_emp": qsd.get("a", 1.0),
            "composition": qsd.get("composition", "and"),
            "inhibition": qsd.get("inhibition", []),
            "saturation": qsd.get("saturation", 0.0),
            "source": "tick_capture" if (reports or qsd.get("source") == "tick_capture") else "original",
        }
        event.factors = {k: float(v) for k, v in qsd.get("factors", {}).items()}
        event.emerged = bool(qsd.get("emerged", True))
    else:
        numeric = {
            k: max(0.0, min(1.0, float(v)))
            for k, v in (event.data or {}).items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        }
        event.equation = "p=clamp(a_emp*prod(f_i),0,1)"
        event.weights = {"a_emp": 1.0, "composition": "and", "inhibition": [],
                         "saturation": 0.0, "source": "reconstructed"}
        event.factors = numeric
        event.emerged = True

    event.rng_branch = (event.data or {}).get("rng_branch", "setup") or "setup"
