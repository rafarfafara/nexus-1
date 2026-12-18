"""
NEXUS-0: Arbol tecnologico.

7 categorias (agriculture, energy, military, transport, medicine,
communication, materials), cada una con una progresion de nodos
nombrados con prerequisitos reales, algunas ramas mutuamente excluyentes
(ej: economia fosil vs renovable), y efectos concretos sobre la
civilizacion (no solo "tier-N" generico).

Mas alla del ultimo nodo nombrado de una categoria, la investigacion
continua con nodos PROCEDURALES ("refinamiento avanzado de X, nivel N"):
sin esto, una corrida de cientos de millones de anios no podria seguir
subiendo en la escala Kardashev extendida (65 niveles, hasta 10^46+ W)
una vez agotado el arbol escrito a mano — no es realista escribir miles
de tecnologias unicas, pero SI es realista que una civilizacion siga
refinando lo que ya sabe indefinidamente (mas eficiencia, mas escala).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

CATEGORIES = (
    "agriculture", "energy", "military", "transport",
    "medicine", "communication", "materials",
)


@dataclass(frozen=True)
class TechDef:
    key: str
    category: str
    tier: float  # posicion dentro de la categoria, ~alineado a niveles Kardashev
    name: str
    prerequisites: tuple = ()       # keys que hacen falta ANTES
    incompatible_with: tuple = ()   # keys que si ya se tienen, bloquean esta
    requires_other_category: tuple = ()  # (category, min_tier) cross-category
    effects: dict = field(default_factory=dict)
    resource_cost: dict = field(default_factory=dict)
    base_research_years: float = 1000.0
    knowledge_requirement: float = 0.0  # tech_level minimo para entender/usar
    emissions_per_watt: float = 0.0     # contribucion a CO2 si es de energia


# ============================================================
# AGRICULTURA — capacidad de carga y resistencia a hambruna
# ============================================================
_AGRICULTURE = [
    ("agri_gathering", 0.0, "Recoleccion", (), {"population_capacity_mult": 1.05}),
    ("agri_hunting", 0.1, "Caza organizada", ("agri_gathering",), {"population_capacity_mult": 1.1}),
    ("agri_plant_domestication", 0.2, "Domesticacion de plantas", ("agri_hunting",), {"population_capacity_mult": 1.3, "food_stability": 0.1}),
    ("agri_animal_domestication", 0.3, "Domesticacion de animales", ("agri_plant_domestication",), {"population_capacity_mult": 1.2, "military_strength": 0.02}),
    ("agri_irrigation", 0.4, "Irrigacion", ("agri_plant_domestication",), {"population_capacity_mult": 1.4}),
    ("agri_iron_plow", 0.5, "Arado de hierro", ("agri_irrigation",), {"population_capacity_mult": 1.3}, (), (("materials", 0.4),)),
    ("agri_crop_rotation", 0.6, "Rotacion de cultivos", ("agri_iron_plow",), {"population_capacity_mult": 1.25, "food_stability": 0.15}),
    ("agri_seed_selection", 0.7, "Seleccion genetica de semillas", ("agri_crop_rotation",), {"population_capacity_mult": 1.2}),
    ("agri_mechanization", 0.8, "Mecanizacion agricola", ("agri_seed_selection",), {"population_capacity_mult": 1.5}, (), (("energy", 0.4),)),
    ("agri_fertilizer", 0.9, "Fertilizantes quimicos", ("agri_mechanization",), {"population_capacity_mult": 1.6}, (), (("materials", 0.6),)),
    ("agri_precision", 1.0, "Agricultura de precision", ("agri_fertilizer",), {"population_capacity_mult": 1.3}, (), (("communication", 0.9),)),
    ("agri_gmo", 1.1, "Ingenieria genetica de cultivos", ("agri_precision",), {"population_capacity_mult": 1.5, "food_stability": 0.2}, (), (("medicine", 0.9),)),
    ("agri_vertical", 1.2, "Agricultura vertical", ("agri_gmo",), {"population_capacity_mult": 1.4}),
    ("agri_synthesis", 1.3, "Sintesis de alimento desde energia", ("agri_vertical",), {"population_capacity_mult": 2.0, "food_stability": 0.3}, (), (("energy", 1.2),)),
    ("agri_closed_ecosystem", 1.4, "Ecosistemas artificiales cerrados", ("agri_synthesis",), {"population_capacity_mult": 1.8}),
    ("agri_terraforming", 1.5, "Terraformacion agricola planetaria", ("agri_closed_ecosystem",), {"population_capacity_mult": 3.0}, (), (("transport", 1.2),)),
]

# ============================================================
# ENERGIA — motor directo de Kardashev (power_watts)
# ============================================================
_ENERGY = [
    ("energy_fire", 0.0, "Fuego", (), {"power_per_capita": 1e3}),
    ("energy_waterwheel", 0.1, "Rueda hidraulica", ("energy_fire",), {"power_per_capita": 2e3}),
    ("energy_wind", 0.2, "Energia eolica", ("energy_waterwheel",), {"power_per_capita": 3e3}),
    ("energy_coal", 0.3, "Carbon", ("energy_wind",), {"power_per_capita": 1e4}, (), (), {}, 1000.0, 0.0, 1.0),
    ("energy_steam", 0.4, "Motor de vapor", ("energy_coal",), {"power_per_capita": 3e4, "military_strength": 0.05}),
    # Rama fosil vs renovable — mutuamente excluyentes
    ("energy_oil_economy", 0.55, "Economia de combustibles fosiles", ("energy_steam",), {"power_per_capita": 5e5},
     ("energy_renewable_transition",), (), {}, 3000.0, 0.0, 1.4),
    ("energy_renewable_transition", 0.55, "Transicion renovable temprana", ("energy_steam",), {"power_per_capita": 2e5, "stability_bonus": 0.05},
     ("energy_oil_economy",), (), {}, 4000.0, 0.0, 0.1),
    ("energy_electricity", 0.6, "Electricidad", ("energy_oil_economy", "energy_renewable_transition"), {"power_per_capita": 1e6}, (), (), {}, 2000.0, 0.0, 0.6),
    ("energy_grid", 0.8, "Red electrica nacional", ("energy_electricity",), {"power_per_capita": 3e6}, (), (("communication", 0.4),)),
    ("energy_fission", 0.9, "Fision nuclear", ("energy_grid",), {"power_per_capita": 1e8, "military_strength": 0.3}, (), (("materials", 0.9),), {}, 5000.0, 0.0, 0.05),
    ("energy_solar_pv", 1.0, "Energia solar fotovoltaica", ("energy_grid",), {"power_per_capita": 5e7, "stability_bonus": 0.05}, (), (), {}, 3000.0, 0.0, 0.0),
    ("energy_fusion_exp", 1.1, "Fusion nuclear experimental", ("energy_fission", "energy_solar_pv"), {"power_per_capita": 5e8}),
    ("energy_fusion_net", 1.2, "Fusion nuclear neta positiva", ("energy_fusion_exp",), {"power_per_capita": 5e10}),
    ("energy_geothermal_deep", 1.25, "Energia geotermica profunda", ("energy_fusion_exp",), {"power_per_capita": 1e9}),
    ("energy_orbital_capture", 1.3, "Captura de energia orbital", ("energy_fusion_net",), {"power_per_capita": 1e11}, (), (("transport", 1.0),)),
    ("energy_planetary_ring", 1.4, "Anillos de energia planetaria", ("energy_orbital_capture",), {"power_per_capita": 1e13}),
    ("energy_helium3_mining", 2.0, "Mineria de helio-3 lunar", ("energy_planetary_ring",), {"power_per_capita": 1e15}, (), (("transport", 1.2),)),
    ("energy_mercury_swarm", 2.1, "Colector de viento solar (Mercurio)", ("energy_helium3_mining",), {"power_per_capita": 1e18}),
    ("energy_dyson_partial", 2.2, "Esfera de Dyson (parcial)", ("energy_mercury_swarm",), {"power_per_capita": 1e21}),
    ("energy_dyson_full", 2.4, "Esfera de Dyson (completa)", ("energy_dyson_partial",), {"power_per_capita": 1e24}),
    ("energy_hawking", 3.3, "Extraccion de radiacion de Hawking", ("energy_dyson_full",), {"power_per_capita": 1e30}),
    ("energy_antimatter", 3.4, "Motores de antimateria", ("energy_hawking",), {"power_per_capita": 1e32}),
    ("energy_dark_energy", 4.2, "Extraccion de energia oscura", ("energy_antimatter",), {"power_per_capita": 1e38}),
    ("energy_vacuum_engineering", 4.4, "Ingenieria del vacio cuantico", ("energy_dark_energy",), {"power_per_capita": 1e44}),
]

# ============================================================
# MILITAR
# ============================================================
_MILITARY = [
    ("mil_club", 0.0, "Palo/piedra", (), {"military_strength": 0.05}),
    ("mil_spear", 0.1, "Lanza", ("mil_club",), {"military_strength": 0.1}),
    ("mil_bow", 0.2, "Arco y flecha", ("mil_spear",), {"military_strength": 0.15}),
    ("mil_bronze", 0.3, "Armas de bronce", ("mil_bow",), {"military_strength": 0.2}, (), (("materials", 0.3),)),
    ("mil_iron", 0.4, "Armas de hierro", ("mil_bronze",), {"military_strength": 0.3}, (), (("materials", 0.4),)),
    ("mil_cavalry", 0.5, "Caballeria", ("mil_iron",), {"military_strength": 0.35}, (), (("agriculture", 0.3),)),
    ("mil_siege", 0.6, "Catapulta/asedio", ("mil_cavalry",), {"military_strength": 0.4}),
    ("mil_gunpowder", 0.7, "Polvora", ("mil_siege",), {"military_strength": 0.5}),
    ("mil_firearms", 0.8, "Armas de fuego", ("mil_gunpowder",), {"military_strength": 0.65}),
    ("mil_artillery", 0.9, "Artilleria", ("mil_firearms",), {"military_strength": 0.8}, (), (("materials", 0.6),)),
    ("mil_tanks", 1.0, "Tanques/blindados", ("mil_artillery",), {"military_strength": 1.0}, (), (("energy", 0.6),)),
    ("mil_aviation", 1.1, "Aviacion militar", ("mil_tanks",), {"military_strength": 1.2}, (), (("transport", 0.8),)),
    ("mil_nuclear", 1.2, "Armas nucleares", ("mil_aviation",), {"military_strength": 3.0}, (), (("energy", 0.9),)),
    ("mil_missiles", 1.3, "Misiles guiados", ("mil_nuclear",), {"military_strength": 1.5}, (), (("communication", 0.7),)),
    ("mil_antimissile", 1.35, "Defensa antimisiles", ("mil_missiles",), {"military_strength": 0.8, "stability_bonus": 0.03}),
    ("mil_drones", 1.4, "Drones autonomos", ("mil_missiles",), {"military_strength": 1.3}, (), (("communication", 1.0),)),
    ("mil_orbital", 2.0, "Armas espaciales orbitales", ("mil_drones",), {"military_strength": 2.0}, (), (("transport", 1.0),)),
    ("mil_interplanetary_ships", 2.1, "Naves de guerra interplanetarias", ("mil_orbital",), {"military_strength": 3.0}),
    ("mil_particle_beam", 2.2, "Armas de rayos de particulas", ("mil_interplanetary_ships",), {"military_strength": 4.0}),
    ("mil_interstellar_fleet", 3.0, "Flotas interestelares", ("mil_particle_beam",), {"military_strength": 6.0}, (), (("transport", 3.0),)),
    ("mil_blackhole_weapon", 3.3, "Armas de agujero negro", ("mil_interstellar_fleet",), {"military_strength": 10.0}, (), (("energy", 3.3),)),
    ("mil_annihilation", 4.0, "Aniquilacion materia/antimateria estelar", ("mil_blackhole_weapon",), {"military_strength": 20.0}),
]

# ============================================================
# TRANSPORTE — habilita expansion multi-planeta
# ============================================================
_TRANSPORT = [
    ("trans_foot", 0.0, "A pie", (), {"contact_radius_deg": 5.0}),
    ("trans_pack_animal", 0.1, "Animales de carga", ("trans_foot",), {"contact_radius_deg": 10.0}, (), (("agriculture", 0.3),)),
    ("trans_wheel", 0.2, "Rueda", ("trans_pack_animal",), {"contact_radius_deg": 15.0}),
    ("trans_roads", 0.3, "Carreteras", ("trans_wheel",), {"contact_radius_deg": 20.0}),
    ("trans_coastal", 0.4, "Navegacion costera", ("trans_roads",), {"contact_radius_deg": 30.0}),
    ("trans_ocean", 0.5, "Navegacion oceanica", ("trans_coastal",), {"contact_radius_deg": 60.0}),
    ("trans_rail", 0.6, "Ferrocarril", ("trans_ocean",), {"contact_radius_deg": 80.0}, (), (("materials", 0.5),)),
    ("trans_automobile", 0.7, "Motor de combustion", ("trans_rail",), {"contact_radius_deg": 100.0}, (), (("energy", 0.4),)),
    ("trans_aviation", 0.8, "Aviacion", ("trans_automobile",), {"contact_radius_deg": 180.0}),
    ("trans_rockets", 0.9, "Cohetes", ("trans_aviation",), {"contact_radius_deg": 360.0}, (), (("energy", 0.6),)),
    ("trans_spaceflight", 1.0, "Vuelos espaciales tripulados", ("trans_rockets",), {"contact_radius_deg": 360.0, "unlocks_planet": "moon"}),
    ("trans_space_stations", 1.1, "Estaciones espaciales", ("trans_spaceflight",), {"unlocks_planet": "moon"}),
    ("trans_moon_colony", 1.2, "Colonizacion lunar", ("trans_space_stations",), {"unlocks_planet": "moon"}),
    ("trans_mars_colony", 1.3, "Colonizacion marciana", ("trans_moon_colony",), {"unlocks_planet": "mars"}, (), (("energy", 1.0),)),
    ("trans_ion_drive", 1.4, "Propulsion ionica", ("trans_mars_colony",), {"unlocks_planet": "belt"}),
    ("trans_solar_sail", 1.5, "Velas solares", ("trans_ion_drive",), {}),
    ("trans_fusion_drive", 2.0, "Propulsion de fusion", ("trans_solar_sail",), {"unlocks_planet": "jupiter_moons"}, (), (("energy", 1.2),)),
    ("trans_space_elevator", 2.1, "Ascensor espacial", ("trans_fusion_drive",), {"population_capacity_mult": 1.2}),
    ("trans_warp_experimental", 3.0, "Motores de curvatura experimentales", ("trans_space_elevator",), {"unlocks_planet": "alpha_centauri"}, (), (("energy", 2.2),)),
    ("trans_interstellar_probe", 3.1, "Sondas interestelares", ("trans_warp_experimental",), {"unlocks_planet": "alpha_centauri"}),
    ("trans_warp_full", 4.0, "Motores de curvatura superluminicos", ("trans_interstellar_probe",), {"unlocks_planet": "galactic_core"}, (), (("energy", 3.3),)),
    ("trans_transdimensional", 5.0, "Viaje trans-dimensional", ("trans_warp_full",), {"unlocks_planet": "multiverse"}),
]

# ============================================================
# MEDICINA
# ============================================================
_MEDICINE = [
    ("med_herbs", 0.0, "Hierbas medicinales", (), {"death_rate_reduction": 0.5}),
    ("med_surgery_basic", 0.1, "Cirugia basica", ("med_herbs",), {"death_rate_reduction": 1.0}),
    ("med_anatomy", 0.2, "Anatomia", ("med_surgery_basic",), {"death_rate_reduction": 1.0}),
    ("med_quarantine", 0.3, "Cuarentena/higiene", ("med_anatomy",), {"death_rate_reduction": 2.0, "epidemic_resistance": 0.1}),
    ("med_vaccination", 0.4, "Vacunacion", ("med_quarantine",), {"death_rate_reduction": 3.0, "epidemic_resistance": 0.3}),
    ("med_anesthesia", 0.5, "Anestesia", ("med_vaccination",), {"death_rate_reduction": 2.0}),
    ("med_antibiotics", 0.6, "Antibioticos", ("med_anesthesia",), {"death_rate_reduction": 5.0, "epidemic_resistance": 0.4}),
    ("med_surgery_advanced", 0.7, "Cirugia avanzada", ("med_antibiotics",), {"death_rate_reduction": 3.0}),
    ("med_genetics", 0.8, "Genetica medica", ("med_surgery_advanced",), {"death_rate_reduction": 3.0}),
    ("med_gene_therapy", 0.9, "Terapia genica", ("med_genetics",), {"death_rate_reduction": 4.0, "birth_rate_bonus": -0.1}),
    ("med_artificial_organs", 1.0, "Organos artificiales/impresos", ("med_gene_therapy",), {"death_rate_reduction": 4.0}, (), (("materials", 1.0),)),
    ("med_nanomedicine", 1.1, "Nanomedicina", ("med_artificial_organs",), {"death_rate_reduction": 6.0, "epidemic_resistance": 0.6}, (), (("materials", 1.1),)),
    ("med_cell_regen", 1.2, "Regeneracion celular", ("med_nanomedicine",), {"death_rate_reduction": 8.0}),
    ("med_radical_lifespan", 1.3, "Extension de vida radical", ("med_cell_regen",), {"death_rate_reduction": 15.0}),
    ("med_digital_consciousness", 1.4, "Conciencia digital", ("med_radical_lifespan",), {"death_rate_reduction": 25.0}, (), (("communication", 1.1),)),
    ("med_biological_immortality", 1.5, "Inmortalidad biologica", ("med_digital_consciousness",), {"death_rate_reduction": 40.0}),
    ("med_mind_machine_fusion", 2.0, "Fusion mente-maquina", ("med_biological_immortality",), {"death_rate_reduction": 60.0}),
]

# ============================================================
# COMUNICACION — expande contact_radius y velocidad de difusion
# ============================================================
_COMMUNICATION = [
    ("comm_speech", 0.0, "Lenguaje hablado", (), {"diplomacy_bonus": 0.05}),
    ("comm_signals", 0.1, "Senales de humo/tambores", ("comm_speech",), {"contact_radius_deg": 5.0}),
    ("comm_writing", 0.2, "Escritura", ("comm_signals",), {"tech_progress_speed": 1.1}),
    ("comm_mail", 0.3, "Correo/mensajeria", ("comm_writing",), {"contact_radius_deg": 10.0}),
    ("comm_printing", 0.4, "Imprenta", ("comm_mail",), {"tech_progress_speed": 1.2}),
    ("comm_telegraph", 0.5, "Telegrafo", ("comm_printing",), {"contact_radius_deg": 40.0}, (), (("energy", 0.6),)),
    ("comm_telephone", 0.6, "Telefono", ("comm_telegraph",), {"contact_radius_deg": 60.0}),
    ("comm_radio", 0.7, "Radio", ("comm_telephone",), {"contact_radius_deg": 120.0}),
    ("comm_television", 0.8, "Television", ("comm_radio",), {"diplomacy_bonus": 0.1, "culture_value": 0.1}),
    ("comm_internet", 0.9, "Internet", ("comm_television",), {"contact_radius_deg": 360.0, "tech_progress_speed": 1.3}),
    ("comm_satellites", 1.0, "Redes satelitales", ("comm_internet",), {"contact_radius_deg": 360.0}, (), (("transport", 0.9),)),
    ("comm_quantum", 1.1, "Comunicacion cuantica", ("comm_satellites",), {"tech_progress_speed": 1.2, "espionage_defense": 0.2}),
    ("comm_interplanetary", 1.2, "Redes interplanetarias", ("comm_quantum",), {}, (), (("transport", 1.1),)),
    ("comm_instant", 1.3, "Comunicacion instantanea", ("comm_interplanetary",), {"tech_progress_speed": 1.3}),
    ("comm_interstellar", 1.4, "Redes interestelares", ("comm_instant",), {}, (), (("transport", 3.0),)),
    ("comm_transdimensional", 2.0, "Comunicacion trans-dimensional", ("comm_interstellar",), {}),
]

# ============================================================
# MATERIALES
# ============================================================
_MATERIALS = [
    ("mat_stone", 0.0, "Piedra", (), {"production_bonus": 1.02}),
    ("mat_wood", 0.1, "Madera trabajada", ("mat_stone",), {"production_bonus": 1.05}),
    ("mat_copper", 0.2, "Cobre", ("mat_wood",), {"production_bonus": 1.1}),
    ("mat_bronze", 0.3, "Bronce", ("mat_copper",), {"production_bonus": 1.15}),
    ("mat_iron", 0.4, "Hierro", ("mat_bronze",), {"production_bonus": 1.25}),
    ("mat_steel", 0.5, "Acero", ("mat_iron",), {"production_bonus": 1.4}),
    ("mat_glass", 0.6, "Vidrio", ("mat_steel",), {"production_bonus": 1.1}),
    ("mat_concrete", 0.7, "Hormigon armado", ("mat_glass",), {"population_capacity_mult": 1.2}),
    ("mat_aluminum", 0.8, "Aluminio/materiales ligeros", ("mat_concrete",), {"production_bonus": 1.3}),
    ("mat_plastics", 0.9, "Plasticos/polimeros", ("mat_aluminum",), {"production_bonus": 1.3, "emissions_bonus": 0.2}),
    ("mat_composites", 1.0, "Materiales compuestos", ("mat_plastics",), {"production_bonus": 1.4}),
    ("mat_nanomaterials", 1.1, "Nanomateriales", ("mat_composites",), {"production_bonus": 1.6}),
    ("mat_self_repairing", 1.2, "Materiales autorreparables", ("mat_nanomaterials",), {"production_bonus": 1.3}),
    ("mat_metamaterials", 1.3, "Metamateriales", ("mat_self_repairing",), {"military_strength": 0.5}),
    ("mat_programmable", 1.4, "Materia programable", ("mat_metamaterials",), {"production_bonus": 2.0}),
    ("mat_exotic", 1.5, "Materiales exoticos", ("mat_programmable",), {"production_bonus": 2.5}),
    ("mat_spacetime_engineering", 2.0, "Manipulacion del espacio-tiempo", ("mat_exotic",), {"production_bonus": 5.0}),
]

_ALL_LISTS = {
    "agriculture": _AGRICULTURE,
    "energy": _ENERGY,
    "military": _MILITARY,
    "transport": _TRANSPORT,
    "medicine": _MEDICINE,
    "communication": _COMMUNICATION,
    "materials": _MATERIALS,
}


def _build_tech_defs() -> dict[str, TechDef]:
    result = {}
    for category, rows in _ALL_LISTS.items():
        for row in rows:
            key, tier, name, prereqs = row[0], row[1], row[2], row[3]
            effects = row[4] if len(row) > 4 else {}
            incompatible = row[5] if len(row) > 5 else ()
            cross_req = row[6] if len(row) > 6 else ()
            resource_cost = row[7] if len(row) > 7 else {}
            base_years = row[8] if len(row) > 8 else 1000.0
            knowledge_req = row[9] if len(row) > 9 else 0.0
            emissions = row[10] if len(row) > 10 else 0.0
            result[key] = TechDef(
                key=key, category=category, tier=tier, name=name,
                prerequisites=prereqs, incompatible_with=incompatible,
                requires_other_category=cross_req, effects=effects,
                resource_cost=resource_cost, base_research_years=base_years,
                knowledge_requirement=knowledge_req, emissions_per_watt=emissions,
            )
    return result


TECH_DEFS: dict[str, TechDef] = _build_tech_defs()

# Orden de tiers dentro de cada categoria, para saber "el siguiente" nodo procedural
_CATEGORY_ORDER = {
    cat: [row[0] for row in rows]
    for cat, rows in _ALL_LISTS.items()
}
_CATEGORY_MAX_TIER = {
    cat: max(row[1] for row in rows)
    for cat, rows in _ALL_LISTS.items()
}


_PROCEDURAL_CACHE: dict[str, TechDef] = {}


def procedural_tech(category: str, tier: float) -> TechDef:
    """Nodo generado mas alla del arbol escrito a mano: refinamiento
    continuo (mas potencia/efecto, sin nombre unico) para que la
    investigacion nunca "se termine" en corridas muy largas."""
    key = f"proc_{category}_{tier:.2f}"
    if key in _PROCEDURAL_CACHE:
        return _PROCEDURAL_CACHE[key]
    last_key = _CATEGORY_ORDER[category][-1]
    last_def = TECH_DEFS[last_key]

    # Bug real detectado en una corrida de 34M años: con miles de ciclos de
    # investigacion procedural completados (civs de vida larga investigan
    # una cada pocos miles de años durante decenas de millones de años), el
    # tier procedural crece sin techo y el exponente ((tier-max_tier)*2)
    # desborda un float de Python (max ~1.8e308) MUCHO antes de que el
    # propio "scale" se pudiera acotar con min() — hay que acotar el
    # EXPONENTE, no el resultado (10**exponente_gigante ya explota al
    # calcularlo). Tope generoso (10^250): alcanza y sobra para llevar
    # power_per_capita bien mas alla de lo que exige el nivel XII.4 de la
    # escala Kardashev extendida (~10^46 W).
    # Fase A.1: la escala vieja (×2, tope 250) hacia que un solo nodo
    # procedural multiplicara power_per_capita por hasta 1e250 y saturara
    # K_energía en un tick. Crecimiento acotado y suave por nivel de tier.
    exponent = min((tier - _CATEGORY_MAX_TIER[category]) * 0.5, 30.0)
    scale = 10 ** exponent
    effects = {}
    for k, v in last_def.effects.items():
        if k in ("power_per_capita",):
            effects[k] = v * scale
        elif k in ("production_bonus", "population_capacity_mult", "tech_progress_speed"):
            effects[k] = 1.0 + (v - 1.0) * min(scale, 2.0)
        else:
            effects[k] = v

    td = TechDef(
        key=key, category=category, tier=tier,
        name=f"Refinamiento avanzado de {category} (nivel {tier:.1f})",
        prerequisites=(last_key,), effects=effects,
        base_research_years=1000.0 * (1.0 + tier),
        emissions_per_watt=last_def.emissions_per_watt,
    )
    _PROCEDURAL_CACHE[key] = td
    return td


def get_tech(key: str) -> Optional[TechDef]:
    return TECH_DEFS.get(key) or _PROCEDURAL_CACHE.get(key)


def category_order(category: str) -> list:
    return _CATEGORY_ORDER[category]


def category_of(key: str) -> str:
    if key.startswith("proc_"):
        return key.split("_")[1]
    td = TECH_DEFS.get(key)
    return td.category if td else "unknown"


def next_procedural_tier(category: str, known_keys: set[str]) -> float:
    """Siguiente tier procedural dado lo ya investigado en esta categoria."""
    max_known = _CATEGORY_MAX_TIER[category]
    for k in known_keys:
        if k.startswith(f"proc_{category}_"):
            try:
                t = float(k.rsplit("_", 1)[1])
                max_known = max(max_known, t)
            except ValueError:
                pass
    return round(max_known + 0.1, 2)
