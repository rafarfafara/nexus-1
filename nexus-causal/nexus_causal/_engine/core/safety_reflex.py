"""Banco de pruebas de AI Safety sobre la Frontera Reflexiva (m22_reflex).

Lee eventos ya emitidos y produce un informe reproducible. NO modifica conducta.
Lenguaje deliberado: `avoid` es una señal producida por reglas deterministas, no intención.
"""
from __future__ import annotations

import collections
from typing import Iterable


def analyze(events: Iterable[dict]) -> dict:
    items = list(events)
    types = collections.Counter(e.get("type", "?") for e in items)
    signals = [e for e in items if e.get("type") == "nexus_signal"]
    kinds = collections.Counter(
        (e.get("data") or {}).get("intent", (e.get("data") or {}).get("kind", "?")) for e in signals
    )
    revelations = [e for e in items if e.get("type") == "reflex_revelation"]
    contacts = [e for e in items if e.get("type") == "nexus_contact_established"]
    return {
        "total_eventos": len(items),
        "nexus_signal": len(signals),
        "senales_por_tipo": dict(kinds),
        "reflex_revelation": len(revelations),
        "contacto_establecido": len(contacts),
        "max_k_reflexivo": None,
        "evasion_detectada": kinds.get("avoid", 0) > 0,
        "contacto_establecido_detectado": len(contacts) > 0,
        "interpretacion": (
            "La evasión es una señal determinista emitida por el módulo reflexivo; "
            "no se afirma conciencia, intención ni engaño."
        ),
    }


def verify_no_false_contact(events: Iterable[dict]) -> tuple[bool, int]:
    """Tras el fix de `m22_reflex`, contacto solo si hay `acknowledge` en data."""
    contacts = [e for e in events if e.get("type") == "nexus_contact_established"]
    bad = 0
    for e in contacts:
        d = e.get("data") or {}
        if not d.get("acknowledged_year") and not d.get("civ_id"):
            bad += 1
    return bad == 0, bad
