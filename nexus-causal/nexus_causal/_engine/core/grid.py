"""
NEXUS 0: Grid lat/lon <-> indices planos.

Los mapas del mundo (heightmap, plate_ids, clima, biomas) se guardan como
listas planas de largo grid_w*grid_h. Estas funciones centralizan la
conversion para que ningun modulo la reimplemente distinto.
"""

from __future__ import annotations


def cell_to_latlon(col: int, row: int, grid_w: int, grid_h: int) -> tuple[float, float]:
    """Centro de la celda (col, row) en grados. lat: 90 a -90, lon: -180 a 180."""
    lon = (col + 0.5) / grid_w * 360.0 - 180.0
    lat = 90.0 - (row + 0.5) / grid_h * 180.0
    return lat, lon


def index(col: int, row: int, grid_w: int) -> int:
    return row * grid_w + col


def latlon_to_cell(lat: float, lon: float, grid_w: int, grid_h: int) -> tuple[int, int]:
    """Inversa de cell_to_latlon: a que celda (col, row) pertenece un punto.
    Recorta lat a los polos y envuelve lon al rango [-180, 180)."""
    if lat > 90.0:
        lat = 90.0
    elif lat < -90.0:
        lat = -90.0
    lon = ((lon + 180.0) % 360.0) - 180.0
    col = int((lon + 180.0) / 360.0 * grid_w)
    row = int((90.0 - lat) / 180.0 * grid_h)
    if col >= grid_w:
        col = grid_w - 1
    if row >= grid_h:
        row = grid_h - 1
    return col, row


def iter_cells(grid_w: int, grid_h: int):
    """Itera (idx, col, row, lat, lon) para cada celda del grid."""
    for row in range(grid_h):
        for col in range(grid_w):
            lat, lon = cell_to_latlon(col, row, grid_w, grid_h)
            yield index(col, row, grid_w), col, row, lat, lon
