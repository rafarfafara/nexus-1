"""
NEXUS-0: Geografia — territorio, planetas, expansion multi-mundo.

Territorio: tiles de la grilla del mundo (misma grilla que Clima/Modulo 2)
identificados por indice plano (row*grid_w+col). La ocupacion es un dict
disperso tile_id -> {civ_id: fraccion} — solo se guardan tiles realmente
reclamados, no toda la grilla (séria memoria O(grid) por civ, inviable a
esta escala de tiempo).

Planetas: Tierra es el "home" (ya modelado en core/types.World). Los
demas (Luna, Marte, cinturon de asteroides, lunas jovianas, Alpha
Centauri, nucleo galactico, multiverso) son entradas mas simples —
grilla mucho mas chica, habitabilidad fija, abundancia de recursos
relativa — que se "descubren" cuando una civilizacion cruza el nivel de
Kardashev / tecnologia de transporte requerido (core/tech_tree.py,
efecto "unlocks_planet").
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from core.types import World, Atmosphere, Climate

# Orden de "alcance": que tan lejos puede llegar una civilizacion segun
# el planeta/region que ya desbloqueo via tech_tree (efecto unlocks_planet).
PLANET_UNLOCK_ORDER = [
    "earth", "moon", "mars", "belt", "jupiter_moons",
    "alpha_centauri", "galactic_core", "multiverse",
]

PLANET_DEFS = {
    "earth": {"habitability": 1.0, "resource_mult": 1.0, "grid_w": 512, "grid_h": 256},
    "moon": {"habitability": 0.05, "resource_mult": 1.5, "grid_w": 32, "grid_h": 16},
    "mars": {"habitability": 0.2, "resource_mult": 1.3, "grid_w": 48, "grid_h": 24},
    "belt": {"habitability": 0.02, "resource_mult": 3.0, "grid_w": 16, "grid_h": 8},
    "jupiter_moons": {"habitability": 0.08, "resource_mult": 2.0, "grid_w": 32, "grid_h": 16},
    "alpha_centauri": {"habitability": 0.6, "resource_mult": 1.5, "grid_w": 64, "grid_h": 32},
    "galactic_core": {"habitability": 0.3, "resource_mult": 5.0, "grid_w": 64, "grid_h": 32},
    "multiverse": {"habitability": 1.0, "resource_mult": 10.0, "grid_w": 16, "grid_h": 8},
}


@dataclass
class Planet:
    key: str
    discovered_year: int
    habitability: float
    resource_mult: float
    grid_w: int
    grid_h: int
    colonizers: set = field(default_factory=set)  # civ_ids presentes
    # Estrato 9 ("Modo Genesis"): clima COMPLETO, no una version
    # simplificada -- mismo pipeline (modules/m1_planet.py,
    # modules/m2_climate.py) que genero el planeta natal, a la escala de
    # grilla reducida que ya define PLANET_DEFS.
    world: Optional[World] = None
    atmosphere: Optional[Atmosphere] = None
    climate: Optional[Climate] = None
    # Fase 10 ("Modo Genesis" post-mortem): vida nativa preexistente,
    # rifada al momento de generar el planeta segun habitabilidad (ver
    # _maybe_seed_native_life abajo) -- None si el planeta esta desierto.
    # native_contacted evita que dos colonizaciones (o una re-colonizacion)
    # dupliquen el primer contacto.
    native_seed: Optional[dict] = None
    native_contacted: bool = False


@dataclass
class Territory:
    """Ownership disperso de tiles, por planeta."""
    # (planet_key, tile_id) -> {civ_id: fraction}
    ownership: dict = field(default_factory=dict)
    # (planet_key, tile_id) -> {civ_id: development_level 0-10}
    development: dict = field(default_factory=dict)
    # historial de disputas: lista de (planet_key, tile_id, civ_id, year, action)
    claim_history: list = field(default_factory=list)

    def owner_fractions(self, planet_key: str, tile_id: int) -> dict:
        return self.ownership.get((planet_key, tile_id), {})

    def claim(self, planet_key: str, tile_id: int, civ_id: int, year: int, fraction: float = 1.0) -> None:
        key = (planet_key, tile_id)
        owners = self.ownership.setdefault(key, {})
        owners[civ_id] = fraction
        self.claim_history.append((planet_key, tile_id, civ_id, year, "claimed"))

    def transfer(self, planet_key: str, tile_id: int, from_civ: int, to_civ: int, year: int) -> None:
        key = (planet_key, tile_id)
        owners = self.ownership.setdefault(key, {})
        frac = owners.pop(from_civ, 0.0)
        owners[to_civ] = owners.get(to_civ, 0.0) + frac
        self.claim_history.append((planet_key, tile_id, to_civ, year, "conquered_from_" + str(from_civ)))

    def tiles_owned_by(self, civ_id: int) -> list:
        return [k for k, owners in self.ownership.items() if civ_id in owners and owners[civ_id] > 0]

    def contested_tiles_between(self, civ_a: int, civ_b: int) -> list:
        result = []
        for key, owners in self.ownership.items():
            if civ_a in owners and civ_b in owners:
                result.append(key)
        return result


# Placas proporcionales al tamaño de grilla (piso de 3: menos que eso no
# genera tectonica/orogenia interesante). El planeta natal usa 512x256
# con ~14 placas tipicas; el resto escala desde ahi.
_HOME_CELLS = 512 * 256
_HOME_PLATES_TYPICAL = 14


def unlock_planet(state, key: str, year: int) -> "Planet":
    """Crea (si hace falta) la entrada de un planeta recien alcanzado, con
    su propio World/Atmosphere/Climate REALES -- mismo pipeline de
    generacion que el planeta natal (modules/m1_planet.py,
    modules/m2_climate.py), a la grilla reducida de PLANET_DEFS. Import
    perezoso (dentro de la funcion): core/state.py importa este modulo, y
    modules/m1_planet.py importa core/state.py -- un import a nivel de
    modulo aca crearia un ciclo."""
    if key in state.planets:
        return state.planets[key]
    from modules.m1_planet import generate_world
    from modules.m2_climate import generate_climate

    d = PLANET_DEFS.get(key, PLANET_DEFS["mars"])
    gw, gh = d["grid_w"], d["grid_h"]
    num_plates = max(3, int(gw * gh / _HOME_CELLS * _HOME_PLATES_TYPICAL))
    ocean_fraction = max(0.0, min(0.90, d["habitability"] * 0.70))

    home_world = state.world
    star_age_ga = home_world.star_age_ga if home_world else 5.0
    radius_km = (home_world.radius_km if home_world else 6371.0) * 0.35

    rng = state.rng.fork(salt=f"planet_gen:{key}")
    world = generate_world(
        rng, gw, gh, num_plates, ocean_fraction, star_age_ga, radius_km,
        seed=rng.randint(0, 2 ** 31 - 1),
    )

    home_co2 = state.atmosphere.co2_ppm if state.atmosphere else 400.0
    # Cuerpos poco habitables (luna, cinturon de asteroides) tienden a
    # atmosferas mas hostiles (CO2 mucho mas alto o practicamente
    # inexistente); se aproxima con el inverso de habitabilidad.
    co2_ppm = max(50.0, home_co2 * (2.5 - d["habitability"] * 2.0))
    climate = generate_climate(world, co2_ppm)

    planet = Planet(
        key=key, discovered_year=year,
        habitability=d["habitability"], resource_mult=d["resource_mult"],
        grid_w=gw, grid_h=gh,
        world=world, atmosphere=Atmosphere(co2_ppm=co2_ppm), climate=climate,
    )
    planet.native_seed = _maybe_seed_native_life(rng, d["habitability"])
    state.planets[key] = planet
    return planet


NATIVE_LIFE_CHANCE_SCALE = 0.70  # probabilidad de vida nativa preexistente escala con habitabilidad
NATIVE_POPULATION_BASE = 50_000


def _maybe_seed_native_life(rng, habitability: float) -> Optional[dict]:
    """Fase 10: hoy toda inteligencia nace en la Tierra y se expande --
    un planeta recien alcanzado puede YA tener vida inteligente propia,
    rifado en el momento de generarlo (no al colonizarlo: la vida nativa
    existe independientemente de que alguien la encuentre o no). Nace
    "ya organizada" (sin agentes/Estrato 1 detras, ver
    modules/m5_civilization.py:_spawn_native_civilization) -- reevolucionar
    un segundo planeta agente-por-agente multiplicaria el costo
    computacional sin cambiar la narrativa real, que es el contacto."""
    if not rng.chance(min(0.9, habitability * NATIVE_LIFE_CHANCE_SCALE)):
        return None
    population = max(500, int(NATIVE_POPULATION_BASE * habitability * rng.uniform(0.3, 2.0)))
    return {"population": population}


def planet_carrying_capacity(planet: Planet, development_level: float, tech_level: float) -> float:
    base = planet.habitability * 1e9
    with_infra = base * (1.0 + development_level / 10.0)
    with_tech = with_infra * (1.0 + tech_level / 5.0)
    return with_tech


def furthest_reachable_planet(unlocked_keys: set) -> str:
    best = "earth"
    for key in PLANET_UNLOCK_ORDER:
        if key in unlocked_keys:
            best = key
    return best
