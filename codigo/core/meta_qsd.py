"""Meta QSD: las reglas sociales pueden reescribir las reglas (NEXUS 1).

Cada civilización posee su propia «ley social» codificada como genoma TLV:
bloques de términos (peso + operación) y un ancla. Eventos extremos o un
K_reflexivo alto mutan ese genoma con los mismos operadores del genoma
biológico (punto, duplicación, deleción, recombinación), de modo que los
pesos f_i cambian y pueden aparecer términos nuevos en la ecuación.

Flag: NEXUS_META_QSD=1. Flag OFF: nada de esto participa del motor.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os

from core.genome_tlv import encode_genome, decode_genome

FLAG = "NEXUS_META_QSD"
HIGH_K = 8.0               # K_reflexivo alto (escala 0..12)
MIN_MUTATION_INTERVAL = 20_000

DEFAULT_TERMS = (
    {"name": "f_estabilidad", "base": "estabilidad", "weight": 0.8, "op": "mul"},
    {"name": "f_legitimidad", "base": "legitimidad", "weight": 0.7, "op": "mul"},
    {"name": "f_riesgo", "base": "riesgo", "weight": 0.4, "op": "inhib"},
    {"name": "f_innovacion", "base": "innovacion", "weight": 0.6, "op": "mul"},
)
FACTOR_POOL = ("estabilidad", "legitimidad", "riesgo", "innovacion",
               "escasez", "entropia", "cohesion", "memoria")
DEFAULT_META = {"a": 0.18, "composition": "and"}
TAG_META = 250
MAX_TERMS = 10


def enabled() -> bool:
    return os.environ.get(FLAG) == "1"


_RUST: list = [None, False]


def _rust_bridge():
    """Backend Rust opcional para mutar reglas (NEXUS_META_QSD_RUST=1)."""
    if os.environ.get("NEXUS_META_QSD_RUST") != "1":
        return None
    if _RUST[1]:
        return _RUST[0]
    from core.rust_bridge import get_bridge
    _RUST[0] = get_bridge()
    _RUST[1] = True
    return _RUST[0]


def _mutate_rules_rust(bridge, rec: dict, rng, op: str) -> tuple[dict, dict]:
    """Extrae los mismos randint que Python y delega la mutación TLV a Rust."""
    rules = rec["rules"]
    terms = rules["terms"]
    n = len(terms)
    tlv = bytes.fromhex(rec["tlv_hex"])
    if op == "punto":
        i = rng.randint(0, n - 1)
        v = rng.randint(0, 200)
        out = bridge.meta_mutate(tlv, 0, i, v, 0, 0)
    elif op == "duplicacion":
        if n >= MAX_TERMS:
            i = rng.randint(0, n - 1)
            out = bridge.meta_mutate(tlv, 1, i, 0, 0, 0)
        else:
            i = rng.randint(0, n - 1)
            used = {t["base"] for t in terms}
            free = [b for b in FACTOR_POOL if b not in used]
            fi = rng.randint(0, len(free) - 1) if free else 0
            p2 = rng.randint(0, 100)
            p3 = rng.randint(0, 1)
            out = bridge.meta_mutate(tlv, 1, i, fi, p2, p3)
    elif op == "delecion":
        i = rng.randint(0, n - 1)
        out = bridge.meta_mutate(tlv, 2, i, 0, 0, 0)
    elif op == "recombinacion":
        i = rng.randint(0, n - 1)
        p1 = rng.randint(0, 50)
        out = bridge.meta_mutate(tlv, 3, i, p1, 0, 0)
    else:
        raise ValueError("operador desconocido: %s" % op)
    new_rules = decode_rules(out)
    rep = {"op": op, "equation_before": equation_string(rules),
           "equation_after": equation_string(new_rules), "rust": True}
    return new_rules, rep


def clamp(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def default_rules() -> dict:
    return {"terms": [dict(t) for t in DEFAULT_TERMS], "meta": dict(DEFAULT_META)}


def rules_hash(rules: dict) -> str:
    return hashlib.sha256(encode_rules(rules)).hexdigest()[:16]


def encode_rules(rules: dict) -> bytes:
    blocks = {}
    for i, term in enumerate(rules["terms"][:MAX_TERMS], start=1):
        blocks[i] = json.dumps(term, sort_keys=True, separators=(",", ":")).encode("utf-8")
    blocks[TAG_META] = json.dumps(rules.get("meta", DEFAULT_META),
                                  sort_keys=True, separators=(",", ":")).encode("utf-8")
    return encode_genome(blocks)


def decode_rules(data: bytes) -> dict:
    blocks = decode_genome(data)
    terms = []
    for tag in sorted(t for t in blocks if t != TAG_META):
        terms.append(json.loads(blocks[tag].decode("utf-8")))
    meta = json.loads(blocks.get(TAG_META, b"{}").decode("utf-8")) or dict(DEFAULT_META)
    if not terms:
        terms = [dict(t) for t in DEFAULT_TERMS]
    return {"terms": terms, "meta": meta}


def equation_string(rules: dict) -> str:
    a = rules["meta"].get("a", DEFAULT_META["a"])
    parts = []
    for t in rules["terms"]:
        w = t["weight"]
        base = "f_" + t["base"]
        if t["op"] == "inhib":
            parts.append("(1-%.3f*%s)" % (w, base))
        else:
            parts.append("%.3f*%s" % (w, base))
    return "p=clamp(%.3f*%s,0,1)" % (a, "*".join(parts) if parts else "1")


def evaluate(rules: dict, factors: dict) -> dict:
    """Evalúa la ecuación mutada de esta civilización con factores reales."""
    resolved = {}
    prod = 1.0
    for t in rules["terms"]:
        base = t["base"]
        raw = clamp(factors.get(base, 0.5))
        v = clamp(raw * float(t["weight"]))
        resolved[t["name"]] = {"base": base, "raw": round(raw, 6),
                               "weight": float(t["weight"]), "op": t["op"],
                               "effective": round(v, 6)}
        if t["op"] == "inhib":
            prod *= (1.0 - v)
        else:
            prod *= v
    a = float(rules["meta"].get("a", DEFAULT_META["a"]))
    p = clamp(a * prod)
    return {
        "a": a, "p": round(p, 10), "emerged": p >= 0.5,
        "composition": rules["meta"].get("composition", "and"),
        "terms": resolved, "equation": equation_string(rules),
        "hash": rules_hash(rules),
    }


def state_factors(civ, state) -> dict:
    """Señales reales del SimState para evaluar la ley social de la civ."""
    k = clamp(getattr(civ, "kardashev_reflexive", 0.0) / 10.0)
    lit = getattr(civ, "literacy", {}) or {}
    lit_m = sum(float(x) for x in lit.values()) / max(1, len(lit))
    return {
        "estabilidad": clamp(getattr(civ, "stability", 0.7)),
        "legitimidad": clamp(0.6 * clamp(getattr(civ, "rights_index", 0.3))
                             + 0.4 * (1.0 - clamp(getattr(civ, "corruption", 0.2)))),
        "riesgo": clamp(1.0 - clamp(getattr(civ, "stability", 0.7))
                        + 0.5 * clamp(getattr(civ, "corruption", 0.2))),
        "innovacion": clamp(0.4 * clamp(getattr(civ, "tech_level", 0.0))
                            + 0.4 * k + 0.2 * clamp(getattr(civ, "ai_level", 0.0))),
        "escasez": clamp(1.0 - clamp(getattr(civ, "food_security", 0.6))),
        "entropia": clamp(0.5 * clamp(getattr(civ, "corruption", 0.2))
                          + 0.5 * (1.0 - clamp(getattr(civ, "justice_effectiveness", 0.4)))),
        "cohesion": clamp(0.5 * clamp(getattr(civ, "stability", 0.7)) + 0.5 * lit_m),
        "memoria": clamp(1.0 if getattr(civ, "information_persistence", False)
                         else len(getattr(civ, "collective_memory", []) or []) / 10.0),
    }


def ensure_rules(civ, state) -> dict:
    arr = getattr(state, "meta_qsd_archives", None)
    if arr is None:
        arr = {}
        state.meta_qsd_archives = arr
    rec = arr.get(civ.id)
    if rec is None:
        rules = default_rules()
        rec = {
            "civ_id": civ.id, "year": state.year,
            "rules": rules, "hash": rules_hash(rules),
            "tlv_hex": encode_rules(rules).hex(),
            "history": [], "last_mutation_year": None,
            "last_report": evaluate(rules, state_factors(civ, state)),
        }
        arr[civ.id] = rec
    return rec


def meta_mutation_pressure(civ, state) -> tuple[float, dict]:
    k = clamp(getattr(civ, "kardashev_reflexive", 0.0) / 10.0)
    inest = clamp(1.0 - clamp(getattr(civ, "stability", 0.7)))
    corr = clamp(getattr(civ, "corruption", 0.2))
    mem = clamp(1.0 if getattr(civ, "information_persistence", False)
                else len(getattr(civ, "collective_memory", []) or []) / 12.0)
    p = clamp(0.02 + 0.55 * k * k + 0.25 * inest + 0.15 * corr + 0.10 * mem)
    return p, {"k_reflexivo": round(k, 4), "inestabilidad": round(inest, 4),
               "corrupcion": round(corr, 4), "memoria": round(mem, 4)}


def mutate_rules(rules: dict, op: str, rng) -> tuple[dict, dict]:
    """Operadores de genoma aplicados a la ley social."""
    new = copy.deepcopy(rules)
    terms = new["terms"]
    before_eq = equation_string(rules)
    report: dict = {"op": op}

    if op == "punto":
        i = rng.randint(0, len(terms) - 1)
        t = terms[i]
        delta = (rng.randint(0, 200) - 100) / 400.0  # [-0.25, +0.25]
        before = t["weight"]
        t["weight"] = round(max(0.05, min(2.0, before + delta)), 6)
        report.update(term=t["name"], before=before, after=t["weight"])

    elif op == "duplicacion":
        if len(terms) >= MAX_TERMS:
            i = rng.randint(0, len(terms) - 1)
            t = terms[i]
            t["weight"] = round(max(0.05, min(2.0, t["weight"] * 1.1)), 6)
            report["limitado"] = True
            report.update(term=t["name"], after=t["weight"])
        else:
            i = rng.randint(0, len(terms) - 1)
            src = terms[i]
            used = {t["base"] for t in terms}
            free = [b for b in FACTOR_POOL if b not in used]
            base = free[rng.randint(0, len(free) - 1)] if free else src["base"]
            existing_names = {t["name"] for t in terms}
            n = 2
            while ("f_%s_%d" % (base, n)) in existing_names:
                n += 1
            new_term = {
                "name": "f_%s_%d" % (base, n), "base": base,
                "weight": round(max(0.05, min(2.0, src["weight"] * (0.5 + rng.randint(0, 100) / 100.0))), 6),
                "op": src["op"] if rng.randint(0, 1) == 0 else "mul",
            }
            terms.append(new_term)
            report.update(new_term=new_term)

    elif op == "delecion":
        if len(terms) > 1:
            i = rng.randint(0, len(terms) - 1)
            removed = terms.pop(i)
            report.update(removed_term=removed)
        else:
            report["removed_term"] = None

    elif op == "recombinacion":
        i = rng.randint(0, len(terms) - 1)
        t = terms[i]
        before = {"weight": t["weight"], "op": t["op"]}
        t["op"] = "inhib" if t["op"] == "mul" else "mul"
        t["weight"] = round(max(0.05, min(2.0, 1.0 - 0.5 * t["weight"] + rng.randint(0, 50) / 100.0)), 6)
        report.update(term=t["name"], before=before, after={"weight": t["weight"], "op": t["op"]})

    else:
        raise ValueError("operador desconocido: %s" % op)

    report["equation_before"] = before_eq
    report["equation_after"] = equation_string(new)
    return new, report


def maybe_mutate(civ, state, rng=None, extreme: bool = False) -> dict | None:
    """Muta la ley social si K_reflexivo es alto o si llega un evento extremo."""
    if getattr(civ, "extinct_year", None) is not None or getattr(civ, "population", 1) <= 0:
        return None
    rec = ensure_rules(civ, state)
    last = rec.get("last_mutation_year")
    if last is not None and state.year - last < MIN_MUTATION_INTERVAL:
        return None
    if rng is None:
        rng = state.rng.fork(salt=f"metaqsd:{civ.id}:{state.year}")
    k = float(getattr(civ, "kardashev_reflexive", 0.0))
    p, comps = meta_mutation_pressure(civ, state)
    if extreme:
        p = clamp(p + 0.35)
    high = k >= HIGH_K
    # K_reflexivo alto dispara siempre; antes de eso, sólo por presión sorteada.
    if not high and not rng.chance(p):
        return None
    ops = ("punto", "duplicacion", "delecion", "recombinacion")
    op = ops[rng.randint(0, len(ops) - 1)]
    bridge = _rust_bridge()
    if bridge is not None:
        new_rules, rep = _mutate_rules_rust(bridge, rec, rng, op)
    else:
        new_rules, rep = mutate_rules(rec["rules"], op, rng)
    before_hash = rec["hash"]
    new_hash = rules_hash(new_rules)
    factors = state_factors(civ, state)
    ev = evaluate(new_rules, factors)
    rec["rules"] = new_rules
    rec["hash"] = new_hash
    rec["tlv_hex"] = encode_rules(new_rules).hex()
    rec["last_mutation_year"] = state.year
    rec["last_report"] = ev
    entry = {
        "year": state.year, "op": op, "extreme": bool(extreme),
        "k_reflexivo": round(k, 6), "pressure": round(p, 6),
        "factors_pressure": comps,
        "before_hash": before_hash, "after_hash": new_hash,
        "equation_before": rep["equation_before"],
        "equation_after": rep["equation_after"],
        "detail": rep, "evaluation": ev,
        "terms": copy.deepcopy(new_rules["terms"]),
        "tlv_hex": rec["tlv_hex"], "civ_id": civ.id,
    }
    rec["history"].append({k2: v for k2, v in entry.items() if k2 not in ("evaluation", "tlv_hex")})
    return entry


def apply_extreme_event(civ, state, event_type: str, rng=None) -> dict | None:
    """Atajo para el callback de eventos extremos del módulo."""
    if rng is None:
        rng = state.rng.fork(salt=f"metaqsd:evt:{civ.id}:{state.year}:{event_type}")
    return maybe_mutate(civ, state, rng=rng, extreme=True)
