"""
Modulo 2: Clima, atmosfera, ciclo hidrologico.

Depende del heightmap y las placas del Modulo 1. Calcula, por celda:
  - Temperatura: banda por latitud + lapse rate de altitud + forzante de
    CO2 (logaritmico, con amplificacion polar).
  - Precipitacion: bandas de Hadley/Ferrel/Polar aproximadas, moduladas por
    continentalidad (distancia BFS al oceano mas cercano) y un bonus
    orografico donde el terreno se eleva sobre su entorno.
  - Humedad: proxy simple (no es humedad relativa meteorologica real).
  - Bioma: Koppen simplificado, arbol de decision exhaustivo.

Toda la matematica pura vive en core/climate_math.py; este modulo solo
orquesta el recorrido del grid y guarda los mapas en el estado.
"""

from __future__ import annotations
import math
import numpy as np

from core.state import SimState
from core.types import World, Climate, Event, EventType
from core.grid import iter_cells
from core.climate_math import (
    temperature_at, base_precip_at_lat, ocean_distance_cells,
    continentality_factor, orographic_bonus_mm, humidity_proxy_pct,
    classify_biome, land_elevation_threshold, MAX_PRECIP_MM,
)
from modules.base import Module


def generate_climate(world: World, co2_ppm: float) -> Climate:
    """Genera el clima completo para un World dado -- EXACTAMENTE el mismo
    pipeline que usa ClimateModule.setup() para el planeta natal, extraido
    como funcion reusable. core/geography.py lo reusa tal cual para
    planetas colonizados (Estrato 9), a una escala de grilla mas chica."""
    gw, gh = world.grid_w, world.grid_h
    n = gw * gh

    is_ocean = [world.heightmap[i] < 0.0 for i in range(n)]
    dist_to_ocean = ocean_distance_cells(is_ocean, gw, gh)
    mountain_threshold = land_elevation_threshold(world.heightmap, target_fraction=0.20)

    temperature = np.zeros(n, dtype=np.float32)
    precipitation = np.zeros(n, dtype=np.float32)
    humidity = np.zeros(n, dtype=np.float32)
    biome = np.empty(n, dtype=object)  # object array para strings

    for idx, col, row, lat, lon in iter_cells(gw, gh):
        elevation = world.heightmap[idx]
        ocean = is_ocean[idx]

        temp = temperature_at(lat, elevation, co2_ppm)
        temperature[idx] = temp

        precip = base_precip_at_lat(lat)
        if not ocean:
            precip *= continentality_factor(dist_to_ocean[idx])
            neighbor_avg = _neighbor_avg_elevation(world.heightmap, gw, gh, col, row)
            precip += orographic_bonus_mm(elevation, neighbor_avg)
        precip = max(0.0, min(MAX_PRECIP_MM, precip))
        precipitation[idx] = precip

        humidity[idx] = humidity_proxy_pct(precip, temp)
        biome[idx] = classify_biome(temp, precip, elevation, ocean, mountain_threshold)

    return Climate(
        temperature_map=temperature,
        precipitation_map=precipitation,
        humidity_map=humidity,
        biome_map=biome,
        avg_temp_c=_area_weighted_avg(temperature, gw, gh),
        avg_precip_mm=_area_weighted_avg(precipitation, gw, gh),
        ice_fraction=_area_weighted_avg(
            np.where(temperature <= 0.0, 1.0, 0.0), gw, gh
        ),
    )


def _neighbor_avg_elevation(heightmap: list, gw: int, gh: int, col: int, row: int) -> float:
    """Promedio de elevacion de los vecinos (para el bonus orografico).
    Longitud envuelve; latitud se recorta en los polos."""
    total, count = 0.0, 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            r = row + dr
            if r < 0 or r >= gh:
                continue
            c = (col + dc) % gw
            total += heightmap[r * gw + c]
            count += 1
    return total / count if count else 0.0


def _area_weighted_avg(values: list, gw: int, gh: int) -> float:
    """Promedio ponderado por area real de celda (cos(lat)): una celda
    cerca del polo representa mucha menos superficie que una en el
    ecuador, y un promedio simple la sobre-pesa."""
    total, weight_sum = 0.0, 0.0
    for row in range(gh):
        lat = 90.0 - (row + 0.5) / gh * 180.0
        w = math.cos(math.radians(lat))
        for col in range(gw):
            v = values[row * gw + col]
            total += v * w
            weight_sum += w
    return total / weight_sum if weight_sum else 0.0


class ClimateModule(Module):
    def setup(self, state: SimState) -> None:
        world = state.world

        atm_cfg = self.config.atmosphere
        n2_pct = self.config.tuned.get("n2_pct", atm_cfg.n2_pct)
        o2_pct = self.config.tuned.get("o2_pct", atm_cfg.o2_pct)
        co2_ppm = self.config.tuned.get("co2_ppm_baseline", atm_cfg.co2_ppm)
        pressure_kpa = self.config.tuned.get("pressure_kpa", atm_cfg.pressure_kpa)

        state.atmosphere.n2_pct = n2_pct
        state.atmosphere.o2_pct = o2_pct
        state.atmosphere.co2_ppm = co2_ppm
        state.atmosphere.pressure_kpa = pressure_kpa
        state.co2_ppm = co2_ppm

        climate = generate_climate(world, co2_ppm)
        state.climate = climate

        n = world.grid_w * world.grid_h
        biome_counts: dict[str, int] = {}
        for b in climate.biome_map:
            biome_counts[b] = biome_counts.get(b, 0) + 1
        top = sorted(biome_counts.items(), key=lambda kv: -kv[1])[:5]
        top_str = ", ".join(f"{name} {count/n:.0%}" for name, count in top)

        self.bus.emit(Event(
            type=EventType.CLIMATE_SETTLED,
            year=state.year,
            description=(
                f"Clima estabilizado: {climate.avg_temp_c:.1f}°C promedio, "
                f"{climate.avg_precip_mm:.0f}mm/año promedio. Biomas: {top_str}"
            ),
            data={
                "avg_temp_c": climate.avg_temp_c,
                "avg_precip_mm": climate.avg_precip_mm,
                "ice_fraction": climate.ice_fraction,
                "biome_counts": biome_counts,
            },
        ))
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        # TODO(real): retroalimentacion CO2 <-> civilizaciones (Modulo 5),
        # glaciaciones/deshielo en escalas de 10K+ años, eventos climaticos
        # extremos, recalculo periodico si el planeta cambia (vulcanismo,
        # deriva continental).
        pass
