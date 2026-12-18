"""
NEXUS-0: Funciones puras para el origen y siembra de la vida.

Tres hipotesis de origen (config `life.origin`), todas en agua profunda sin
luz solar (coherente con que el metabolismo inicial sea quimiosintetico,
sin necesitar fotosintesis):

  - "ocean_deep":  cualquier celda oceanica de gran profundidad.
  - "hydrothermal": celda oceanica ademas junto a un borde de placas (los
    respiraderos hidrotermales reales se forman en dorsales oceanicas,
    bordes divergentes/convergentes bajo el agua) — hipotesis cientifica
    real de origen de la vida (Martin & Russell, 2007).
  - "mantle": variante especulativa, no ligada a geografia de superficie
    (el manto esta bajo la corteza, no lo modelamos); se implementa como
    el punto oceanico mas profundo del planeta, documentado como
    simplificacion.

La vida no aparece dispersa por todo el planeta: nace en UN lugar y desde
ahi se esparce. Por eso los agentes iniciales se muestrean cerca del punto
de origen (radio angular chico), no uniformemente sobre la esfera entera.
"""

from __future__ import annotations
import math

from core.rng import Rng
from core.grid import cell_to_latlon, latlon_to_cell, iter_cells

DEEP_OCEAN_PERCENTILE = 0.25   # el 25% mas profundo del oceano califica como "profundo"
SPREAD_RADIUS_DEG = 6.0        # radio angular donde se esparcen los agentes iniciales


def ocean_cell_indices(heightmap: list) -> list[int]:
    return [i for i, h in enumerate(heightmap) if h < 0.0]


def is_boundary_cell(idx: int, plate_ids: list, grid_w: int, grid_h: int) -> bool:
    """True si algun vecino pertenece a otra placa (esta sobre un borde)."""
    row, col = divmod(idx, grid_w)
    pid = plate_ids[idx]
    right = row * grid_w + (col + 1) % grid_w
    left = row * grid_w + (col - 1) % grid_w
    if plate_ids[right] != pid or plate_ids[left] != pid:
        return True
    if row > 0 and plate_ids[(row - 1) * grid_w + col] != pid:
        return True
    if row < grid_h - 1 and plate_ids[(row + 1) * grid_w + col] != pid:
        return True
    return False


def origin_candidates(heightmap: list, plate_ids: list, grid_w: int, grid_h: int,
                       origin_kind: str) -> list[int]:
    """Celdas candidatas a punto de origen de la vida, segun la hipotesis."""
    ocean = ocean_cell_indices(heightmap)
    if not ocean:
        return []

    depths = sorted(ocean, key=lambda i: heightmap[i])  # mas negativo (profundo) primero
    cutoff = max(1, int(len(depths) * DEEP_OCEAN_PERCENTILE))
    deep = depths[:cutoff]

    if origin_kind == "mantle":
        # Simplificacion: el punto oceanico mas profundo del planeta.
        return [depths[0]]

    if origin_kind == "hydrothermal":
        boundary_deep = [i for i in deep if is_boundary_cell(i, plate_ids, grid_w, grid_h)]
        return boundary_deep if boundary_deep else deep  # fallback si no hay coincidencia

    # "ocean_deep" (default) y cualquier valor no reconocido caen aca.
    return deep


def pick_origin(rng: Rng, heightmap: list, plate_ids: list, grid_w: int, grid_h: int,
                 origin_kind: str) -> tuple[float, float, int]:
    """Elige el punto de origen. Devuelve (lat, lon, idx_celda)."""
    candidates = origin_candidates(heightmap, plate_ids, grid_w, grid_h, origin_kind)
    if not candidates:
        # No deberia pasar con ocean_fraction razonable, pero no reventar.
        idx = 0
    else:
        idx = rng.choice(candidates)
    row, col = divmod(idx, grid_w)
    lat, lon = cell_to_latlon(col, row, grid_w, grid_h)
    return lat, lon, idx


def sample_near(rng: Rng, center_lat: float, center_lon: float, radius_deg: float,
                 heightmap: list, grid_w: int, grid_h: int,
                 max_attempts: int = 8) -> tuple[float, float, int]:
    """Punto aleatorio dentro de un disco angular alrededor del centro,
    con rechazo si cae en tierra (la vida temprana esta en el agua).
    Si todos los intentos fallan, devuelve el centro."""
    for _ in range(max_attempts):
        # Muestreo uniforme en un disco (no en un cuadrado): sqrt(u) para el radio.
        r = radius_deg * math.sqrt(rng.uniform(0.0, 1.0))
        theta = rng.uniform(0.0, 2 * math.pi)
        lat = center_lat + r * math.sin(theta)
        lon = center_lon + r * math.cos(theta) / max(0.15, math.cos(math.radians(center_lat)))
        lat = max(-90.0, min(90.0, lat))
        lon = ((lon + 180.0) % 360.0) - 180.0

        col, row = latlon_to_cell(lat, lon, grid_w, grid_h)
        idx = row * grid_w + col
        if heightmap[idx] < 0.0:
            return lat, lon, idx
    col, row = latlon_to_cell(center_lat, center_lon, grid_w, grid_h)
    return center_lat, center_lon, row * grid_w + col


def depth_for_cell(heightmap: list, idx: int, elev_scale_m: float, rng: Rng) -> float:
    """Profundidad (metros, negativa) para un agente en esta celda: entre
    superficie y el fondo real de esa celda oceanica."""
    floor_m = heightmap[idx] * elev_scale_m  # negativo
    return rng.uniform(floor_m, 0.0)
