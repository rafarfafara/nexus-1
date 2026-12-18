"""
NEXUS-0: Estrato 9 -- Planeta y recursos.

Transicion energetica y seguridad alimentaria/hidrica son targets moviles
(mismo patron de inercia/path-dependency que sectores del Estrato 6):
fosil domina temprano, nuclear/renovable ganan terreno con tech media,
fusion solo a tech muy alta. La migracion climatica mueve poblacion real
entre civilizaciones en contacto cuando el estres local es alto y hay
alternativa mejor cerca -- no un numero abstracto.
"""

from __future__ import annotations
import math

ENERGY_SOURCES = ("fosil", "nuclear", "renovable", "fusion")

# Cuanto emite cada fuente, relativo a fosil=1.0 -- antes energy_mix se
# actualizaba (abajo) sin conectar con emissions_rate en ningun lado.
ENERGY_EMISSIONS_PER_SOURCE = {"fosil": 1.0, "nuclear": 0.05, "renovable": 0.02, "fusion": 0.0}
ENERGY_MIX_EMISSIONS_DECAY_RATE = 0.02

ENERGY_MIX_ADJUST_RATE = 0.03
FOOD_SECURITY_ADJUST_RATE = 0.04
WATER_STRESS_ADJUST_RATE = 0.04

TERRAFORM_TECH_FLOOR = 1.4  # aprox. agri_terraforming (tier 1.5) en core/tech_tree.py
TERRAFORM_RATE = 0.01


def energy_mix_cleanliness(energy_mix: dict) -> float:
    """0.0 (100% fosil) a ~1.0 (100% fusion) -- que tan limpia es la
    mezcla energetica actual."""
    dirtiness = sum(energy_mix.get(k, 0.0) * v for k, v in ENERGY_EMISSIONS_PER_SOURCE.items())
    return max(0.0, min(1.0, 1.0 - dirtiness))


def target_energy_mix(tech_level: float) -> dict:
    """Mezcla energetica de equilibrio: fosil cae, nuclear/renovable
    ganan con tech media, fusion solo a tech muy alta -- suman 1.0."""
    t = max(0.0, tech_level)
    fosil = max(0.05, 1.0 - t * 0.30)
    nuclear = min(0.40, max(0.0, t - 0.4) * 0.30)
    renovable = min(0.50, max(0.0, t - 0.3) * 0.35)
    fusion = min(0.60, max(0.0, t - 1.0) * 0.40)
    total = fosil + nuclear + renovable + fusion
    return {
        "fosil": fosil / total, "nuclear": nuclear / total,
        "renovable": renovable / total, "fusion": fusion / total,
    }


def target_food_security(food_per_capita: float, climate_stress: float) -> float:
    """Seguridad alimentaria de equilibrio: comida disponible per capita,
    penalizada por estres climatico (anomalia de temperatura global)."""
    base = min(1.0, max(0.0, food_per_capita) / 500.0)
    return max(0.0, base * (1.0 - min(1.0, climate_stress) * 0.5))


def target_water_stress(population: int, avg_precip_mm: float, tech_level: float) -> float:
    """Estres hidrico de equilibrio: sube con densidad poblacional y
    precipitacion baja, baja con tecnologia (desalinizacion, gestion)."""
    density_component = math.log10(max(10, population)) * 0.05
    precip_component = max(0.0, (1000.0 - avg_precip_mm) / 1000.0) * 0.40
    tech_relief = min(0.30, max(0.0, tech_level) * 0.10)
    return max(0.0, min(1.0, density_component + precip_component - tech_relief))
