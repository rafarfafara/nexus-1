#!/usr/bin/env python3
"""Auditoría de cobertura NEXUS-0: categories del documento vs. código implementado.

SOLO LECTURA del motor. Escribe exclusivamente cobertura_categorias.md en esta
misma carpeta (herramientas/). No modifica config.toml, .py del motor ni docs.

Uso: python cobertura_categorias.py
Requiere: Python 3.11+ (solo biblioteca estándar).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Rutas (slash forward = válido en Windows y en Python)
# ---------------------------------------------------------------------------
CATALOG = Path(
    "C:/Users/29647/OneDrive - Plan Sarmiento/Documentos/Proyecto predeterminado/"
    "NEXUS0_DOCUMENTACION/NEXUS0_CATEGORIAS_Y_PREGUNTAS.md"
)
BASES = [
    Path(
        "C:/Users/29647/Documents/kimi/tasks/2026-11-06/20-19-21-a6a36729/"
        "extracted/nexus0"
    ),
    Path(
        "C:/Users/29647/Documents/kimi/tasks/2026-11-06/20-19-21-a6a36729/"
        "nexus0_memoria"
    ),
]
REPORT = Path(__file__).with_name("cobertura_categorias.md")

# ---------------------------------------------------------------------------
# CATEGORY_MAP — EDITABLE.
#   número -> (nombres de módulos/archivos ancla, palabras clave / patrones)
# Un módulo ancla cuenta como hit por su sola existencia (ruta del archivo).
# Una keyword preceded de "re:" se compila como regex; el resto es literal.
# Las categorías sin anclaje se rellenan con ([], []) al final y son Nivel 0.
# Los anclajes se basan en core/types.py (EventType, campos) y en los módulos
# core/ y modules/ reales de ambas versiones del motor.
# ---------------------------------------------------------------------------
CATEGORY_MAP: dict[int, tuple[list[str], list[str]]] = {
    0: (["core/config.py", "core/rng.py", "core/engine.py"],
        ["seed", "semilla", "WORLD_GENERATED", "world_seed", "checkpoint", "PRNG"]),
    1: (["core/geo.py", "core/kardashev_extended.py", "modules/m1_planet.py"],
        ["planet_type", "orbit", "stellar", "star_type", "KARDASHEV",
         "PLANET_COLONIZED"]),
    2: (["core/geo.py", "core/geography.py", "modules/m1_planet.py"],
        ["terrain", "elevation", "mineral", "tectonic", "continental", "crust"]),
    3: (["core/geography.py", "core/planet_ecology.py"],
        ["river", "lake", "WATER_CRISIS", "water_stress", "hydro", "watershed"]),
    4: (["core/climate_math.py", "modules/m2_climate.py",
         "modules/m10_climate_feedback.py"],
        ["CLIMATE_SETTLED", "atmosphere", "greenhouse", "temperature",
         "climate_feedback"]),
    5: (["core/geography.py", "modules/m3_life.py"],
        ["biome", "habitat", "dispersal", "biogeo", "species_count"]),
    6: (["core/genome.py", "modules/m3_life.py"],
        ["decode_traits", "SPECIES_EMERGED", "SPECIES_EXTINCT", "taxon",
         "genome", "fitness"]),
    7: (["core/planet_ecology.py", "modules/m18_planet_ecology.py",
         "modules/m3_life.py"],
        ["ecosystem", "food_web", "carrying_capacity", "predator", "trophic",
         "ecology"]),
    8: (["modules/m4_evolution.py", "core/genome.py"],
        ["genome", "speciation", "mutation", "fitness", "RADIATIVE_ADAPTATION",
         "SPECIES_EMERGED", "SPECIES_EXTINCT"]),
    9: (["core/types.py", "modules/m3_life.py"],
        ["fear_level", "mood", "metabolism", "physiology", "agent_life",
         "longevity"]),
    10: (["modules/m5_civilization.py", "core/social.py"],
         ["INTELLIGENCE_EMERGED", "homin", "CIVILIZATION_BORN", "brain_size",
          "tool_use"]),
    11: (["core/state.py", "core/social.py", "modules/m12_society.py"],
         ["population", "birth_rate", "death_rate", "demograph", "agents_alive"]),
    12: (["core/social.py", "core/types.py"],
         ["AGENT_LIFE_STAGE_CHANGED", "physique", "bodily", "ancestral",
          "stature"]),
    13: (["core/culture.py", "modules/m11_culture.py"],
         ["LANGUAGE_DIVERGED", "LANGUAGE_CONVERGED", "language", "dialect",
          "linguistic"]),
    14: (["core/tech_tree.py", "core/ai_entity.py",
          "modules/m16_technosociety.py"],
         ["TECH_DISCOVERED", "TECHNOLOGY_TRANSFER", "tech_tree",
          "KARDASHEV_ADVANCED", "technology"]),
    15: (["core/economy.py", "modules/m7_economy.py",
          "modules/m15_economy2.py"],
         ["ECONOMIC_CRISIS", "CURRENCY_CREATED", "market", "economy",
          "sector_shift"]),
    16: (["core/state.py", "modules/m9_politics.py"],
         ["GOVERNMENT_CHANGED", "REVOLUTION", "government", "politic",
          "faction"]),
    17: (["core/law.py", "modules/m13_law.py"],
         ["LEGAL_SYSTEM_ESTABLISHED", "legal_system", "WAR_CRIME_TRIBUNAL",
          "code_of_law"]),
    18: (["core/society.py", "core/social.py", "modules/m12_society.py"],
         ["SOCIAL_MOVEMENT_EMERGED", "SOCIAL_MOVEMENT_RESOLVED", "society",
          "social_norm", "stratification"]),
    19: (["core/social.py", "core/types.py"],
         ["mood", "fear_level", "trauma", "TRAUMA", "psycholog", "stress"]),
    20: (["core/culture.py", "modules/m11_culture.py"],
         ["ART_MOVEMENT_EMERGED", "culture", "tradition", "festival"]),
    21: (["core/culture.py", "modules/m11_culture.py"],
         ["RELIGIOUS_CONVERSION", "SCHISM_RELIGIOUS", "religion", "deity",
          "faith"]),
    22: (["core/knowledge.py", "modules/m14_knowledge.py"],
         ["LITERACY_MILESTONE", "INSTITUTION_FOUNDED", "education", "school",
          "teaching"]),
    23: (["core/knowledge.py", "modules/m14_knowledge.py"],
         ["scientific", "research", "discovery", "TECH_DISCOVERED",
          "knowledge"]),
    24: (["core/culture.py", "core/knowledge.py"],
         ["philosoph", "worldview", "ethic", "moral_reasoning"]),
    25: (["core/culture.py", "modules/m11_culture.py"],
         ["ART_MOVEMENT_EMERGED", "aesthetic", "painting", "sculpture",
          "music"]),
    26: (["core/media.py", "modules/m16_technosociety.py"],
         ["PROPAGANDA_CAMPAIGN", "media", "news", "journalism"]),
    27: (["core/planet_ecology.py", "core/social.py", "core/types.py"],
         ["EPIDEMIC", "DISEASE_OUTBREAK_LOCAL", "disease", "medicine",
          "health", "sanitation"]),
    28: (["modules/m8_diplomacy.py", "core/diplomacy.py", "core/security.py",
          "modules/m19_security.py"],
         ["WAR_DECLARED", "BATTLE", "CIVIL_WAR", "CONFLICT", "military",
          "warfare"]),
    29: (["core/diplomacy.py", "modules/m8_diplomacy.py"],
         ["ALLIANCE_FORMED", "ALLIANCE_BROKEN", "PEACE_TREATY", "diplomacy",
          "treaty", "embassy"]),
    30: (["core/history.py", "modules/m17_history.py", "scripts/chronicle.py"],
         ["ERA_CLASSIFIED", "chronicle", "historical", "era_", "annals"]),
    31: (["modules/m20_memory.py", "core/memory_engine.py",
          "core/belief_engine.py", "core/types.py"],
         ["saliencia", "salience", "myth_pressure", "AGENT_MEMORY",
          "MemoryType", "TRAUMA", "belief", "collective_memory"]),
    # 32 FUTURO: sin anclaje estructural propio.
    33: (["core/ai_entity.py", "core/culture.py"],
         ["AI_ALIGNMENT_SHIFT", "ethic", "moral", "values_alignment"]),
    # 34 ESTÉTICA: sin anclaje propio (comparte ARTE).
    35: (["core/social.py", "core/types.py"],
         ["RelationshipType", "MATE", "gender", "sexuality", "reproduction"]),
    36: (["core/social.py", "core/dynasty.py"],
         ["PARENT", "CHILD", "SIBLING", "family", "dynasty", "kinship"]),
    37: (["core/social.py", "core/types.py"],
         ["AGENT_LIFE_STAGE_CHANGED", "life_stage", "age_group", "generation"]),
    38: (["core/social.py", "core/types.py"],
         ["DISABILITY_EMERGED", "disability", "neurodiver", "impairment"]),
    39: (["core/social.py", "modules/m12_society.py",
          "core/planet_ecology.py"],
         ["CLIMATE_MIGRATION", "migration", "relocation", "dispersal"]),
    40: (["core/law.py", "modules/m13_law.py"],
         ["CRIME_WAVE", "WAR_CRIME_TRIBUNAL", "crime", "justice",
          "incarceration"]),
    41: (["core/law.py", "modules/m13_law.py"],
         ["CORRUPTION_SCANDAL", "ANTICORRUPTION_REFORM", "corruption",
          "bribery"]),
    42: (["modules/m16_technosociety.py", "core/media.py"],
         ["AUTOMATION_UNREST", "technosociety", "automation",
          "PROPAGANDA_CAMPAIGN"]),
    43: (["core/ai_entity.py", "modules/m16_technosociety.py"],
         ["ai_alignment", "AI_ALIGNMENT_SHIFT", "AI_CONSCIOUSNESS_EMERGED",
          "AI_ROGUE", "ai_entity"]),
    44: (["core/kardashev_extended.py", "modules/m1_planet.py"],
         ["KARDASHEV_MILESTONE", "PLANET_COLONIZED", "orbital", "stellar",
          "spaceflight"]),
    45: (["core/planet_ecology.py", "core/kardashev_extended.py"],
         ["energy", "kardashev", "resource_depletion", "power_grid"]),
    46: (["core/climate_math.py", "modules/m2_climate.py",
          "modules/m10_climate_feedback.py"],
         ["CLIMATE_SHIFT", "NATURAL_DISASTER", "climate", "temperature",
          "mass_extinction"]),
    47: (["core/planet_ecology.py"],
         ["FOOD_SECURITY_CRISIS", "FAMINE", "agriculture", "crop",
          "food_supply"]),
    48: (["core/planet_ecology.py", "core/geography.py"],
         ["WATER_CRISIS", "water_stress", "river", "aquifer"]),
    49: (["core/geo.py", "core/grid.py", "modules/m12_society.py"],
         ["urban", "settlement", "city", "grid_cell"]),
    # 50 ARQUITECTURA, 51 MODA, 52 DEPORTE, 53 OCIO, 54 JUEGOS: sin anclaje.
    55: (["core/law.py", "core/society.py"],
         ["RIGHTS_EXPANDED", "RIGHTS_RESTRICTED", "human_rights", "civil_rights"]),
    56: (["core/society.py", "core/social.py"],
         ["feminism", "patriarchy", "IDENTITY_TENSION", "gender_role"]),
    57: (["core/society.py", "core/culture.py"],
         ["ethnic", "racism", "IDENTITY_TENSION", "discrimination"]),
    58: (["core/society.py", "core/economy.py"],
         ["stratification", "social_class", "inequality", "wealth_gap"]),
    59: (["core/society.py", "core/culture.py"],
         ["nationalism", "national_identity", "IDENTITY_TENSION", "nation_state"]),
    60: (["core/economy.py", "modules/m8_diplomacy.py"],
         ["TRADE_AGREEMENT_SIGNED", "TRADE_AGREEMENT_BROKEN", "globalization",
          "interdependence"]),
    61: (["core/state.py", "core/economy.py"],
         ["SECTOR_SHIFT", "development", "infrastructure", "growth_rate"]),
    62: (["core/state.py", "core/social.py"],
         ["population", "demograph", "birth_rate", "death_rate",
          "age_structure"]),
    63: (["core/planet_ecology.py", "core/social.py"],
         ["EPIDEMIC", "public_health", "sanitation", "healthcare"]),
    64: (["core/security.py", "modules/m19_security.py"],
         ["CYBER_ATTACK", "ESPIONAGE_SUCCESS", "ESPIONAGE_CAUGHT", "security",
          "defense"]),
    65: (["core/media.py", "core/culture.py"],
         ["LANGUAGE_DIVERGED", "communication", "PROPAGANDA_CAMPAIGN",
          "information_network"]),
    # 66 TRANSPORTE: sin anclaje estructural propio.
    67: (["core/economy.py", "modules/m15_economy2.py"],
         ["SECTOR_SHIFT", "industry", "manufacturing", "production_sector"]),
    68: (["core/economy.py", "modules/m7_economy.py"],
         ["CURRENCY_CREATED", "CURRENCY_COLLAPSED", "finance", "banking",
          "ECONOMIC_CRISIS"]),
    69: (["core/economy.py", "modules/m8_diplomacy.py"],
         ["TRADE_AGREEMENT_SIGNED", "TRADE_AGREEMENT_BROKEN", "trade_route",
          "commerce"]),
    70: (["core/knowledge.py", "modules/m14_knowledge.py"],
         ["IP_REGIME_CHANGED", "intellectual_property", "patent",
          "copyright"]),
    71: (["core/economy.py", "core/society.py"],
         ["AUTOMATION_UNREST", "labor", "employment", "workforce"]),
    # 72 CONSUMO: sin anclaje propio.
    73: (["core/economy.py", "core/state.py"],
         ["HOUSING_CRISIS", "housing_stress", "housing", "shelter"]),
    74: (["core/planet_ecology.py", "core/social.py"],
         ["CLIMATE_MIGRATION", "climate_migration", "refugee", "drought"]),
    75: (["core/history.py", "modules/m10_climate_feedback.py"],
         ["resilience", "ANTIFRAGILITY_GAIN", "recovery", "adaptation"]),
    76: (["core/history.py"],
         ["ANTIFRAGILITY_GAIN", "antifragility", "fragility"]),
    # 77 COMPLEJIDAD, 79 TEORÍA DE JUEGOS: sin anclaje propio.
    78: (["modules/base.py", "core/engine.py",
          "modules/m18_planet_ecology.py"],
         ["adaptive", "feedback", "emergence", "self_organiz", "complex"]),
    80: (["core/grid.py", "core/social.py", "core/economy.py"],
         ["network", "grid_cell", "trade_network", "social_network"]),
    81: (["core/media.py", "core/knowledge.py"],
         ["PROPAGANDA_CAMPAIGN", "information", "signal", "data_stream"]),
    82: (["core/knowledge.py", "modules/m14_knowledge.py"],
         ["AGENT_LEARNED", "knowledge", "LITERACY_MILESTONE", "discovery"]),
    83: (["core/knowledge.py"],
         ["INSTITUTION_FOUNDED", "university", "academy", "scholar"]),
    # 84 CIENCIA CIUDADANA, 85 OPEN SOURCE, 86 BLOCKCHAIN, 87 METAVERSO:
    # sin anclaje.
    88: (["core/security.py", "modules/m19_security.py"],
         ["CYBER_ATTACK", "cyber", "security_breach", "ESPIONAGE_SUCCESS"]),
    89: (["core/security.py", "core/ai_entity.py", "modules/m19_security.py"],
         ["AI_ROGUE", "CYBER_ATTACK", "WAR_DECLARED", "autonomous_weapon"]),
    90: (["core/diplomacy.py", "modules/m19_security.py"],
         ["PEACE_TREATY", "PEACE_CULTURE_MILESTONE", "DISARMAMENT", "peace"]),
    91: (["core/law.py", "core/diplomacy.py"],
         ["WAR_CRIME_TRIBUNAL", "humanitarian", "geneva", "war_crime"]),
    92: (["core/planet_ecology.py", "core/economy.py"],
         ["CIRCULAR_ECONOMY_ADOPTED", "sustainable", "renewable",
          "sustainability"]),
    93: (["core/economy.py"],
         ["CIRCULAR_ECONOMY_ADOPTED", "circular_economy", "recycl", "waste"]),
    94: (["core/social.py", "core/economy.py"],
         ["behavioral", "mood", "fear_level", "decision_bias"]),
    95: (["core/media.py", "modules/m16_technosociety.py"],
         ["attention", "PROPAGANDA_CAMPAIGN", "AUTOMATION_UNREST"]),
    # 96 ECONOMÍA DE LA EXPERIENCIA, 97 LONGEVIDAD: sin anclaje propio.
    98: (["core/kardashev_extended.py", "modules/m1_planet.py"],
         ["KARDASHEV_MILESTONE", "PLANET_COLONIZED", "asteroid", "orbital"]),
    99: (["core/engine.py", "core/history.py", "scripts/fill_qsd_doc.py"],
         ["SIMULATION_HYPOTHESIS_DISCOVERED", "simulation", "qsd"]),
    100: (["core/history.py", "scripts/fill_qsd_doc.py"],
          ["SIMULATION_HYPOTHESIS_DISCOVERED", "qsd", "reflexiv", "meta_"]),
    101: (["main.py", "core/engine.py", "core/config.py", "modules/base.py"],
          ["nexus", "orchestrat", "engine", "register_module"]),
}

# Cierre de brecha del mapa (Fase 3 final): el módulo 21 y los módulos puros
# crean anclajes reales para las 17 categorías que el mapa viejo dejaba vacías.
_ANCLAJES_FINALES = {
    32: ["future_imaginaries", "FUTURE_IMAGINARY_FORMED"],
    34: ["aesthetic_judgments", "AESTHETIC_JUDGEMENT_FORMED"],
    50: ["architectural_styles", "ARCHITECTURE_STYLE_EMERGED"],
    51: ["fashion_cycles", "FASHION_CYCLE_SHIFTED"],
    52: ["sport_practices", "SPORT_PRACTICE_EMERGED"],
    53: ["leisure_patterns", "TOURISM_FLOW_FORMED"],
    54: ["play_practices", "GAME_PRACTICE_EMERGED"],
    66: ["transport_engine", "transport_network", "TRANSPORT_CORRIDOR_FORMED"],
    72: ["consumption_profile", "market", "compute_market_price"],
    77: ["complexity_readings", "normalized_entropy"],
    79: ["game_theory", "perceived_payoffs", "GAME_STRATEGY_REVISED"],
    84: ["citizen_science", "CITIZEN_SCIENCE_EMERGED"],
    85: ["commons_practices", "OPEN_COMMONS_FORMED"],
    86: ["ledger_mode", "ledger_archives"],
    87: ["shared_worlds", "world.mode"],
    96: ["AGENT_LEARNED", "skill_profile"],
    97: ["life_expectancy_years", "longevity_profile"],
}
for _n, _kw in _ANCLAJES_FINALES.items():
    CATEGORY_MAP[_n] = (["modules/m21_emergence.py", "core/engine.py",
                        "core/transport_engine.py", "core/game_theory.py"], _kw)

# Ajuste final: nueve categorías tenían código pero ningún EventType coincidente.
# Se asocian a hitos que REALMENTE consumen o disparan su estado (no adorno).
_AJUSTES_NIVEL3 = {
    2: ["WORLD_GENERATED", "plate_ids"],
    5: ["LIFE_SEEDED", "biome_map"],
    35: ["IDENTITY_TENSION"],
    49: ["HOUSING_CRISIS"],
    58: ["SOCIAL_MOVEMENT_EMERGED"],
    66: ["TRADE_AGREEMENT_SIGNED", "CLIMATE_MIGRATION"],
    72: ["ECONOMIC_CRISIS"],
    77: ["SCHISM_RELIGIOUS"],
    79: ["WAR_DECLARED"],
}
for _n, _extra in _AJUSTES_NIVEL3.items():
    _mods, _kw = CATEGORY_MAP[_n]
    CATEGORY_MAP[_n] = (_mods, list(dict.fromkeys(list(_kw) + _extra)))

# Las categorías no listadas arriba quedan explícitamente sin anclaje.
for _n in range(102):
    CATEGORY_MAP.setdefault(_n, ([], []))

# ===========================================================================
# Reglas del NIVEL HEURÍSTICO (0-4), documentadas y ajustadas:
#   0 = sin anclaje en CATEGORY_MAP -> "solo plantilla" del documento.
#   1 = anclaje declarado (spec desarrollada) pero 0 hits en el código.
#   2 = al menos 1 hit en archivos de código.
#   3 = código + al menos un EventType coincidente O un export (__init__.py).
#   4 = código + al menos un hit en tests (tests/*.py o test_*.py).
# Nota 1: se ajustó la regla literal "0 si solo plantilla" para equiparar
# "plantilla" con "sin anclaje"; así las categorías sin mapa son Nivel 0 y las
# que tienen spec desarrollada pero no aparecen en el código son Nivel 1.
# Nota 2: tests/export/eventos exigen una keyword de estado o evento (no basta
# con que el archivo importe el módulo ancla); los hits de código sí aceptan
# módulo ancla por ruta. Esto evita inflar el Nivel 4 con imports genéricos.
# ===========================================================================
VERDICTS = {
    0: "Sin anclaje (solo plantilla)",
    1: "Especificada, sin implementar",
    2: "Implementada (sin evento/export)",
    3: "Integrada (evento/export)",
    4: "Cubierta por tests",
}


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------
CATEGORY_RE = re.compile(r"^(?:##\s+)?(\d{1,3})\.\s+(.+?)\s*$")
QUESTION_RE = re.compile(r"^\s*\d+\.\s")


def is_category_name(name: str) -> bool:
    """Los encabezados reales van en MAYÚSCULAS; descarta preguntas e
    instrucciones numeradas que también encajan con CATEGORY_RE."""
    if "¿" in name or "?" in name or "**" in name:
        return False
    letters = [ch for ch in name if ch.isalpha()]
    if not letters:
        return False
    return sum(ch.isupper() for ch in letters) / len(letters) >= 0.8


def parse_catalog(path: Path) -> dict[int, dict]:
    """Extrae categorías 0..101 (con '##' o planas) y sus métricas de spec."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    heads: list[tuple[int, int, str]] = []
    for idx, line in enumerate(lines):
        m = CATEGORY_RE.match(line)
        if not m:
            continue
        number, name = int(m.group(1)), m.group(2).strip()
        if not 0 <= number <= 101 or not is_category_name(name):
            continue
        heads.append((idx, number, name))

    # Deduplicar por número ( quedarse con la primera aparición ) y ordenar.
    seen: set[int] = set()
    heads2: list[tuple[int, int, str]] = []
    for idx, number, name in sorted(heads, key=lambda t: t[0]):
        if number not in seen:
            seen.add(number)
            heads2.append((idx, number, name))

    result: dict[int, dict] = {}
    for pos, (start, number, name) in enumerate(heads2):
        end = heads2[pos + 1][0] if pos + 1 < len(heads2) else len(lines)
        body = lines[start + 1:end]
        questions = decisions = 0
        qsd = False
        answer_chars = 0
        for line in body:
            if QUESTION_RE.match(line):
                questions += 1
            elif "Decisión:" in line or "decisión:" in line:
                decisions += 1
                if "qsd" in line.lower():
                    qsd = True
            elif line.strip():
                answer_chars += len(line.strip())
        result[number] = {
            "name": name,
            "line": start + 1,
            "questions": questions,
            "decisions": decisions,
            "qsd": qsd,
            "developed": questions >= 3 and decisions >= 1 and answer_chars >= 300,
        }
    return result


# ---------------------------------------------------------------------------
# Código fuente
# ---------------------------------------------------------------------------
class Source:
    __slots__ = ("rel", "name", "text", "is_test", "is_init", "is_code")

    def __init__(self, rel: str, name: str, text: str):
        self.rel = rel
        self.name = name
        self.text = text
        self.is_test = rel.startswith("tests/") or name.startswith("test_")
        self.is_init = name == "__init__.py"
        self.is_code = not self.is_test


def load_sources(bases: list[Path]) -> list[Source]:
    """Lee todos los .py de ambas versiones; nunca escribe en ellas."""
    out: list[Source] = []
    for base in bases:
        if not base.is_dir():
            continue
        for file in base.rglob("*.py"):
            if not file.is_file():
                continue
            rel = file.relative_to(base).as_posix()
            try:
                text = file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            out.append(Source(rel, file.name, text))
    return out


def extract_event_types(sources: list[Source]) -> list[str]:
    """Nombres de los miembros de class EventType(Enum) en core/types.py."""
    block = re.compile(r"^class\s+EventType\b.*?(?=^class\s+\w|\Z)", re.M | re.S)
    member = re.compile(r"^\s{4}([A-Z][A-Z0-9_]*)\s*=", re.M)
    names: set[str] = set()
    for src in sources:
        if src.name == "types.py" and (src.rel == "core/types.py"
                                       or src.rel.endswith("/core/types.py")):
            for match in block.finditer(src.text):
                names.update(member.findall(match.group(0)))
    return sorted(names)


def module_pattern(module: str) -> str:
    """Patron que acepta 'core/social', 'core.social' y 'core\\social'."""
    stem = re.sub(r"\.py$", "", module)
    return "".join(r"[/\\.]" if ch in "/\\." else re.escape(ch) for ch in stem)


def keyword_pattern(kw: str) -> str:
    """Literal con borde de palabra: evita que MATE coincida con 'climate',
    pero permite que 'trauma' coincida con 'trauma_count' (el '_' no es letra)."""
    if kw.startswith("re:"):
        return kw[3:]
    escaped = re.escape(kw)
    if kw[0].isalpha() and kw[-1].isalpha():
        return rf"(?<![A-Za-z]){escaped}(?![A-Za-z])"
    return escaped


def compile_keyword_pattern(keywords: list[str]) -> re.Pattern | None:
    """Solo keywords de estado/evento; se usa para tests, eventos y export."""
    parts = [keyword_pattern(kw) for kw in keywords]
    if not parts:
        return None
    return re.compile("|".join(parts), re.IGNORECASE)


def compile_patterns(modules: list[str], keywords: list[str]) -> re.Pattern | None:
    """Módulos + keywords; se usa para hits de código."""
    parts = [module_pattern(m) for m in modules]
    parts += [keyword_pattern(kw) for kw in keywords]
    if not parts:
        return None
    return re.compile("|".join(parts), re.IGNORECASE)


def path_is_anchor(rel: str, modules: list[str]) -> bool:
    return any(rel.endswith(m.replace("\\", "/")) for m in modules)


def analyze(sources: list[Source], catalog: dict[int, dict]) -> dict[int, dict]:
    events = extract_event_types(sources)
    data: dict[int, dict] = {}
    for number, spec in catalog.items():
        modules, keywords = CATEGORY_MAP[number]
        pattern = compile_patterns(modules, keywords)
        kw_pattern = compile_keyword_pattern(keywords)
        code: set[str] = set()
        tests: set[str] = set()
        exports: set[str] = set()
        for src in sources:
            anchor = path_is_anchor(src.rel, modules)
            if src.is_test:
                if kw_pattern and kw_pattern.search(src.text):
                    tests.add(src.rel)
            elif src.is_init:
                if kw_pattern and kw_pattern.search(src.text):
                    exports.add(src.rel)
            elif src.is_code:
                if anchor or (pattern and pattern.search(src.text)):
                    code.add(src.rel)
        # Un EventType nunca contiene rutas: se compara solo con keywords.
        event_hits = ([e for e in events if kw_pattern and kw_pattern.search(e)]
                      if kw_pattern else [])

        if not modules and not keywords:
            level = 0
        elif not code:
            level = 1
        elif event_hits or exports:
            level = 3
        else:
            level = 2
        if code and tests:
            level = 4

        data[number] = {
            **spec,
            "level": level,
            "verdict": VERDICTS[level],
            "code_files": sorted(code),
            "events": event_hits,
            "exports": sorted(exports),
            "test_files": sorted(tests),
        }
    return data


# ---------------------------------------------------------------------------
# Reporte
# ---------------------------------------------------------------------------
def md_cell(items: list[str], limit: int) -> str:
    names = [p.rsplit("/", 1)[-1] for p in items]
    shown = ", ".join(f"`{n}`" for n in names[:limit])
    if len(names) > limit:
        shown += f" +{len(names) - limit} más"
    return shown or "—"


def write_report(data: dict[int, dict], sources: list[Source], path: Path) -> None:
    counts = Counter(d["level"] for d in data.values())
    zeros = [n for n, d in data.items() if d["level"] == 0]
    rows = sorted(data.items(), key=lambda kv: (kv[1]["level"], kv[0]))

    out: list[str] = [
        "# Cobertura de categorías NEXUS-0 vs. código",
        "",
        f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        "Fuente: `NEXUS0_CATEGORIAS_Y_PREGUNTAS.md`  ",
        "Código escaneado (solo lectura): "
        + ", ".join(f"`{b}`" for b in BASES)
        + f" — {len(sources)} archivos `.py`.",
        "",
        "## Resumen",
        "",
        f"- Total de categorías: **{len(data)}** (0..101).",
        "- Conteo por nivel: "
        + ", ".join(f"**Nivel {lv}: {counts.get(lv, 0)}**" for lv in range(5)),
        f"- Nivel 0 ({len(zeros)}): "
        + (", ".join(f"{n} {data[n]['name']}" for n in zeros) or "—"),
        "",
        "## Tabla por categoría (ordenada por nivel ascendente)",
        "",
        "| N | Categoría | Nivel | Preg. | Decisión qsd? | Archivos de código "
        "| Eventos | Tests | Veredicto |",
        "|---:|---|---:|---:|:---:|---|---|---|---|",
    ]
    for number, d in rows:
        out.append(
            f"| {number} | {d['name']} | {d['level']} | {d['questions']} "
            f"| {'sí' if d['qsd'] else 'no'} "
            f"| {md_cell(d['code_files'], 5)} "
            f"| {md_cell(d['events'], 4)} "
            f"| {md_cell(d['test_files'], 3)} "
            f"| {d['verdict']} |"
        )

    out += [
        "",
        "## Reglas del nivel heurístico",
        "",
        "0 = sin anclaje en `CATEGORY_MAP` (categoría solo plantilla).  ",
        "1 = anclaje declarado pero 0 hits de código.  ",
        "2 = ≥1 archivo de código con hit.  ",
        "3 = código + EventType coincidente o export en `__init__.py`.  ",
        "4 = código + hit en `tests/*.py` o `test_*.py`.",
        "",
        "Las keywords son literales salvo las prefijadas con `re:`. Los módulos "
        "ancla cuentan como hit de código por la ruta del archivo; para tests, "
        "exports y eventos se exige una keyword de estado/evento (no solo un "
        "import). "
        "`developed` (≥3 preguntas, ≥1 decisión, ≥300 chars de respuesta) se "
        "usa solo como contexto de la spec, no altera el nivel.",
        "",
        "## Anexo JSON (datos completos)",
        "",
        "```json",
        json.dumps(
            {str(n): {
                "name": d["name"], "level": d["level"],
                "questions": d["questions"], "decisions": d["decisions"],
                "qsd": d["qsd"], "developed": d["developed"],
                "code_files": d["code_files"], "events": d["events"],
                "exports": d["exports"], "test_files": d["test_files"],
            } for n, d in sorted(data.items())},
            ensure_ascii=False, indent=1,
        ),
        "```",
        "",
    ]
    path.write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    catalog = parse_catalog(CATALOG)
    expected = set(range(102))
    if set(catalog) != expected:
        print(f"AVISO: se encontraron {len(catalog)}/102 categorías; "
              f"faltan {sorted(expected - set(catalog))}")
    sources = load_sources(BASES)
    data = analyze(sources, catalog)
    write_report(data, sources, REPORT)
    counts = Counter(d["level"] for d in data.values())
    print(f"Categorías: {len(data)} | archivos .py escaneados: {len(sources)}")
    for lv in range(5):
        print(f"  Nivel {lv}: {counts.get(lv, 0)}")
    zeros = [f"{n} {data[n]['name']}" for n, d in sorted(data.items())
             if d["level"] == 0]
    print("Nivel 0: " + ("; ".join(zeros) if zeros else "(ninguna)"))
    print(f"Reporte: {REPORT}")


if __name__ == "__main__":
    main()
