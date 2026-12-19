"""
NEXUS 0: Deteccion de "contacto" entre civilizaciones.

Compartido por Modulo 7 (economia/comercio) y Modulo 8 (diplomacia/guerra)
para no duplicar la logica ni depender del orden de ejecucion entre
ambos modulos: cualquiera puede preguntar "estan en contacto A y B, "
de forma independiente.
"""

from __future__ import annotations
import math

from core.geo import angular_distance
from core.noise import latlon_to_xyz
from core.diplomacy import base_contact_radius_deg
from core.transport_engine import coverage


def effective_contact_radius_deg(civ) -> float:
    tech_bonus = civ.tech_effects_accum.get("contact_radius_deg", 0.0)
    radius = base_contact_radius_deg(civ.kardashev_composite, tech_bonus)
    # Fenotipo V2: las modalidades sensoriales de la especie amplían el contacto.
    mods = getattr(civ, "_fenotipo_mods", {}) or {}
    return radius * mods.get("contact_radius_mult", 1.0)


def civs_in_contact(civ_a, civ_b) -> bool:
    radius_a = effective_contact_radius_deg(civ_a)
    radius_b = effective_contact_radius_deg(civ_b)

    if civ_a.planet != civ_b.planet:
        if radius_a == float("inf") or radius_b == float("inf"):
            return True
        return civ_b.planet in civ_a.unlocked_planets and civ_a.planet in civ_b.unlocked_planets

    if radius_a == float("inf") or radius_b == float("inf"):
        return True

    xyz_a = latlon_to_xyz(civ_a.lat, civ_a.lon)
    xyz_b = latlon_to_xyz(civ_b.lat, civ_b.lon)
    distance_deg = math.degrees(angular_distance(xyz_a, xyz_b))
    return distance_deg <= max(radius_a, radius_b)


def contact_strength(civ_a, civ_b) -> float:
    """Intensidad continua del contacto [0,1].

    `civs_in_contact` sigue siendo la compuerta booleana; esta función mide
    cuánto corredor queda después de aplicarla. Un radio infinito da 1;
    en el mismo planeta la cobertura es `radio / (radio + distancia)`.
    La usan el comercio y la migración para ponderar flujos, no para
    decidir si hay contacto.
    """
    if not civs_in_contact(civ_a, civ_b):
        return 0.0
    if civ_a.planet != civ_b.planet:
        return 1.0
    radius = max(effective_contact_radius_deg(civ_a),
                 effective_contact_radius_deg(civ_b))
    xyz_a = latlon_to_xyz(civ_a.lat, civ_a.lon)
    xyz_b = latlon_to_xyz(civ_b.lat, civ_b.lon)
    distance = math.degrees(angular_distance(xyz_a, xyz_b))
    return coverage(radius, distance)
