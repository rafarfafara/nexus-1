"""
Modulo 1: Planeta (geologia, tectonica).

Genera:
  - Placas tectonicas distribuidas por espiral de Fibonacci sobre la esfera
    (evita amontonamiento en los polos), cada una con tipo (continental u
    oceanica), velocidad y direccion de movimiento.
  - Heightmap por Voronoi esferico (cada celda pertenece a la placa mas
    cercana) + ruido de gradiente 3D (sin costuras) + bias continental u
    oceanico, calibrado por percentil para respetar ocean_fraction.
  - Stress de borde: donde dos placas convergen se eleva (orogenia), donde
    divergen se hunde (rift/fosa). Calculado con rumbo esferico real (no
    con vectores tangentes en proyeccion plana, que es donde el intento
    anterior tenia el bug de signo).

Sin numpy instalado, todo corre en stdlib puro (ruta original). Si numpy
esta disponible, se usa una ruta vectorizada (core/noise_np.py) para el
heightmap: perfilando el setup completo, el ruido de Perlin escalar
explicaba 9.8 de 11.7 segundos (84%) — el cuello de botella real, no la
busqueda de placa mas cercana como se sospechaba en el TODO(perf)
original. numpy es opcional a proposito: el proyecto arranca en cualquier
sesion nueva sin depender de que este preinstalado (ver README).
"""

from __future__ import annotations
import math
import numpy as np

from core.state import SimState
from core.types import World, Atmosphere, Plate, Event, EventType
from core.noise import Perlin3D, latlon_to_xyz
from core.geo import fibonacci_sphere, dot, angular_distance, bearing_deg
from core.grid import iter_cells
from modules.base import Module

try:
    _HAS_NUMPY = True
except ImportError:
    _HAS_NUMPY = False

# Sesgo de elevacion antes de calibrar por percentil (unidades arbitrarias,
# la escala real la fija el paso de sea-level).
_CONTINENTAL_BIAS = 0.35
_OCEANIC_BIAS = -0.45
_NOISE_AMPLITUDE = 0.6

# Cuanto puede mover el stress de borde la elevacion final (post sea-level).
_BOUNDARY_MAX_BONUS = 0.45
# Ancho angular (radianes) de la "zona de borde" donde el stress se siente.
_BOUNDARY_WIDTH_RAD = math.radians(9.0)
# Velocidad de placa (cm/año) que satura el stress a +/-1.
_STRESS_SATURATION_CM_YR = 18.0


def generate_world(rng, gw: int, gh: int, num_plates: int, ocean_fraction: float,
                    star_age_ga: float, radius_km: float, seed: int) -> World:
    """Genera un mundo completo (placas + heightmap) para el grid dado --
    EXACTAMENTE el mismo pipeline que usa PlanetModule.setup() para el
    planeta natal, extraido como funcion reusable. core/geography.py lo
    reusa tal cual para planetas colonizados (Estrato 9), a una escala de
    grilla mas chica (PLANET_DEFS)."""
    world = World(
        seed=seed, radius_km=radius_km, num_plates=num_plates,
        ocean_fraction=ocean_fraction, star_age_ga=star_age_ga,
        grid_w=gw, grid_h=gh,
    )

    plates, plate_xyz = _build_plates(rng, num_plates, ocean_fraction)
    world.plates = plates

    if _HAS_NUMPY:
        heightmap, plate_ids = _build_heightmap_numpy(gw, gh, plates, plate_xyz, rng.fork(salt=1))
    else:
        perlin = Perlin3D(rng.fork(salt=1))
        heightmap, plate_ids = _build_heightmap(gw, gh, plates, plate_xyz, perlin)
    world.heightmap = heightmap
    world.plate_ids = plate_ids
    return world


class PlanetModule(Module):
    def setup(self, state: SimState) -> None:
        cfg = self.config.world
        gw, gh = 512, 256

        num_plates = self.config.tuned.get("num_plates", cfg.num_plates)
        ocean_fraction = self.config.tuned.get("ocean_fraction", cfg.ocean_fraction)
        star_age_ga = self.config.tuned.get("star_age_ga", cfg.star_age_ga)

        world = generate_world(state.rng, gw, gh, num_plates, ocean_fraction, star_age_ga, cfg.radius_km, cfg.seed)
        plates = world.plates

        state.world = world
        state.atmosphere = Atmosphere(
            n2_pct=self.config.atmosphere.n2_pct,
            o2_pct=self.config.atmosphere.o2_pct,
            co2_ppm=self.config.atmosphere.co2_ppm,
            pressure_kpa=self.config.atmosphere.pressure_kpa,
        )

        actual_ocean = sum(1 for h in world.heightmap if h < 0.0) / len(world.heightmap)
        n_continental = sum(1 for p in plates if p.is_continental)
        self.bus.emit(Event(
            type=EventType.WORLD_GENERATED,
            year=state.year,
            description=(
                f"Mundo generado: {len(plates)} placas "
                f"({n_continental} continentales, {len(plates) - n_continental} oceanicas), "
                f"oceano real {actual_ocean:.0%} (objetivo {cfg.ocean_fraction:.0%})"
            ),
            data={
                "seed": cfg.seed,
                "num_plates": len(plates),
                "ocean_fraction_target": cfg.ocean_fraction,
                "ocean_fraction_actual": actual_ocean,
            },
        ))
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        # TODO(real): deriva de placas en escalas de 1M+ años (mover
        # centroides segun velocity/direction, recalcular Voronoi y stress
        # periodicamente), vulcanismo puntual, erosion hidrica/glacial que
        # depende del clima (Modulo 2), cambios de composicion atmosferica
        # por vulcanismo/vida.
        pass


# -- construccion de placas -------------------------------------------

def _build_plates(rng, num_plates: int,
                   ocean_fraction: float) -> tuple[list[Plate], list[tuple[float, float, float]]]:
    """Distribuye placas sobre la esfera y les asigna tipo/velocidad."""
    seeds = fibonacci_sphere(num_plates)
    continental_fraction = 1.0 - ocean_fraction

    plates: list[Plate] = []
    xyz: list[tuple[float, float, float]] = []
    for i, (lat, lon) in enumerate(seeds):
        is_continental = rng.chance(continental_fraction)
        plates.append(Plate(
            id=i,
            lat=lat,
            lon=lon,
            is_continental=is_continental,
            velocity_cm_yr=rng.uniform(1.0, 15.0),
            direction_deg=rng.uniform(0.0, 360.0),
        ))
        xyz.append(latlon_to_xyz(lat, lon))
    return plates, xyz


# -- heightmap ----------------------------------------------------------

def _build_heightmap(gw: int, gh: int, plates: list[Plate],
                      plate_xyz: list[tuple[float, float, float]],
                      perlin: Perlin3D) -> tuple[np.ndarray, np.ndarray]:
    n = gw * gh
    base_elev = [0.0] * n
    plate_ids_list = [0] * n
    # (idx_nearest, idx_second, d_nearest, d_second) por celda, para el
    # paso de boundary stress sin recalcular Voronoi dos veces.
    boundary_info: list[tuple[int, int, float, float]] = [None] * n  # type: ignore

    # Ruta de respaldo (sin numpy). O(celdas * placas): perfilado real
    # muestra que esto es BARATO comparado al ruido de Perlin escalar
    # (ver _build_heightmap_numpy, la ruta usada cuando numpy esta
    # disponible — ahi esta el ~84% del costo real, no aca).
    for idx, col, row, lat, lon in iter_cells(gw, gh):
        p_xyz = latlon_to_xyz(lat, lon)

        best_i, best_d = -1, -2.0
        second_i, second_d = -1, -2.0
        for i, q in enumerate(plate_xyz):
            d = dot(p_xyz, q)
            if d > best_d:
                second_i, second_d = best_i, best_d
                best_i, best_d = i, d
            elif d > second_d:
                second_i, second_d = i, d

        plate_ids_list[idx] = best_i
        plates[best_i].area_cells += 1

        owner = plates[best_i]
        bias = _CONTINENTAL_BIAS if owner.is_continental else _OCEANIC_BIAS
        nz = perlin.fractal(p_xyz[0] * 2.0, p_xyz[1] * 2.0, p_xyz[2] * 2.0,
                             octaves=5, persistence=0.5, lacunarity=2.0)
        base_elev[idx] = nz * _NOISE_AMPLITUDE + bias

        d_nearest = angular_distance(p_xyz, plate_xyz[best_i])
        d_second = angular_distance(p_xyz, plate_xyz[second_i])
        boundary_info[idx] = (best_i, second_i, d_nearest, d_second)

    sea_level = _percentile(base_elev, plates_ocean_fraction(plates))
    elevation = [0.0] * n
    for idx in range(n):
        shifted = base_elev[idx] - sea_level
        i_near, i_second, d_near, d_second = boundary_info[idx]
        bonus = _boundary_bonus(plates[i_near], plates[i_second], d_near, d_second)
        elevation[idx] = _clip(shifted + bonus, -1.0, 1.0)

    return np.array(elevation, dtype=np.float32), np.array(plate_ids_list, dtype=np.int32)


def _build_heightmap_numpy(gw: int, gh: int, plates: list[Plate],
                            plate_xyz: list[tuple[float, float, float]],
                            rng) -> tuple[list[float], list[int]]:
    """Misma logica que _build_heightmap (ruido + Voronoi esferico +
    sea-level por percentil + stress de borde), vectorizada. Devuelve
    listas planas Python identicas en FORMA a la ruta escalar — el
    resto del pipeline (Modulos 2-6) no sabe ni le importa cual de las
    dos rutas genero el mundo."""
    from core.noise_np import Perlin3DVectorized

    cols = np.arange(gw)
    rows = np.arange(gh)
    col_grid, row_grid = np.meshgrid(cols, rows)  # (gh, gw)
    lon = (col_grid + 0.5) / gw * 360.0 - 180.0
    lat = 90.0 - (row_grid + 0.5) / gh * 180.0
    lat_r, lon_r = np.radians(lat), np.radians(lon)
    x = np.cos(lat_r) * np.cos(lon_r)
    y = np.cos(lat_r) * np.sin(lon_r)
    z = np.sin(lat_r)

    perlin = Perlin3DVectorized(rng)
    nz = perlin.fractal(x * 2.0, y * 2.0, z * 2.0, octaves=5, persistence=0.5, lacunarity=2.0)

    plate_arr = np.array(plate_xyz, dtype=np.float64)  # (P, 3)
    dots = (x[..., None] * plate_arr[:, 0]
            + y[..., None] * plate_arr[:, 1]
            + z[..., None] * plate_arr[:, 2])  # (gh, gw, P)
    order = np.argsort(-dots, axis=-1)
    nearest_idx = order[..., 0]
    second_idx = order[..., 1]

    is_continental = np.array([p.is_continental for p in plates])
    bias = np.where(is_continental[nearest_idx], _CONTINENTAL_BIAS, _OCEANIC_BIAS)
    base_elev = nz * _NOISE_AMPLITUDE + bias

    frac = plates_ocean_fraction(plates)
    flat_sorted = np.sort(base_elev.flatten())
    sea_idx = min(len(flat_sorted) - 1, max(0, int(frac * len(flat_sorted))))
    sea_level = flat_sorted[sea_idx]
    shifted = base_elev - sea_level

    # Stress de borde: bearing entre TODAS las placas se precalcula una
    # sola vez (P es chico, ~14) y se indexa por celda — evita
    # recalcular trigonometria esferica 131072 veces.
    plate_lat_r = np.radians(np.array([p.lat for p in plates]))
    plate_lon_r = np.radians(np.array([p.lon for p in plates]))
    lat1, lon1 = plate_lat_r[:, None], plate_lon_r[:, None]
    lat2, lon2 = plate_lat_r[None, :], plate_lon_r[None, :]
    dlambda = lon2 - lon1
    by = np.sin(dlambda) * np.cos(lat2)
    bx = np.cos(lat1) * np.sin(lat2) - np.sin(lat1) * np.cos(lat2) * np.cos(dlambda)
    bearing_matrix = (np.degrees(np.arctan2(by, bx)) + 360.0) % 360.0  # (P, P): [i,j] = rumbo i->j

    near_dot = np.take_along_axis(dots, nearest_idx[..., None], axis=-1)[..., 0]
    second_dot = np.take_along_axis(dots, second_idx[..., None], axis=-1)[..., 0]
    d_near = np.arccos(np.clip(near_dot, -1.0, 1.0))
    d_second = np.arccos(np.clip(second_dot, -1.0, 1.0))
    proximity = np.clip(1.0 - (d_second - d_near) / _BOUNDARY_WIDTH_RAD, 0.0, 1.0)

    vel = np.array([p.velocity_cm_yr for p in plates])
    direction = np.array([p.direction_deg for p in plates])
    bearing_a_to_b = bearing_matrix[nearest_idx, second_idx]
    bearing_b_to_a = bearing_matrix[second_idx, nearest_idx]
    approach_a = vel[nearest_idx] * np.cos(np.radians(direction[nearest_idx] - bearing_a_to_b))
    approach_b = vel[second_idx] * np.cos(np.radians(direction[second_idx] - bearing_b_to_a))
    stress = np.clip((approach_a + approach_b) / _STRESS_SATURATION_CM_YR, -1.0, 1.0)

    same_plate = nearest_idx == second_idx  # guarda para el caso degenerado (P<2)
    bonus = np.where(same_plate, 0.0, stress * proximity * _BOUNDARY_MAX_BONUS)

    elevation = np.clip(shifted + bonus, -1.0, 1.0)

    counts = np.bincount(nearest_idx.flatten(), minlength=len(plates))
    for i, p in enumerate(plates):
        p.area_cells = int(counts[i])

    return elevation.flatten().astype(np.float32), nearest_idx.flatten().astype(np.int32)


def _boundary_bonus(a: Plate, b: Plate, d_near: float, d_second: float) -> float:
    """Ajuste de elevacion por convergencia/divergencia de placas.

    Se calcula el rumbo real (esferico) de cada placa hacia la otra y se
    proyecta su vector de movimiento sobre esa direccion: si ambas se
    acercan, convergen (stress positivo -> eleva); si se alejan,
    divergen (stress negativo -> hunde).
    """
    if a.id == b.id:
        return 0.0

    # Que tan cerca del borde exacto esta esta celda (1 = justo en el
    # borde, 0 = lejos, mas alla del ancho de banda configurado).
    gap = d_second - d_near
    proximity = max(0.0, 1.0 - gap / _BOUNDARY_WIDTH_RAD)
    if proximity <= 0.0:
        return 0.0

    bearing_a_to_b = bearing_deg(a.lat, a.lon, b.lat, b.lon)
    bearing_b_to_a = bearing_deg(b.lat, b.lon, a.lat, a.lon)

    # Componente de la velocidad de cada placa hacia la otra (cm/año).
    # cos(0) = se mueve derecho hacia la otra placa (convergente).
    approach_a = a.velocity_cm_yr * math.cos(math.radians(a.direction_deg - bearing_a_to_b))
    approach_b = b.velocity_cm_yr * math.cos(math.radians(b.direction_deg - bearing_b_to_a))
    stress = (approach_a + approach_b) / _STRESS_SATURATION_CM_YR
    stress = _clip(stress, -1.0, 1.0)

    return stress * proximity * _BOUNDARY_MAX_BONUS


def plates_ocean_fraction(plates: list[Plate]) -> float:
    """Fraccion objetivo de oceano, derivada de que placas son oceanicas.

    Nota: esto pesa las placas por cantidad, no por area real (que todavia
    no conocemos en este punto del calculo). Es una aproximacion razonable
    cuando las placas tienen tamaño similar (Fibonacci sphere); con pocas
    placas muy desiguales puede desviar el oceano real del configurado.
    """
    if not plates:
        return 0.5
    n_oceanic = sum(1 for p in plates if not p.is_continental)
    return n_oceanic / len(plates)


def _percentile(values: list[float], fraction: float) -> float:
    """Valor tal que aproximadamente `fraction` de la lista queda por
    debajo. Se usa para calibrar el nivel del mar y respetar ocean_fraction."""
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(fraction * len(s))))
    return s[idx]


def _clip(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v
