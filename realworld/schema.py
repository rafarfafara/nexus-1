"""Esquema de ingesta del Modo Mundo Real. Aislado del motor; sin datos reales cargados."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Observation:
    variable: str
    valor: float
    unidad: str
    fecha: date
    fuente: str
    licencia: str
    confianza: float = 1.0

    def valida(self) -> bool:
        return bool(self.fuente and self.licencia and 0.0 <= self.confianza <= 1.0)


@dataclass
class WorldState:
    observaciones: list[Observation] = field(default_factory=list)
    paso: str = "mes"   # "dia" | "mes"; nunca "año" en este modo

    def agregar(self, o: Observation) -> None:
        if not o.valida():
            raise ValueError("observación sin procedencia verificable")
        self.observaciones.append(o)

    def resumen(self) -> dict:
        return {
            "paso": self.paso,
            "observaciones": len(self.observaciones),
            "variables": sorted({o.variable for o in self.observaciones}),
            "fuentes": sorted({o.fuente for o in self.observaciones}),
        }
