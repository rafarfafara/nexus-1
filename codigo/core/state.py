"""
NEXUS-0: Estado global de la simulacion.

Es el unico objeto que los modulos comparten y mutan. El motor lo pasa de
modulo en modulo. Incluye el Rng determinista y los contadores de ID.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from core.rng import Rng
from core.types import (
    World, Atmosphere, Climate,
    Agent, Species, Civilization, Language, Belief, Technology, Figure,
)
from core.geography import Territory, Planet
from core.economy import Currency, MarketState, TradeAgreement
from core.dynasty import Ruler, Faction
from core.diplomacy import Relationship, CivMemory, Conflict
from core.ai_entity import AIEntity
from core.security import CyberConflict


@dataclass
class SimState:
    """Estado mutable compartido por todos los modulos."""
    rng: Rng
    year: int = 0

    # Mundo fisico
    world: Optional[World] = None
    atmosphere: Optional[Atmosphere] = None
    climate: Optional[Climate] = None

    # Entidades vivas (indexadas por id)
    agents: dict[int, Agent] = field(default_factory=dict)
    species: dict[int, Species] = field(default_factory=dict)
    civilizations: dict[int, Civilization] = field(default_factory=dict)
    languages: dict[int, Language] = field(default_factory=dict)
    beliefs: dict[int, Belief] = field(default_factory=dict)
    technologies: dict[int, Technology] = field(default_factory=dict)
    figures: dict[int, Figure] = field(default_factory=dict)

    # -- v2: economia, territorio, diplomacia, dinastias --
    planets: dict[str, Planet] = field(default_factory=dict)
    territory: Territory = field(default_factory=Territory)
    currencies: dict[int, Currency] = field(default_factory=dict)
    market: MarketState = field(default_factory=MarketState)
    trade_agreements: dict[int, TradeAgreement] = field(default_factory=dict)
    relationships: dict[tuple, Relationship] = field(default_factory=dict)
    civ_memories: dict[int, CivMemory] = field(default_factory=dict)
    conflicts: dict[int, Conflict] = field(default_factory=dict)
    active_conflict_ids: set[int] = field(default_factory=set)
    rulers: dict[int, Ruler] = field(default_factory=dict)
    factions: dict[int, Faction] = field(default_factory=dict)

    # -- Estrato 8: IA como actor propio (core/ai_entity.py) --
    ai_entities: dict[int, AIEntity] = field(default_factory=dict)

    # -- Estrato 7: Ciberguerra (core/security.py) --
    cyber_conflicts: dict[int, CyberConflict] = field(default_factory=dict)

    # -- Estrato 10: Historia y reflexividad (core/history.py) --
    era_log: list = field(default_factory=list)

    # -- Estrato 11: Memoria (core/memory_engine.py, modules/m20_memory.py) --
    # Las tres capas (popular/oficial/mito) + monumentos + métricas de
    # emergencia, por civilización.
    memory_archives: dict = field(default_factory=dict)  # civ_id -> MemoryArchive
    # Fase C (IX): archivos que sobreviven al colapso de su civilizacion.
    eternal_archives: dict = field(default_factory=dict)  # civ_id -> record
    # Fase D: rastro de intervenciones del Observador (via A al XI).
    intervention_log: list = field(default_factory=list)
    # Fase D: contacto bilateral (civ_id -> dict con estado y propuestas).
    nexus_contact: dict = field(default_factory=dict)
    belief_archives: dict = field(default_factory=dict)  # civ_id -> BeliefArchive (Estrato 21)
    sustainability_archives: dict = field(default_factory=dict)  # civ_id -> lecturas de pilares (sin indice)
    philosophy_archives: dict = field(default_factory=dict)  # civ_id -> articulaciones de worldview
    ledger_archives: dict = field(default_factory=dict)      # civ_id -> registros distribuidos (modo/auditorias)
    shared_worlds: dict = field(default_factory=dict)        # id -> entorno compartido (mode/governance/participants)
    # NEXUS-1 (flags NEXUS_POWER_VECTOR / NEXUS_META_QSD): archivos estructurales.
    institutional_archives: dict = field(default_factory=dict)  # civ_id -> vector/grafo/historial
    institutional_registry: dict = field(default_factory=dict)  # hash -> primera vez
    meta_qsd_archives: dict = field(default_factory=dict)       # civ_id -> genoma de reglas

    # Clima / catastrofe global
    co2_ppm: float = 400.0
    global_temperature_anomaly: float = 0.0
    radiative_adaptation_until: int = 0
    radiative_adaptation_mutation_mult: float = 1.0

    # Contadores de ID (privados, via next_id)
    _counters: dict[str, int] = field(default_factory=dict)

    # Indices de "vivos", mantenidos incrementalmente (agregar al crear,
    # sacar al extinguir/colapsar). Bug de rendimiento real detectado en
    # una corrida de 100M+ años: sin esto, living_species()/
    # living_civilizations() y el recuento de poblacion recorrian TODO el
    # diccionario historico (incluidas entidades muertas hace eones) cada
    # vez que se llamaban — costo O(total_creado_alguna_vez), no O(vivos).
    # Con miles de especies acumuladas el costo por año simulado crecia sin
    # techo (~cuadratico en el total de años), explicando por que el motor
    # se iba frenando: 44M años tardaron a ~192K años/seg, muy por debajo
    # de los ~476K años/seg medidos en los primeros 5M.
    alive_species_ids: set[int] = field(default_factory=set)
    alive_civilization_ids: set[int] = field(default_factory=set)

    # Estadisticas acumuladas
    total_species: int = 0
    total_extinctions: int = 0
    total_civilizations: int = 0
    # Compatibilidad: indice de desarrollo (ex compuesto). NO es Kardashev.
    kardashev: float = 0.0
    # Fase A: escalas separadas. Reflexivo se implementa en Fase B/C/D.
    kardashev_energy: float = 0.0
    kardashev_reflexive: float = 0.0

    def next_id(self, kind: str) -> int:
        """Devuelve un id unico y creciente para un tipo de entidad."""
        n = self._counters.get(kind, 0) + 1
        self._counters[kind] = n
        return n

    # Helpers de consulta -------------------------------------------------

    def living_species(self) -> list[Species]:
        return [self.species[i] for i in self.alive_species_ids]

    def living_civilizations(self) -> list[Civilization]:
        return [self.civilizations[i] for i in self.alive_civilization_ids]

    def get_relationship(self, civ_a: int, civ_b: int) -> "Relationship":
        """Relacion PERMANENTE entre un par de civs (nunca se borra)."""
        from core.diplomacy import relationship_key, Relationship
        key = relationship_key(civ_a, civ_b)
        rel = self.relationships.get(key)
        if rel is None:
            rel = Relationship(civ_a=key[0], civ_b=key[1], since_year=self.year)
            self.relationships[key] = rel
        return rel

    def get_memory(self, civ_id: int) -> "CivMemory":
        mem = self.civ_memories.get(civ_id)
        if mem is None:
            mem = CivMemory(civ_id=civ_id)
            self.civ_memories[civ_id] = mem
        return mem
