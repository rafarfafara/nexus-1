"""
Modulo 5: Civilizaciones — emergencia, poblacion, gobierno, investigacion.

v2 (reescritura completa sobre el esqueleto v1). Cambios centrales:

  - EMERGENCIA MULTIPLE: en v1, con MAX_LIVING_AGENTS=4000 compartido
    entre TODAS las especies del planeta, una sola especie dominante
    acaparaba casi todo el presupuesto de agentes y nunca habia una
    segunda especie con poblacion suficiente para "despertar" en
    simultaneo — no era que el codigo prohibiera multiples civilizaciones
    (una civ colapsada libera su especie automaticamente, el chequeo solo
    excluye especies con civ VIVA), sino que la competencia por un cupo
    de agentes muy chico dejaba a casi todas las demas especies sin
    poblacion suficiente. Con el cupo resuelto por dificultad
    (core/difficulty.py, max_living_agents) y el sorteo de emergencia
    evaluado INDEPENDIENTEMENTE por cada especie candidata (no una unica
    tirada global que elige una sola), pueden coexistir muchas
    civilizaciones de especies distintas.

  - POBLACION REAL: nacimientos y muertes por tasas (por mil habitantes
    por año) que dependen de tecnologia, gobierno, creencia, estabilidad
    y comida disponible — no una curva logistica ciega con tope fijo.
    Incluye hambruna (produccion de comida insuficiente) y epidemias
    (chance ligada a densidad poblacional, mitigada por medicina).

  - GOBIERNO: transicion por poblacion sigue existiendo aca; la
    transicion por INESTABILIDAD (revolucion, guerra civil) vive en
    Modulo 9 (politica/dinastias), que lee civ.stability y las Faction.

  - INVESTIGACION REAL: arbol de tecnologia con 7 categorias, dependencias
    y ramas mutuamente excluyentes (core/tech_tree.py). Cada tecnologia
    descubierta aplica efectos concretos (capacidad de poblacion, fuerza
    militar, radio de contacto, produccion, emisiones, etc.) acumulados
    en civ.tech_effects_accum en vez de un "tier" generico sin semantica.

  - RECURSOS: produccion/consumo real de food/energy/minerals/luxury
    segun bioma de origen y poblacion (core/economy.py), con un modelo de
    flujo + retencion parcial (no acumulacion infinita sin sentido fisico
    a lo largo de cientos de millones de años).
"""

from __future__ import annotations
import math
import os

from core.state import SimState
from core.qsd_pressure import pressure, report_dict, clamp
from core.types import Civilization, Language, Belief, Species, Technology, Event, EventType
from core.genome import decode_traits
from core.grid import latlon_to_cell
from core.tech_tree import (
    TECH_DEFS, CATEGORIES, get_tech, category_of, category_order,
    next_procedural_tier, procedural_tech,
)
from core.economy import RESOURCES, resource_yield_for_biome
from core.dynasty import new_ruler
from core.diplomacy import KnownCivInfo
from core.geography import unlock_planet, planet_carrying_capacity
from core.reflex_engine import (
    can_persist_as_information, inherit_eternal, seed_legacy, store_eternal,
)
from core.emergence_readers import (
    bias_modifiers, epistemology_research_modifier, future_research_weights,
)
from core.cultural_fields import complexity_modifier
from modules.base import Module

AWAKENING_CHECK_YEARS = 500_000
CIV_EVENT_STEP_YEARS = 1_000

GOVERNMENT_THRESHOLDS = (
    (150, "tribal"),
    (5_000, "chiefdom"),
    (100_000, "estado"),
    (math.inf, "imperio"),
)

POP_SOFT_CAP_BASE = 2_000_000
GOVERNMENT_CHANGE_COOLDOWN_YEARS = 20_000  # amortigua oscilacion caotica cerca de un umbral

RESOURCE_CARRYOVER = {"food": 0.3, "energy": 0.6, "minerals": 0.7, "luxury": 0.5}
RESOURCE_DEMAND_PER_CAPITA_BASE = {"food": 1.0, "energy": 0.01, "minerals": 0.005, "luxury": 0.002}

BELIEF_BIRTH_BONUS = {
    "animismo": 1.1, "politeismo": 1.0, "monoteismo": 1.1,
    "ateismo": 0.8, "pantheismo": 0.9,
}
GOVERNMENT_BIRTH_BONUS = {"tribal": 1.0, "chiefdom": 1.0, "estado": 0.9, "imperio": 0.8}


def _government_for_population(population: int) -> str:
    for threshold, name in GOVERNMENT_THRESHOLDS:
        if population < threshold:
            return name
    return "imperio"


MULT_EFFECT_CAP = 1e6
PER_KEY_MULT_CAP = {
    # 10,000x el soft cap base (2M) = 20.000 millones de habitantes tope:
    # generoso para una civilizacion Kardashev alto (multi-planetaria),
    # pero no las 10^12+ personas que salian sin este tope especifico.
    "population_capacity_mult": 1e4,
}
# Tope a los efectos "*_mult" acumulados. Bug real detectado probando una
# corrida de 2M años: mas alla del arbol escrito a mano, la investigacion
# sigue generando nodos PROCEDURALES indefinidamente (core/tech_tree.py),
# y cada uno que toca una clave "_mult" (ej: population_capacity_mult) se
# COMBINA MULTIPLICANDO contra el acumulado anterior. Con cientos de nodos
# procedurales investigados (posible en corridas largas: la investigacion
# se acelera con la poblacion, y la poblacion crece con population_capacity
# _mult — retroalimentacion positiva sin freno), el acumulado escala como
# ~5^N y en unos pocos cientos de tecnologias da numeros sin sentido fisico
# (poblacion, CO2 y PBI se fueron a ~10^77 en la prueba). Mismo patron que
# el bug de "2**tier" de v1 (ver TECH_POWER_GROWTH_PER_TIER mas abajo),
# resuelto igual: un tope duro, generoso pero finito.


def accumulate_mult_effect(civ: Civilization, key: str, value: float, cap: float = None) -> None:
    if cap is None:
        cap = PER_KEY_MULT_CAP.get(key, MULT_EFFECT_CAP)
    current = civ.tech_effects_accum.get(key, 1.0)
    civ.tech_effects_accum[key] = min(cap, current * value)


def apply_tech_effects(state: SimState, civ: Civilization, effects: dict, bus=None) -> None:
    """Aplica los efectos de una tecnologia sobre el estado acumulado de la
    civilizacion. Claves '*_mult' se combinan multiplicando (bonus
    compuestos, con tope — ver MULT_EFFECT_CAP), el resto sumando.
    'unlocks_planet' dispara colonizacion real (core/geography.py) la
    PRIMERA vez que la civ alcanza ese planeta — varias tecnologias de
    transporte apuntan al mismo planeta a distintos tiers (llegar,
    asentarse, colonia plena), asi que solo la primera cuenta como
    "nuevo"."""
    for key, value in effects.items():
        if key == "unlocks_planet":
            if value not in civ.unlocked_planets:
                civ.unlocked_planets.add(value)
                _colonize_planet(state, civ, value, bus)
            continue
        if key.endswith("_mult"):
            accumulate_mult_effect(civ, key, value)
        else:
            civ.tech_effects_accum[key] = civ.tech_effects_accum.get(key, 0.0) + value


COLONY_SEED_POPULATION_FRACTION = 0.02  # fraccion de la poblacion total que migra a fundar la colonia
COLONY_SEED_TREASURY_PER_CAPITA = 150.0  # colchon inicial menor que _found_civilization (300/capita): una colonia parte con menos que una civilizacion nueva


def _colonize_planet(state: SimState, civ: Civilization, planet_key: str, bus=None) -> None:
    planet = unlock_planet(state, planet_key, state.year)
    planet.colonizers.add(civ.id)
    state.territory.claim(planet_key, 0, civ.id, state.year)

    capacity = planet_carrying_capacity(planet, development_level=1.0, tech_level=civ.tech_level)
    capacity_bonus = min(2.0, capacity / 1e9 * 0.1)
    civ.tech_effects_accum["population_capacity_mult"] = (
        civ.tech_effects_accum.get("population_capacity_mult", 1.0) * (1.0 + capacity_bonus)
    )

    # Fase 7: poblacion real por planeta -- colonizar dejaba de ser solo
    # "existe un planeta con clima generado" (colonizado pero deshabitado
    # en la practica, toda la produccion seguia leyendo el planeta natal
    # via civ.population/civ.treasury unicos). Ahora una fraccion real de
    # la poblacion migra a fundar la colonia.
    if not civ.population_by_planet:
        civ.population_by_planet = {civ.planet: civ.population}
    source_key = civ.planet if civ.planet in civ.population_by_planet else max(
        civ.population_by_planet, key=civ.population_by_planet.get, default=civ.planet)
    available = civ.population_by_planet.get(source_key, civ.population)
    seed_population = min(max(10, int(civ.population * COLONY_SEED_POPULATION_FRACTION)), max(0, available - 10))
    if seed_population > 0:
        civ.population_by_planet[source_key] = available - seed_population
    civ.population_by_planet[planet_key] = civ.population_by_planet.get(planet_key, 0) + seed_population

    if not civ.treasury_by_planet:
        civ.treasury_by_planet = {civ.planet: dict(civ.treasury)}
    civ.treasury_by_planet.setdefault(planet_key, {
        r: max(20.0, seed_population * COLONY_SEED_TREASURY_PER_CAPITA) for r in RESOURCES
    })

    # Fase C (VIII): una civ con fusion mente-codigo no solo lleva gente:
    # lleva su archivo y su worldview. La colonia hereda el linaje.
    legacy = seed_legacy(civ, state, planet_key, state.year)
    if legacy is not None and bus is not None:
        bus.emit(Event(
            type=EventType.REFLEX_SEEDING,
            year=state.year,
            description=(f"{civ.name}: siembra en {planet_key} con "
                         f"{len(legacy['memory_fingerprints'])} huellas heredadas"),
            data={"civ_id": civ.id, "planet": planet_key,
                  "memory_fingerprints": len(legacy["memory_fingerprints"])},
        ))

    if bus is not None:
        bus.emit(Event(
            type=EventType.PLANET_COLONIZED,
            year=state.year,
            description=f"{civ.name} coloniza {planet_key} ({seed_population:,} colonos)",
            data={"civ_id": civ.id, "planet": planet_key, "seed_population": seed_population},
        ))

    # Fase 10: el planeta puede tener vida nativa preexistente (rifada al
    # generarlo, core/geography.py:_maybe_seed_native_life) -- el primer
    # contacto real ocurre aca, al colonizar, no en el chequeo periodico
    # de modules/m8_diplomacy.py:_discover_contacts (que asume ambas
    # civs ya se "unlockearon" mutuamente).
    if planet.native_seed is not None and not planet.native_contacted:
        planet.native_contacted = True
        _spawn_native_civilization(state, civ, planet, planet_key, bus)


def _spawn_native_civilization(state: SimState, contactor: Civilization, planet, planet_key: str, bus=None) -> None:
    """Vida nativa que ya estaba ahi -- nace ya organizada (sin agentes
    de Estrato 1 detras: reevolucionar un segundo planeta agente-por-
    agente multiplicaria el costo computacional sin cambiar la narrativa
    real, que es el contacto). El primer contacto dispara diplomacia
    REAL (core/diplomacy.py, core/contact.py), no solo un evento de
    logging: relacion + memoria mutua ya pobladas, unlocked_planets
    simetrico para que civs_in_contact() siga viendo contacto en los
    chequeos de guerra/comercio/cultura de aca en adelante."""
    population = planet.native_seed["population"]

    lang = Language(id=state.next_id("language"))
    state.languages[lang.id] = lang
    belief = Belief(
        id=state.next_id("belief"),
        kind=state.rng.weighted_choice(
            ["animismo", "politeismo", "monoteismo", "ateismo", "pantheismo"], [30, 30, 25, 10, 5]),
        deities=state.rng.randint(0, 7),
    )
    state.beliefs[belief.id] = belief

    native_sp = Species(
        id=state.next_id("species"), name=f"nativo-{planet_key}",
        parent_id=None, born_year=state.year, population=population,
    )
    state.species[native_sp.id] = native_sp
    state.total_species += 1
    from core.fenotipo_bridge import attach_from_species
    attach_from_species(state, native_sp)  # nativos también tienen fenotipo

    lat, lon = state.rng.uniform(-90.0, 90.0), state.rng.uniform(-180.0, 180.0)
    yields = resource_yield_for_biome(None)

    native_civ = Civilization(
        id=state.next_id("civilization"), name=f"nativo-{state.next_id('civ_name')}",
        species_id=native_sp.id, born_year=state.year, lat=lat, lon=lon,
        planet=planet_key, population=population,
        language_id=lang.id, belief_id=belief.id,
        government=_government_for_population(population),
        research_allocation={c: 100.0 / len(CATEGORIES) for c in CATEGORIES},
    )
    native_civ.unlocked_planets = {planet_key, contactor.planet}
    native_civ.population_by_planet = {planet_key: population}
    from core.fenotipo_bridge import attach_mods_to_civ
    attach_mods_to_civ(state, native_civ)
    native_civ.treasury = {r: max(100.0, population * 300.0 * (yields.get(r, 0.5) / 2.0)) for r in RESOURCES}
    native_civ.treasury_by_planet = {planet_key: dict(native_civ.treasury)}

    # Nace ya inteligente y organizada (no evoluciona por Estrato 1) --
    # mismo piso tecnologico minimo que cualquier civilizacion fundada
    # via _found_civilization (fuego + herramientas de piedra), no
    # arranca en cero absoluto.
    for key in ("energy_fire", "mat_stone"):
        tdef = TECH_DEFS[key]
        native_civ.known_tech_keys.add(key)
        apply_tech_effects(state, native_civ, tdef.effects, bus)

    ruler = new_ruler(state, native_civ.id, state.year, dynasty_name=f"dinastia-{native_civ.name}")
    state.rulers[ruler.id] = ruler
    native_civ.ruler_id = ruler.id
    native_civ.dynasty_name = ruler.dynasty_name

    state.civilizations[native_civ.id] = native_civ
    state.alive_civilization_ids.add(native_civ.id)
    state.total_civilizations += 1
    state.territory.claim(planet_key, 0, native_civ.id, state.year)

    contactor.unlocked_planets.add(planet_key)

    rel = state.get_relationship(contactor.id, native_civ.id)
    rel.last_contact_year = state.year
    mem_contactor = state.get_memory(contactor.id)
    mem_native = state.get_memory(native_civ.id)
    mem_contactor.known_civs[native_civ.id] = KnownCivInfo(
        discovered_year=state.year, known_location=(lat, lon, planet_key),
        known_tech_level=native_civ.tech_level, known_military_strength=native_civ.military_strength,
    )
    mem_native.known_civs[contactor.id] = KnownCivInfo(
        discovered_year=state.year, known_location=(contactor.lat, contactor.lon, contactor.planet),
        known_tech_level=contactor.tech_level, known_military_strength=contactor.military_strength,
    )

    if bus is not None:
        bus.emit(Event(
            type=EventType.FIRST_CONTACT_NATIVE,
            year=state.year,
            description=(
                f"{contactor.name} encuentra vida inteligente nativa en {planet_key}: "
                f"{native_civ.name} ({population:,} hab.)"
            ),
            data={"contactor_civ_id": contactor.id, "native_civ_id": native_civ.id, "planet": planet_key},
        ))


class CivilizationModule(Module):
    def setup(self, state: SimState) -> None:
        self._tech_speed = self.config.tuned.get("research_speed_mult", 1.0)
        self.faction_formation_threshold = self.config.tuned.get("faction_formation_threshold", 0.5)
        self.famine_base_chance = self.config.tuned.get("famine_base_chance", 0.008)
        self.resource_regen_variance = self.config.tuned.get("resource_regen_variance", 0.3)
        self.luxury_goods_scarcity = self.config.tuned.get("luxury_goods_scarcity", 0.5)
        self.procedure_tech_tier_boost = self.config.tuned.get("procedure_tech_tier_boost", 1.0)
        self.tech_discovery_variance = self.config.tuned.get("tech_discovery_variance", 0.5)
        self.civilization_cap_multiplier = self.config.tuned.get("civilization_cap_multiplier", 1.0)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % AWAKENING_CHECK_YEARS == 0:
            self._maybe_emerge_intelligence(state)

        if state.year > 0 and state.year % CIV_EVENT_STEP_YEARS == 0:
            self._update_civilizations(state)

    # -- emergencia (multiple, independiente por especie) --------------------

    def _maybe_emerge_intelligence(self, state: SimState) -> None:
        already_civilized = {
            state.civilizations[i].species_id for i in state.alive_civilization_ids
        }
        min_pop = self.config.tuned.get("min_pop_for_intelligence", 50)
        min_age = self.config.tuned.get("min_age_for_intelligence_yr", 500_000)
        awakening_chance = self.config.tuned.get("awakening_chance", 0.2)

        candidates = [
            sp for sp in state.living_species()
            if sp.id not in already_civilized
            and sp.population >= min_pop
            and (state.year - sp.born_year) >= min_age
        ]
        for sp in candidates:
            if not state.rng.chance(awakening_chance):
                continue
            weight = 0.5
            if sp.representative_genome:
                weight = max(0.05, decode_traits(sp.representative_genome)["cognitive_complexity"])
            if state.rng.chance(min(0.95, weight)):
                self._found_civilization(state, sp)

    def _found_civilization(self, state: SimState, sp) -> None:
        civ_population = max(25, int(sp.population * state.rng.uniform(0.2, 0.6)))

        lang = Language(id=state.next_id("language"))
        state.languages[lang.id] = lang

        belief = Belief(
            id=state.next_id("belief"),
            kind=self._pick_belief(state),
            deities=state.rng.randint(0, 7),
        )
        state.beliefs[belief.id] = belief

        origin_lat = sp.traits.get("origin_lat", 0.0)
        origin_lon = sp.traits.get("origin_lon", 0.0)

        civ = Civilization(
            id=state.next_id("civilization"),
            name=f"civ-{state.next_id('civ_name')}",
            species_id=sp.id,
            born_year=state.year,
            lat=origin_lat,
            lon=origin_lon,
            population=civ_population,
            language_id=lang.id,
            belief_id=belief.id,
            government=_government_for_population(civ_population),
            research_allocation={c: 100.0 / len(CATEGORIES) for c in CATEGORIES},
        )
        state.civilizations[civ.id] = civ
        state.alive_civilization_ids.add(civ.id)
        state.total_civilizations += 1
        from core.fenotipo_bridge import attach_mods_to_civ
        attach_mods_to_civ(state, civ)

        # Fase C (IX): una civ nacida donde murio otra hereda parte de su
        # archivo y de sus capacidades reflexivas (path-dependency real).
        inherited = inherit_eternal(state, civ)
        if inherited is not None:
            self.bus.emit(Event(
                type=EventType.REFLEX_ETERNITY,
                year=state.year,
                description=(f"{civ.name} hereda el archivo eterno de "
                             f"{inherited.get('name', 'una civ anterior')}"),
                data={"civ_id": civ.id, "source_civ_id": inherited.get("civ_id"),
                      "direction": "inherited",
                      "capacities": dict(civ.reflex_capacities)},
            ))

        for key in ("energy_fire", "mat_stone"):
            tdef = TECH_DEFS[key]
            civ.known_tech_keys.add(key)
            apply_tech_effects(state, civ, tdef.effects, self.bus)

        fire_def = TECH_DEFS["energy_fire"]
        fire = Technology(
            id=state.next_id("technology"),
            name=fire_def.name,
            year=state.year,
            tier=0,
            power_watts=civ_population * fire_def.effects.get("power_per_capita", 1e3),
        )
        state.technologies[fire.id] = fire
        civ.tech_ids.append(fire.id)
        civ.tech_level = 0.0

        col, row = latlon_to_cell(origin_lat, origin_lon, state.world.grid_w, state.world.grid_h)
        tile_id = row * state.world.grid_w + col
        state.territory.claim("earth", tile_id, civ.id, state.year)

        ruler = new_ruler(state, civ.id, state.year, dynasty_name=f"dinastia-{civ.name}")
        state.rulers[ruler.id] = ruler
        civ.ruler_id = ruler.id
        civ.dynasty_name = ruler.dynasty_name

        # biome_map es numpy ndarray en esta version (types.py lo declara
        # list pero m2_climate lo construye como array): `if arr` rompe con
        # "truth value of an array is ambiguous" — bug real disparado al
        # fundar la primera civilizacion. Se prueba contra None.
        biome = state.climate.biome_at(col, row, state.world.grid_w) \
            if state.climate.biome_map is not None else None
        yields = resource_yield_for_biome(biome)
        # Tesoro inicial ESCALADO CON LA POBLACION (no un monto fijo): bug
        # real detectado probando 30M años — un monto fijo de ~50-150 daba
        # <0.1 comida/capita a una civilizacion de miles de habitantes,
        # condenandola a hambruna instantanea y colapso en ~10.000 años sin
        # importar bioma ni tasas demograficas (85 civilizaciones nacieron
        # y las 85 colapsaron identicamente). 300/capita en un bioma
        # promedio (yield~2) da un colchon inicial razonable — el
        # ciclo de produccion/consumo (ver _produce_and_consume_resources)
        # sigue siendo lo que determina la sostenibilidad a largo plazo.
        civ.treasury = {
            r: max(100.0, civ_population * 300.0 * (yields.get(r, 0.5) / 2.0))
            for r in RESOURCES
        }
        civ.population_by_planet = {"earth": civ_population}
        civ.treasury_by_planet = {"earth": dict(civ.treasury)}

        self.bus.emit(Event(
            type=EventType.INTELLIGENCE_EMERGED,
            year=state.year,
            description=(
                f"Inteligencia emerge en {sp.name} (pob={sp.population}, "
                f"edad={state.year - sp.born_year:,} años) -> {civ.name}"
            ),
            data={"civ_id": civ.id, "species_id": sp.id},
        ))
        self.bus.emit(Event(
            type=EventType.CIVILIZATION_BORN,
            year=state.year,
            description=(
                f"Civilizacion {civ.name}: creencia '{belief.kind}', "
                f"{civ.population} hab., gobierno '{civ.government}'"
            ),
            data={"civ_id": civ.id, "belief": belief.kind, "population": civ.population},
        ))

    def _pick_belief(self, state: SimState) -> str:
        pref = self.config.civilization.dominant_belief
        if pref != "qsd":
            return pref
        kinds = ["animismo", "politeismo", "monoteismo", "ateismo", "pantheismo"]
        weights = [30, 30, 25, 10, 5]
        return state.rng.weighted_choice(kinds, weights)

    # -- ciclo economico-demografico-tecnologico por civilizacion ------------

    def _update_civilizations(self, state: SimState) -> None:
        dt_years = CIV_EVENT_STEP_YEARS
        for civ in list(state.living_civilizations()):
            self._produce_and_consume_resources(state, civ, dt_years)
            self._update_population(state, civ, dt_years)
            if civ.collapsed:
                self._collapse_civilization(state, civ, "colapso poblacional")
                continue
            self._maybe_epidemic(state, civ)
            if civ.collapsed:
                self._collapse_civilization(state, civ, "epidemia")
                continue
            self._update_government(state, civ)
            self._advance_research(state, civ, dt_years)
            self._update_culture_value(state, civ)
            self._update_military_strength(state, civ)

    def _update_military_strength(self, state: SimState, civ: Civilization) -> None:
        tech_bonus = civ.tech_effects_accum.get("military_strength", 0.0)
        civ.military_strength = (1.0 + tech_bonus) * math.log10(max(civ.population, 10))

    def _planet_world_climate(self, state: SimState, planet_key: str):
        """(world, climate, resource_mult) para planet_key -- "earth" es
        el planeta natal (state.world/state.climate); cualquier otro
        busca state.planets (Estrato 9: clima completo generado por
        planeta). Fallback al natal si el planeta no tiene clima
        generado todavia (no deberia pasar una vez colonizado, pero
        evita un crash si el orden de eventos lo dejara a medio armar)."""
        if planet_key == "earth" or planet_key not in state.planets:
            return state.world, state.climate, 1.0
        planet = state.planets[planet_key]
        if planet.world is None or planet.climate is None:
            return state.world, state.climate, 1.0
        return planet.world, planet.climate, planet.resource_mult

    def _reconcile_by_planet(self, civ: Civilization) -> None:
        """Fase 7: cerrar el circulo de population_by_planet/
        treasury_by_planet sin tocar los DOCENAS de sitios en otros
        modulos que mutan civ.population/civ.treasury directo (guerra,
        corrupcion, comercio, epidemia, IA rogue, crimen, etc.) -- en vez
        de perseguir cada uno, se reabsorbe la diferencia
        proporcionalmente antes de producir/crecer este tick. Para una
        civ de un solo planeta esto es un no-op exacto (un unico share
        que ya suma el 100%)."""
        if not civ.population_by_planet:
            civ.population_by_planet = {civ.planet: civ.population}
        total_pop = sum(civ.population_by_planet.values())
        if total_pop > 0 and civ.population != total_pop:
            ratio = civ.population / total_pop
            for key in civ.population_by_planet:
                civ.population_by_planet[key] = max(0, int(civ.population_by_planet[key] * ratio))

        if not civ.treasury_by_planet:
            civ.treasury_by_planet = {civ.planet: dict(civ.treasury)}
        for resource in RESOURCES:
            total = sum(t.get(resource, 0.0) for t in civ.treasury_by_planet.values())
            target = civ.treasury.get(resource, 0.0)
            if total > 1e-9 and abs(target - total) > 1e-6:
                ratio = target / total
                for t in civ.treasury_by_planet.values():
                    t[resource] = t.get(resource, 0.0) * ratio

    def _produce_and_consume_resources(self, state: SimState, civ: Civilization, dt_years: int) -> None:
        # Fase 7: cada planeta colonizado produce/consume segun SU PROPIO
        # clima y SU PROPIA poblacion local -- antes toda la produccion
        # leia unicamente civ.population contra un solo planeta (Fase 3
        # ya arreglo CUAL planeta se lee para civ.planet, pero seguia
        # siendo uno solo).
        self._reconcile_by_planet(civ)

        weighted_food_flow = 0.0
        total_food_flow_weight = 0.0

        for planet_key, local_pop in list(civ.population_by_planet.items()):
            world, climate, resource_mult = self._planet_world_climate(state, planet_key)
            col, row = latlon_to_cell(civ.lat, civ.lon, world.grid_w, world.grid_h)
            biome = climate.biome_at(col, row, world.grid_w) if climate.biome_map is not None else None
            yields = resource_yield_for_biome(biome)
            production_mult = civ.tech_effects_accum.get("production_bonus", 1.0) * resource_mult

            local_treasury = civ.treasury_by_planet.setdefault(planet_key, {})
            local_food_flow = 1.0
            for resource in RESOURCES:
                base_yield = yields.get(resource, 0.2)
                produced = base_yield * local_pop * production_mult * dt_years
                demand_mult = 1.0 + (civ.tech_level * 0.3 if resource != "food" else 0.0)
                consumed = RESOURCE_DEMAND_PER_CAPITA_BASE[resource] * local_pop * dt_years * demand_mult
                carry = RESOURCE_CARRYOVER[resource]
                prev = local_treasury.get(resource, 0.0)
                local_treasury[resource] = max(0.0, prev * carry + produced - consumed)
                if resource == "food":
                    local_food_flow = produced / max(1.0, consumed)

            if local_pop > 0:
                weighted_food_flow += local_food_flow * local_pop
                total_food_flow_weight += local_pop

        # civ.food_flow_ratio (produccion/consumo de ESTE tick, promedio
        # ponderado por poblacion entre planetas) -- bug real detectado
        # probando 25M años: food_ratio en _update_population se calculaba
        # SOLO del stock acumulado (treasury), que decae geometricamente
        # por RESOURCE_CARRYOVER incluso en equilibrio exacto (produccion
        # == consumo): una civ perfectamente autosuficiente igual
        # convergia a stock=0 y "hambruna" segun ese calculo (14/14 civs
        # colapsadas en 5.000-12.000 años en biomas de yield<=demanda,
        # identico con o sin cambios de Fase 2). El stock sigue
        # importando como colchon ante malas rachas, pero ya no es la
        # UNICA señal de seguridad alimentaria.
        civ.food_flow_ratio = (weighted_food_flow / total_food_flow_weight) if total_food_flow_weight > 0 else 1.0

        # Agregado: todo el resto del motor (ley, diplomacia, comercio,
        # figuras) sigue leyendo civ.treasury unico, sin saber de planetas.
        for resource in RESOURCES:
            civ.treasury[resource] = sum(t.get(resource, 0.0) for t in civ.treasury_by_planet.values())

        prices = state.market.prices
        civ.gdp = sum(civ.treasury.get(r, 0.0) * prices.get(r, 1.0) for r in ("energy", "minerals", "luxury"))
        civ.gdp_history.append(civ.gdp)
        if len(civ.gdp_history) > 500:
            civ.gdp_history.pop(0)

    def _update_population(self, state: SimState, civ: Civilization, dt_years: int) -> None:
        base_birth = self.config.tuned.get("base_birth_rate_per_1000", 40.0)
        base_death = self.config.tuned.get("base_death_rate_per_1000", 30.0)

        tech_birth_mod = 1.0 - min(0.6, civ.tech_level / 20.0)
        gov_bonus = GOVERNMENT_BIRTH_BONUS.get(civ.government, 1.0)
        belief = state.beliefs.get(civ.belief_id)
        belief_kind = belief.kind if belief else "undefined"
        belief_birth_bonus = BELIEF_BIRTH_BONUS.get(belief_kind, 1.0)
        # bug real detectado probando 25M años: stability_mod penalizaba
        # birth_rate multiplicativamente incluso con estabilidad SANA
        # (0.7-0.8), sin una reduccion equivalente de death_rate (que solo
        # tiene war_penalty por estabilidad BAJA, umbral 0.6). Una tasa neta
        # apenas negativa (nacimientos ligeramente por debajo de muertes)
        # se composicionaba via (1+r)**dt_years sobre 1000 años y colapsaba
        # la poblacion a la mitad cada tick (clamp de -50%), sin importar
        # comida ni bioma: 14/14 civs colapsadas en 5.000-12.000 años en
        # una corrida, identico con civs recien nacidas en biomas con
        # superavit de recursos. Simetrico con war_penalty: sin penalizacion
        # de estabilidad sobre el umbral de 0.6.
        stability_mod = 1.0 if civ.stability >= 0.6 else max(0.2, civ.stability / 0.6)

        food_stability_bonus = civ.tech_effects_accum.get("food_stability", 0.0)
        food_per_capita = civ.treasury.get("food", 0.0) / max(1, civ.population)
        stock_ratio = (food_per_capita / 500.0) * (1.0 + food_stability_bonus)
        # food_ratio es lo mejor entre el stock acumulado (colchon ante
        # malas rachas) y la autosuficiencia de ESTE tick (food_flow_ratio):
        # una civ que produce lo que consume no deberia morir de hambre
        # solo porque el stock decayo por RESOURCE_CARRYOVER.
        food_ratio = min(1.0, max(stock_ratio, civ.food_flow_ratio))

        birth_rate = base_birth * tech_birth_mod * gov_bonus * belief_birth_bonus * stability_mod * (0.3 + 0.7 * food_ratio)
        birth_rate += civ.tech_effects_accum.get("birth_rate_bonus", 0.0) * base_birth
        birth_rate = max(2.0, min(60.0, birth_rate))

        tech_death_reduction = civ.tech_effects_accum.get("death_rate_reduction", 0.0)
        war_penalty = (1.0 - civ.stability) * 20.0 if civ.stability < 0.6 else 0.0
        starvation_penalty = 0.0
        if food_ratio < 0.5:
            starvation_penalty = 25.0 * (1.0 - food_ratio / 0.5)

        death_rate = base_death - tech_death_reduction + war_penalty + starvation_penalty
        death_rate = max(1.0, min(80.0, death_rate))

        civ.births_per_year = birth_rate * civ.population / 1000.0
        civ.deaths_per_year = death_rate * civ.population / 1000.0

        # bug real detectado probando 25M años, dos vueltas: primero
        # componer (1+r)**dt_years y clampear el RESULTADO a un +/-X% fijo
        # por tick (probado con 50% y con 8%) convertia esa constante
        # arbitraria en la tasa de crecimiento real de facto en cuanto
        # nacimiento != muerte (la composicion sobre dt_years=1000 satura
        # cualquier clamp fijo con una brecha minima) -- 50% daba
        # explosion a miles de millones en 100.000 años, 8% daba una
        # civilizacion que tarda 5x mas que el pueblo cazador-recolector
        # mas lento documentado en duplicarse. Ninguna constante fija es
        # correcta para TODOS los contextos (una civ en guerra/hambruna
        # cronica y una en paz con medicina moderna no deberian crecer a
        # la misma tasa tope) -- el contexto (tech/gobierno/creencia/
        # estabilidad/comida) ya determina birth_rate y death_rate
        # arriba; lo que hacia falta era intergrar ESA tasa correctamente
        # sobre dt_years, no volver a clampear el resultado.
        #
        # Solucion cerrada de la ecuacion logistica (dP/dt = r*P*(1-P/K)),
        # que YA modela nacimiento/muerte + capacidad de carga en una sola
        # formula continua: crece ~exponencial cuando la poblacion esta
        # lejos de la capacidad K, se autolimita suave cerca de K (sin
        # necesidad de un factor de amortiguacion posterior ad-hoc), y
        # decae hacia 0 (no hacia K) cuando la muerte domina -- sin clamp
        # arbitrario en ningun caso, el techo real es K (capacidad de
        # carga: soft_cap, que a su vez es contextual via
        # population_capacity_mult acumulado de tecnologia).
        raw_growth_per_year = (birth_rate - death_rate) / 1000.0
        capacity_mult = civ.tech_effects_accum.get("population_capacity_mult", 1.0)
        soft_cap = POP_SOFT_CAP_BASE * capacity_mult

        p0 = float(civ.population)
        if p0 <= 0.0:
            new_population = 0.0
        else:
            r = raw_growth_per_year
            k = soft_cap
            exponent = -r * dt_years
            if exponent > 700:  # e^700 ya desborda un double: la civ decae a 0 igual
                new_population = 0.0
            else:
                a = (k - p0) / p0
                denom = 1.0 + a * math.exp(exponent)
                if denom <= 1e-9:
                    # Asintota matematica del modelo (poblacion YA sobre
                    # capacidad y con muerte dominante: ambas presiones
                    # apuntan para el mismo lado) -- se resuelve como
                    # decaimiento exponencial simple en vez de dividir
                    # por un denominador que cruza cero.
                    new_population = p0 * math.exp(r * dt_years)
                else:
                    new_population = k / denom

        civ.population = max(0, int(new_population))

        # Fase 7: el crecimiento/decaimiento se calcula agregado (misma
        # formula logistica ya validada, sin duplicarla N veces con el
        # riesgo de reintroducir el bug de colapso/explosion) y se
        # redistribuye proporcionalmente entre planetas -- cada colonia
        # crece/decae al mismo ritmo relativo que el conjunto, en vez de
        # perder su distribucion. _reconcile_by_planet ya dejo
        # population_by_planet sincronizado con el civ.population DE
        # ANTES de este calculo (p0), asi que ese es el total correcto
        # para la razon.
        if p0 > 0 and civ.population_by_planet:
            ratio = civ.population / p0
            for key in civ.population_by_planet:
                civ.population_by_planet[key] = max(0, int(civ.population_by_planet[key] * ratio))

        if civ.population > soft_cap:
            overflow = (civ.population - soft_cap) / soft_cap
            civ.stability = max(0.0, civ.stability - overflow * 0.01)
        else:
            civ.stability = min(1.0, civ.stability + 0.001)

        if starvation_penalty > 5.0:
            self.bus.emit(Event(
                type=EventType.FAMINE,
                year=state.year,
                description=f"{civ.name}: hambruna (comida/capita={food_per_capita:.1f})",
                data={"civ_id": civ.id, "food_ratio": food_ratio},
            ))
            civ.stability = max(0.0, civ.stability - 0.02)

    def _maybe_epidemic(self, state: SimState, civ: Civilization) -> None:
        base_chance = self.config.tuned.get("epidemic_base_chance", 0.01)
        density_factor = min(3.0, civ.population / 500_000.0)
        resistance = civ.tech_effects_accum.get("epidemic_resistance", 0.0)
        chance = base_chance * max(0.05, density_factor) * (1.0 - min(0.9, resistance)) * (CIV_EVENT_STEP_YEARS / 1_000_000.0)
        if state.rng.chance(max(0.0, min(1.0, chance))):
            severity = state.rng.uniform(0.05, 0.4) * (1.0 - min(0.7, resistance))
            deaths = int(civ.population * severity)
            civ.population = max(0, civ.population - deaths)
            civ.stability = max(0.0, civ.stability - 0.15)
            self.bus.emit(Event(
                type=EventType.EPIDEMIC,
                year=state.year,
                description=f"{civ.name}: epidemia mata {deaths:,} ({severity*100:.0f}%)",
                data={"civ_id": civ.id, "deaths": deaths, "severity": severity},
            ))

    def _collapse_civilization(self, state: SimState, civ: Civilization, reason: str) -> None:
        # Fase C (X): la identidad persiste como informacion aunque caiga el
        # ultimo agente. No se da dos veces: una vez persistida, el colapso
        # real llega cuando otra causa (guerra, epidemia) la termina.
        if can_persist_as_information(civ) and not civ.information_persistence:
            civ.information_persistence = True
            civ.population = max(1, civ.population)
            self.bus.emit(Event(
                type=EventType.REFLEX_PERSISTENCE,
                year=state.year,
                description=(f"{civ.name}: el ultimo agente cae, pero la identidad "
                             f"persiste como informacion ({reason})"),
                data={"civ_id": civ.id, "reason": reason,
                      "level": civ.kardashev_reflexive},
            ))
            return
        # Fase C (IX): parte del archivo sobrevive al colapso.
        eternal = store_eternal(state, civ)
        if eternal is not None:
            self.bus.emit(Event(
                type=EventType.REFLEX_ETERNITY,
                year=state.year,
                description=(f"{civ.name}: {len(eternal['memories'])} memorias "
                             f"y su worldview sobreviven al colapso"),
                data={"civ_id": civ.id, "planet": civ.planet,
                      "memories": len(eternal["memories"])},
            ))
        civ.extinct_year = state.year
        civ.collapse_reason = reason
        state.alive_civilization_ids.discard(civ.id)
        collapse_data = {"civ_id": civ.id, "reason": reason}
        # NEXUS-CausalBench: coeficientes qsd reales del tick, derivados del SimState.
        # Con el flag apagado el evento es byte-idéntico al de NEXUS-0 v3.
        if os.environ.get("NEXUS_CAUSAL_DAG") == "1":
            factors = {
                "anomalia_termica": clamp(1.0 - getattr(civ, "stability", 0.7)),
                "deficit_alimentario": clamp(1.0 - getattr(civ, "sectors", {}).get("primario", 0.7)),
                "alfabetizacion": clamp(1.0 - getattr(civ, "literacy", {}).get("masa", 0.02)),
                "guerra_externa": clamp((getattr(civ, "wars", 0) or 0) / 10.0),
                "corrupcion": clamp(getattr(civ, "corruption", 0.2)),
            }
            rep = pressure(0.8, factors, composition="or", mode="instant")
            q = report_dict(rep)
            q["source"] = "tick_capture"  # coeficientes derivados del SimState en este tick
            collapse_data["qsd"] = q
        self.bus.emit(Event(
            type=EventType.CIVILIZATION_COLLAPSED,
            year=state.year,
            description=f"{civ.name} colapsa ({reason})",
            data=collapse_data,
        ))

    def _update_government(self, state: SimState, civ: Civilization) -> None:
        # NEXUS-1 (A): con el flag ON el sistema político es el vector continuo;
        # no se elige una etiqueta de gobierno por umbral de población.
        if os.environ.get("NEXUS_POWER_VECTOR") == "1":
            return
        new_gov = _government_for_population(civ.population)
        if new_gov == civ.government:
            return

        # bug real detectado con Fase 10 (civ nativa chica, poblacion
        # inestable en su primer tramo de vida): sin cooldown, una
        # poblacion que oscila alrededor de un umbral (GOVERNMENT_THRESHOLDS)
        # cambia de gobierno CASI CADA TICK, y cada cambio dispara una
        # Figura (tirano/legislador, modules/m6_figures.py) que empuja
        # stability +/- -- eso realimenta birth/death_rate (via los
        # umbrales de stability_mod/war_penalty en _update_population) y
        # amplifica la oscilacion en vez de dejarla asentarse: una civ
        # chica y fragil puede quedar en un ciclo caotico de crecer-
        # colapsar-crecer hasta morir. Cooldown minimo entre cambios de
        # gobierno (independiente de cuantos ticks pasen entremedio).
        if civ.government_changed_year is not None and state.year - civ.government_changed_year < GOVERNMENT_CHANGE_COOLDOWN_YEARS:
            return

        old_gov = civ.government
        civ.government = new_gov
        civ.government_changed_year = state.year
        self.bus.emit(Event(
            type=EventType.GOVERNMENT_CHANGED,
            year=state.year,
            description=f"{civ.name}: '{old_gov}' -> '{new_gov}' ({civ.population} hab.)",
            data={"civ_id": civ.id, "from": old_gov, "to": new_gov},
        ))

    # -- investigacion --------------------------------------------------------

    def _advance_research(self, state: SimState, civ: Civilization, dt_years: int) -> None:
        if not civ.researching_tech_key:
            self._select_next_research(state, civ)
            if not civ.researching_tech_key:
                return

        td = get_tech(civ.researching_tech_key)
        if td is None:
            civ.researching_tech_key = None
            return

        speed_mult = self._tech_speed * civ.tech_effects_accum.get("tech_progress_speed", 1.0)
        pop_bonus = max(0.2, math.log10(max(civ.population, 10)) / 4.0)
        civ.research_progress_years += dt_years * speed_mult * pop_bonus

        if civ.research_progress_years >= td.base_research_years:
            self._complete_research(state, civ, td)

    def _select_next_research(self, state: SimState, civ: Civilization) -> None:
        candidates = []
        for category in CATEGORIES:
            for key in category_order(category):
                if key in civ.known_tech_keys:
                    continue
                td = TECH_DEFS[key]
                if any(p not in civ.known_tech_keys for p in td.prerequisites):
                    continue
                if any(inc in civ.known_tech_keys for inc in td.incompatible_with):
                    continue
                if not self._cross_category_ok(civ, td):
                    continue
                candidates.append((category, td))
                break

        if not candidates:
            category = self._pick_focus_category(state, civ)
            tier = next_procedural_tier(category, civ.known_tech_keys)
            td = procedural_tech(category, tier)
            civ.researching_tech_key = td.key
            civ.research_progress_years = 0.0
            return

        weights = self._research_weights(state, civ, candidates)
        # behavioral_bias (m21): el sesgo de anclaje amplifica el foco
        # investigador ya elegido por la civilización, nunca inventa uno.
        shift = bias_modifiers(getattr(civ, "behavioral_bias", {}), {})["research_shift"]
        if shift and len(weights) > 1:
            focus = max(weights)
            weights = [w * (1.0 + shift) if w == focus else w for w in weights]
        chosen = state.rng.weighted_choice(candidates, weights)
        civ.researching_tech_key = chosen[1].key
        civ.research_progress_years = 0.0

    def _adjusted_allocation(self, civ) -> dict:
        """Asignación de investigación con los imaginarios del futuro (§32).

        Devuelve copia: `civ.research_allocation` permanece intacta para que
        el efecto sea una decisión derivada, no una escritura persistente.
        """
        return future_research_weights(
            getattr(civ, "research_allocation", {}) or {},
            getattr(civ, "future_imaginaries", {}) or {},
        )

    def _research_weights(self, state, civ, candidates) -> list:
        """Pesos base de investigación, con dos lectores de `m21`.

        `epistemologia` (§24) sesga la selección según el `kind` articulado;
        el conteo por categoría se precalcula solo cuando el campo está activo
        para no pagar el costo en el caso habitual (sin epistemología).
        """
        allocation = self._adjusted_allocation(civ)
        base = [max(1.0, allocation.get(cat, 10.0)) for cat, td in candidates]
        # Fenotipo V2: la destreza manual de la especie sesga la investigación.
        from core.fenotipo_bridge import modifiers_from_species
        _sp = (getattr(state, "species", {}) or {}).get(getattr(civ, "species_id", None))
        _research_mult = modifiers_from_species(_sp).get("research_mult", 1.0) if _sp else 1.0
        base = [w * _research_mult for w in base]
        worldview = getattr(civ, "worldview", {}) or {}
        record = worldview.get("epistemologia", {}) or {}
        if record.get("kind", "") not in ("auto", "rule", "chaos"):
            return base

        literacy = getattr(civ, "literacy", {}) or {}
        lit = sum(float(v) for v in literacy.values()) / max(1, len(literacy))
        known_by_cat = {}
        for key in civ.known_tech_keys:
            cat = category_of(key)
            known_by_cat[cat] = known_by_cat.get(cat, 0) + 1

        out = []
        for (cat, td), weight in zip(candidates, base):
            features = {
                "literacy": lit,
                "cross_category": bool(td.requires_other_category),
                "tier": td.tier,
                "known_in_category": known_by_cat.get(cat, 0),
            }
            weight *= complexity_modifier(
                getattr(civ, "complexity_readings", {}))
            out.append(weight * epistemology_research_modifier(worldview, features))
        return out

    def _cross_category_ok(self, civ: Civilization, td) -> bool:
        for other_cat, min_tier in td.requires_other_category:
            max_tier_known = 0.0
            for key in civ.known_tech_keys:
                if category_of(key) == other_cat:
                    kd = get_tech(key)
                    if kd:
                        max_tier_known = max(max_tier_known, kd.tier)
            if max_tier_known < min_tier:
                return False
        return True

    def _pick_focus_category(self, state: SimState, civ: Civilization):
        allocation = self._adjusted_allocation(civ)
        if allocation:
            return state.rng.weighted_choice(list(allocation.keys()), list(allocation.values()))
        return state.rng.choice(CATEGORIES)

    def _complete_research(self, state: SimState, civ: Civilization, td) -> None:
        civ.known_tech_keys.add(td.key)
        civ.research_progress_years = 0.0
        civ.researching_tech_key = None
        apply_tech_effects(state, civ, td.effects, self.bus)

        if td.emissions_per_watt > 0:
            civ.emissions_rate += td.emissions_per_watt

        power_per_capita = td.effects.get("power_per_capita")
        if power_per_capita:
            tech = Technology(
                id=state.next_id("technology"),
                name=td.name,
                year=state.year,
                tier=len(civ.tech_ids),
                # Fase A.1: techo fisico IV.4 (1e46 W). Sin este tope, el
                # ultimo nodo named (1e44 W/habitante) ya saturaba la escala.
                power_watts=min(civ.population * power_per_capita, 1e46),
            )
            state.technologies[tech.id] = tech
            civ.tech_ids.append(tech.id)
            civ.tech_level = td.tier

        self.bus.emit(Event(
            type=EventType.TECH_DISCOVERED,
            year=state.year,
            description=f"{civ.name} descubre '{td.name}' ({td.category})",
            data={"civ_id": civ.id, "tech_key": td.key, "category": td.category, "tier": td.tier},
        ))

    def _update_culture_value(self, state: SimState, civ: Civilization) -> None:
        civ.culture_value = (
            0.1 + civ.tech_effects_accum.get("culture_value", 0.0)
            + math.log10(max(civ.population, 10)) * 0.02
        )
