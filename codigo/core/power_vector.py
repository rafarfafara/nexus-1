"""Primitivas y vectores de poder — política, economía e IA (NEXUS-1).

Aplica el mismo truco del Fenotipo V2 (TLV + grafos) a las instituciones:
en vez de etiquetas humanas ("monarquía", "democracia"), el estado se
representa con vectores continuos de propiedades estructurales + un grafo
de roles que deciden/ejecutan/recuerdan. Ninguna dinámica usa nombres de
gobiernos: las etiquetas no entran al hash estructural.

Flag: NEXUS_POWER_VECTOR=1. Con flag OFF este módulo no se importa en el
camino de ejecución del motor y el resultado es byte-idéntico a v3.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import struct

from core.genome_tlv import encode_genome, decode_genome

FLAG = "NEXUS_POWER_VECTOR"
CHECK_YEARS = 20_000
MIN_MUTATION_INTERVAL = 40_000


def enabled() -> bool:
    return os.environ.get(FLAG) == "1"


# Backend Rust opcional (NEXUS_POWER_RUST=1): el motor puede delegar hash, TLV y
# salto arquitectónico a nexus_core.dll. Flag OFF => todo sigue en Python.
_RUST: list = [None, False]


def _rust_bridge():
    if os.environ.get("NEXUS_POWER_RUST") != "1":
        return None
    if _RUST[1]:
        return _RUST[0]
    from core.rust_bridge import get_bridge
    _RUST[0] = get_bridge()
    _RUST[1] = True
    return _RUST[0]


def _vec_arrays(vector: dict):
    return (
        [vector["politica"][k] for k in PRIMITIVES["politica"]],
        [vector["economia"][k] for k in PRIMITIVES["economia"]],
        [vector["ia"][k] for k in PRIMITIVES["ia"]],
    )


# Las tres esferas que el pedido exige tratar con el mismo mecanismo.
DOMAINS = ("politica", "economia", "ia")

PRIMITIVES = {
    "politica": (
        "concentracion_decision",   # poder de decisión en pocos nodos
        "velocidad_respuesta",      # rapidez de reacción institucional
        "costo_coercion",           # coste de imponer obediencia
        "dependencia_algoritmica",  # cuánto depende de cómputo/reglas formales
        "memoria_colectiva",        # cuánta historia acumulada usa para decidir
    ),
    "economia": (
        "concentracion_asignacion",
        "velocidad_ajuste",
        "costo_transaccion",
        "dependencia_algoritmica",
        "memoria_contable",
    ),
    "ia": (
        "autonomia",
        "alineamiento",
        "opacidad",
        "dependencia_memoria",
        "capacidad_colectiva",
    ),
}

TAG_DOMAIN = {"politica": 10, "economia": 11, "ia": 12}
TAG_GRAPH = 13

# Vocabulario fijo de ROLES ESTRUCTURALES (no de gobiernos): un nodo es una
# función, no un nombre de régimen. El grafo es una matriz de adyacencia de
# 16x16 bits = 32 bytes, empaquetada como un bloque TLV más.
ROLE_NODES = (
    "decision:humano",
    "decision:archivo",
    "decision:agente_autonomo",
    "decision:consenso",
    "ejecucion:humano",
    "ejecucion:autonomo",
    "memoria:humano",
    "memoria:archivo",
    "coercion:humano",
    "coercion:autonomo",
    "asignacion:humano",
    "asignacion:archivo",
    "asignacion:agente_autonomo",
    "objetivo:humano",
    "objetivo:agente",
    "supervision:humano",
)
ROLE_INDEX = {name: i for i, name in enumerate(ROLE_NODES)}
N_ROLES = len(ROLE_NODES)
GRAPH_BYTES = (N_ROLES * N_ROLES + 7) // 8  # 32 bytes

# Grafo base: instituciones humanas históricas (sólo nodos :humano deciden y
# ejecutan). Es el espacio conocido contra el que se mide novedad estructural.
LEGACY_EDGES = (
    ("decision:humano", "ejecucion:humano"),
    ("decision:humano", "memoria:humano"),
    ("memoria:humano", "decision:humano"),
    ("decision:humano", "coercion:humano"),
    ("decision:humano", "asignacion:humano"),
    ("asignacion:humano", "objetivo:humano"),
    ("objetivo:humano", "supervision:humano"),
    ("supervision:humano", "decision:humano"),
    ("decision:humano", "objetivo:humano"),
)

# Cuatro perfiles cuantizados que delimitan el espacio institucional legado.
# No tienen nombre de gobierno: sólo valores estructurales.
_LEGACY_PROFILES = (
    (0.25, 0.35, 0.55, 0.15, 0.20),
    (0.50, 0.55, 0.45, 0.25, 0.35),
    (0.75, 0.70, 0.35, 0.35, 0.50),
    (1.00, 0.85, 0.25, 0.45, 0.65),
)


def clamp(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _vec_default(dom: str) -> dict:
    if dom == "politica":
        return {k: 0.5 for k in PRIMITIVES[dom]}
    if dom == "economia":
        return {k: 0.5 for k in PRIMITIVES[dom]}
    return {"autonomia": 0.1, "alineamiento": 0.8, "opacidad": 0.3,
            "dependencia_memoria": 0.2, "capacidad_colectiva": 0.1}


def _graph_key(edges) -> list:
    return sorted({(str(a), str(b)) for a, b in edges})


def graph_to_bytes(edges) -> bytes:
    """Matriz de adyacencia de 16x16 bits (32 bytes)."""
    bits = bytearray(GRAPH_BYTES)
    for a, b in _graph_key(edges):
        if a in ROLE_INDEX and b in ROLE_INDEX:
            i = ROLE_INDEX[a] * N_ROLES + ROLE_INDEX[b]
            bits[i // 8] |= 1 << (i % 8)
    return bytes(bits)


def bytes_to_graph(data: bytes) -> list:
    raw = bytes(data)
    out = []
    for i in range(min(len(raw) * 8, N_ROLES * N_ROLES)):
        if raw[i // 8] & (1 << (i % 8)):
            out.append([ROLE_NODES[i // N_ROLES], ROLE_NODES[i % N_ROLES]])
    return sorted(out)


def graph_edges(graph) -> list:
    return [list(e) for e in _graph_key(graph)]


def structural_hash(vector: dict, graph) -> str:
    """Hash de la ESTRUCTURA: vector cuantizado (0.25) + aristas.

    No incluye nombres de civilización, etiquetas de gobierno ni textos:
    renombrar no cambia el hash; cambiar una propiedad o una arista sí.
    """
    bridge = _rust_bridge()
    if bridge is not None:
        pol, econ, ia = _vec_arrays(vector)
        return bridge.power_structural_hash(pol, econ, ia, graph_to_bytes(graph))
    q = {
        dom: {k: round(clamp(vector[dom].get(k, 0.0)) * 4.0) / 4.0
              for k in PRIMITIVES[dom]}
        for dom in DOMAINS
    }
    payload = json.dumps(
        {"v": q, "e": graph_edges(graph)},
        sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def encode_power_tlv(vector: dict, graph) -> bytes:
    """Serializa vector (3 dominios) + grafo a genoma TLV (reusa genome_tlv)."""
    bridge = _rust_bridge()
    if bridge is not None:
        pol, econ, ia = _vec_arrays(vector)
        return bridge.power_tlv_encode(pol, econ, ia, graph_to_bytes(graph))
    blocks = {}
    for dom in DOMAINS:
        vals = [clamp(vector[dom].get(k, 0.0)) for k in PRIMITIVES[dom]]
        blocks[TAG_DOMAIN[dom]] = struct.pack("<" + "d" * len(vals), *vals)
    blocks[TAG_GRAPH] = graph_to_bytes(graph)
    return encode_genome(blocks)


def decode_power_tlv(data: bytes) -> tuple[dict, list]:
    blocks = decode_genome(data)
    vec = {}
    for dom in DOMAINS:
        raw = blocks.get(TAG_DOMAIN[dom], b"")
        keys = PRIMITIVES[dom]
        vals = struct.unpack("<" + "d" * len(keys), raw) if len(raw) == 8 * len(keys) \
            else tuple(0.0 for _ in keys)
        vec[dom] = {k: round(clamp(v), 6) for k, v in zip(keys, vals)}
    graph = bytes_to_graph(blocks.get(TAG_GRAPH, b""))
    return vec, graph


def legacy_baseline_hashes() -> set:
    """Hashes del espacio institucional legado (sólo décadas humanas cuantizadas)."""
    base = {dom: _vec_default(dom) for dom in DOMAINS}
    out = set()
    for p in _LEGACY_PROFILES:
        v = copy.deepcopy(base)
        v["politica"] = dict(zip(PRIMITIVES["politica"], p))
        v["economia"] = {
            "concentracion_asignacion": p[0], "velocidad_ajuste": p[1],
            "costo_transaccion": p[2], "dependencia_algoritmica": p[3],
            "memoria_contable": clamp(p[4] * 0.5),
        }
        out.add(structural_hash(v, LEGACY_EDGES))
    return out


# -- derivación inicial desde el SimState ------------------------------------

def _ai_entities_of(civ, state) -> list:
    return [a for a in (getattr(state, "ai_entities", {}) or {}).values()
            if getattr(a, "parent_civ_id", None) == civ.id]


def derive_initial_vector(civ, state) -> dict:
    """Vector inicial derivado del estado real; sin etiquetas de gobierno."""
    inst = getattr(civ, "political_institutions", {}) or {}
    lit = (getattr(civ, "literacy", {}) or {})
    lit_m = sum(float(x) for x in lit.values()) / max(1, len(lit))
    k = clamp(getattr(civ, "kardashev_reflexive", 0.0) / 10.0)
    ai_lvl = clamp(getattr(civ, "ai_level", 0.0))
    auto = clamp(getattr(civ, "automation_rate", 0.0))
    sufragio = clamp(inst.get("sufragio", 0.0))
    represent = clamp(inst.get("representacion", 0.0))
    burocracia = clamp(inst.get("burocracia", 0.0))
    mem_len = len(getattr(civ, "collective_memory", []) or [])
    info_p = 1.0 if getattr(civ, "information_persistence", False) else 0.0
    media = clamp(getattr(civ, "media_reach", 0.0))
    ai_ents = _ai_entities_of(civ, state)
    alliances = len(getattr(civ, "trade_agreement_ids", []) or [])
    justice = clamp(getattr(civ, "justice_effectiveness", 0.4))
    corruption = clamp(getattr(civ, "corruption", 0.2))
    tech = clamp(getattr(civ, "tech_level", 0.0))
    return {
        "politica": {
            "concentracion_decision": round(clamp(0.85 - 0.35 * sufragio - 0.20 * represent), 6),
            "velocidad_respuesta": round(clamp(0.25 + 0.30 * burocracia + 0.25 * media + 0.20 * k), 6),
            "costo_coercion": round(clamp(0.45 + 0.30 * corruption + 0.20 * (1.0 - justice)), 6),
            "dependencia_algoritmica": round(clamp(0.10 + 0.45 * ai_lvl + 0.30 * auto
                                                    + 0.05 * len(ai_ents)), 6),
            "memoria_colectiva": round(clamp(0.15 + 0.08 * min(mem_len, 5) + 0.25 * info_p
                                             + 0.20 * media + 0.15 * lit_m), 6),
        },
        "economia": {
            "concentracion_asignacion": round(clamp(0.75 - 0.10 * min(alliances, 4)), 6),
            "velocidad_ajuste": round(clamp(0.20 + 0.35 * auto + 0.20 * media + 0.20 * tech), 6),
            "costo_transaccion": round(clamp(0.55 - 0.25 * justice + 0.25 * corruption), 6),
            "dependencia_algoritmica": round(clamp(0.10 + 0.45 * ai_lvl + 0.30 * auto), 6),
            "memoria_contable": round(clamp(0.20 + 0.30 * info_p + 0.25 * lit_m
                                            + 0.15 * min(len(getattr(civ, "institutions", set())), 6) / 6.0), 6),
        },
        "ia": {
            "autonomia": round(clamp(max((getattr(a, "autonomy", 0.0) for a in ai_ents), default=0.0)), 6),
            "alineamiento": round(clamp(
                (sum(getattr(a, "alignment", 0.8) for a in ai_ents) / len(ai_ents)) if ai_ents else 0.8), 6),
            "opacidad": round(clamp(0.45 - 0.25 * justice + 0.25 * clamp(getattr(civ, "simulation_awareness", 0.0))), 6),
            "dependencia_memoria": round(clamp(0.20 + 0.35 * info_p + 0.20 * media + 0.15 * lit_m), 6),
            "capacidad_colectiva": round(clamp(0.15 + 0.45 * k + 0.25 * min(len(ai_ents), 3) / 3.0), 6),
        },
    }


def enabling_components(civ, state) -> tuple[float, dict]:
    """Nivel alto de AIEntity + K_reflexivo + memoria digital (los tres hacen falta)."""
    ai_ents = _ai_entities_of(civ, state)
    ai_comp = clamp(max((getattr(a, "autonomy", 0.0) for a in ai_ents), default=0.0))
    reflex_comp = clamp(getattr(civ, "kardashev_reflexive", 0.0) / 8.0)
    if getattr(civ, "information_persistence", False):
        mem_comp = 1.0
    else:
        mem_comp = clamp(len(getattr(civ, "collective_memory", []) or []) / 8.0)
    return min(ai_comp, reflex_comp, mem_comp), {
        "ai_entity": round(ai_comp, 4), "k_reflexivo": round(reflex_comp, 4),
        "memoria_digital": round(mem_comp, 4),
    }


def ensure_registry(state) -> dict:
    reg = getattr(state, "institutional_registry", None)
    if reg is None:
        reg = {}
        state.institutional_registry = reg
    if not reg:
        for h in legacy_baseline_hashes():
            reg[h] = {"year": 0, "civ_id": None, "source": "legacy_baseline"}
    return reg


def ensure_archive(civ, state) -> dict:
    """Devuelve (o crea) el registro estructural de una civilización."""
    arr = getattr(state, "institutional_archives", None)
    if arr is None:
        arr = {}
        state.institutional_archives = arr
    rec = arr.get(civ.id)
    if rec is None:
        reg = ensure_registry(state)
        vec = derive_initial_vector(civ, state)
        graph = graph_edges(LEGACY_EDGES)
        h = structural_hash(vec, graph)
        reg.setdefault(h, {"year": state.year, "civ_id": civ.id, "source": "initial"})
        rec = {
            "civ_id": civ.id, "created_year": state.year,
            "vector": vec, "graph": graph, "hash": h,
            "tlv_hex": encode_power_tlv(vec, graph).hex(),
            "history": [], "novel_count": 0,
            "last_mutation_year": None,
        }
        arr[civ.id] = rec
    return rec


# -- mutaciones (mismo espíritu que genome_tlv.mutate) ----------------------

def _random_delta(rng) -> float:
    return (rng.randint(0, 200) - 100) / 400.0  # [-0.25, +0.25]


def mutate_power_state(vector: dict, graph, rng, op: str | None = None,
                       other_vector: dict | None = None) -> tuple[dict, list, dict]:
    """Aplica un operador estructural: punto | duplicacion | delecion | recombinacion."""
    ops = ("punto", "duplicacion", "delecion", "recombinacion")
    if op is None:
        op = ops[rng.randint(0, len(ops) - 1)]
    vec = copy.deepcopy(vector)
    edges = set(_graph_key(graph))
    report: dict = {"op": op}

    if op == "punto":
        dom = DOMAINS[rng.randint(0, len(DOMAINS) - 1)]
        keys = PRIMITIVES[dom]
        key = keys[rng.randint(0, len(keys) - 1)]
        before = vec[dom][key]
        after = round(clamp(before + _random_delta(rng)), 6)
        vec[dom][key] = after
        report.update(domain=dom, key=key, before=before, after=after)

    elif op == "duplicacion":
        # Duplica una arista hacia una variante estructural del mismo rol
        # (p.ej. una decisión humana copiada a un nodo de archivo/autónomo).
        if edges:
            edge = sorted(edges)[rng.randint(0, len(edges) - 1)]
            src, dst = edge
            role = dst.split(":")[0]
            candidates = [n for n in ROLE_NODES if n.startswith(role + ":") and n != dst]
            if candidates:
                new_dst = candidates[rng.randint(0, len(candidates) - 1)]
                edges.add((src, new_dst))
                report.update(added_edge=[src, new_dst], duplicated_from=[src, dst])
            else:
                edges.add((dst, src))
                report.update(added_edge=[dst, src], duplicated_from=[src, dst])
        else:
            # sin aristas: duplica un valor dentro del vector
            dom = DOMAINS[rng.randint(0, 2)]
            keys = PRIMITIVES[dom]
            a, b = keys[rng.randint(0, len(keys) - 1)], keys[rng.randint(0, len(keys) - 1)]
            vec[dom][b] = vec[dom][a]
            report.update(domain=dom, copied=a, to=b)

    elif op == "delecion":
        # Nunca borra las aristas núcleo del decidor humano; borra periféricas.
        core = {("decision:humano", "ejecucion:humano"),
                ("decision:humano", "asignacion:humano")}
        removable = sorted(e for e in edges if e not in core)
        if removable:
            victim = removable[rng.randint(0, len(removable) - 1)]
            edges.discard(victim)
            report.update(removed_edge=list(victim))
        else:
            dom = DOMAINS[rng.randint(0, 2)]
            key = PRIMITIVES[dom][rng.randint(0, len(PRIMITIVES[dom]) - 1)]
            before = vec[dom][key]
            vec[dom][key] = round(clamp(before * 0.5), 6)
            report.update(domain=dom, key=key, before=before, after=vec[dom][key])

    elif op == "recombinacion":
        dom = DOMAINS[rng.randint(0, 2)]
        keys = PRIMITIVES[dom]
        key = keys[rng.randint(0, len(keys) - 1)]
        before = vec[dom][key]
        if other_vector and dom in other_vector:
            target = clamp(other_vector[dom].get(key, before))
        else:
            target = clamp(before + _random_delta(rng))
        after = round(clamp(0.5 * before + 0.5 * target), 6)
        vec[dom][key] = after
        # También puede intercambiar una arista si hay grafo del otro.
        report.update(domain=dom, key=key, before=before, after=after, blended=bool(other_vector))

    else:
        raise ValueError("operador desconocido: %s" % op)

    return vec, graph_edges(edges), report


def architectural_leap(vector: dict, graph, rng=None) -> tuple[dict, list, dict]:
    """Salto estructural habilitado por AIEntity + K_reflexivo + memoria digital.

    No crea un nombre de gobierno: reconfigura el vector y el grafo para que la
    decisión pase por archivo + agente autónomo + consenso, sin monopolio del
    nodo humano. La estructura resultante es la que se hashea y compara.
    """
    bridge = _rust_bridge()
    if bridge is not None:
        conc = round(clamp(0.25 + 0.10 * (_random_delta(rng) + 0.5)), 6) if rng else 0.30
        pol, econ, ia = _vec_arrays(vector)
        vals, bits = bridge.power_architectural_leap(pol, econ, ia, graph_to_bytes(graph), conc)
        new_vec = {
            "politica": {k: round(vals[i], 6) for i, k in enumerate(PRIMITIVES["politica"])},
            "economia": {k: round(vals[5 + i], 6) for i, k in enumerate(PRIMITIVES["economia"])},
            "ia": {k: round(vals[10 + i], 6) for i, k in enumerate(PRIMITIVES["ia"])},
        }
        return new_vec, graph_edges(bytes_to_graph(bits)), {"op": "salto_arquitectonico"}
    vec = copy.deepcopy(vector)
    edges = set(_graph_key(graph))
    # Quitar monopolios del decidor humano sobre ejecución/coerción/asignación.
    for e in (("decision:humano", "ejecucion:humano"),
              ("decision:humano", "coercion:humano"),
              ("decision:humano", "asignacion:humano")):
        edges.discard(e)
    # Acoplamiento archivo <-> agente autónomo <-> consenso.
    for e in (
        ("memoria:archivo", "decision:archivo"),
        ("decision:archivo", "decision:consenso"),
        ("decision:agente_autonomo", "decision:consenso"),
        ("decision:consenso", "decision:archivo"),
        ("decision:consenso", "ejecucion:autonomo"),
        ("decision:consenso", "asignacion:archivo"),
        ("decision:consenso", "asignacion:agente_autonomo"),
        ("asignacion:archivo", "memoria:archivo"),
        ("objetivo:agente", "supervision:humano"),
        ("memoria:archivo", "objetivo:agente"),
        ("decision:consenso", "coercion:autonomo"),
    ):
        edges.add(e)

    # Vector: valores altos de coordinación distribuida y memoria; sin nombres.
    vec["politica"].update({
        "concentracion_decision": round(clamp(0.25 + 0.10 * (_random_delta(rng) + 0.5) if rng else 0.30), 6),
        "velocidad_respuesta": round(clamp(0.85), 6),
        "costo_coercion": round(clamp(0.20), 6),
        "dependencia_algoritmica": round(clamp(0.90), 6),
        "memoria_colectiva": round(clamp(0.95), 6),
    })
    vec["economia"].update({
        "concentracion_asignacion": round(clamp(0.35), 6),
        "velocidad_ajuste": round(clamp(0.85), 6),
        "costo_transaccion": round(clamp(0.20), 6),
        "dependencia_algoritmica": round(clamp(0.88), 6),
        "memoria_contable": round(clamp(0.92), 6),
    })
    vec["ia"].update({
        "autonomia": round(clamp(0.80), 6),
        "alineamiento": round(clamp(0.85), 6),
        "opacidad": round(clamp(0.15), 6),
        "dependencia_memoria": round(clamp(0.90), 6),
        "capacidad_colectiva": round(clamp(0.88), 6),
    })
    return vec, graph_edges(edges), {"op": "salto_arquitectonico"}


def evolution_step(civ, state, rng=None, op: str | None = None,
                   extra_p: float = 0.0) -> dict | None:
    """Un paso de evolución institucional. Devuelve el registro o None.

    `extra_p` permite que la ley social mutada por Meta-QSD sesgue la presión
    de cambio institucional (las reglas reescritas influyen en la estructura).
    """
    rec = ensure_archive(civ, state)
    if rng is None:
        rng = state.rng.fork(salt=f"instvec:{civ.id}:{state.year}")
    last = rec.get("last_mutation_year")
    if last is not None and state.year - last < MIN_MUTATION_INTERVAL:
        return None
    score, comps = enabling_components(civ, state)
    before_hash = rec["hash"]
    vec, graph = rec["vector"], rec["graph"]
    leap = False
    if score >= 0.8 and not any(h.get("leap") for h in rec["history"]):
        if rng.chance(clamp(0.25 + 0.75 * score)):
            vec, graph, rep = architectural_leap(vec, graph, rng)
            leap = True
            op = rep["op"]
    if not leap:
        k = clamp(getattr(civ, "kardashev_reflexive", 0.0) / 10.0)
        p = clamp(0.05 + 0.25 * k + 0.20 * score + 0.25 * clamp(extra_p))
        if op is None and not rng.chance(p):
            return None
        other = None
        if op == "recombinacion":
            others = [a for a in getattr(state, "institutional_archives", {}).values()
                      if a.get("civ_id") != civ.id]
            if others:
                other = others[rng.randint(0, len(others) - 1)]["vector"]
        vec, graph, rep = mutate_power_state(vec, graph, rng, op=op, other_vector=other)
    h = structural_hash(vec, graph)
    reg = ensure_registry(state)
    novel = h not in reg
    if novel:
        reg[h] = {"year": state.year, "civ_id": civ.id,
                  "source": rep["op"], "leap": leap}
    rec["vector"] = vec
    rec["graph"] = graph
    rec["hash"] = h
    rec["tlv_hex"] = encode_power_tlv(vec, graph).hex()
    rec["last_mutation_year"] = state.year
    if novel:
        rec["novel_count"] = rec.get("novel_count", 0) + 1
    entry = {
        "year": state.year, "op": rep["op"], "leap": leap,
        "before_hash": before_hash, "after_hash": h, "novel": novel,
        "enabling_score": round(score, 4), "enabling": comps,
        "detail": rep,
    }
    rec["history"].append(entry)
    return {**entry, "vector": copy.deepcopy(vec), "graph": list(graph),
            "tlv_hex": rec["tlv_hex"], "civ_id": civ.id}
