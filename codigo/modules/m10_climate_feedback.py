"""
Modulo 10: Retroalimentacion climatica de la civilizacion.

Modulo 2 genera el clima "natural" del planeta. Este modulo es la parte
que v1 no tenia: las civilizaciones EMITEN (segun que tecnologias
energeticas usan, core/tech_tree.py: emissions_per_watt) y eso sube CO2
global, que sube la temperatura, que se aplica de vuelta sobre el mapa de
temperatura real que el Modulo 4 usa para calcular fitness — una
civilizacion con economia fosil intensiva literalmente empeora las
condiciones de vida (incluida la suya) a largo plazo. Tambien maneja
desastres naturales puntuales (independientes del cambio climatico
gradual).
"""

from __future__ import annotations
import math

from core.state import SimState
from core.types import Event, EventType
from modules.base import Module

EMISSIONS_UPDATE_YEARS = 10_000
DISASTER_CHECK_YEARS = 20_000

NATURAL_CARBON_SINK = 0.3
DISASTER_BASE_CHANCE = 0.05
DISASTER_TYPES = ("terremoto", "huracan", "sequia", "inundacion")


class ClimateFeedbackModule(Module):
    def setup(self, state: SimState) -> None:
        self._base_temperature_map = None
        self.co2_warming_sensitivity = self.config.tuned.get("co2_warming_sensitivity", 3.0)
        self.natural_disaster_base_chance = self.config.tuned.get("natural_disaster_base_chance", 0.02)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % EMISSIONS_UPDATE_YEARS == 0:
            self._update_emissions_and_climate(state)

        if state.year > 0 and state.year % DISASTER_CHECK_YEARS == 0:
            self._maybe_natural_disaster(state)

    def _update_emissions_and_climate(self, state: SimState) -> None:
        civs = state.living_civilizations()
        if not civs:
            return

        # Emisiones proporcionales a log10(poblacion), no a la poblacion
        # lineal: bug real detectado probando 2M años — con poblaciones que
        # llegan a decenas de miles de millones (population_capacity_mult
        # acumulado, con tope propio en modules/m5_civilization.py), una
        # formula lineal empujaba el CO2 a miles de millones de ppm (mas
        # ppm que moleculas tiene el aire). El Kardashev mismo se mide en
        # escala logaritmica por la misma razon: la "escala" de una
        # civilizacion industrial no es directamente proporcional a cuantos
        # habitantes tiene.
        global_emissions = sum(
            civ.emissions_rate * math.log10(max(civ.population, 10))
            for civ in civs
        )
        delta = (global_emissions - NATURAL_CARBON_SINK) * 0.01
        state.co2_ppm = max(150.0, min(50_000.0, state.co2_ppm + delta))

        ratio = max(0.3, state.co2_ppm / 280.0)
        new_anomaly = self.co2_warming_sensitivity * math.log(ratio)
        anomaly_delta = new_anomaly - state.global_temperature_anomaly
        state.global_temperature_anomaly = new_anomaly

        if state.climate and state.climate.temperature_map is not None and abs(anomaly_delta) > 1e-6:
            state.climate.temperature_map = state.climate.temperature_map + anomaly_delta
            state.climate.avg_temp_c += anomaly_delta

        if abs(new_anomaly) > 2.0 and state.year % (EMISSIONS_UPDATE_YEARS * 20) == 0:
            self.bus.emit(Event(
                type=EventType.CLIMATE_SHIFT,
                year=state.year,
                description=f"Anomalia termica global: {new_anomaly:+.2f}°C (CO2 {state.co2_ppm:.0f}ppm)",
                data={"anomaly_c": new_anomaly, "co2_ppm": state.co2_ppm},
            ))

    def _maybe_natural_disaster(self, state: SimState) -> None:
        civs = state.living_civilizations()
        if not civs:
            return
        for civ in civs:
            if not state.rng.chance(self.natural_disaster_base_chance * 0.05):
                continue
            disaster_type = state.rng.choice(DISASTER_TYPES)
            severity = state.rng.uniform(1.0, 10.0)
            death_toll = int(civ.population * (severity / 10.0) * 0.08)
            civ.population = max(0, civ.population - death_toll)
            civ.stability = max(0.0, civ.stability - severity / 50.0)
            self.bus.emit(Event(
                type=EventType.NATURAL_DISASTER,
                year=state.year,
                description=f"{civ.name}: {disaster_type} (severidad {severity:.1f}) mata {death_toll:,}",
                data={"civ_id": civ.id, "type": disaster_type, "severity": severity, "death_toll": death_toll},
            ))
