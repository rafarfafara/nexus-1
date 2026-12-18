"""
Modulo 18: Planeta y recursos.

Estrato 9 de "Modo Genesis". Transicion energetica, seguridad alimentaria
e hidrica son targets moviles (mismo patron de inercia que sectores del
Estrato 6) -- no valores elegidos a mano. La migracion climatica mueve
poblacion REAL entre civilizaciones en contacto (core/contact.py) cuando
el estres local es alto y hay una alternativa mejor cerca. La
terraformacion ajusta gradualmente habitabilidad y clima de un planeta ya
colonizado (core/geography.py:Planet ahora tiene su propio Climate real,
Estrato 9) hacia condiciones tipo Tierra.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.contact import civs_in_contact, contact_strength
from core.planet_ecology import (
    ENERGY_SOURCES, ENERGY_MIX_ADJUST_RATE, ENERGY_MIX_EMISSIONS_DECAY_RATE,
    FOOD_SECURITY_ADJUST_RATE, WATER_STRESS_ADJUST_RATE,
    TERRAFORM_TECH_FLOOR, TERRAFORM_RATE,
    target_energy_mix, target_food_security, target_water_stress, energy_mix_cleanliness,
)
from core.emergence_readers import sustainability_modifiers
from core.resilience import resilience_damping
from core.cultural_fields import leisure_modifier
from modules.base import Module

ENERGY_CHECK_YEARS = 10_000
FOOD_WATER_CHECK_YEARS = 10_000
CRISIS_CHECK_YEARS = 20_000
TERRAFORM_CHECK_YEARS = 50_000
MIGRATION_CHECK_YEARS = 20_000

FOOD_SECURITY_CRISIS_THRESHOLD = 0.25
WATER_CRISIS_THRESHOLD = 0.75
MIGRATION_ORIGIN_FOOD_FLOOR = 0.30
MIGRATION_ORIGIN_WATER_CEIL = 0.70
MIGRATION_TARGET_FOOD_FLOOR = 0.60
MIGRATION_TARGET_WATER_CEIL = 0.50


class PlanetEcologyModule(Module):
    def setup(self, state: SimState) -> None:
        self.terraform_chance = self.config.tuned.get("terraform_check_chance", 0.10)
        self.climate_migration_chance = self.config.tuned.get("climate_migration_chance", 0.15)
        self.food_security_crisis_chance = self.config.tuned.get("food_security_crisis_chance", 0.15)
        self.water_crisis_chance = self.config.tuned.get("water_crisis_chance", 0.15)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % ENERGY_CHECK_YEARS == 0:
            self._update_energy_mix(state)

        if state.year > 0 and state.year % FOOD_WATER_CHECK_YEARS == 0:
            self._update_food_and_water(state)

        if state.year > 0 and state.year % CRISIS_CHECK_YEARS == 0:
            self._maybe_food_water_crisis(state)

        if state.year > 0 and state.year % TERRAFORM_CHECK_YEARS == 0:
            self._maybe_terraform(state)

        if state.year > 0 and state.year % MIGRATION_CHECK_YEARS == 0:
            self._maybe_climate_migration(state)

    # -- transicion energetica (path-dependency, mismo patron que sectores) --

    def _update_energy_mix(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            target = target_energy_mix(civ.tech_level)
            # sustainability_posture (m21): la postura declarada sesga la
            # mezcla hacia fuentes limpias (o hacia fósiles si es negación).
            clean_bonus = sustainability_modifiers(
                getattr(civ, "sustainability_posture", ""))["clean_bonus"]
            if clean_bonus:
                target["fosil"] = max(0.0, target.get("fosil", 0.0) * (1.0 - clean_bonus))
                for clean in ("nuclear", "renovable", "fusion"):
                    target[clean] = max(0.0, target.get(clean, 0.0) * (1.0 + clean_bonus))
            for key in ENERGY_SOURCES:
                civ.energy_mix[key] += (target[key] - civ.energy_mix[key]) * ENERGY_MIX_ADJUST_RATE
            total = sum(civ.energy_mix.values())
            if total > 0:
                for key in ENERGY_SOURCES:
                    civ.energy_mix[key] /= total

            # energy_mix se actualizaba y no conectaba con nada mas --
            # una mezcla limpia decae emissions_rate con el tiempo (no
            # pelea con el acumulado por tech de modules/m5_civilization.py,
            # solo lo atenua proporcionalmente).
            cleanliness = energy_mix_cleanliness(civ.energy_mix)
            civ.emissions_rate = max(0.0, civ.emissions_rate * (1.0 - cleanliness * ENERGY_MIX_EMISSIONS_DECAY_RATE))

    # -- seguridad alimentaria e hidrica -----------------------------------------

    def _update_food_and_water(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            food_per_capita = civ.treasury.get("food", 0.0) / max(1, civ.population)
            climate_stress = abs(state.global_temperature_anomaly)
            target_fs = target_food_security(food_per_capita, climate_stress)
            civ.food_security = max(0.0, min(1.0, civ.food_security + (target_fs - civ.food_security) * FOOD_SECURITY_ADJUST_RATE))

            avg_precip = state.climate.avg_precip_mm if state.climate else 1000.0
            target_ws = target_water_stress(civ.population, avg_precip, civ.tech_level)
            # Fenotipo V2: termorregulación y eficiencia digestiva cambian la necesidad.
            from core.fenotipo_bridge import attach_mods_to_civ, culture_effect, niche_from_state
            _mods = getattr(civ, "_fenotipo_mods", None) or attach_mods_to_civ(state, civ)
            target_ws *= _mods.get("food_need_mult", 1.0)
            # Coevolución: infraestructura cultural modifica el nicho local.
            _sp = state.species.get(getattr(civ, "species_id", None))
            if _sp is not None:
                _cult = culture_effect(civ, _sp, niche_from_state(state, civ))
                target_ws *= _cult["water_mult"]
            civ.water_stress = max(0.0, min(1.0, civ.water_stress + (target_ws - civ.water_stress) * WATER_STRESS_ADJUST_RATE))

    def _maybe_food_water_crisis(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            # Cat. 75: tres capacidades (absorción/adaptación/transformación)
            # amortiguan la severidad, no solo el escalar de antifragilidad.
            damping = resilience_damping(getattr(civ, "resilience_profile", {}))
            if civ.food_security < FOOD_SECURITY_CRISIS_THRESHOLD and state.rng.chance(self.food_security_crisis_chance):
                loss = state.rng.uniform(0.02, 0.08) * damping
                civ.population = max(1, int(civ.population * (1.0 - loss)))
                civ.stability = max(0.0, civ.stability - 0.05 * damping)
                self.bus.emit(Event(
                    type=EventType.FOOD_SECURITY_CRISIS,
                    year=state.year,
                    description=f"{civ.name}: crisis de seguridad alimentaria (seguridad={civ.food_security:.2f})",
                    data={"civ_id": civ.id, "food_security": civ.food_security},
                ))
            if civ.water_stress > WATER_CRISIS_THRESHOLD and state.rng.chance(self.water_crisis_chance):
                civ.stability = max(0.0, civ.stability - 0.04 * damping)
                self.bus.emit(Event(
                    type=EventType.WATER_CRISIS,
                    year=state.year,
                    description=f"{civ.name}: crisis hidrica (estres={civ.water_stress:.2f})",
                    data={"civ_id": civ.id, "water_stress": civ.water_stress},
                ))

    # -- terraformacion (ajusta el Planet real, no un stub) ---------------------

    def _maybe_terraform(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.tech_level < TERRAFORM_TECH_FLOOR:
                continue
            for planet_key in sorted(civ.unlocked_planets):
                if planet_key == "earth":
                    continue
                planet = state.planets.get(planet_key)
                if planet is None or planet.habitability >= 0.95:
                    continue
                if not state.rng.chance(self.terraform_chance):
                    continue
                planet.habitability = min(1.0, planet.habitability + TERRAFORM_RATE)
                if planet.climate is not None:
                    planet.climate.avg_temp_c += (15.0 - planet.climate.avg_temp_c) * 0.05
                    planet.climate.ice_fraction = max(0.0, planet.climate.ice_fraction * 0.9)
                self.bus.emit(Event(
                    type=EventType.PLANET_TERRAFORMED,
                    year=state.year,
                    description=f"{civ.name}: terraforma {planet_key} (habitabilidad={planet.habitability:.2f})",
                    data={"civ_id": civ.id, "planet": planet_key, "habitability": planet.habitability},
                ))

    # -- migracion climatica (mueve poblacion real entre civs) -----------------

    def _maybe_climate_migration(self, state: SimState) -> None:
        living = state.living_civilizations()
        for civ in living:
            if civ.food_security >= MIGRATION_ORIGIN_FOOD_FLOOR and civ.water_stress <= MIGRATION_ORIGIN_WATER_CEIL:
                continue
            candidates = [
                other for other in living
                if other.id != civ.id and other.food_security > MIGRATION_TARGET_FOOD_FLOOR
                and other.water_stress < MIGRATION_TARGET_WATER_CEIL
                and civs_in_contact(civ, other)
            ]
            flujos = leisure_modifier(getattr(civ, "leisure_patterns", {}))
            if (not candidates
                    or not state.rng.chance(self.climate_migration_chance * flujos)):
                continue
            # El corredor real pesa: se migra hacia quien queda más cerca
            # dentro del radio de contacto, no a cualquiera en contacto.
            pesos = [max(0.01, contact_strength(civ, other)) for other in candidates]
            target = state.rng.weighted_choice(candidates, pesos)
            migrants = int(civ.population * state.rng.uniform(0.02, 0.08))
            if migrants <= 0:
                continue
            civ.population = max(1, civ.population - migrants)
            target.population += migrants
            self.bus.emit(Event(
                type=EventType.CLIMATE_MIGRATION,
                year=state.year,
                description=f"{migrants:,} migran de {civ.name} a {target.name} por estres climatico",
                data={"from_civ": civ.id, "to_civ": target.id, "migrants": migrants},
            ))
