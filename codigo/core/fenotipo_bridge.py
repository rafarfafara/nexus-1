"""
Puente de integración del Fenotipo V2 con el motor actual.

Este archivo NO se importa todavía desde m4/m5/m18: hacerlo ahora cambiaría
las corridas en marcha. Contiene las funciones exactas que esos módulos
llamarán cuando se complete la integración, con tests propios.

Cada función devuelve un multiplicador o un estado; ninguna escribe en el RNG
global. Los sorteos pasan por un rng ya forkeado.
"""
from __future__ import annotations
import hashlib
from core.phenotype import build_phenotype, MODULES
from core.genome_tlv import mutate, encode_genome
from core.niche import niche_vector
from core.qsd_pressure import clamp


def genome_from_legacy(legacy: bytes, species_id: int) -> bytes:
    """Envuelve el genoma de 256 bits en TLV con bloques derivados por hash.

    Los bloques siempre existen como(bytes); la presión qsd decide después
    qué módulos emergen. Determinista y sin RNG.
    """
    base = bytes(legacy or b"")[:32].ljust(32, b"\x00")
    blocks = {0: base}
    for tag in MODULES:
        seed = hashlib.sha256(base + ("%d:%d" % (species_id, tag)).encode("utf-8")).digest()
        blocks[tag] = seed[:8]
    return encode_genome(blocks)


def niche_from_state(state, civ=None) -> dict:
    """Construye el vector de nicho desde el estado real de la simulación."""
    planet = None
    planets = getattr(state, "planets", {}) or {}
    if planets:
        key = getattr(civ, "planet", None) if civ else None
        planet = planets.get(key) if key in planets else next(iter(planets.values()))
    temp = getattr(getattr(planet, "climate", None), "avg_temp_c", 15.0)
    hum = getattr(planet, "humidity", 0.5)
    bio = getattr(planet, "biome", "estepa_templada")
    pop = getattr(state, "population", 0) or 1000
    competitors = clamp(len(getattr(state, "living_civilizations", lambda: [])()) / 100.0)
    resources = clamp(1.0 - (getattr(state, "food_security_crisis", 0.0) or 0.0))
    return niche_vector(temp, hum, bio, resources, competitors, 0.0)


def attach_phenotype(species, genome: bytes, niche: dict, *, energy: float = 12.0) -> dict:
    """Calcula y cachea el fenotipo en la especie (dataclass abierta)."""
    pheno = build_phenotype(genome, niche=niche, energy_budget=energy)
    species.phenotype = pheno
    species.phenome_hash = pheno["genome_hash"]
    return pheno


def attach_from_species(state, species) -> dict:
    """Atajo usado por m3/m4/m5 al crear una especie."""
    g = getattr(species, "genome_tlv", None)
    if not g:
        g = genome_from_legacy(getattr(species, "representative_genome", b""), species.id)
    species.genome_tlv = g
    n = niche_from_state(state, None)
    return attach_phenotype(species, g, n)


def attach_mods_to_civ(state, civ) -> dict:
    """Copia los multiplicadores del fenotipo al civ (para contact.py)."""
    sp = state.species.get(getattr(civ, "species_id", None))
    civ._fenotipo_mods = modifiers_from_species(sp) if sp else {}
    return civ._fenotipo_mods


def modifiers_from_species(species) -> dict:
    """Multiplicadores listos para consumir en los módulos."""
    return modifiers(getattr(species, "phenotype", {}) or {})


def disease_resistance(species) -> float:
    """Solo `disease_resistance` de modifiers(): se consulta por agente y por paso."""
    mods = (getattr(species, "phenotype", {}) or {}).get("modulos", {})
    return mods.get("simbiosis", {}).get("resistencia", 0.0)


def modifiers(pheno: dict) -> dict:
    """Multiplicadores que los módulos existentes consumirán."""
    mods = pheno.get("modulos", {})
    loco = mods.get("locomotion", {})
    sensory = mods.get("sensory", {})
    thermo = mods.get("thermoregulation", {})
    digestivo = mods.get("digestivo", {})
    manip = mods.get("manipulacion", {})
    senal = mods.get("senalizacion", {})
    simb = mods.get("simbiosis", {})
    return {
        "dispersal_mult": 0.5 + loco.get("resistencia", 0.0),
        "contact_radius_mult": 0.5 + len(sensory.get("modalidades", {})) * 0.15,
        "food_need_mult": 1.3 - thermo.get("aislamiento", 0.0) * 0.5
                          - digestivo.get("eficiencia", 0.5) * 0.3,
        "research_mult": 0.5 + manip.get("destreza", 0.0),
        "cohesion_mult": 0.5 + (senal.get("bandas_pigmento") and 0.3 or 0.0),
        "disease_resistance": simb.get("resistencia", 0.0),
        "modulos_presentes": sorted(mods),
        "modulos_ausentes": sorted(pheno.get("modulos_ausentes", [])),
    }


def mate_choice(agent, candidates, phenotype: dict, rng):
    """Selección no aleatoria por señales (cualquier modalidad)."""
    bands = phenotype.get("modulos", {}).get("senalizacion", {}).get("bandas_pigmento", [])
    if not bands or not candidates:
        return None
    scored = []
    for c in candidates:
        h = int.from_bytes(hashlib.sha256(
            ("%d:%d" % (agent.id, c.id)).encode("utf-8")).digest()[:4], "big")
        scored.append((bands[h % len(bands)].get("v", 0.0), c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


def recombine_genomes(a: bytes, b: bytes, rng) -> bytes:
    """Crossover simple con el rng ya forkeado."""
    if not a or not b:
        return a
    cut = getattr(rng, "randint", lambda x, y: 0)(0, min(len(a), len(b)))
    return a[:cut] + b[cut:]


def culture_effect(civ, species, niche: dict) -> dict:
    """Coevolución cultura ↔ cuerpo: artefactos culturales reducen presiones."""
    from core.niche import construct_niche
    culture = {
        "canales": "mitigacion" in str(getattr(civ, "sustainability_posture", "") or ""),
        "monticulos": bool(getattr(civ, "commons_practices", None)),
        "arrecifes": bool(getattr(civ, "future_imaginaries", None)),
    }
    new, rep = construct_niche(niche, getattr(species, "phenotype", {}) or {}, culture)
    return {
        "water_mult": clamp(niche.get("humedad", 0.5) / max(0.1, new.get("humedad", 0.5))),
        "resources_delta": round(new.get("recursos", 0.5) - niche.get("recursos", 0.5), 6),
        "constructores": rep["constructores"],
    }


def mutate_for_birth(genome: bytes, state_rng, agent_id: int, year: int) -> tuple[bytes, dict]:
    """Mutación del genoma con fork propio (nunca RNG global)."""
    salts = ("punto", "duplicacion", "delecion", "recombinacion")
    salt = "genome:%s:%d:%d" % (salts[agent_id % len(salts)], agent_id, year)
    child_rng = state_rng.fork(salt=salt)
    op = salts[agent_id % len(salts)]
    return mutate(genome, op, child_rng, salt=salt)
