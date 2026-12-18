"""Gramática composicional abierta (prototipo) — hitos 13/14 de NEXUS-1.

Flag: NEXUS_OPEN_GRAMMAR=1. Con flag OFF el motor es idéntico a v3.

NO reemplaza todavía las listas cerradas del motor: ofrece una ruta paralela que
puede ensamblar instituciones/creencias/tecnologías a partir de reglas primitivas
y medir novedad ESTRUCTURAL (no por renombrado).
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import Iterable

ENABLED = os.environ.get("NEXUS_OPEN_GRAMMAR") == "1"

# Reglas primitivas: verbos mínimos, sin "construir institución" como verbo de alto nivel.
PRIMITIVES = (
    "recognize",   # reconocer estatus
    "possess",     # poseer recurso
    "exchange",    # intercambiar
    "sanction",    # sancionar desvío
    "delegate",    # delegar decisión
    "accumulate",  # acumular excedente
    "transmit",    # transmitir a descendientes / otros
)

# Vocabularios cerrados vigentes (legacy), que el modo abierto debe poder sustituir.
LEGACY_BELIEFS = ("auto", "rule", "chaos", "animism", "monotheism")
LEGACY_GOVERNMENTS = ("tribe", "chiefdom", "monarchy", "republic")
LEGACY_TECHS = ("agriculture", "materials", "communication", "medicine", "energy", "transport", "information")


@dataclass(frozen=True)
class Assembled:
    rule_ids: tuple[str, ...]
    relation: str               # and | or | inhib
    structural_hash: str        # NO incluye etiquetas legibles
    label: str                  # nombre legible, NO cuenta para novedad

    @property
    def structure(self) -> tuple[str, ...]:
        return self.rule_ids + (self.relation,)


def structural_hash(rule_ids: Iterable[str], relation: str) -> str:
    """Hash de la ESTRUCTURA: cambia si cambian reglas o relación, no si cambia el nombre."""
    raw = "|".join(list(rule_ids) + [relation]).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def assemble(rng, budget: int = 3) -> list[Assembled]:
    """Ensambla hasta `budget` combinaciones nuevas usando el RNG derivado de cada tick."""
    out: list[Assembled] = []
    for _ in range(budget):
        n = rng.randint(2, 4)
        chosen = tuple(sorted({PRIMITIVES[rng.randint(0, len(PRIMITIVES) - 1)] for _ in range(n)}))
        relation = ("and", "or", "inhib")[rng.randint(0, 2)]
        label = "-".join(chosen)
        out.append(Assembled(chosen, relation, structural_hash(chosen, relation), label))
    return out


def novelty_rate(assemblies: Iterable[Assembled]) -> tuple[float, int, int]:
    items = list(assemblies)
    if not items:
        return 0.0, 0, 0
    unique = len({a.structural_hash for a in items})
    return unique / len(items), unique, len(items)


def novelty_is_structural() -> bool:
    """Renombrar una ensambladura NO debe cambiar su contribución a la novedad."""
    a = Assembled(("exchange", "sanction"), "and", structural_hash(("exchange", "sanction"), "and"), "gremio")
    b = Assembled(("exchange", "sanction"), "and", structural_hash(("exchange", "sanction"), "and"), "cofradia")
    return a.structural_hash == b.structural_hash and a.structure == b.structure
