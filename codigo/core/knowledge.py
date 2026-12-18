"""
NEXUS-0: Estrato 5 -- Saber e instruccion.

La alfabetizacion no es un solo float: se trackea por estrato social
(elite/media/masa), ligada a la desigualdad ya existente
(core/society.py:gini) -- una civilizacion puede tener una elite muy
instruida y una masa analfabeta, y eso multiplica la velocidad de
investigacion via un promedio PONDERADO (la elite pesa mas: hace la
ciencia, pero una masa alfabetizada amplia la base de talento real).

Las instituciones (biblioteca/universidad/academia/observatorio) dan
bonus NO LINEAL a investigacion al desbloquearse -- reusan
accumulate_mult_effect de modules/m5_civilization.py, el mismo mecanismo
de efectos acumulados que ya usa el arbol tecnologico.

El regimen de propiedad intelectual modula la fuga tecnologica entre
civilizaciones (modules/m8_diplomacy.py:TECH_LEAKAGE_CHANCE ya existe):
un regimen abierto difunde tecnologia mas rapido, uno patentado la
protege.
"""

from __future__ import annotations

LITERACY_ADJUST_RATE = 0.04


def target_literacy(gini: float, tech_level: float) -> dict:
    """Distribucion de alfabetizacion de equilibrio: la elite siempre lee
    mas que la masa; la brecha se ensancha con la desigualdad y se achica
    con la tecnologia (imprenta, educacion masiva, internet)."""
    tech_lift = min(0.6, max(0.0, tech_level) * 0.15)
    elite = min(0.98, 0.60 + tech_lift + 0.20)
    masa = max(0.02, 0.15 + tech_lift - gini * 0.30)
    media = max(masa, min(elite, (elite + masa) / 2.0 * 0.9))
    return {"elite": elite, "media": media, "masa": masa}


_LITERACY_RESEARCH_WEIGHTS = {"elite": 0.6, "media": 0.3, "masa": 0.1}


def literacy_research_multiplier(literacy: dict, citizen_science: dict | None = None) -> float:
    """Cuanto multiplica la alfabetizacion (por estrato) la velocidad de
    investigacion. `citizen_science` (m21) traslada peso desde la elite
    hacia la masa: la ciencia ciudadana amplía la base de talento real."""
    weights = dict(_LITERACY_RESEARCH_WEIGHTS)
    if citizen_science:
        participation = max(0.0, min(0.4, float(citizen_science.get("participation", 0.0))))
        weights["masa"] = round(weights["masa"] + participation, 4)
        weights["elite"] = round(max(0.1, weights["elite"] - participation), 4)
        total = sum(weights.values())
        weights = {k: v / total for k, v in weights.items()}
    avg = sum(literacy.get(k, 0.0) * w for k, w in weights.items())
    return max(0.3, min(1.5, 0.5 + avg))


INSTITUTIONS = ("biblioteca", "universidad", "academia", "observatorio")

INSTITUTION_REQUIREMENTS = {
    "biblioteca":   {"tech_level": 0.2, "population": 5_000},
    "universidad":  {"tech_level": 0.5, "population": 50_000},
    "observatorio": {"tech_level": 0.6, "population": 20_000},
    "academia":     {"tech_level": 0.8, "population": 100_000},
}

INSTITUTION_RESEARCH_BONUS = {
    "biblioteca": 1.05, "universidad": 1.15, "observatorio": 1.10, "academia": 1.25,
}


def institution_unlocked(civ, institution: str) -> bool:
    req = INSTITUTION_REQUIREMENTS[institution]
    return civ.tech_level >= req["tech_level"] and civ.population >= req["population"]


IP_REGIMES = ("abierto", "patentado", "mixto")

IP_REGIME_BASE_WEIGHTS = {"abierto": 30.0, "mixto": 40.0, "patentado": 30.0}

LEGAL_SYSTEM_IP_BIAS = {
    "codificado":     {"patentado": 1.6},
    "consuetudinario": {"abierto": 1.4},
    "religioso":      {"mixto": 1.2},
    "hibrido":        {"mixto": 1.3},
}

IP_REGIME_LEAKAGE_MULT = {"abierto": 2.5, "mixto": 1.0, "patentado": 0.4}


def ip_regime_weights(legal_system: str, rights_index: float) -> tuple[list, list]:
    """Pesos que compiten para el regimen de PI al fundarse -- una
    civilizacion con derechos altos tiende mas a lo abierto, pero nunca de
    forma determinista."""
    weights = dict(IP_REGIME_BASE_WEIGHTS)
    for kind, mult in LEGAL_SYSTEM_IP_BIAS.get(legal_system, {}).items():
        weights[kind] *= mult
    weights["abierto"] *= (1.0 + rights_index * 0.5)
    return list(weights.keys()), list(weights.values())


def ip_regime_leakage_multiplier(ip_regime: str) -> float:
    return IP_REGIME_LEAKAGE_MULT.get(ip_regime, 1.0)
