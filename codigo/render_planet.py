#!/usr/bin/env python3
"""
NEXUS-0: renderiza el heightmap y el mapa de biomas a PNG para inspeccion visual.

Uso:
    python3 render_planet.py [config.toml] [dir_salida]

Genera dos archivos en dir_salida (default: render/):
    - planet_heightmap.png : elevacion + bordes de placa en rojo
    - planet_biomes.png    : bioma por celda (Modulo 2), un color por bioma
"""

from __future__ import annotations
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from core.engine import Engine
from core.png_writer import write_png
from core.grid import latlon_to_cell

BIOME_COLORS = {
    "oceano":                 (20, 60, 130),
    "montaña":                (150, 145, 140),
    "tundra":                 (200, 205, 195),
    "taiga":                  (55, 90, 65),
    "estepa_fria":            (150, 150, 110),
    "estepa_templada":        (185, 170, 100),
    "bosque_templado":        (70, 130, 60),
    "bosque_templado_humedo": (35, 100, 55),
    "desierto_tropical":      (225, 195, 110),
    "sabana":                 (190, 175, 80),
    "selva_tropical":         (10, 90, 30),
}
DEFAULT_COLOR = (255, 0, 255)  # magenta: si aparece, hay un bioma sin mapear


def elevation_to_rgb(h: float) -> tuple[int, int, int]:
    """h en [-1, 1]. Bajo cero: oceano. Sobre cero: tierra."""
    if h < 0.0:
        depth = min(1.0, -h)
        r = int(10 + 20 * (1 - depth))
        g = int(40 + 60 * (1 - depth))
        b = int(90 + 140 * (1 - depth))
        return (r, g, min(255, b))
    else:
        t = min(1.0, h)
        if t < 0.35:
            k = t / 0.35
            r = int(60 + k * (150 - 60))
            g = int(140 + k * (120 - 140))
            b = int(60 + k * (40 - 60))
        elif t < 0.75:
            k = (t - 0.35) / 0.40
            r = int(150 + k * (140 - 150))
            g = int(120 + k * (130 - 120))
            b = int(40 + k * (130 - 40))
        else:
            k = (t - 0.75) / 0.25
            r = int(140 + k * (255 - 140))
            g = int(130 + k * (255 - 130))
            b = int(130 + k * (255 - 130))
        return (min(255, r), min(255, g), min(255, b))


def render_heightmap(world, out_path: str) -> int:
    gw, gh = world.grid_w, world.grid_h
    pixels = [elevation_to_rgb(h) for h in world.heightmap]

    border_count = 0
    for row in range(gh):
        for col in range(gw):
            idx = row * gw + col
            pid = world.plate_ids[idx]
            right = row * gw + ((col + 1) % gw)
            down = ((row + 1) % gh) * gw + col
            if world.plate_ids[right] != pid or world.plate_ids[down] != pid:
                pixels[idx] = (220, 30, 30)
                border_count += 1

    write_png(out_path, gw, gh, pixels)
    return border_count


def render_biomes(world, climate, out_path: str) -> None:
    pixels = [BIOME_COLORS.get(b, DEFAULT_COLOR) for b in climate.biome_map]
    write_png(out_path, world.grid_w, world.grid_h, pixels)


def render_agents(world, climate, agents, out_path: str) -> None:
    """Biomas de fondo + un punto amarillo por celda con al menos un agente,
    para ver a ojo si la vida inicial quedo agrupada o dispersa."""
    gw, gh = world.grid_w, world.grid_h
    pixels = [BIOME_COLORS.get(b, DEFAULT_COLOR) for b in climate.biome_map]
    occupied = set()
    for a in agents:
        col, row = latlon_to_cell(a.lat, a.lon, gw, gh)
        occupied.add(row * gw + col)
    for idx in occupied:
        pixels[idx] = (255, 230, 40)
    write_png(out_path, gw, gh, pixels)
    return len(occupied)


def main(argv: list[str]) -> int:
    config_path = argv[1] if len(argv) > 1 else "config.toml"
    out_dir = argv[2] if len(argv) > 2 else "render"
    os.makedirs(out_dir, exist_ok=True)

    cfg = Config.load(config_path)
    cfg.verbose = False
    engine = Engine(cfg)
    engine.setup()
    world = engine.state.world
    climate = engine.state.climate

    height_path = os.path.join(out_dir, "planet_heightmap.png")
    biome_path = os.path.join(out_dir, "planet_biomes.png")
    agents_path = os.path.join(out_dir, "planet_agents.png")

    border_count = render_heightmap(world, height_path)
    render_biomes(world, climate, biome_path)
    occupied_cells = render_agents(world, climate, engine.state.agents.values(), agents_path)

    ocean = sum(1 for h in world.heightmap if h < 0) / len(world.heightmap)
    n = len(climate.biome_map)
    counts: dict[str, int] = {}
    for b in climate.biome_map:
        counts[b] = counts.get(b, 0) + 1

    print(f"planeta: {len(world.plates)} placas, oceano real {ocean:.1%} "
          f"(objetivo {world.ocean_fraction:.0%})")
    print(f"celdas de borde marcadas: {border_count}")
    print(f"clima: {climate.avg_temp_c:.1f}°C promedio, {climate.avg_precip_mm:.0f}mm/año promedio")
    print("biomas:")
    for name, cnt in sorted(counts.items(), key=lambda kv: -kv[1]):
        marker = "  " if name in BIOME_COLORS else " ⚠ sin color mapeado"
        print(f"  {name:<24} {cnt/n:6.1%}{marker}")
    print(f"vida: {len(engine.state.agents)} agentes en {occupied_cells} celda(s) distintas")
    print(f"escrito: {height_path}")
    print(f"escrito: {biome_path}")
    print(f"escrito: {agents_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
