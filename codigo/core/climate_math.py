"""
NEXUS-0: Funciones puras del clima. Sin estado, sin dependencias externas.

Modelo simplificado pero con motivacion fisica real, no ruido decorativo:

  - Temperatura: banda por latitud (radiacion solar ~ cos(lat)), lapse rate
    de -6.5 C/km sobre tierra, forzante de CO2 logaritmica (como en clima
    real: cada duplicacion de CO2 suma ~T grados) con amplificacion polar.
  - Precipitacion: bandas de Hadley/Ferrel/Polar aproximadas con gaussianas
    centradas en 0°, ±30°, ±50-60°, ±90° (humedo-seco-humedo-seco, como en
    la Tierra real), modulado por continentalidad (mas seco lejos del
    oceano, via distancia BFS) y un bonus orografico (mas lluvia donde el
    terreno se eleva localmente).
  - Humedad: proxy simple precip/capacidad-por-temperatura, NO es humedad
    relativa meteorologica real (documentado como heuristica).
  - Bioma: arbol de decision Koppen-simplificado, exhaustivo (sin "unknown").
"""

from __future__ import annotations
import math
from collections import deque

ELEV_SCALE_M = 6000.0      # metros que representa heightmap=1.0 (tierra) o -1.0 (oceano)
LAPSE_RATE_C_PER_KM = 6.5  # enfriamiento por km de altitud
CO2_REFERENCE_PPM = 400.0
CLIMATE_SENSITIVITY_C = 3.0  # grados por cada duplicacion de CO2 (ECS aprox real)
POLAR_AMPLIFICATION = 1.6    # el forzante de CO2 pega mas fuerte cerca de los polos

CONTINENTALITY_SCALE_CELLS = 10.0  # a cuantas celdas de la costa se "seca" la mitad
OROGRAPHIC_MM_PER_M = 0.6           # lluvia extra por metro de relieve local
MAX_PRECIP_MM = 11000.0


def _gauss(x: float, mu: float, sigma: float) -> float:
    return math.exp(-((x - mu) ** 2) / (2.0 * sigma * sigma))


def co2_forcing_c(co2_ppm: float) -> float:
    """Corrimiento de temperatura global por CO2, escala logaritmica real."""
    if co2_ppm <= 0:
        return 0.0
    ratio = co2_ppm / CO2_REFERENCE_PPM
    return CLIMATE_SENSITIVITY_C * math.log2(ratio) if ratio > 0 else 0.0


def temperature_at(lat: float, elevation_norm: float, co2_ppm: float) -> float:
    """Temperatura superficial en °C para una celda.

    lat: grados. elevation_norm: heightmap en [-1,1] (solo >0 aplica lapse).
    """
    base_equator = 30.0
    base_pole = -25.0
    forcing = co2_forcing_c(co2_ppm)
    # El forzante pega mas fuerte en los polos (amplificacion polar real).
    lat_frac = abs(lat) / 90.0  # 0 en ecuador, 1 en polo
    local_forcing = forcing * (1.0 + (POLAR_AMPLIFICATION - 1.0) * lat_frac)

    t_lat = base_pole + (base_equator - base_pole) * math.cos(math.radians(lat))
    t_lat += local_forcing

    if elevation_norm > 0:
        altitude_km = (elevation_norm * ELEV_SCALE_M) / 1000.0
        t_lat -= LAPSE_RATE_C_PER_KM * altitude_km

    return t_lat


def base_precip_at_lat(lat: float) -> float:
    """Precipitacion base (mm/año) por banda latitudinal, antes de ajustar
    por continentalidad u orografia. Aproxima Hadley/Ferrel/Polar."""
    a = abs(lat)
    precip = 300.0
    precip += 2200.0 * _gauss(a, 0.0, 8.0)     # zona de convergencia ecuatorial
    precip -= 1100.0 * _gauss(a, 25.0, 9.0)    # cinturon seco subtropical (desiertos)
    precip += 750.0 * _gauss(a, 52.0, 12.0)    # frente polar / vientos del oeste
    precip -= 250.0 * _gauss(a, 90.0, 15.0)    # desierto polar
    return max(0.0, precip)


def ocean_distance_cells(is_ocean: list[bool], grid_w: int, grid_h: int) -> list[int]:
    """BFS multi-fuente: distancia en celdas al oceano mas cercano.
    La longitud envuelve (columna 0 es vecina de columna gw-1); la latitud
    no (los polos son bordes reales del grid)."""
    n = grid_w * grid_h
    dist = [-1] * n
    q: deque[int] = deque()
    for idx, ocean in enumerate(is_ocean):
        if ocean:
            dist[idx] = 0
            q.append(idx)

    while q:
        idx = q.popleft()
        row, col = divmod(idx, grid_w)
        d = dist[idx]
        neighbors = (
            row * grid_w + (col - 1) % grid_w,
            row * grid_w + (col + 1) % grid_w,
        )
        for nb in neighbors:
            if dist[nb] == -1:
                dist[nb] = d + 1
                q.append(nb)
        if row > 0:
            nb = (row - 1) * grid_w + col
            if dist[nb] == -1:
                dist[nb] = d + 1
                q.append(nb)
        if row < grid_h - 1:
            nb = (row + 1) * grid_w + col
            if dist[nb] == -1:
                dist[nb] = d + 1
                q.append(nb)
    return dist


def continentality_factor(distance_cells: int) -> float:
    """1.0 en la costa, decae hacia 0.4 en el interior profundo del continente."""
    x = distance_cells / CONTINENTALITY_SCALE_CELLS
    return 0.4 + 0.6 * math.exp(-x)


def orographic_bonus_mm(elevation_norm: float, neighbor_avg_norm: float) -> float:
    """Lluvia extra donde el terreno sobresale respecto a su entorno
    (ascenso forzado de aire humedo). No modela sombra de lluvia (leeward)."""
    relative_m = max(0.0, (elevation_norm - neighbor_avg_norm) * ELEV_SCALE_M)
    return relative_m * OROGRAPHIC_MM_PER_M


def humidity_proxy_pct(precip_mm: float, temp_c: float) -> float:
    """Indice de humedad (NO es humedad relativa meteorologica real): que
    fraccion de la capacidad de humedad tipica a esa temperatura representa
    la precipitacion local. Sirve como heuristica para biomas/vida."""
    capacity = 20.0 + max(0.0, temp_c) * 3.5
    return max(0.0, min(100.0, 100.0 * precip_mm / (capacity * 40.0)))


def land_elevation_threshold(heightmap: list, target_fraction: float = 0.20) -> float:
    """Elevacion tal que aproximadamente `target_fraction` de la TIERRA (no
    del grid completo) queda por encima. Se usa para "montaña": un corte
    absoluto (ej. h>0.55) no sirve porque la distribucion de elevacion en
    tierra depende del sesgo continental y del bonus de borde, y puede
    quedar concentrada arriba (ver bug detectado: mediana de tierra en
    0.63 con corte fijo en 0.55 clasificaba 2/3 de la tierra como montaña).
    """
    land = sorted(h for h in heightmap if h >= 0.0)
    if not land:
        return 1.0
    idx = min(len(land) - 1, max(0, int((1.0 - target_fraction) * len(land))))
    return land[idx]


def classify_biome(temp_c: float, precip_mm: float, elevation_norm: float, is_ocean: bool,
                    mountain_threshold: float = 0.75) -> str:
    """Koppen simplificado, arbol exhaustivo (todo combo cae en algo).

    mountain_threshold: elevacion sobre la cual una celda de tierra se
    clasifica como montaña sin importar temp/precip. Calculado por
    `land_elevation_threshold` para representar ~20% de la tierra, no un
    valor fijo arbitrario.
    """
    if is_ocean:
        return "oceano"
    if elevation_norm > mountain_threshold:
        return "montaña"

    if temp_c > 18.0:
        if precip_mm < 250.0:
            return "desierto_tropical"
        if precip_mm < 1300.0:
            return "sabana"
        return "selva_tropical"
    if temp_c > 5.0:
        if precip_mm < 400.0:
            return "estepa_templada"
        if precip_mm < 1500.0:
            return "bosque_templado"
        return "bosque_templado_humedo"
    if temp_c > -10.0:
        if precip_mm < 300.0:
            return "estepa_fria"
        return "taiga"
    return "tundra"
