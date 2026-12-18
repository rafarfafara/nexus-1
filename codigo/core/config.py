"""
NEXUS-0: Configuracion.

Carga config.toml con tomllib (stdlib, sin dependencias). Cada seccion es
un dataclass plano. Los valores "qsd" (que se defina) se resuelven en los
modulos: el sistema elige segun probabilidades.
"""

from __future__ import annotations
from dataclasses import dataclass, field, fields
import os

try:
    import tomllib
except ImportError:
    import tomli as tomllib


@dataclass
class WorldCfg:
    seed: int = 42
    radius_km: float = 6371.0
    num_plates: int = 14
    ocean_fraction: float = 0.70
    star_age_ga: float = 5.0


@dataclass
class AtmosphereCfg:
    n2_pct: float = 78.0
    o2_pct: float = 21.0
    co2_ppm: float = 400.0
    pressure_kpa: float = 101.3


@dataclass
class LifeCfg:
    initial_population: int = 100_000_000
    origin: str = "ocean_deep"        # ocean_deep | hydrothermal | mantle
    metabolism: str = "qsd"


@dataclass
class EvolutionCfg:
    mutation_rate_pct: float = 0.1
    speciation_threshold: int = 80    # bits de Hamming
    extinction_every_my: int = 100    # cada X millones de años
    extinction_severity_pct: float = 75.0


@dataclass
class CivilizationCfg:
    tech_speed: str = "normal"        # fast | normal | slow | qsd
    war_probability_pct: float = 50.0
    dominant_belief: str = "qsd"
    dominant_government: str = "qsd"


@dataclass
class ObserverCfg:
    """Fase 8 ("Modo Genesis" post-mortem): Modo Observador. El operador
    puede intervenir una corrida ya en marcha de dos formas (definidas
    por el operador, no un default arbitrario): intervenciones
    pre-programadas por config ([[observer.intervention]] en el TOML,
    cargadas una vez al arrancar) y un archivo de comandos que el motor
    chequea periodicamente durante el loop principal (funciona con
    corridas largas desatendidas en background, sin parar el proceso)."""
    commands_file: str = "./observer_commands.json"
    check_every_years: int = 1_000


@dataclass
class Config:
    # Control del motor
    max_years: int = 4_000_000_000
    year_step: int = 100              # granularidad del loop
    snapshot_every: int = 500_000
    stop_at: int = 0                  # 0 = correr hasta max_years
    verbose: bool = True
    save_dir: str = "./data"
    difficulty: str = "qsd"           # easy | realistic | hard | qsd

    # Sub-configuraciones
    world: WorldCfg = field(default_factory=WorldCfg)
    atmosphere: AtmosphereCfg = field(default_factory=AtmosphereCfg)
    life: LifeCfg = field(default_factory=LifeCfg)
    evolution: EvolutionCfg = field(default_factory=EvolutionCfg)
    civilization: CivilizationCfg = field(default_factory=CivilizationCfg)
    observer: ObserverCfg = field(default_factory=ObserverCfg)

    # Intervenciones pre-programadas ([[observer.intervention]] en el
    # TOML) -- lista de dicts libres, ver Engine.inject() para el
    # esquema (type: "narrative" | "civ_param" | "global_param").
    observer_interventions: list = field(default_factory=list)

    # Parametros resueltos por dificultad (ver core/difficulty.py), llenados
    # en Engine.setup() una vez que existe el Rng de la corrida — no aca,
    # porque dependen de la semilla (mismo seed -> mismos valores en modo qsd).
    tuned: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: str) -> "Config":
        """Carga desde TOML; campos ausentes usan defaults."""
        if not os.path.exists(path):
            # Antes esto caia silenciosamente a defaults: una config mal escrita
            # producia corridas con seed 42 y save_dir './data_test' sin aviso.
            raise FileNotFoundError(f"Config no encontrada: {path!r}")
        with open(path, "rb") as f:
            raw = tomllib.load(f)

        sim = raw.get("simulation", {})
        cfg = cls(
            max_years=sim.get("max_years", cls.max_years),
            year_step=sim.get("year_step", cls.year_step),
            snapshot_every=sim.get("snapshot_every", cls.snapshot_every),
            stop_at=sim.get("stop_at", cls.stop_at),
            verbose=sim.get("verbose", cls.verbose),
            save_dir=sim.get("save_dir", cls.save_dir),
            difficulty=sim.get("difficulty", cls.difficulty),
            world=_fill(WorldCfg, raw.get("world", {})),
            atmosphere=_fill(AtmosphereCfg, raw.get("atmosphere", {})),
            life=_fill(LifeCfg, raw.get("life", {})),
            evolution=_fill(EvolutionCfg, raw.get("evolution", {})),
            civilization=_fill(CivilizationCfg, raw.get("civilization", {})),
            observer=_fill(ObserverCfg, raw.get("observer", {})),
            observer_interventions=raw.get("observer", {}).get("intervention", []),
        )
        return cfg


def _fill(cls, data: dict):
    """Instancia un dataclass tomando solo las claves que conoce."""
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in known})
