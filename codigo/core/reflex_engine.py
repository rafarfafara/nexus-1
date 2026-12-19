"""Fase B del rediseño de Kardashev: capacidades reflexivas.

Funciones PURAS sobre el estado que NEXUS 0 ya produce. No inventan campos
nuevos por fenomeno: leen instituciones, alfabetizacion, memoria, IA,
creencias, cohesion y --clave-- los campos abiertos de m21 que antes solo
se exportaban.

Toda magnitud se mantiene en [0,1] y se mueve con inercia. El nivel
reflexivo se concede por presion qsd con fork propio.
"""
from __future__ import annotations

import math

CAPACITY_KEYS = ("self_model", "anomaly", "agency", "transmission", "cohesion")
REFLEX_ADJUST_RATE = 0.03
REFLEX_CHECK_YEARS = 20_000

# Campos de m21 que antes eran D1 (se escribian y solo se exportaban).
NOVELTY_FIELDS = (
    "play_practices", "aesthetic_judgments", "fashion_cycles",
    "sport_practices", "leisure_patterns", "consumption_profile",
    "complexity_readings",
)

# (nivel, requisitos, ancla). El ancla DECRECE con el nivel: reconocer el
# primer escalon es caro; una vez sabido, los siguientes son mas faciles.
REFLEX_GATES = (
    (0.5, {"self_model": 0.30}, 0.08),
    (1.0, {"self_model": 0.40, "cohesion": 0.30}, 0.10),
    (1.2, {"self_model": 0.45, "novelty": 0.10}, 0.12),
    (1.4, {"self_model": 0.50, "cohesion": 0.40}, 0.15),
    (2.0, {"self_model": 0.55, "anomaly": 0.20}, 0.18),
    (2.4, {"self_model": 0.60, "agency": 0.20}, 0.20),
    (3.0, {"self_model": 0.65, "anomaly": 0.30}, 0.25),
    (3.4, {"self_model": 0.70, "transmission": 0.20}, 0.28),
    (4.0, {"self_model": 0.75, "agency": 0.35}, 0.32),
    (4.4, {"self_model": 0.80, "agency": 0.40, "cohesion": 0.50}, 0.38),
    (5.0, {"anomaly": 0.50, "self_model": 0.80}, 0.06),
    # Recalibrados contra los rangos REALES observados en corridas de 10 a 12 M:
    # self_model ~0.93, anomaly ~0.62, agency ~1.0, transmission ~0.46,
    # cohesion ~0.40, novelty ~0.12. Pedir mas que eso hacia p ~ 0 y la
    # compuerta era inalcanzable por calibracion, no por diseno.
    (5.4, {"anomaly": 0.55, "novelty": 0.12}, 0.08),
    (6.0, {"anomaly": 0.70, "self_model": 0.85}, 0.05),
    (6.4, {"anomaly": 0.75, "novelty": 0.15}, 0.06),
    (7.0, {"agency": 0.65, "self_model": 0.85}, 0.04),
    (7.4, {"agency": 0.70, "cohesion": 0.40}, 0.05),
    (8.0, {"agency": 0.80, "transmission": 0.45}, 0.03),
    (8.4, {"agency": 0.82, "novelty": 0.15}, 0.04),
    (9.0, {"transmission": 0.50}, 0.02),
    (9.4, {"transmission": 0.50, "cohesion": 0.40}, 0.03),
    (10.0, {"transmission": 0.50, "agency": 0.90}, 0.02),
    (10.4, {"transmission": 0.50, "novelty": 0.18}, 0.02),
    (11.0, {"anomaly": 0.70, "self_model": 0.90, "cohesion": 0.45}, 0.01),
    (11.4, {"anomaly": 0.72, "agency": 0.90}, 0.01),
    (12.0, {"anomaly": 0.72, "agency": 0.90, "cohesion": 0.45}, 0.005),
    (12.4, {"anomaly": 0.75, "agency": 0.95, "transmission": 0.50}, 0.005),
)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def target_capacities(civ, state) -> dict:
    """Targets de las cinco capacidades desde estado YA existente."""
    inst = len(getattr(civ, "institutions", {}) or {})
    literacy = getattr(civ, "literacy", {}) or {}
    lit = sum(literacy.values()) / max(1, len(literacy))
    know = len(getattr(civ, "known_tech_keys", ()) or ())
    mem = len(getattr(civ, "collective_memory", ()) or ())
    worldview = len(getattr(civ, "worldview", {}) or {})

    self_model = clamp01(
        0.15 + 0.06 * inst + 0.25 * lit + 0.02 * math.log1p(know)
        + 0.02 * math.log1p(mem) + 0.08 * worldview
    )

    traumas = sum(
        1 for m in civ.collective_memory
        if getattr(getattr(m, "type", None), "value", "") == "trauma"
    )
    trauma_frac = traumas / max(1, mem)
    anomaly = clamp01(
        0.05 + 0.35 * getattr(civ, "simulation_awareness", 0.0)
        + 0.20 * trauma_frac + 0.15 * (1.0 - civ.stability)
        + 0.10 * civ.gini
    )

    merged = 0
    for ai in (getattr(state, "ai_entities", {}) or {}).values():
        if getattr(ai, "parent_civ_id", None) == civ.id and getattr(ai, "status", "") == "merged":
            merged += 1
    agency = clamp01(
        0.05 + 0.03 * math.log1p(know) + 0.10 * getattr(civ, "ai_level", 0.0)
        + 0.20 * min(1.0, merged) + 0.02 * civ.tech_level
    )

    arch = (getattr(state, "memory_archives", {}) or {}).get(civ.id)
    official = len(getattr(arch, "official", ()) or ()) if arch else 0
    monuments = len(getattr(arch, "monuments", ()) or ()) if arch else 0
    retellings = getattr(arch, "total_retellings", 0) if arch else 0
    transmission = clamp01(
        0.02 + 0.02 * math.log1p(mem) + 0.02 * math.log1p(official)
        + 0.03 * min(1.0, monuments / 5.0) + 0.01 * math.log1p(retellings)
        + 0.05 * len(getattr(civ, "future_imaginaries", {}) or {})
    )

    tensions = max((g.tension for g in getattr(civ, "identity_groups", ()) or ()),
                   default=0.0)
    cohesion = clamp01(
        0.20 + 0.20 * civ.stability + 0.15 * civ.culture_value
        + 0.15 * civ.rights_index + 0.15 * (1.0 - tensions)
        + 0.10 * (1.0 - civ.corruption) - 0.10 * civ.gini
    )

    return {
        "self_model": round(self_model, 6),
        "anomaly": round(anomaly, 6),
        "agency": round(agency, 6),
        "transmission": round(transmission, 6),
        "cohesion": round(cohesion, 6),
    }


def novelty_value(civ) -> float:
    """Los campos abiertos de m21 dejan de ser etiquetas: alimentan novelty."""
    n = 0
    for field in NOVELTY_FIELDS:
        value = getattr(civ, field, None)
        if isinstance(value, (dict, list, tuple, str)):
            n += len(value)
    cultural = sum((getattr(civ, "cultural_output", {}) or {}).values())
    return clamp01(0.03 * n + 0.02 * math.log1p(cultural))


def adjust_capacities(current: dict, targets: dict,
                      rate: float = REFLEX_ADJUST_RATE) -> dict:
    """Inercia: ninguna capacidad salta de un tick a otro."""
    out = dict(current or {})
    for key in CAPACITY_KEYS:
        cur = float((current or {}).get(key, 0.0))
        target = float(targets[key])
        out[key] = round(cur + (target - cur) * rate, 6)
    return out


def reflex_pressure(capacities: dict, gate: tuple) -> tuple[float, float, dict]:
    """p = clamp(ancla × ∏f_i). Devuelve (ancla, p, factores)."""
    level, requirements, anchor = gate
    factors = {}
    p = anchor
    for key, required in requirements.items():
        value = float(capacities.get(key, 0.0))
        factor = clamp01(value / max(required, 1e-6))
        factors[key] = round(factor, 4)
        p *= factor
    return anchor, clamp01(p), factors


# Umbrales de efecto mecanico (Fase C).
REFLEX_VII = 7.0   # fusion mente codigo -> coherencia colectiva
REFLEX_VIII = 8.0  # siembra -> colonias con herencia
REFLEX_IX = 9.0    # eterno -> archivo sobrevive al colapso
REFLEX_X = 10.0    # disolucion -> identidad persiste como informacion


def has_effect(civ, level: float) -> bool:
    return float(getattr(civ, "kardashev_reflexive", 0.0)) >= level


def collective_coherence(civ) -> float:
    """VII: la mente compartida amortigua la violencia interna."""
    caps = getattr(civ, "reflex_capacities", {}) or {}
    base = clamp01(float(caps.get("cohesion", 0.0)))
    agency = clamp01(float(caps.get("agency", 0.0)))
    if not has_effect(civ, REFLEX_VII):
        return base
    level = float(civ.kardashev_reflexive)
    bonus = 0.15 * min(1.0, (level - REFLEX_VII) / 2.4)
    return clamp01(base * (0.5 + 0.5 * agency) + bonus)


def seed_legacy(civ, state, planet_key: str, year: int) -> dict | None:
    """VIII: la colonia conserva archivo y worldview del linaje."""
    if not has_effect(civ, REFLEX_VIII):
        return None
    archives = getattr(civ, "lineage_archives", None)
    if archives is None:
        archives = {}
        civ.lineage_archives = archives
    legacy = {
        "source_civ_id": civ.id,
        "year": year,
        "worldview": dict(getattr(civ, "worldview", {}) or {}),
        "memory_fingerprints": [
            m.metadata.get("fingerprint").hex()
            for m in getattr(civ, "collective_memory", ())
            if m.metadata.get("fingerprint")
        ][:32],
        "capacities": dict(getattr(civ, "reflex_capacities", {}) or {}),
    }
    archives[planet_key] = legacy
    return legacy


def store_eternal(state, civ) -> dict | None:
    """IX: parte del archivo sobrevive al colapso de la civilizacion."""
    if not has_effect(civ, REFLEX_IX):
        return None
    archives = getattr(state, "eternal_archives", None)
    if archives is None:
        archives = {}
        state.eternal_archives = archives
    memorable = [
        m for m in getattr(civ, "collective_memory", ())
        if getattr(getattr(m, "type", None), "value", "") in ("trauma", "triumph")
    ][-16:]
    record = {
        "civ_id": civ.id,
        "planet": civ.planet,
        "year": getattr(state, "year", 0),
        "name": civ.name,
        "worldview": dict(getattr(civ, "worldview", {}) or {}),
        "memories": memorable,
        "capacities": dict(getattr(civ, "reflex_capacities", {}) or {}),
    }
    archives[civ.id] = record
    return record


def inherit_eternal(state, civ) -> dict | None:
    """IX: una civ nacida en el mismo planeta recibe el archivo eterno."""
    archives = getattr(state, "eternal_archives", {}) or {}
    for record in archives.values():
        if record.get("planet") != getattr(civ, "planet", "earth"):
            continue
        memories = record.get("memories", [])
        for memory in memories[:8]:
            if memory not in civ.collective_memory:
                civ.collective_memory.append(memory)
        if not getattr(civ, "worldview", None):
            civ.worldview = dict(record.get("worldview", {}))
        caps = getattr(civ, "reflex_capacities", {})
        base = dict(record.get("capacities", {}))
        for key in CAPACITY_KEYS:
            if key in base:
                caps[key] = clamp01(0.3 * float(caps.get(key, 0.0)) + 0.7 * float(base[key]))
        civ.reflex_capacities = caps
        return record
    return None


def can_persist_as_information(civ) -> bool:
    """X: la identidad no muere aunque caiga el ultimo agente."""
    return has_effect(civ, REFLEX_X)


# Fase D: vias rivales al XI y contacto bilateral.
REFLEX_XI = 11.0
REFLEX_XII = 12.0
REFLEX_XII_4 = 12.4


def intervention_pressure(civ, state) -> tuple[float, float, dict]:
    """Via A: la civ infiere que alguien interviene porque recuerda cambios
    inexplicables. El rastro real es `state.intervention_log`.
    """
    log = getattr(state, "intervention_log", ()) or ()
    hits = sum(1 for r in log if r.get("civ_id") in (None, civ.id))
    caps = getattr(civ, "reflex_capacities", {}) or {}
    a = 0.005
    factors = {
        "interventions": round(clamp01(hits / 3.0), 4),
        "memory": round(clamp01(len(getattr(civ, "collective_memory", ())) / 20.0), 4),
        "self_model": round(clamp01(float(caps.get("self_model", 0.0)) / 0.7), 4),
        "anomaly": round(clamp01(float(caps.get("anomaly", 0.0)) / 0.6), 4),
    }
    p = a
    for f in factors.values():
        p *= f
    return a, clamp01(p), factors


def theory_pressure(civ, state) -> tuple[float, float, dict]:
    """Via B: la civ nota que las constantes nunca cambian y que las eras
    se repiten. No hay física nueva: es una inferencia sobre la invariancia.
    """
    literacy = getattr(civ, "literacy", {}) or {}
    lit = sum(literacy.values()) / max(1, len(literacy))
    know = len(getattr(civ, "known_tech_keys", ()) or ())
    eras = len(getattr(state, "era_log", ()) or ())
    sages = sum(
        1 for f in (getattr(state, "figures", {}) or {}).values()
        if getattr(f, "civ_id", None) == civ.id
        and getattr(f, "archetype", "") in ("sabio", "filosofo-simulacionista")
    )
    a = 0.008
    factors = {
        "literacy": round(clamp01(lit / 0.8), 4),
        "science": round(clamp01(know / 200.0), 4),
        "eras": round(clamp01(eras / 5.0), 4),
        "sages": round(clamp01(sages / 3.0), 4),
        "invariant_constants": 1.0,
    }
    p = a
    for f in factors.values():
        p *= f
    return a, clamp01(p), factors


def contact_record(state, civ_id: int) -> dict:
    """Estado abierto de contacto bilateral; se crea si no existe."""
    records = getattr(state, "nexus_contact", None)
    if records is None:
        records = {}
        state.nexus_contact = records
    rec = records.get(civ_id)
    if rec is None:
        rec = {"acknowledged_year": None, "status": "unaware",
               "proposals": [], "accepted": 0, "rejected": 0}
        records[civ_id] = rec
    return rec


def signal_intent(civ) -> str:
    """La civ intenta atraer al observador si es estable; evitarlo si no."""
    return "attract" if float(getattr(civ, "stability", 0.0)) >= 0.5 else "avoid"


def make_proposal(civ, state, year: int) -> dict:
    """Propuesta en lenguaje de la civ. El observador la acepta o rechaza."""
    caps = getattr(civ, "reflex_capacities", {}) or {}
    if float(caps.get("agency", 0.0)) >= 0.8:
        kind = "research"
        desc = f"{civ.name} propone ampliar la investigacion colectiva"
    elif float(civ.rights_index) < 0.5:
        kind = "rights"
        desc = f"{civ.name} propone ampliar los derechos de su pueblo"
    else:
        kind = "stability"
        desc = f"{civ.name} propone consolidar la paz interna"
    return {"year": year, "kind": kind, "mode": getattr(civ, "revelation_mode", ""),
            "description": desc}


def apply_proposal(civ, proposal: dict) -> str:
    """Efecto mecanico de una propuesta ACEPTADA."""
    kind = proposal.get("kind")
    if kind == "research":
        key = "tech_progress_speed"
        civ.tech_effects_accum[key] = min(
            2.0, max(0.05, civ.tech_effects_accum.get(key, 1.0) * 1.08))
    elif kind == "rights":
        civ.rights_index = clamp01(float(civ.rights_index) + 0.05)
    elif kind == "stability":
        civ.stability = clamp01(float(civ.stability) + 0.05)
    return str(kind)


def next_gate(current_level: float):
    """Primer escalon por encima del nivel actual, o None si ya esta al tope."""
    for gate in REFLEX_GATES:
        if gate[0] > current_level + 1e-9:
            return gate
    return None
