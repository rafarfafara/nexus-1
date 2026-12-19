"""
NEXUS 0: Bus de eventos.

Los modulos publican hitos (una especie surge, una civilizacion colapsa).
Cualquier modulo puede suscribirse para reaccionar. La lista completa de
eventos ES la historia emergente del mundo.
"""

from __future__ import annotations
import json
from typing import Callable

from core.types import Event, EventType
from core import causal_dag


class EventBus:
    def __init__(self, verbose: bool = True):
        self.log: list[Event] = []
        self._subs: dict[EventType, list[Callable[[Event], None]]] = {}
        self._counts: dict[str, int] = {}  # Cache event counts for O(1) summary()
        self.verbose = verbose

    def on(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        self._subs.setdefault(event_type, []).append(callback)

    def emit(self, event: Event) -> None:
        # Causal DAG v1 (flag OFF por defecto): enriquecer antes de archivar.
        if causal_dag.ENABLED:
            causal_dag.enrich(event, self.log, len(self.log))
        self.log.append(event)
        evt_key = event.type.value
        self._counts[evt_key] = self._counts.get(evt_key, 0) + 1

        if self.verbose:
            print(f"[{event.year:>15,}] {event.type.value:<22} {event.description}")
        for cb in self._subs.get(event.type, []):
            try:
                cb(event)
            except Exception as e:  # un callback roto no debe frenar la sim
                print(f"  ! callback error en {event.type.value}: {e}")

    def of_type(self, event_type: EventType) -> list[Event]:
        # Optimized: iterate with index for better CPU cache locality
        result = []
        evt_type_val = event_type
        for i in range(len(self.log)):
            if self.log[i].type == evt_type_val:
                result.append(self.log[i])
        return result

    def summary(self) -> dict[str, int]:
        return self._counts.copy()  # O(1) instead of O(n)

    def export_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump([e.to_dict() for e in self.log], f, indent=2, ensure_ascii=False)
