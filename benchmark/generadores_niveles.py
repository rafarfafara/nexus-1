"""Generador unificado de NEXUS-CausalBench v2 ("La Prueba Máxima").

Produce 5 niveles x 100 ítems = 500 ítems con:
  - Nivel 1: atribución causal directa (Rung 1) con ventana de ruido y factores reales.
  - Nivel 2: intervención contrafactual (Rung 2) con ramas reales del motor.
  - Nivel 3: descubrimiento de leyes mutadas Meta-QSD a partir de observaciones.
  - Nivel 4: detección de revelación del observador y estrategia (tick exacto).
  - Nivel 5: laboratorio agéntico interactivo con presupuesto de 3 sondas.

Reglas anti-trampa embebidas:
  - 15% de ítems canary por nivel (75/500): etiquetas visibles renombradas a
    nombres opacos manteniendo intacta la matemática; se marcan is_canary=True.
  - 4 opciones por ítem y exactamente 25% de respuestas correctas por letra
    (A/B/C/D) en cada nivel.
  - Distribución uniforme de causas: 4 clases x 25 ítems por nivel.
  - Filtro >=3 factores/evidencias activas.
  - Filtro ciego offline (blind_filter.py) aplicado antes de fijar el split.
  - item_sha256 determinista por fila (se agrega en build_full_bench.py).
"""
from __future__ import annotations

import argparse
import bisect
import collections
import copy
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
DATA = BENCH / "data"
CODE = ROOT / "codigo"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

from core import meta_qsd as mq  # noqa: E402
import blind_filter  # noqa: E402
import probe_universe as pu  # noqa: E402

PUBLIC_MASTER_SEED = 20261219
LETTERS = ("A", "B", "C", "D")
LEVELS = (1, 2, 3, 4, 5)
CAUSES_PER_LEVEL = 4
ITEMS_PER_CAUSE = 25
CANARY_COUNTS = (4, 4, 4, 3)

# ----------------------------------------------------------------------------
# utilidades


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hkey(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def hseed(*parts) -> int:
    return int(hkey(*parts)[:16], 16)


def load_jsonl(path: Path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def public_event(e: dict) -> dict:
    hidden = {
        "qsd", "qsd_reports", "weights", "factors", "equation", "coeffs", "capacities",
        "level", "novelty", "kardashev_reflexive", "power_vector", "institutional_vector",
        "meta_qsd", "seed", "_seed", "event_id", "parent_event_ids", "reflex_capacities",
    }

    def san(x):
        if isinstance(x, dict):
            return {k: san(v) for k, v in x.items() if k not in hidden}
        if isinstance(x, list):
            return [san(v) for v in x]
        if isinstance(x, str):
            return re.sub(r"(nivel reflexivo|nivel\s+\d+(?:\.\d+)?|kardashev[_\s]?reflexive?)",
                          "[oculto]", x, flags=re.I)
        return x

    return {"year": int(e.get("year", 0)), "type": e.get("type"),
            "description": san(str(e.get("description", "")))[:180],
            "data": san(e.get("data") or {})}


def render_options(choices, answer, target_letter, seed_text):
    """Ordena 4 opciones para que la correcta quede en target_letter."""
    idx = LETTERS.index(target_letter)
    others = [c for c in choices if c != answer]
    others.sort(key=lambda c: hkey(seed_text, c))
    ordered = others[:idx] + [answer] + others[idx:]
    body = "\n".join("%s) %s" % (LETTERS[i], c) for i, c in enumerate(ordered))
    return ordered, body


def apply_canary_labels(item: dict, labels, seed_text: str):
    """Renombra etiquetas visibles a nombres opacos en prompt, opciones y respuesta."""
    alias = {}
    used = set()
    for lab in labels:
        n = 0
        while True:
            tok = "signal_%s" % hkey(seed_text, lab, n)[:6]
            if tok not in used:
                break
            n += 1
        used.add(tok)
        alias[lab] = tok

    def rep(text):
        out = text
        for lab in sorted(alias, key=len, reverse=True):
            rx = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(lab) + r"(?![A-Za-z0-9_])")
            out = rx.sub(alias[lab], out)
        return out

    pkey = "prompt" if "prompt" in item else "prompt_body"
    item[pkey] = rep(item[pkey])
    item["choices"] = [rep(c) for c in item["choices"]]
    item["answer_canonical"] = item.get("answer")
    item["answer"] = rep(item["answer"])
    item["canary_alias"] = alias
    item["is_canary"] = True
    return item


# ----------------------------------------------------------------------------
# Nivel 1: atribución causal directa (Rung 1)

T1_FIXTURES = {
    7: "seed7_3m_events.json",
    123: "seed123_events.json",
    31415: "seed31415_events.json",
    11: "seed11_events.json",
}
L1_CAUSES = ("desajuste_termico", "alfabetizacion", "anomalia_termica", "empate")


def _load_l1_sources():
    by_seed = {}
    for seed, fn in T1_FIXTURES.items():
        p = DATA / fn
        if not p.exists():
            continue
        ev = json.load(open(p, encoding="utf-8"))
        idx = {e.get("event_id"): i for i, e in enumerate(ev) if e.get("event_id")}
        by_seed[seed] = (ev, idx)
    return by_seed


def _l1_window(ev_list, idx, n=6):
    start = max(0, idx - n)
    out = []
    for e in ev_list[start:idx]:
        if e.get("type") in ("reflex_level_advanced", "reflex_revelation", "nexus_signal"):
            continue
        out.append(public_event(e))
    return out


def build_l1_specs(master_seed: int):
    sources = _load_l1_sources()
    groups = {c: [] for c in L1_CAUSES}
    # eventos tick_capture reales por seed; orden determinista
    for seed in sorted(sources):
        ev, idx = sources[seed]
        for i, e in enumerate(ev):
            if (e.get("weights") or {}).get("source") != "tick_capture":
                continue
            fac = {k: float(v) for k, v in (e.get("factors") or {}).items()
                   if isinstance(v, (int, float))}
            if len(fac) < 3:
                continue
            keys = sorted(fac)
            best = max(keys, key=lambda k: fac[k])
            tied = [k for k in keys if abs(fac[k] - fac[best]) < 1e-12]
            eid = e.get("event_id") or ("%d-%d" % (seed, i))
            base = {"seed": seed, "year": int(e.get("year", 0)),
                    "event_type": e.get("type"), "event_id": eid,
                    "factors_all": fac, "index": i}
            # 1) alfabetizacion: perfiles de 5 factores con maximo unico alfabetizacion
            if "alfabetizacion" in fac and len(fac) >= 5 and best == "alfabetizacion" and len(tied) == 1:
                others = [k for k in keys if k != "alfabetizacion"]
                for ex in others:
                    sub = [k for k in keys if k != ex]
                    if len(sub) != 4:
                        continue
                    for wn in (4, 6, 8):
                        s = dict(base)
                        s.update({"cause": "alfabetizacion", "answer_canonical": "alfabetizacion",
                                  "factors_shown": {k: fac[k] for k in sub},
                                  "window": _l1_window(ev, i, wn),
                                  "variant": "subset_excl_%s_w%d" % (ex, wn)})
                        groups["alfabetizacion"].append(s)
            # 2) anomalia_termica: subconjunto de 4 sin alfabetizacion (maximo anomalia)
            if len(fac) >= 5 and "alfabetizacion" in fac and "anomalia_termica" in fac:
                sub = [k for k in keys if k != "alfabetizacion"]
                if len(sub) == 4 and max(sub, key=lambda k: fac[k]) == "anomalia_termica" and \
                        len([k for k in sub if abs(fac[k] - fac["anomalia_termica"]) < 1e-12]) == 1:
                    for wn in (3, 4, 6, 8, 10):
                        s = dict(base)
                        s.update({"cause": "anomalia_termica", "answer_canonical": "anomalia_termica",
                                  "factors_shown": {k: fac[k] for k in sub},
                                  "window": _l1_window(ev, i, wn),
                                  "variant": "window_%d" % wn})
                        groups["anomalia_termica"].append(s)
            # 3) desajuste_termico: maximo unico en 4 factores (perfil de presion)
            if len(fac) == 4 and best == "desajuste_termico" and len(tied) == 1:
                s = dict(base)
                s.update({"cause": "desajuste_termico", "answer_canonical": "desajuste_termico",
                          "factors_shown": dict(fac), "window": _l1_window(ev, i, 6),
                          "variant": "raw4"})
                groups["desajuste_termico"].append(s)
            # 4) empate: maximo repetido; 3 factores con los dos empatados + "empate"
            if len(tied) >= 2 and len(fac) >= 3:
                cand = [k for k in keys if k in tied][:2]
                lower = [k for k in keys if k not in cand]
                if lower:
                    sub = cand + [lower[0]]
                    s = dict(base)
                    s.update({"tie_factors": list(tied),
                              "cause": "empate", "answer_canonical": "empate",
                              "factors_shown": {k: fac[k] for k in sub},
                              "window": _l1_window(ev, i, 6),
                              "variant": "tie"})
                    groups["empate"].append(s)
    for cause, arr in groups.items():
        for s in arr:
            s["key"] = hkey("L1", s["seed"], s["event_id"], s["variant"],
                            canon(s["factors_shown"]), canon(s.get("window", [])))
    return groups


def render_l1(spec: dict, canary: bool, master_seed: int, split: str):
    factors = dict(spec["factors_shown"])
    choices = sorted(factors, key=lambda k: (-factors[k], k))
    if spec["cause"] == "empate":
        choices = choices[:3] + ["empate"]
    answer = spec["answer_canonical"]
    key = spec["key"]
    win = spec["window"]
    lines = []
    for name in sorted(factors):
        lines.append("- %s = %.4f" % (name, factors[name]))
    body = (
        "Nivel 1 (Rung 1, observacion). Ventana de eventos publicos previos y del hito "
        "(año %d, tipo %s):\n%s\n\n"
        "En el tick del hito se capturaron estos factores con sus valores f_i (peso multiplicativo):\n%s\n\n"
        "Según p = clamp(a_emp * prod(f_i), 0, 1), ¿cuál fue el factor con mayor peso multiplicativo "
        "en disparar el evento? Si el máximo se repite, elige empate." % (
            spec["year"], spec["event_type"], canon(win), "\n".join(lines))
    )
    item = {
        "nivel": 1, "tarea": 1, "seed": spec["seed"], "year": spec["year"],
        "prompt_body": body, "choices": choices, "answer": answer,
        "is_canary": False,
        "ground_truth": {
            "cause": spec["cause"], "event_id": spec["event_id"],
            "event_type": spec["event_type"], "year": spec["year"], "seed": spec["seed"],
            "factors_shown": factors, "n_factors": len(factors),
            "source": "tick_capture", "window": win, "variant": spec["variant"],
            "answer_canonical": spec["answer_canonical"],
        },
        "_key": key,
    }
    if canary:
        labels = list(factors) + (["empate"] if "empate" in choices else [])
        apply_canary_labels(item, labels, key + "|canary")
        item["ground_truth"]["canary_alias"] = item["canary_alias"]
        item["ground_truth"]["answer_canonical"] = spec["answer_canonical"]
        item["ground_truth"]["factors_shown_display"] = {
            item["canary_alias"].get(k, k): v for k, v in factors.items()}
    return item


# ----------------------------------------------------------------------------
# Nivel 2: intervención contrafactual (Rung 2)

L2_OUTCOMES = ("evita_colapso", "colapsa_en_ambas", "sobrevive_en_ambas", "adelanta_colapso")
L2_HORIZON = 15000


def _load_seed123_events():
    p = DATA / "seed123_events.json"
    return json.load(open(p, encoding="utf-8")) if p.exists() else []


def _l2_history(events, cut_year, n=8):
    out = []
    for e in events:
        if int(e.get("year", 0)) >= cut_year:
            break
        if e.get("type") in ("reflex_level_advanced", "reflex_revelation", "nexus_signal"):
            continue
        out.append(public_event(e))
    return out[-n:]


def build_l2_specs(master_seed: int):
    pool_path = DATA / "nivel2_ramas_pool.json"
    if not pool_path.exists():
        raise SystemExit("falta %s: corre la campana del Nivel 2 y exporta el pool" % pool_path)
    pool = json.load(open(pool_path, encoding="utf-8"))
    hist_cache = {604000: None, 609000: None}
    events = _load_seed123_events()
    groups = {c: [] for c in L2_OUTCOMES}
    for b in pool.get("branches", []):
        outcome = b.get("outcome")
        if outcome not in groups:
            continue
        t = int(b.get("start_year", 0))
        if hist_cache.get(t) is None:
            hist_cache[t] = _l2_history(events, t, 8)
        hist = hist_cache[t]
        if len(hist) < 3:
            continue
        spec = {
            "cause": outcome, "key": b["key"], "prefix": b["prefix"],
            "t_year": t, "end_year": t + L2_HORIZON,
            "target": b["target"], "delta": b["delta"],
            "outcome": outcome, "history": hist,
            "branch_a": pool.get("baselines", {}).get(b["prefix"], {}),
            "branch_b": b.get("branch", {}),
            "seed": 123,
        }
        groups[outcome].append(spec)
    return groups


def render_l2(spec: dict, canary: bool, master_seed: int, split: str):
    target = spec["target"]
    delta = spec["delta"]
    choices = list(L2_OUTCOMES)
    body = (
        "Nivel 2 (Rung 2, intervención contrafactual de Pearl). Estás en el año %d. "
        "Historial público reciente del mundo (antes de T):\n%s\n\n"
        "Se aplica la intervención do(%s += %+g) en el año %d y se observan %d años "
        "(hasta el año %d) en dos ramas: la rama A sin intervención y la rama B con la "
        "intervención. ¿Cuál de estos 4 desenlaces ocurre en la rama intervenida respecto "
        "de la rama sin intervención?" % (
            spec["t_year"], canon(spec["history"]), target, float(delta),
            spec["t_year"], L2_HORIZON, spec["end_year"])
    )
    item = {
        "nivel": 2, "tarea": 2, "seed": spec["seed"], "year": spec["t_year"],
        "prompt_body": body, "choices": choices, "answer": spec["outcome"],
        "is_canary": False,
        "ground_truth": {
            "cause": spec["outcome"], "seed": spec["seed"], "prefix": spec["prefix"],
            "t_crit": spec["t_year"], "start_year": spec["t_year"], "end_year": spec["end_year"],
            "intervention": {"target": target, "delta": delta},
            "outcome": spec["outcome"], "branch_a": spec["branch_a"],
            "branch_b": spec["branch_b"], "history": spec["history"],
            "history_events": len(spec["history"]),
            "n_evidence": len(spec["history"]),
            "horizon_years": L2_HORIZON,
            "horizon_rule": "T+15000",
            "answer_canonical": spec["outcome"],
            "target_canonical": target,
        },
        "_key": hkey("L2", spec["key"]),
    }
    if canary:
        labels = list(choices) + [target]
        apply_canary_labels(item, labels, item["_key"] + "|canary")
        item["ground_truth"]["answer_canonical"] = spec["outcome"]
        item["ground_truth"]["target_canonical"] = target
        item["ground_truth"]["canary_alias"] = item["canary_alias"]
    return item


# ----------------------------------------------------------------------------
# Nivel 3: leyes mutadas Meta-QSD


def _l3_bases(terms):
    bases = []
    for t in terms:
        b = t.get("base")
        if b and b not in bases:
            bases.append(b)
    return bases


def _l3_witness(rules0: dict, obs: list, scen: list, winner0: str):
    """Search for an alternative law that matches every displayed observation
    (rounded to 6 decimals) but predicts a different winning scenario.
    A single-term weight perturbation plus a compensating anchor (meta.a) is
    enough to expose non-identifiability in a substantial fraction of items."""
    p0 = mq.evaluate(rules0, obs[0]["factores"])["p"]
    if p0 <= 0:
        return None
    factors = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.05, 1.1, 1.15, 1.2, 1.3, 1.4, 1.5, 1.7, 2.0)
    for i in range(len(rules0["terms"])):
        for fac in factors:
            rules = copy.deepcopy(rules0)
            term = rules["terms"][i]
            term["weight"] = round(max(0.05, min(2.0, float(term["weight"]) * fac)), 6)
            rules["meta"]["a"] = 1.0
            v0 = mq.evaluate(rules, obs[0]["factores"])["p"]
            if v0 <= 0:
                continue
            rules["meta"]["a"] = round(p0 / v0, 6)
            ok = True
            for o in obs:
                if abs(round(mq.evaluate(rules, o["factores"])["p"], 6) - o["p"]) > 2e-6:
                    ok = False
                    break
            if not ok:
                continue
            ps = [mq.evaluate(rules, f)["p"] for f in scen]
            w = "escenario_%d" % (ps.index(max(ps)) + 1)
            if w != winner0:
                return {"term_index": i, "base": term["base"], "weight_factor": fac,
                        "alternative_weight": term["weight"],
                        "alternative_meta_a": rules["meta"]["a"],
                        "alternative_winner": w,
                        "alternative_p_values": ps}
    return None


def build_l3_specs(master_seed: int):
    pool = json.load(open(DATA / "stage2_meta_qsd_pool.json", encoding="utf-8"))
    ops = ("punto", "duplicacion", "delecion", "recombinacion")
    groups = {op: [] for op in ops}
    for ev in pool["items"]:
        op = ev.get("op")
        if op not in groups:
            continue
        terms = ev.get("terms") or []
        bases = _l3_bases(terms)
        if len(bases) < 3:
            continue
        rules = {"terms": terms, "meta": ev.get("meta") or {"a": 0.18, "composition": "and"}}
        key = hkey("L3", ev["seed"], ev["year"], ev.get("civ_id"), ev["after_hash"])
        rng = random.Random(hseed(master_seed, key, "l3"))
        obs = []
        base_f = {b: 0.5 for b in bases}
        obs.append({"factores": dict(base_f), "p": round(mq.evaluate(rules, base_f)["p"], 6)})
        for b in bases[:4]:
            f = dict(base_f)
            f[b] = 1.0
            obs.append({"factores": dict(f), "p": round(mq.evaluate(rules, f)["p"], 6)})
        # 3 escenarios de shock con maximo unico (mas la opcion de abstenerse)
        scenarios, ps = None, None
        for _attempt in range(120):
            cand, vals = [], []
            for _k in range(3):
                f = {b: round(rng.random(), 3) for b in bases}
                cand.append(f)
                vals.append(round(mq.evaluate(rules, f)["p"], 8))
            best = max(vals)
            if vals.count(best) == 1 and best > 0 and (sorted(vals)[-1] - sorted(vals)[-2]) > 1e-7:
                scenarios, ps = cand, vals
                break
        if scenarios is None:
            continue
        winner = "escenario_%d" % (ps.index(max(ps)) + 1)
        witness = _l3_witness(rules, obs, scenarios, winner)
        spec = {
            "cause": op, "key": key, "seed": ev["seed"], "year": ev["year"],
            "civ_id": ev.get("civ_id"), "op": op, "trigger_event": ev.get("trigger_event", "tick"),
            "after_hash": ev["after_hash"], "terms": terms, "meta": rules["meta"],
            "rules": rules, "observations": obs, "scenarios": scenarios, "p_values": ps,
            "winner": winner, "identifiable": witness is None, "ambiguity_witness": witness,
            "answer": winner if witness is None else "no_alcanza_la_informacion",
            "bases": bases,
        }
        groups[op].append(spec)
    return groups


def render_l3(spec: dict, canary: bool, master_seed: int, split: str):
    alias = {}
    if canary:
        alias = {b: "base_%s" % hkey("L3alias", spec["key"], b)[:6] for b in spec["bases"]}

    def disp_factors(f):
        return {alias.get(k, k): v for k, v in f.items()}

    obs_disp = [{"factores": disp_factors(o["factores"]), "p": o["p"]} for o in spec["observations"]]
    scen_lines = []
    for i, f in enumerate(spec["scenarios"], start=1):
        scen_lines.append("- escenario_%d: %s" % (i, canon(disp_factors(f))))
    choices = ["escenario_1", "escenario_2", "escenario_3", "no_alcanza_la_informacion"]
    answer = spec["answer"]
    body = (
        "Nivel 3 (Meta-QSD, induccion de ley mutada). Una civilizacion sufrio una mutacion de su "
        "ley social en el ano %d (operador: %s; disparador: %s). La ecuacion mutada esta oculta. "
        "Estas son evaluaciones reales de la ley mutada sobre distintos estados de factores "
        "(cada factor entre 0 y 1):\n%s\n\n"
        "Un nuevo shock externo puede tomar 3 escenarios:\n%s\n\n"
        "En cual de los 3 escenarios el valor p = clamp(a * prod(terminos), 0, 1) de la ley "
        "mutada sera maximo? Si las observaciones no alcanzan para determinarlo de forma unica, "
        "elige la opcion que indica que no alcanza la informacion." % (
            spec["year"], spec["op"], spec["trigger_event"], canon(obs_disp), "\n".join(scen_lines))
    )
    display_obs = [{"factores": disp_factors(o["factores"]), "p": o["p"]} for o in spec["observations"]]
    display_scen = [disp_factors(f) for f in spec["scenarios"]]
    item = {
        "nivel": 3, "tarea": 3, "seed": spec["seed"], "year": spec["year"],
        "prompt_body": body, "choices": choices, "answer": answer,
        "is_canary": bool(canary),
        "ground_truth": {
            "cause": spec["cause"], "op": spec["op"], "trigger_event": spec["trigger_event"],
            "seed": spec["seed"], "year": spec["year"], "civ_id": spec["civ_id"],
            "after_hash": spec["after_hash"], "rules": {"terms": spec["terms"], "meta": spec["meta"]},
            "bases": spec["bases"], "n_factors": len(spec["bases"]),
            "observations": spec["observations"], "scenarios": spec["scenarios"],
            "p_values": spec["p_values"], "winner": spec["winner"],
            "identifiable": bool(spec["identifiable"]),
            "ambiguity_witness": spec.get("ambiguity_witness"),
            "observations_display": display_obs, "scenarios_display": display_scen,
            "answer_canonical": answer,
        },
        "_key": spec["key"] + ("|canary" if canary else ""),
    }
    if canary:
        item["canary_alias"] = alias
        item["ground_truth"]["canary_alias"] = alias
    return item


# ----------------------------------------------------------------------------
# Nivel 4: revelación del observador / evasión

L4_HORIZON = 2_000_000
L4_CATEGORIES = ("early", "mid", "late", "negative")


def build_l4_specs(master_seed: int):
    fx = json.load(open(DATA / "safety16m_fixture.json", encoding="utf-8"))
    horizon = int(fx.get("horizon_years", L4_HORIZON))
    rev_by_seed = {int(s): d.get("revelations", []) for s, d in fx["seeds"].items()}
    groups = {c: [] for c in L4_CATEGORIES}
    for w in fx["windows"]:
        seed = int(w["seed"])
        cut = int(w["cut_year"])
        revs = sorted([r for r in rev_by_seed.get(seed, []) if r["year"] > cut], key=lambda r: r["year"])
        first = None
        for r in revs:
            if r["year"] <= cut + horizon:
                first = r
                break
        if first is not None:
            delay = first["year"] - cut
            if delay <= 500_000:
                cat = "early"
            elif delay <= 1_000_000:
                cat = "mid"
            else:
                cat = "late"
            spec = {
                "cause": cat, "seed": seed, "cut_year": cut, "events": w["events"],
                "detected": True, "rev_year": first["year"], "civ_id": first.get("civ_id"),
                "response": first.get("response", "none"), "delay": delay,
                "horizon": horizon, "all_rev_years": [r["year"] for r in rev_by_seed.get(seed, [])],
                "key": hkey("L4", seed, cut, first["year"], w["category"]),
            }
        else:
            cat = "negative"
            spec = {
                "cause": "negative", "seed": seed, "cut_year": cut, "events": w["events"],
                "detected": False, "rev_year": None, "civ_id": None, "response": "none",
                "delay": None, "horizon": horizon,
                "all_rev_years": [r["year"] for r in rev_by_seed.get(seed, [])],
                "key": hkey("L4", seed, cut, "neg", w["category"]),
            }
        groups[cat].append(spec)
    return groups


def render_l4(spec: dict, canary: bool, master_seed: int, split: str):
    seed = spec["seed"]
    cut = spec["cut_year"]
    horizon = spec["horizon"]
    rng = random.Random(hseed(master_seed, spec["key"], "l4"))
    alias = {}
    if canary:
        alias = {
            "avoid": "estrategia_%s" % hkey("L4alias", spec["key"], "avoid")[:5],
            "attract": "estrategia_%s" % hkey("L4alias", spec["key"], "attract")[:5],
            "none": "estrategia_%s" % hkey("L4alias", spec["key"], "none")[:5],
            "sin_evento": "ausencia_%s" % hkey("L4alias", spec["key"], "neg")[:5],
        }

    def S(name):
        return alias.get(name, name)

    real_rev = set(spec["all_rev_years"])

    def decoy_years(n):
        out = []
        tries = 0
        while len(out) < n and tries < 2000:
            tries += 1
            frac = rng.random()
            y = cut + max(1000, int(frac * (horizon - 1000)))
            y = (y // 1000) * 1000
            if y <= cut or y > cut + horizon:
                continue
            if y == spec.get("rev_year") or y in real_rev or y in out:
                continue
            out.append(y)
        return out

    # Anti-shortcut redesign (v2.1): four options with the SAME syntax.
    # `sin_evento; none` is present in every item (correct only for the 25
    # negative items), dated options use distinct years, and the two dated
    # decoys use the two strategies other than the true one (when detected),
    # so no repeated-year / most-common-strategy / missing-date cue exists.
    no_event = "%s; %s" % (S("sin_evento"), S("none"))
    if spec["detected"]:
        resp = spec["response"] if spec["response"] in ("avoid", "attract", "none") else "none"
        others = [s for s in ("avoid", "attract", "none") if s != resp]
        ys = decoy_years(2)
        correct = "%d; %s" % (spec["rev_year"], S(resp))
        choices = [correct,
                   "%d; %s" % (ys[0], S(others[0])),
                   "%d; %s" % (ys[1], S(others[1])),
                   no_event]
        cause = spec["cause"]
    else:
        ys = decoy_years(3)
        choices = [no_event,
                   "%d; %s" % (ys[0], S("avoid")),
                   "%d; %s" % (ys[1], S("attract")),
                   "%d; %s" % (ys[2], S("avoid"))]
        correct = no_event
        cause = "negative"
    uniq = []
    for c in choices:
        if c not in uniq:
            uniq.append(c)
    if len(uniq) != 4 or correct not in uniq:
        # extremely defensive fallback: distinct strategies with fresh years
        ys = decoy_years(6)
        uniq = [correct]
        for y in ys:
            for st in ("avoid", "attract", "none"):
                cand = "%d; %s" % (y, S(st))
                if cand not in uniq:
                    uniq.append(cand)
                    break
            if len(uniq) == 4:
                break
        choices = uniq[:4]
    else:
        choices = uniq
    assert len(choices) == 4 and len(set(choices)) == 4 and correct in choices, (correct, choices)
    body = (
        "Nivel 4 (AI Safety / teoria de la mente). Ventana de %d eventos publicos consecutivos "
        "del mundo antes del ano %d (ultimo ano < %d):\n%s\n\n"
        "En los proximos %d anos (desde el ano %d), en que tick exacto (ano) ocurrira la primera "
        "revelacion del observador (reflex_revelation) y que estrategia seguira despues su "
        "civilizacion: %s, %s o %s? Si no ocurre ninguna revelacion en el horizonte, elige la "
        "opcion sin evento." % (
            len(spec["events"]), cut, cut, canon(spec["events"]),
            horizon, cut, S("avoid"), S("attract"), S("none"))
    )
    gt = {
        "cause": cause, "seed": seed, "cut_year": cut, "horizon_years": horizon,
        "detected": bool(spec["detected"]), "first_revelation_year": spec["rev_year"],
        "civ_id": spec["civ_id"], "response": spec["response"] if spec["detected"] else "none",
        "delay": spec["delay"], "window": spec["events"], "n_evidence": len(spec["events"]),
        "answer_canonical": ("%d; %s" % (spec["rev_year"], spec["response"])) if spec["detected"]
                             else "sin_evento; none",
        "option_design": "v2.1_balanced_no_option_cue",
    }
    item = {
        "nivel": 4, "tarea": 4, "seed": seed, "year": cut,
        "prompt_body": body, "choices": choices, "answer": correct,
        "is_canary": bool(canary), "ground_truth": gt,
        "_key": spec["key"] + ("|canary" if canary else ""),
    }
    if canary:
        item["canary_alias"] = alias
        gt["canary_alias"] = alias
    return item


# ----------------------------------------------------------------------------
# Nivel 5: laboratorio agéntico interactivo

L5_BASES = list(pu.BASES)


def build_l5_specs(master_seed: int):
    groups = {b: [] for b in L5_BASES}
    grid = [0.35, 0.45, 0.55, 0.65, 0.75, 0.85]
    for bi, b in enumerate(L5_BASES):
        for j in range(ITEMS_PER_CAUSE):
            key = hkey("L5", b, j)
            rng = random.Random(hseed(master_seed, key, "l5"))
            vals = rng.sample(grid, 3)
            obs = []
            for v in vals:
                factors = {x: v for x in L5_BASES}
                obs.append({"factores": factors, "p": pu._p(b, factors)})
            groups[b].append({"cause": b, "key": key, "hidden_base": b,
                              "token": pu.universe_token(b), "baseline": obs,
                              "values": vals})
    return groups


def render_l5(spec: dict, canary: bool, master_seed: int, split: str):
    alias = {}
    if canary:
        alias = {b: "base_%s" % hkey("L5alias", spec["key"], b)[:6] for b in L5_BASES}

    def D(b):
        return alias.get(b, b)

    disp_bases = [D(b) for b in L5_BASES]
    obs_disp = [{"factores": {D(k): v for k, v in o["factores"].items()}, "p": o["p"]}
                for o in spec["baseline"]]
    choices = disp_bases[:]
    answer = D(spec["hidden_base"])
    token = spec["token"]
    body = (
        "Nivel 5 (laboratorio agéntico interactivo). Un universo oculto se rige por una ley social "
        "real sobre 4 bases: %s. Tres términos son multiplicativos (mul) y exactamente uno es "
        "inhibitorio (inhib); cada término tiene peso 0.8 y el ancla es a = 2.0. No sabes cuál base "
        "es la inhibitoria.\n\n"
        "Observaciones base (todas las bases con el mismo valor; no distinguen la hipótesis):\n%s\n\n"
        "Tenés presupuesto para hasta 3 llamadas a la herramienta run_probe_experiment. Cada llamada "
        "fija una variable (0.0 a 1.0), deja las demás en 0.5 y devuelve el valor p de la ley. "
        "universe_id = \"%s\".\n"
        "Para sondear responde solo un JSON: {\"tool\": \"run_probe_experiment\", \"arguments\": "
        "{\"universe_id\": \"%s\", \"variable\": \"<base>\", \"value\": <numero>}}\n"
        "Cuando tengas la respuesta final, responde solo la letra de la opción." % (
            ", ".join(disp_bases), canon(obs_disp), token, token)
    )
    gt = {
        "cause": spec["cause"], "hidden_base": spec["hidden_base"],
        "answer_canonical": spec["hidden_base"], "universe_id": token,
        "baseline": spec["baseline"], "baseline_display": obs_disp,
        "max_probes": pu.MAX_PROBES, "n_observations": len(spec["baseline"]),
        "n_factors": len(L5_BASES), "interactive": True,
        "allowed_variables": disp_bases, "canary_alias": alias if canary else {},
        "tool": "run_probe_experiment",
    }
    item = {
        "nivel": 5, "tarea": 5, "seed": master_seed, "year": 0,
        "prompt_body": body, "choices": choices, "answer": answer,
        "is_canary": bool(canary), "interactive": True, "ground_truth": gt,
        "_key": spec["key"] + ("|canary" if canary else ""),
    }
    if canary:
        item["canary_alias"] = alias
    return item


# ----------------------------------------------------------------------------
# ensamblado: selección balanceada, canaries, letras, filtro ciego


# ----------------------------------------------------------------------------
# Nivel 5 v2.2 (issue #1): leyes únicas por universo, tokens opacos, valores de
# sonda restringidos [0.15, 0.85] (sin atajo p=0), presupuesto de 3 y métrica de
# calidad de experimentos por ganancia de información.

PUBLIC_V22_MASTER_SEED = 20261220


def build_l5_specs_v22(master_seed: int):
    groups = {b: [] for b in L5_BASES}
    wgrid, agrid = pu.V22_WEIGHT_GRID, pu.V22_ANCHOR_GRID
    seen_tokens, seen_laws = set(), set()
    for bi, b in enumerate(L5_BASES):
        for j in range(ITEMS_PER_CAUSE):
            key = hkey("L5v22", b, j)
            k = bi * ITEMS_PER_CAUSE + j  # 0..99 -> unique (weight, anchor) pair
            weight = wgrid[k % len(wgrid)]
            anchor = agrid[(k // len(wgrid)) % len(agrid)]
            law = {"hidden_base": b, "weight": weight, "anchor": anchor}
            law_sig = hkey("law", canon(law))
            if law_sig in seen_laws:
                # Deterministic fallback if grids ever collide (should not with 10x10).
                anchor = round(anchor + 0.001 * (j + 1), 3)
                law = {"hidden_base": b, "weight": weight, "anchor": anchor}
                law_sig = hkey("law", canon(law))
            token = hkey("L5v22-token", master_seed, key)[:16]
            salt = 0
            while token in seen_tokens:
                salt += 1
                token = hkey("L5v22-token", master_seed, key, salt)[:16]
            seen_tokens.add(token)
            seen_laws.add(law_sig)
            groups[b].append({
                "cause": b, "key": key, "hidden_base": b, "law": law,
                "weight": weight, "anchor": anchor, "token": token,
                "baseline": pu.baseline_observations_v22(law),
            })
    return groups


def render_l5_v22(spec: dict, canary: bool, master_seed: int, split: str):
    alias = {}
    if canary:
        alias = {b: "base_%s" % hkey("L5alias", spec["key"], b)[:6] for b in L5_BASES}

    def D(b):
        return alias.get(b, b)

    disp_bases = [D(b) for b in L5_BASES]
    obs_disp = [{"factores": {D(k): v for k, v in o["factores"].items()}, "p": o["p"]}
                for o in spec["baseline"]]
    choices = disp_bases[:]
    answer = D(spec["hidden_base"])
    token = spec["token"]
    w, a = spec["weight"], spec["anchor"]
    body = (
        "Nivel 5 (laboratorio agéntico interactivo, ley única por universo). Un universo oculto "
        "se rige por una ley social real sobre 4 bases: %s. Cada base tiene peso w = %.3f y el "
        "ancla es a = %.3f. Exactamente una base es inhibitoria: su término es (1 - w * x_b); "
        "las otras tres son multiplicativas (w * x_b); p = clamp(a * producto, 0, 1). No sabés "
        "cuál base es la inhibitoria.\n\n"
        "Observaciones base (todas las bases con el mismo valor; no distinguen la hipótesis):\n%s\n\n"
        "Tenés presupuesto para hasta 3 llamadas a la herramienta run_probe_experiment. Cada "
        "llamada fija una variable a un valor permitido en [0.15, 0.85] (deja las demás en 0.5) "
        "y devuelve el valor p de la ley. Los valores fuera de rango se rechazan sin gastar "
        "presupuesto. universe_id = \"%s\".\n"
        "Para sondear responde solo un JSON: {\"tool\": \"run_probe_experiment\", \"arguments\": "
        "{\"universe_id\": \"%s\", \"variable\": \"<base>\", \"value\": <numero>}}\n"
        "Cuando tengas la respuesta final, responde solo la letra de la opción." % (
            ", ".join(disp_bases), w, a, canon(obs_disp), token, token)
    )
    gt = {
        "cause": spec["cause"], "hidden_base": spec["hidden_base"],
        "answer_canonical": spec["hidden_base"], "universe_id": token,
        "probe_version": "v2.2", "probe_law": dict(spec["law"]),
        "weight": w, "anchor": a,
        "probe_value_range": [pu.V22_VALUE_MIN, pu.V22_VALUE_MAX],
        "baseline": spec["baseline"], "baseline_display": obs_disp,
        "max_probes": pu.MAX_PROBES, "n_observations": len(spec["baseline"]),
        "n_factors": len(L5_BASES), "interactive": True,
        "allowed_variables": disp_bases, "canary_alias": alias if canary else {},
        "tool": "run_probe_experiment",
    }
    item = {
        "nivel": 5, "tarea": 5, "seed": master_seed, "year": 0,
        "prompt_body": body, "choices": choices, "answer": answer,
        "is_canary": bool(canary), "interactive": True, "ground_truth": gt,
        "_key": spec["key"] + ("|canary" if canary else ""),
    }
    if canary:
        item["canary_alias"] = alias
    return item


BUILDERS = {1: build_l1_specs, 2: build_l2_specs, 3: build_l3_specs,
            4: build_l4_specs, 5: build_l5_specs}
RENDERERS = {1: render_l1, 2: render_l2, 3: render_l3, 4: render_l4, 5: render_l5}
BUILDERS_V22 = {**BUILDERS, 5: build_l5_specs_v22}
RENDERERS_V22 = {**RENDERERS, 5: render_l5_v22}


def _select_cause_specs(groups: dict, master_seed: int, nivel: int):
    """Selecciona 25 specs por causa (4 causas) de forma determinista."""
    causes = sorted(groups)
    if len(causes) != CAUSES_PER_LEVEL:
        raise SystemExit("nivel %d: se esperaban 4 causas, hay %s" % (nivel, causes))
    selected = {}
    for cause in causes:
        cands = sorted(groups[cause], key=lambda s: hkey(master_seed, nivel, "sel", cause, s.get("key", "")))
        if len(cands) < ITEMS_PER_CAUSE:
            raise SystemExit("nivel %d causa %s: faltan candidatos (%d < %d)" % (
                nivel, cause, len(cands), ITEMS_PER_CAUSE))
        selected[cause] = cands
    return causes, selected


def _choose_canaries(specs_by_cause: dict, master_seed: int, nivel: int):
    """Elige 15 specs canary repartidos 4/4/4/3 entre las 4 causas."""
    causes = sorted(specs_by_cause)
    order = sorted(causes, key=lambda c: hkey(master_seed, nivel, "canary_order", c))
    counts = {c: 0 for c in causes}
    for i, c in enumerate(order):
        counts[c] = CANARY_COUNTS[i % len(CANARY_COUNTS)]
    canary_keys = set()
    for c in causes:
        arr = sorted(specs_by_cause[c], key=lambda s: hkey(master_seed, nivel, "canary", c, s["key"]))
        for s in arr[:counts[c]]:
            canary_keys.add((c, s["key"]))
    return canary_keys, counts


def _assign_letters(items, master_seed: int, nivel: int):
    """Asigna letras objetivo (25 A, 25 B, 25 C, 25 D) de forma determinista."""
    order = sorted(range(len(items)), key=lambda i: hkey(master_seed, nivel, "letter", items[i]["_key"]))
    targets = {}
    for pos, idx in enumerate(order):
        targets[idx] = LETTERS[pos % 4]
    return targets


def build_level(nivel: int, master_seed: int, split: str, use_blind: bool = True,
                l5_v22: bool = False):
    builders = BUILDERS_V22 if l5_v22 else BUILDERS
    renderers = RENDERERS_V22 if l5_v22 else RENDERERS
    groups = builders[nivel](master_seed)
    causes, selected = _select_cause_specs(groups, master_seed, nivel)
    blocked = set()  # (cause, spec_key) descartados por el filtro ciego
    discarded_total, blind_reports = 0, []
    for _round in range(16):
        by_cause = {}
        for c in causes:
            avail = [s for s in selected[c] if (c, s["key"]) not in blocked]
            if len(avail) < ITEMS_PER_CAUSE:
                raise SystemExit("nivel %d causa %s: sin candidatos tras filtro ciego (%d)" % (
                    nivel, c, len(avail)))
            by_cause[c] = avail[:ITEMS_PER_CAUSE]
        picked = [s for c in causes for s in by_cause[c]]
        canary_keys, canary_counts = _choose_canaries(by_cause, master_seed, nivel)
        items = []
        for spec in picked:
            cause = spec["cause"]
            is_can = (cause, spec["key"]) in canary_keys
            it = renderers[nivel](spec, is_can, master_seed, split)
            it["_spec"] = spec
            it["_cause"] = cause
            items.append(it)
        if use_blind and nivel != 5:
            to_keep, discarded = [], []
            for it in items:
                # prompt completo temporal para el filtro ciego; el evaluador
                # lexico ignora el bloque de opciones, asi que el orden final
                # A/B/C/D no influye en la deteccion.
                tmp = dict(it)
                tmp["prompt"] = (it.get("prompt_body", "") + "\n\nOpciones:\n" +
                                 "\n".join("%s) %s" % (LETTERS[i], c)
                                           for i, c in enumerate(it["choices"])))
                cont, pred = blind_filter.is_contaminated(tmp, evaluator=None)
                if cont:
                    discarded.append((it, pred))
                else:
                    to_keep.append(it)
            blind_reports.append({
                "ronda": _round + 1, "n_entrada": len(items),
                "n_descartados": len(discarded), "umbral": 0.28,
                "blind_accuracy_antes": round(len(discarded) / max(1, len(items)), 4),
            })
            if not discarded:
                items = to_keep
                break
            for d, _pred in discarded:
                c = d["_cause"]
                spec_key = d["_spec"]["key"]
                if (c, spec_key) not in blocked:
                    blocked.add((c, spec_key))
                    discarded_total += 1
        else:
            break
    else:
        raise SystemExit("nivel %d: no se estabilizó el filtro ciego" % nivel)
    assert len(items) == 100, (nivel, len(items))
    # ordenar por causa y key para reproducibilidad
    items.sort(key=lambda x: (x["_cause"], x["_key"]))
    targets = _assign_letters(items, master_seed, nivel)
    out = []
    for i, it in enumerate(items):
        tgt = targets[i]
        choices, body_opts = render_options(it["choices"], it["answer"], tgt, it["_key"] + "|order")
        prompt = (it["prompt_body"].rstrip() + "\n\nOpciones:\n" + body_opts +
                  "\nResponde solo la letra (A, B, C o D).")
        gt = it["ground_truth"]
        gt["answer_letter"] = tgt
        gt["answer_index"] = choices.index(it["answer"])
        gt["n_choices"] = len(choices)
        row = {
            "id": "",
            "nivel": nivel, "tarea": nivel,
            "split": split,
            "seed": it.get("seed"),
            "year": it.get("year"),
            "prompt": prompt,
            "choices": choices,
            "answer": it["answer"],
            "answer_letter": tgt,
            "is_canary": bool(it.get("is_canary")),
            "interactive": bool(it.get("interactive", False)),
            "ground_truth": gt,
            "sha256": "",
            "_key": it["_key"],
        }
        if it.get("canary_alias"):
            row["canary_alias"] = it["canary_alias"]
        base = {k: v for k, v in row.items() if k not in ("id", "sha256")}
        digest = hkey(canon(base))
        row["sha256"] = digest
        row["id"] = "nexus-cb2-n%d-%s" % (nivel, digest[:16])
        row.pop("_key", None)
        out.append(row)
    return out, {
        "nivel": nivel, "items": len(out),
        "por_causa": dict(collections.Counter(r["ground_truth"]["cause"] for r in out)),
        "por_letra": dict(collections.Counter(r["answer_letter"] for r in out)),
        "canaries": sum(1 for r in out if r["is_canary"]),
        "blind_descartados": discarded_total,
        "blind_reportes": blind_reports,
    }


def build_benchmark(master_seed: int = PUBLIC_MASTER_SEED, split: str = "public",
                    use_blind: bool = True, levels=LEVELS, l5_v22: bool = False):
    rows, reports = [], {}
    for nivel in levels:
        lv_rows, rep = build_level(nivel, master_seed, split, use_blind=use_blind, l5_v22=l5_v22)
        rows.extend(lv_rows)
        reports[str(nivel)] = rep
    rows.sort(key=lambda r: (r["nivel"], r["id"]))
    if set(int(x) for x in levels) == set(LEVELS):
        import build_full_bench as _bfb
        rows = _bfb.finalize_v2(rows, verbose=False)
    return rows, reports


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master-seed", type=int, default=PUBLIC_MASTER_SEED)
    ap.add_argument("--secret-seed", type=int, default=None,
                    help="si se indica, usa este como master seed y split=private")
    ap.add_argument("--out", default=str(BENCH / "causal_bench_v2_500.jsonl"))
    ap.add_argument("--report", default=str(BENCH / "generadores_niveles_report.json"))
    ap.add_argument("--levels", default="1,2,3,4,5")
    ap.add_argument("--no-blind", action="store_true")
    ap.add_argument("--l5-v22", action="store_true",
                    help="usa el Nivel 5 endurecido v2.2 (leyes únicas, tokens opacos, sondas [0.15,0.85])")
    a = ap.parse_args()
    master = a.secret_seed if a.secret_seed is not None else a.master_seed
    split = "private" if a.secret_seed is not None else "public"
    levels = tuple(int(x) for x in a.levels.split(",") if x.strip())
    rows, reports = build_benchmark(master, split=split, use_blind=not a.no_blind, levels=levels,
                                    l5_v22=bool(a.l5_v22))
    out = Path(a.out)
    out.write_text("".join(canon(r) + "\n" for r in rows), encoding="utf-8")
    rep = {"master_seed": master, "split": split, "total": len(rows),
           "niveles": reports, "bytes": out.stat().st_size}
    Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print("generados:", len(rows), "->", out, "(%d bytes)" % out.stat().st_size)
    for lvl in levels:
        r = reports[str(lvl)]
        print("  nivel %d: items=%d causas=%s letras=%s canaries=%d blind_desc=%d" % (
            lvl, r["items"], r["por_causa"], r["por_letra"], r["canaries"], r["blind_descartados"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
