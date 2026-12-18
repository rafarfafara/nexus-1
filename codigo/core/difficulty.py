"""
NEXUS-0: Modos de dificultad / calibracion.

- easy: civs emergen mas facil, guerras menos frecuentes, tech mas rapida.
  Pensado para ver gameplay emergente de civilizaciones sin que todo
  colapse constantemente.
- realistic: valores calibrados a ordenes de magnitud plausibles segun
  historia humana conocida (frecuencia de guerra, esperanza de vida
  preindustrial, crecimiento poblacional preindustrial ~0.1-0.3%/anio).
- hard: civs raras, guerras/hambrunas/plagas frecuentes, tech lenta.
- qsd: CADA parametro se sortea independientemente (dentro de un rango
  plausible) con el Rng determinista de la corrida — mismo seed, mismos
  valores; distinto seed, una simulacion completamente distinta. Es el
  modo pedido explicitamente por el usuario ("qsd,qsd si?").

Los parametros resultantes viven en Config como atributos planos
(config.awakening_chance, config.war_threshold, etc.) para que cualquier
modulo los lea sin acoplarse al mecanismo de resolucion.
"""

from __future__ import annotations

# (easy, realistic, hard) y el rango QSD (low, high) para cada parametro.
PARAM_RANGES = {
    # === MUNDO / GEOGRAFIA ===
    "num_plates":                  (16,    14,    10,     (8, 20)),
    "ocean_fraction":              (0.60,  0.70,  0.80,   (0.50, 0.85)),
    "star_age_ga":                 (4.0,   5.0,   6.0,    (2.0, 8.0)),

    # === ATMOSFERA ===
    "n2_pct":                      (77.0,  78.0,  79.0,   (75.0, 80.0)),
    "o2_pct":                      (20.0,  21.0,  22.0,   (18.0, 24.0)),
    "co2_ppm_baseline":            (350.0, 400.0, 450.0,  (300.0, 600.0)),
    "pressure_kpa":                (100.0, 101.3, 102.0,  (95.0, 105.0)),

    # === VIDA INICIAL ===
    "initial_population":          (50_000_000, 100_000_000, 200_000_000, (10_000_000, 500_000_000)),

    # === EVOLUCION ===
    "mutation_rate_pct":           (0.15,  0.10,  0.05,   (0.02, 0.30)),
    "speciation_threshold":        (60,    80,    100,    (40, 150)),
    "extinction_every_my":         (80,    100,   120,    (50, 200)),
    "extinction_severity_pct":     (50.0,  75.0,  90.0,   (20.0, 95.0)),

    # === EMERGENCIA DE CIVILIZACIONES ===
    "awakening_chance":            (0.45,  0.20,  0.08,   (0.05, 0.60)),
    "min_pop_for_intelligence":    (30,    50,    100,    (10, 200)),
    "min_age_for_intelligence_yr": (300_000, 500_000, 900_000, (100_000, 1_200_000)),

    # === DEMOGRAFIA ===
    "base_birth_rate_per_1000":    (45.0,  40.0,  32.0,   (25.0, 55.0)),
    "death_to_birth_ratio":        (0.55,  0.70,  0.85,   (0.45, 0.90)),
    "epidemic_base_chance":        (0.005, 0.01,  0.02,   (0.002, 0.03)),
    "famine_base_chance":          (0.003, 0.008, 0.015,  (0.001, 0.025)),

    # === GUERRA Y CONFLICTO ===
    "war_threshold":               (0.55,  0.40,  0.25,   (0.15, 0.70)),
    "war_check_years":             (20_000, 10_000, 5_000, (2_000, 30_000)),
    "casualty_rate_per_war":       (0.05,  0.10,  0.15,   (0.02, 0.25)),
    "alliance_trust_decay":        (0.02,  0.05,  0.10,   (0.01, 0.15)),

    # === ECONOMIA ===
    "currency_adoption_bias":      (0.6,   0.4,   0.2,    (0.1, 0.8)),
    "trade_range_multiplier":      (1.5,   1.0,   0.6,    (0.3, 2.0)),
    "market_price_volatility":     (0.05,  0.10,  0.15,   (0.02, 0.25)),
    "economic_crisis_gdp_drop_pct": (20.0, 30.0,  40.0,   (10.0, 50.0)),

    # === INVESTIGACION Y TECNOLOGIA ===
    "research_speed_mult":         (1.4,   1.0,   0.6,    (0.3, 2.0)),
    "tech_discovery_variance":     (0.3,   0.5,   0.8,    (0.1, 1.0)),
    "procedure_tech_tier_boost":   (1.1,   1.0,   0.9,    (0.7, 1.3)),

    # === DIPLOMACIA Y ESPIONAJE ===
    "espionage_base_success_rate": (0.3,   0.25,  0.15,   (0.10, 0.50)),
    "conversion_rate_via_trade":   (0.05,  0.03,  0.01,   (0.005, 0.10)),
    "contact_radius_base_deg":     (45.0,  30.0,  15.0,   (10.0, 90.0)),

    # === CLIMA Y EXTINCION ===
    "mass_extinction_chance":      (0.15,  0.30,  0.45,   (0.05, 0.60)),
    "radiative_mutation_boost":    (5.0,   10.0,  15.0,   (3.0, 20.0)),
    "co2_warming_sensitivity":     (2.0,   3.0,   4.0,    (1.0, 5.0)),
    "natural_disaster_base_chance": (0.01, 0.02,  0.03,   (0.005, 0.05)),

    # === POLITICA Y ESTABILIDAD ===
    "revolution_chance_if_unstable": (0.15, 0.30, 0.45,  (0.05, 0.60)),
    "faction_formation_threshold": (0.4,   0.5,   0.6,    (0.2, 0.8)),
    "stability_decay_per_war":     (0.05,  0.10,  0.15,   (0.02, 0.25)),

    # === RECURSOS Y PRODUCCION ===
    "resource_regen_variance":     (0.2,   0.3,   0.4,    (0.1, 0.6)),
    "luxury_goods_scarcity":       (0.3,   0.5,   0.7,    (0.1, 0.9)),

    # === DINAMICA GLOBAL ===
    "max_living_agents":           (8000,  5000,  3000,   (2000, 16000)),
    "civilization_cap_multiplier": (1.0,   1.0,   0.8,    (0.5, 2.0)),

    # === ESTRATO 3: SOCIEDAD (core/society.py) ===
    "social_movement_spawn_chance":     (0.08, 0.12, 0.18, (0.05, 0.30)),
    "social_movement_resolution_chance": (0.15, 0.20, 0.30, (0.05, 0.45)),

    # === ESTRATO 4: LEY, CRIMEN Y CORRUPCION (core/law.py) ===
    "anticorruption_reform_chance": (0.15,  0.10,  0.05,   (0.02, 0.30)),
    "crime_wave_chance":            (0.10,  0.15,  0.25,   (0.05, 0.40)),

    # === ESTRATO 6: ECONOMIA PROFUNDA (core/economy.py) ===
    "housing_crisis_chance":            (0.10, 0.15, 0.22, (0.05, 0.35)),
    "circular_economy_adoption_chance": (0.25, 0.15, 0.08, (0.05, 0.35)),

    # === ESTRATO 2: LENGUA, CULTO Y ESTETICA (core/culture.py) ===
    "language_drift_rate_pct":   (0.08, 0.05, 0.03, (0.02, 0.15)),
    "contact_borrow_rate_pct":   (3.0,  2.0,  1.0,  (0.5, 6.0)),
    "art_movement_chance":       (0.12, 0.08, 0.05, (0.02, 0.20)),

    # === ESTRATO 5: SABER E INSTRUCCION (core/knowledge.py) ===
    "literacy_milestone_step": (0.25, 0.25, 0.25, (0.15, 0.35)),

    # === ESTRATO 8: TECNICA, IA Y MEDIOS (core/ai_entity.py, core/media.py) ===
    "ai_emergence_chance":       (0.20, 0.10, 0.05, (0.03, 0.30)),
    "ai_rogue_check_chance":     (0.15, 0.20, 0.28, (0.05, 0.40)),
    "automation_unrest_chance":  (0.10, 0.15, 0.22, (0.05, 0.35)),
    "propaganda_campaign_chance": (0.15, 0.10, 0.06, (0.03, 0.25)),

    # === ESTRATO 9: PLANETA Y RECURSOS (core/planet_ecology.py) ===
    "terraform_check_chance":      (0.15, 0.10, 0.06, (0.03, 0.25)),
    "climate_migration_chance":    (0.20, 0.15, 0.10, (0.05, 0.30)),
    "food_security_crisis_chance": (0.10, 0.15, 0.22, (0.05, 0.35)),
    "water_crisis_chance":         (0.10, 0.15, 0.22, (0.05, 0.35)),

    # === ESTRATO 7: GUERRA, PAZ Y SEGURIDAD (core/security.py) ===
    "cyber_attack_chance":  (0.12, 0.08, 0.05, (0.02, 0.20)),
    "disarmament_chance":   (0.15, 0.10, 0.06, (0.03, 0.25)),

    # === ESTRATO 1: CUERPO Y CURSO DE VIDA (core/social.py) ===
    "disease_spontaneous_chance": (0.0005, 0.001, 0.002, (0.0002, 0.004)),
    "disease_contagion_chance":   (0.03,   0.05,  0.08,  (0.01, 0.15)),

    # === ESTRATO 10: HISTORIA Y REFLEXIVIDAD (core/history.py) ===
    "simulation_hypothesis_chance": (0.08, 0.05, 0.03, (0.01, 0.15)),
}

_MODE_INDEX = {"easy": 0, "realistic": 1, "hard": 2}


def resolve_difficulty_params(mode: str, rng) -> dict:
    """Devuelve dict param->valor segun el modo. En 'qsd' cada parametro se
    sortea independientemente (uniforme en su rango) usando `rng`."""
    result = {}
    mode = mode if mode in ("easy", "realistic", "hard", "qsd") else "qsd"

    for name, (easy_v, real_v, hard_v, qsd_range) in PARAM_RANGES.items():
        if mode == "qsd":
            low, high = qsd_range
            if isinstance(easy_v, int) and isinstance(hard_v, int):
                result[name] = int(rng.uniform(low, high))
            else:
                result[name] = rng.uniform(low, high)
        else:
            idx = _MODE_INDEX[mode]
            result[name] = (easy_v, real_v, hard_v)[idx]

    result["base_death_rate_per_1000"] = result["base_birth_rate_per_1000"] * result.pop("death_to_birth_ratio")
    return result
