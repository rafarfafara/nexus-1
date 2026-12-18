"""
NEXUS-0: Interfaz base de un modulo.

Cada modulo se inicializa una vez y luego avanza en cada tick. Se comunican
solo por SimState (estado compartido) y EventBus (hitos). Sin acoplamiento
directo entre modulos.
"""

from __future__ import annotations
from abc import ABC, abstractmethod

from core.config import Config
from core.events import EventBus
from core.state import SimState


class Module(ABC):
    def __init__(self, config: Config, bus: EventBus):
        self.config = config
        self.bus = bus
        self.name = self.__class__.__name__
        self.ready = False

    @abstractmethod
    def setup(self, state: SimState) -> None:
        """Inicializacion unica. Debe dejar self.ready = True."""

    @abstractmethod
    def tick(self, state: SimState, dt_years: int) -> None:
        """Avanza dt_years. Se llama en cada paso del loop principal."""

    def log(self, msg: str) -> None:
        if self.config.verbose:
            print(f"  · {self.name}: {msg}")
