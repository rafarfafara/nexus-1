"""
NEXUS-0: Economia — recursos, moneda, mercado.

Recursos son un vector fijo por civilizacion (treasury). El mercado global
computa precio de equilibrio via oferta/demanda agregada (todas las
civilizaciones vivas), no hay orderbook por civ — a esta escala (cientos
de civilizaciones, cientos de millones de anios) un mercado walrasiano
simple es lo que se puede correr rapido y sigue siendo economicamente real
(precio sube con escasez, baja con superabundancia).

La moneda es OPCIONAL y decidida por cada civilizacion (ver
modules/m7_economy.py): el valor no es fijo, se resuelve por acuerdo
(reserve backing + reputacion + adopcion), y puede colapsar.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

RESOURCES = ("food", "energy", "minerals", "luxury")

# Claves EXACTAS de core/climate_math.py:classify_biome (español, arbol
# Koppen simplificado) — bug real detectado probando 30M años: la version
# anterior de este dict usaba claves en ingles ("ocean", "forest", etc.)
# que NUNCA coincidian con los strings reales que devuelve classify_biome
# ("oceano", "bosque_templado", etc.), asi que resource_yield_for_biome
# caia en "default" (yield de comida = 1.0, exactamente el punto de
# equilibrio nulo con el consumo) para PRACTICAMENTE TODAS las
# civilizaciones sin importar donde nacieran. Resultado observado: 85
# civilizaciones nacidas en una corrida, las 85 en hambruna perpetua desde
# el primer tick y colapsadas en ~10.000 años, todas identicas — no era
# una cuestion de mala suerte de bioma, el bioma real nunca se leia.
BASE_REGEN_BY_BIOME = {
    "oceano":                 {"food": 3.0, "energy": 0.3, "minerals": 0.3, "luxury": 0.2},
    "selva_tropical":         {"food": 2.8, "energy": 0.3, "minerals": 0.5, "luxury": 0.7},
    "bosque_templado_humedo": {"food": 2.5, "energy": 0.3, "minerals": 0.5, "luxury": 0.5},
    "bosque_templado":        {"food": 2.2, "energy": 0.3, "minerals": 0.5, "luxury": 0.4},
    "sabana":                 {"food": 1.8, "energy": 0.5, "minerals": 0.4, "luxury": 0.3},
    "taiga":                  {"food": 1.4, "energy": 0.3, "minerals": 0.7, "luxury": 0.3},
    "estepa_templada":        {"food": 1.6, "energy": 0.4, "minerals": 0.5, "luxury": 0.2},
    "montaña":                {"food": 0.8, "energy": 0.5, "minerals": 2.2, "luxury": 0.4},
    "estepa_fria":            {"food": 1.0, "energy": 0.4, "minerals": 0.6, "luxury": 0.15},
    "desierto_tropical":      {"food": 0.7, "energy": 1.2, "minerals": 1.3, "luxury": 0.35},
    "tundra":                 {"food": 0.7, "energy": 0.3, "minerals": 0.9, "luxury": 0.1},
    "default":                {"food": 1.5, "energy": 0.4, "minerals": 0.5, "luxury": 0.25},
}


def resource_yield_for_biome(biome: Optional[str]) -> dict:
    return dict(BASE_REGEN_BY_BIOME.get(biome or "default", BASE_REGEN_BY_BIOME["default"]))


@dataclass
class Currency:
    id: int
    civ_id: int
    name: str
    year_created: int
    backing_type: str = "commodity"  # commodity | decree | energy | hybrid
    backing_reserves: dict = field(default_factory=lambda: {"energy": 0.0})
    total_supply: float = 1_000_000.0
    accepted_by: set = field(default_factory=set)  # civ_ids
    inflation_history: list = field(default_factory=list)
    collapse_year: Optional[int] = None
    collapse_reason: Optional[str] = None


def currency_value(currency: Currency, civ_stability: float, num_total_civs: int, year: int,
                   ledger_mode: str = "") -> float:
    """Valor relativo de una moneda. `ledger_mode` (m21) modula la
    confianza en el registro: institucional la sostiene, emergente la debilita."""
    from core.emergence_readers import ledger_value_multiplier
    if currency.collapse_year is not None and year >= currency.collapse_year:
        return 0.0

    reserve_backing = 0.0
    if currency.total_supply > 0:
        reserve_backing = currency.backing_reserves.get("energy", 0.0) / currency.total_supply

    reputation = 1.0 if civ_stability > 0.7 else max(0.1, civ_stability)
    adoption = len(currency.accepted_by) / max(1, num_total_civs)

    value = max(0.001, reserve_backing) * reputation * (1.0 + adoption)
    return value * ledger_value_multiplier(ledger_mode)


def check_currency_collapse(currency: Currency, civ_stability: float, year: int, rng,
                            ledger_value: float | None = None) -> bool:
    """Colapso si backing insuficiente + inestabilidad (hiperinflacion)."""
    if currency.collapse_year is not None:
        return True
    reserve_ratio = currency.backing_reserves.get("energy", 0.0) / max(1.0, currency.total_supply)
    collapse_chance = 0.0
    if reserve_ratio < 0.01 and civ_stability < 0.4:
        collapse_chance = 0.05
    if ledger_value is not None and ledger_value < 0.05:
        # registro emergente / valor muy bajo: la moneda se desconfía antes
        collapse_chance += 0.03
    if rng.chance(collapse_chance):
        currency.collapse_year = year
        currency.collapse_reason = "hiperinflacion: reservas insuficientes + inestabilidad politica"
        return True
    return False


@dataclass
class MarketState:
    """Precio de equilibrio global por recurso, recalculado periodicamente."""
    prices: dict = field(default_factory=lambda: {r: 1.0 for r in RESOURCES})
    price_history: dict = field(default_factory=lambda: {r: [] for r in RESOURCES})
    global_supply: dict = field(default_factory=lambda: {r: 0.0 for r in RESOURCES})
    global_demand: dict = field(default_factory=lambda: {r: 0.0 for r in RESOURCES})


def compute_market_price(supply: float, demand: float, base_price: float = 1.0) -> float:
    if demand <= 0:
        return max(0.01, base_price * 0.2)
    if supply <= 0:
        return base_price * 5.0  # escasez extrema / monopolio

    ratio = supply / demand
    if ratio < 0.5:
        price = base_price * (3.0 * (1.0 - ratio) + 1.0)
    elif ratio < 1.0:
        price = base_price * (1.0 + (1.0 - ratio))
    elif ratio < 2.0:
        price = base_price / max(0.5, ratio)
    else:
        price = base_price * 0.2
    return max(0.01, price)


@dataclass
class TradeAgreement:
    id: int
    civ_a: int
    civ_b: int
    year_signed: int
    resource: str
    quantity_per_check: float
    price_per_unit: float
    direction: str  # "a_to_b" | "b_to_a"
    active: bool = True
    breaches: list = field(default_factory=list)
    end_year: Optional[int] = None


SECTORS = ("primario", "secundario", "terciario", "cuaternario")

SECTOR_INERTIA_RATE = 0.03  # fraccion de la brecha hacia el target que se cierra por check


def target_sectors(tech_level: float) -> dict:
    """Mezcla de sectores 'ideal' segun tech_level. civ.sectors se mueve
    GRADUALMENTE hacia esto (modules/m15_economy2.py, SECTOR_INERTIA_RATE)
    -- nunca salta de un tick a otro: una civilizacion puede quedar
    rezagada respecto de lo que su tech_level "deberia" dar (path-
    dependency real, pedido explicito del operador)."""
    t = max(0.0, tech_level)
    primario = max(0.05, 1.0 - t * 0.35)
    secundario = min(0.5, t * 0.25)
    terciario = min(0.45, max(0.0, (t - 0.6) * 0.35))
    cuaternario = min(0.4, max(0.0, (t - 1.3) * 0.30))
    total = primario + secundario + terciario + cuaternario
    return {
        "primario": primario / total, "secundario": secundario / total,
        "terciario": terciario / total, "cuaternario": cuaternario / total,
    }


def target_housing_stress(gini: float, population: int) -> float:
    """Estres habitacional de equilibrio: sube con densidad (proxy: escala
    logaritmica de poblacion, no requiere conocer la capacidad de carga
    real de modules/m5_civilization.py) y con desigualdad."""
    density_component = min(0.30, math.log10(max(10, population)) * 0.03)
    inequality_component = max(0.0, gini - 0.4) * 0.5
    return max(0.0, min(0.9, density_component + inequality_component))


def target_employment_rate(cuaternario_share: float, stability: float) -> float:
    """Empleo de equilibrio: la automatizacion tipica de una economia
    cuaternaria (informacion/atencion) reduce empleo directo; la
    inestabilidad tambien lo golpea."""
    base = 0.95 - cuaternario_share * 0.30 - max(0.0, 0.5 - stability) * 0.40
    return max(0.15, min(0.98, base))


def trade_agreement_benefit(agreement: TradeAgreement, market_price: float, is_civ_a: bool) -> float:
    """Beneficio neto para una de las partes vs. vender/comprar a precio de mercado."""
    qty = agreement.quantity_per_check
    if is_civ_a:
        # civ_a exporta si direction == a_to_b (recibe pago), importa si b_to_a
        if agreement.direction == "a_to_b":
            return (agreement.price_per_unit - market_price) * qty
        else:
            return (market_price - agreement.price_per_unit) * qty
    else:
        if agreement.direction == "a_to_b":
            return (market_price - agreement.price_per_unit) * qty
        else:
            return (agreement.price_per_unit - market_price) * qty
