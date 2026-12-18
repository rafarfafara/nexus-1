"""Campos culturales que el JSON prometía pero nadie escribía (T0.4).

Siete registros abiertos con presión qsd canónica: p = clamp(a_emp × ∏f_i),
sorteo con `state.rng.fork(salt=...)`, coeficientes en el evento y ausencia
válida. Ningún enum para el fenómeno emergente, ningún índice compuesto.

Anclas (difficulty.py salvo indicación):
  aesthetic/architectural/sport: art_movement_chance=0.08 (:112)
  fashion: contact_borrow_rate_pct=2.0 / 100 (:111)
  leisure: climate_migration_chance=0.15 (:125)
  consumption: circular_economy_adoption_chance=0.15 (:107)
  complexity: institution_founding_chance=0.05 (m21 setup default)
"""
from __future__ import annotations

import math

A_ART = 0.08
A_BORROW = 0.02
A_MIGRATION = 0.15
A_CIRCULAR = 0.15
A_INSTITUTION = 0.05

FIELDS = ("aesthetic_judgments", "architectural_styles", "fashion_cycles",
          "sport_practices", "leisure_patterns", "consumption_profile",
          "complexity_readings")


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, float(x)))


def _lit(civ):
    d = getattr(civ, "literacy", {}) or {}
    return sum(float(v) for v in d.values()) / max(1, len(d))


def _output(civ, key):
    return clamp((getattr(civ, "cultural_output", {}) or {}).get(key, 0.0))


def _sector(civ, key):
    return clamp((getattr(civ, "sectors", {}) or {}).get(key, 0.0))


# -- presion qsd ---------------------------------------------------------------

def aesthetic_pressure(civ):
    a = A_ART
    f = {"a": a,
         "f_lit": round(0.3 + 2 * _lit(civ), 6),
         "f_cultura": round(0.5 + clamp(getattr(civ, "culture_value", 0.0)), 6),
         "f_inst": round(0.8 + 0.05 * len(getattr(civ, "institutions", ()) or ()), 6)}
    return clamp(a * f["f_lit"] * f["f_cultura"] * f["f_inst"]), f


def architectural_pressure(civ):
    a = A_ART
    f = {"a": a,
         "f_secundario": round(0.5 + _sector(civ, "secundario"), 6),
         "f_tech": round(0.6 + clamp(getattr(civ, "tech_level", 0.0) / 10.0), 6),
         "f_pop": round(0.8 + min(0.3, math.log10(max(10, getattr(civ, "population", 10))) / 10.0), 6)}
    return clamp(a * f["f_secundario"] * f["f_tech"] * f["f_pop"]), f


def fashion_pressure(civ):
    a = A_BORROW
    f = {"a": a,
         "f_media": round(0.5 + clamp(getattr(civ, "media_reach", 0.0)), 6),
         "f_moda": round(0.5 + _output(civ, "moda"), 6),
         "f_contacto": round(0.8 + 0.1 * len(getattr(civ, "allies", ()) or ()), 6)}
    return clamp(a * f["f_media"] * f["f_moda"] * f["f_contacto"]), f


def sport_pressure(civ):
    a = A_ART
    f = {"a": a,
         "f_ocio": round(0.4 + _output(civ, "ocio"), 6),
         "f_stabilidad": round(0.5 + clamp(getattr(civ, "stability", 0.0)), 6),
         "f_ocio_tiempo": round(0.6 + (1.0 - clamp(getattr(civ, "employment_rate", 0.5))), 6)}
    return clamp(a * f["f_ocio"] * f["f_stabilidad"] * f["f_ocio_tiempo"]), f


def leisure_pressure(civ):
    a = A_MIGRATION
    f = {"a": a,
         "f_ocio": round(0.3 + _output(civ, "ocio"), 6),
         "f_terciario": round(0.5 + _sector(civ, "terciario"), 6),
         "f_pop": round(0.8 + min(0.3, math.log10(max(10, getattr(civ, "population", 10))) / 10.0), 6)}
    return clamp(a * f["f_ocio"] * f["f_terciario"] * f["f_pop"]), f


def consumption_pressure(civ):
    a = A_CIRCULAR
    gdp = float(getattr(civ, "gdp", 0.0) or 0.0)
    pop = max(1, int(getattr(civ, "population", 1) or 1))
    f = {"a": a,
         "f_riqueza": round(0.3 + min(1.0, gdp / pop / 100.0), 6),
         "f_igualdad": round(0.5 + (1.0 - clamp(getattr(civ, "gini", 0.3))), 6),
         "f_terciario": round(0.5 + _sector(civ, "terciario"), 6)}
    return clamp(a * f["f_riqueza"] * f["f_igualdad"] * f["f_terciario"]), f


def complexity_pressure(civ):
    a = A_INSTITUTION
    f = {"a": a,
         "f_tech": round(0.5 + clamp(getattr(civ, "tech_level", 0.0) / 10.0), 6),
         "f_inst": round(0.6 + 0.05 * len(getattr(civ, "institutions", ()) or ()), 6),
         "f_lit": round(0.4 + 2 * _lit(civ), 6)}
    return clamp(a * f["f_tech"] * f["f_inst"] * f["f_lit"]), f


PRESSURES = {
    "aesthetic_judgments": aesthetic_pressure,
    "architectural_styles": architectural_pressure,
    "fashion_cycles": fashion_pressure,
    "sport_practices": sport_pressure,
    "leisure_patterns": leisure_pressure,
    "consumption_profile": consumption_pressure,
    "complexity_readings": complexity_pressure,
}


# -- registros (rng = fork del writer) ---------------------------------------

def make_records(civ, rng, year):
    """Construye los siete registros con el fork ya resuelto."""
    out = {}
    lit = _lit(civ)
    cultura = clamp(getattr(civ, "culture_value", 0.0))
    inst = len(getattr(civ, "institutions", ()) or ())
    aliados = len(getattr(civ, "allies", ()) or ())

    out["aesthetic_judgments"] = {
        "criterion": rng.weighted_choice(
            ("armonia", "originalidad", "funcion"),
            (1 + cultura, 1 + lit, 1 + inst)),
        "weight": round(clamp(0.3 + cultura * 0.4 + lit * 0.3), 6),
        "year": year,
    }
    out["architectural_styles"] = {
        "material": rng.weighted_choice(
            ("piedra", "madera", "metal", "sintetico"),
            (1 + (1 - _sector(civ, "secundario")), 1 + _sector(civ, "primario"),
             1 + _sector(civ, "secundario"), 1 + getattr(civ, "tech_level", 0.0))),
        "form": rng.weighted_choice(
            ("monumental", "funcional", "organica"),
            (1 + cultura, 1 + getattr(civ, "tech_level", 0.0), 1 + inst)),
        "prestige": round(clamp(cultura * 0.5 + 0.3), 6),
    }
    vel = clamp(0.3 + clamp(getattr(civ, "media_reach", 0.0)) * 0.4
                + min(0.3, aliados * 0.05))
    out["fashion_cycles"] = {
        "linea": rng.weighted_choice(
            ("ornamental", "funcional", "hibrida"),
            (1 + _output(civ, "moda"), 1 + getattr(civ, "tech_level", 0.0), 1 + lit)),
        "phase": "emergente" if vel < 0.4 else ("pico" if vel < 0.7 else "declinio"),
        "velocity": round(vel, 6),
        "adoption": round(clamp(_output(civ, "moda") * 0.6
                                + clamp(getattr(civ, "media_reach", 0.0)) * 0.4), 6),
    }
    out["sport_practices"] = {
        "practica": rng.weighted_choice(
            ("carrera", "combate", "equipo", "resistencia"),
            (1 + _output(civ, "ocio"), 1 + (1 - clamp(getattr(civ, "stability", 0.5))),
             1 + aliados, 1 + clamp(getattr(civ, "food_security", 0.5)))),
        "year": year,
        "scope": "local" if aliados < 2 else ("regional" if aliados < 5 else "global"),
    }
    out["leisure_patterns"] = {
        "destino": rng.weighted_choice(
            ("interno", "costero", "interplanetario"),
            (1 + _output(civ, "ocio"), 1 + _sector(civ, "terciario"),
             1 + getattr(civ, "tech_level", 0.0))),
        "flows": round(clamp(_output(civ, "ocio") * 0.4 + _sector(civ, "terciario") * 0.4
                             + (1 - clamp(getattr(civ, "employment_rate", 0.5))) * 0.2), 6),
        "year": year,
    }
    gdp = float(getattr(civ, "gdp", 0.0) or 0.0)
    pop = max(1, int(getattr(civ, "population", 1) or 1))
    riqueza = min(1.0, gdp / pop / 100.0)
    out["consumption_profile"] = {
        "lectura": "austera" if riqueza < 0.3 else ("mixta" if riqueza < 0.7 else "opulenta"),
        "riqueza": round(riqueza, 6),
        "equalshare": round(clamp(1.0 - clamp(getattr(civ, "gini", 0.3))), 6),
        "year": year,
    }
    out["complexity_readings"] = {
        "lectura": "simple" if inst < 3 else ("compuesta" if inst < 6 else "hipercompleja"),
        "value": round(clamp(0.2 + clamp(getattr(civ, "tech_level", 0.0) / 10.0) * 0.3
                             + inst * 0.02 + lit * 0.2), 6),
        "components": {"instituciones": inst,
                       "tecnologias": len(getattr(civ, "known_tech_keys", ()) or ())},
        "year": year,
    }
    return out


# -- lectores (efecto real, sin logging) --------------------------------------

def aesthetic_modifier(field):
    return {"armonia": 1.06, "originalidad": 1.12, "funcion": 1.0}.get(
        (field or {}).get("criterion", ""), 1.0)


def architectural_modifier(field):
    return 1.0 + A_ART * clamp((field or {}).get("prestige", 0.0))


def fashion_modifier(field):
    return 1.0 + A_BORROW * clamp((field or {}).get("adoption", 0.0))


def sport_modifier(field):
    return {"local": 1.03, "regional": 1.07, "global": 1.12}.get(
        (field or {}).get("scope", ""), 1.0)


def leisure_modifier(field):
    return 1.0 + A_MIGRATION * clamp((field or {}).get("flows", 0.0))


def consumption_modifier(field):
    return {"austera": 0.94, "mixta": 1.0, "opulenta": 1.08}.get(
        (field or {}).get("lectura", ""), 1.0)


def complexity_modifier(field):
    return 1.0 + A_INSTITUTION * clamp((field or {}).get("value", 0.0))
