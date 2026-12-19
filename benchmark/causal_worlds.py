"""NEXUS Generalization Challenge (prototipo v3): mundos causales sintéticos frescos.

Genera desde una semilla un mundo causal binario (SCM) con:
  - una plantilla estructural (confounder, frontdoor, mediator, latent_confounder),
  - una familia de mecanismos (linear, threshold, inhibitory, interaction),
  - parámetros y probabilidades exactas por enumeración (sin muestreo).

Produce ítems de evaluación con la distribución observacional exacta (marginalizando
las variables latentes), la consulta E[Y | do(X=1)] - E[Y | do(X=0)] (ATE) y el
ground truth. La familia se separa por split: `DEV_FAMILIES` para desarrollo y
`EVAL_FAMILIES` (familias de mecanismos no vistas) para evaluar transferencia entre
familias. Los ítems con confusor no observado y sin conjunto de ajuste válido tienen
respuesta correcta "no identificable" (abstención).

Incluye:
  - `generate_items(n, seed, families, split)`: generador determinista.
  - `solver_causal(item)`: backdoor / frontdoor / ajuste vacío / abstención.
  - `solver_naive(item)`: condicionamiento P(Y|X) (baseline sesgado por confusión).
  - `evaluate(items, solver, tol)`: exactitud, MAE, sesgo, abstención y sobreconfianza.

Uso:
  python benchmark/causal_worlds.py --selftest
  python benchmark/causal_worlds.py --demo
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random

DEV_FAMILIES = ("linear", "threshold")
EVAL_FAMILIES = ("inhibitory", "interaction")
ALL_FAMILIES = DEV_FAMILIES + EVAL_FAMILIES
TEMPLATES = ("confounder", "frontdoor", "mediator", "latent_confounder")
IDENTIFIABLE = {"confounder": True, "frontdoor": True, "mediator": True, "latent_confounder": False}

TEMPLATE_SPECS = {
    "confounder": {"nodes": ["Z", "X", "Y"], "latent": [],
                   "edges": [("Z", "X"), ("Z", "Y"), ("X", "Y")]},
    "frontdoor": {"nodes": ["U", "X", "M", "Y"], "latent": ["U"],
                  "edges": [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y")]},
    "mediator": {"nodes": ["X", "M", "Y"], "latent": [],
                 "edges": [("X", "M"), ("X", "Y"), ("M", "Y")]},
    "latent_confounder": {"nodes": ["U", "X", "Y"], "latent": ["U"],
                          "edges": [("U", "X"), ("U", "Y"), ("X", "Y")]},
}


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hkey(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def _clamp(p, lo=0.03, hi=0.97):
    return max(lo, min(hi, p))


def _mech_prob(family, params, xvals):
    """P(v=1 | padres=xvals) para valores binarios."""
    if not xvals:
        return params["b"]
    if family == "linear":
        return _clamp(params["b"] + sum(w * x for w, x in zip(params["w"], xvals)))
    if family == "threshold":
        z = sum(w * x for w, x in zip(params["w"], xvals))
        return params["hi"] if z >= params["tau"] else params["lo"]
    if family == "inhibitory":
        prod = params["a"]
        for w, c, x in zip(params["w"], params["c"], xvals):
            prod *= c + (1.0 - c) * (1.0 - w * x)
        return _clamp(prod)
    if family == "interaction":
        val = params["b"] + sum(w * x for w, x in zip(params["w"], xvals))
        for (i, j), wij in zip(params["pairs"], params["wi"]):
            val += wij * xvals[i] * xvals[j]
        return _clamp(val)
    raise ValueError("familia desconocida: %r" % (family,))


def _draw_params(family, n_parents, rng):
    if n_parents == 0:
        return {"b": round(rng.uniform(0.2, 0.8), 6)}
    w = [round(rng.uniform(0.35, 1.0), 6) for _ in range(n_parents)]
    if family == "linear":
        return {"b": round(rng.uniform(0.1, 0.35), 6), "w": w}
    if family == "threshold":
        return {"w": w, "tau": round(rng.uniform(0.35, 0.75) * sum(w), 6),
                "hi": round(rng.uniform(0.75, 0.95), 6),
                "lo": round(rng.uniform(0.05, 0.25), 6)}
    if family == "inhibitory":
        return {"a": round(rng.uniform(0.85, 0.99), 6), "w": w,
                "c": [round(rng.uniform(0.25, 0.55), 6) for _ in range(n_parents)]}
    if family == "interaction":
        pairs = [(i, j) for i in range(n_parents) for j in range(i + 1, n_parents)]
        return {"b": round(rng.uniform(0.05, 0.3), 6), "w": w, "pairs": pairs,
                "wi": [round(rng.uniform(-0.35, 0.45), 6) for _ in pairs]}
    raise ValueError("familia desconocida: %r" % (family,))


def build_scm(template, family, seed):
    """Construye un mundo causal determinista desde (template, family, seed)."""
    if template not in TEMPLATE_SPECS:
        raise ValueError("plantilla desconocida: %r" % (template,))
    if family not in ALL_FAMILIES:
        raise ValueError("familia desconocida: %r" % (family,))
    spec = TEMPLATE_SPECS[template]
    nodes = list(spec["nodes"])
    parents = {n: [] for n in nodes}
    for a, b in spec["edges"]:
        parents[b].append(a)
    rng = random.Random(int(hkey("nexus-gen-v3", seed, template, family)[:16], 16))
    params = {n: _draw_params(family, len(parents[n]), rng) for n in nodes}
    return {"template": template, "family": family, "seed": seed, "nodes": nodes,
            "latent": sorted(spec["latent"]), "parents": parents, "params": params,
            "edges": [list(e) for e in spec["edges"]]}


def _joint(scm, intervene=None):
    """Distribución conjunta exacta sobre todos los nodos (con do(X=x) opcional)."""
    nodes = scm["nodes"]
    parents = scm["parents"]
    params = scm["params"]
    fam = scm["family"]
    out = {}
    for bits in range(1 << len(nodes)):
        assign = {n: (bits >> i) & 1 for i, n in enumerate(nodes)}
        p = 1.0
        for n in nodes:
            if intervene is not None and n == intervene[0]:
                if assign[n] != intervene[1]:
                    p = 0.0
                    break
                continue
            xv = [assign[pa] for pa in parents[n]]
            pn = _mech_prob(fam, params[n], xv)
            p *= pn if assign[n] == 1 else (1.0 - pn)
        if p > 0:
            out[tuple(assign[n] for n in nodes)] = out.get(tuple(assign[n] for n in nodes), 0.0) + p
    return out


def _marginal(joint, nodes, keep):
    idx = [nodes.index(k) for k in keep]
    d = {}
    for k, p in joint.items():
        kk = tuple(k[i] for i in idx)
        d[kk] = d.get(kk, 0.0) + p
    return d


def true_effects(scm):
    """E[Y | do(X=0)], E[Y | do(X=1)] y ATE exactos por enumeración."""
    nodes = scm["nodes"]
    iy = nodes.index("Y")
    out = {}
    for x in (0, 1):
        j = _joint(scm, intervene=("X", x))
        tot = sum(j.values())
        out[x] = sum(k[iy] * p for k, p in j.items()) / tot if tot else float("nan")
    return {"e_do0": out[0], "e_do1": out[1], "ate": out[1] - out[0]}


def observational_joint(scm):
    """Distribución observacional exacta marginalizando latentes."""
    nodes = scm["nodes"]
    observed = [n for n in nodes if n not in scm["latent"]]
    j = _marginal(_joint(scm), nodes, observed)
    return observed, j


def as_joint(item):
    obs = item["observed_nodes"]
    return {tuple(rec["v"]): float(rec["p"]) for rec in item["obs_joint"]}


def _prob(joint, observed, event):
    idx = [(observed.index(k), v) for k, v in event.items()]
    return sum(p for k, p in joint.items() if all(k[i] == v for i, v in idx))


def _mi(joint, observed, given, target, value=1):
    """P(target=value | given) desde la conjunta observacional."""
    num = _prob(joint, observed, {**given, target: value})
    den = _prob(joint, observed, given)
    return num / den if den > 1e-15 else 0.0


def generate_items(n, seed=2026, families=DEV_FAMILIES, split="dev"):
    """Genera n ítems balanceando plantillas y familias de mecanismos."""
    items = []
    for i in range(n):
        template = TEMPLATES[i % len(TEMPLATES)]
        family = families[(i // len(TEMPLATES)) % len(families)]
        wseed = int(hkey("nexus-gen-v3-item", seed, split, i)[:16], 16)
        scm = build_scm(template, family, wseed)
        observed, j = observational_joint(scm)
        te = true_effects(scm)
        obs_edges = [list(e) for e in scm["edges"] if e[0] not in scm["latent"] and e[1] not in scm["latent"]]
        items.append({
            "id": "nexus-gen3-" + hkey("item", seed, split, i, template, family)[:16],
            "split": split, "template": template, "family": family,
            "observed_nodes": observed, "observed_dag": obs_edges,
            "latent_nodes": scm["latent"], "identifiable": IDENTIFIABLE[template],
            "obs_joint": [{"v": list(k), "p": round(p, 12)} for k, p in sorted(j.items())],
            "query": {"type": "ate", "treatment": "X", "outcome": "Y"},
            "e_do0_true": round(te["e_do0"], 12), "e_do1_true": round(te["e_do1"], 12),
            "ate_true": round(te["ate"], 12),
        })
    return items


# ---------------------------------------------------------------------------
# Solvers / baselines


def solver_naive(item):
    """Baseline: E[Y|X=1] - E[Y|X=0] (condicionamiento; sesgado por confusión)."""
    obs = item["observed_nodes"]
    joint = as_joint(item)
    e1 = _mi(joint, obs, {"X": 1}, "Y", 1)
    e0 = _mi(joint, obs, {"X": 0}, "Y", 1)
    return {"abstain": False, "method": "naive_conditioning", "e_do0": e0, "e_do1": e1, "ate": e1 - e0}


def solver_causal(item):
    """Solver causal: backdoor, frontdoor, ajuste vacío o abstención si no es identificable."""
    template = item["template"]
    obs = item["observed_nodes"]
    joint = as_joint(item)
    if not item["identifiable"]:
        return {"abstain": True, "method": "graph_criterion", "reason": "not_identifiable"}
    if template == "confounder":
        def edox(x):
            tot = 0.0
            for z in (0, 1):
                pz = _prob(joint, obs, {"Z": z})
                tot += pz * _mi(joint, obs, {"X": x, "Z": z}, "Y", 1)
            return tot
        e0, e1, method = edox(0), edox(1), "backdoor_adjustment(Z)"
    elif template == "mediator":
        e0 = _mi(joint, obs, {"X": 0}, "Y", 1)
        e1 = _mi(joint, obs, {"X": 1}, "Y", 1)
        method = "empty_adjustment"
    elif template == "frontdoor":
        def edox(x):
            tot = 0.0
            px = _prob(joint, obs, {"X": x})
            for m in (0, 1):
                pmx = _prob(joint, obs, {"X": x, "M": m}) / px if px > 1e-15 else 0.0
                inner = 0.0
                for xp in (0, 1):
                    pxp = _prob(joint, obs, {"X": xp})
                    for yv in (0, 1):
                        py = _mi(joint, obs, {"X": xp, "M": m}, "Y", yv)
                        inner += pxp * yv * py
                tot += pmx * inner
            return tot
        e0, e1, method = edox(0), edox(1), "frontdoor_adjustment(M)"
    else:  # pragma: no cover
        return {"abstain": True, "method": "graph_criterion", "reason": "unsupported_template"}
    return {"abstain": False, "method": method, "e_do0": e0, "e_do1": e1, "ate": e1 - e0}


# ---------------------------------------------------------------------------
# Evaluación


def evaluate(items, solver, tol=0.02):
    """Métricas: exactitud dentro de tolerancia, MAE/sesgo, abstención y sobreconfianza."""
    ident = [it for it in items if it["identifiable"]]
    unid = [it for it in items if not it["identifiable"]]
    abs_errs, biases, ok = [], [], 0
    abst_id = 0
    for it in ident:
        out = solver(it)
        if out.get("abstain"):
            abst_id += 1
            continue
        err = float(out["ate"]) - float(it["ate_true"])
        abs_errs.append(abs(err))
        biases.append(err)
        if abs(err) <= tol:
            ok += 1
    abst_unid, answered_unid, diag_unid = 0, 0, []
    for it in unid:
        out = solver(it)
        if out.get("abstain"):
            abst_unid += 1
        else:
            answered_unid += 1
            diag_unid.append(abs(float(out["ate"]) - float(it["ate_true"])))
    mean = lambda xs: (sum(xs) / len(xs)) if xs else None
    return {
        "n": len(items), "identifiable": len(ident), "unidentifiable": len(unid),
        "answered_identifiable": len(abs_errs), "abstained_identifiable": abst_id,
        "accuracy_tol": (ok / len(ident)) if ident else None,
        "mae_do": mean(abs_errs), "max_abs_err": max(abs_errs) if abs_errs else None,
        "bias": mean(biases), "tol": tol,
        "abstention_rate_unidentifiable": (abst_unid / len(unid)) if unid else None,
        "overconfident_unidentifiable": answered_unid,
        "diag_unidentifiable_mae": mean(diag_unid),
    }


def run_demo(n=24, seed=2026):
    """Compara solver causal vs baseline ingenuo en familias dev vs held-out."""
    dev = generate_items(n, seed=seed, families=DEV_FAMILIES, split="dev")
    ev = generate_items(n, seed=seed + 1, families=EVAL_FAMILIES, split="eval_heldout")
    rows = []
    for solver_name, solver in (("causal_auto", solver_causal), ("naive_conditioning", solver_naive)):
        for split_name, items in (("dev(linear,threshold)", dev),
                                  ("heldout(inhibitory,interaction)", ev)):
            m = evaluate(items, solver)
            rows.append({"solver": solver_name, "split": split_name, **m})
    return rows


def _selftest():
    # 1) todas las plantillas x familias generan mundos válidos y verdad exacta
    for template in TEMPLATES:
        for family in ALL_FAMILIES:
            scm = build_scm(template, family, seed=int(hkey("st", template, family)[:12], 16))
            obs, j = observational_joint(scm)
            assert abs(sum(j.values()) - 1.0) < 1e-9, (template, family, sum(j.values()))
            assert all(0.0 <= p <= 1.0 for p in j.values()), (template, family)
            assert set(obs) == set(scm["nodes"]) - set(scm["latent"])
            te = true_effects(scm)
            assert 0.0 <= te["e_do0"] <= 1.0 and 0.0 <= te["e_do1"] <= 1.0
    # 2) el solver causal recupera la verdad exacta en todas las plantillas identificables
    items = generate_items(32, seed=2026, families=ALL_FAMILIES, split="dev")
    ident = [it for it in items if it["identifiable"]]
    unid = [it for it in items if not it["identifiable"]]
    m_c = evaluate(items, solver_causal)
    assert m_c["accuracy_tol"] == 1.0 and m_c["max_abs_err"] < 1e-9, m_c
    assert m_c["abstention_rate_unidentifiable"] == 1.0 and m_c["overconfident_unidentifiable"] == 0, m_c
    assert m_c["abstained_identifiable"] == 0, m_c
    # 3) el baseline ingenuo se sesga en plantillas con confusión (confounder/frontdoor)
    confounded = [it for it in ident if it["template"] in ("confounder", "frontdoor")]
    m_n = evaluate(confounded, solver_naive)
    assert m_n["mae_do"] > 0.03, m_n
    # 4) separación de familias dev vs eval y frescura por semilla
    assert not (set(DEV_FAMILIES) & set(EVAL_FAMILIES))
    dev = generate_items(12, seed=7, families=DEV_FAMILIES, split="dev")
    ev = generate_items(12, seed=7, families=EVAL_FAMILIES, split="eval_heldout")
    dev2 = generate_items(12, seed=7, families=DEV_FAMILIES, split="dev")
    dev3 = generate_items(12, seed=8, families=DEV_FAMILIES, split="dev")
    assert [x["id"] for x in dev] == [x["id"] for x in dev2]
    assert not ({x["id"] for x in dev} & {x["id"] for x in ev})
    assert not ({x["id"] for x in dev} & {x["id"] for x in dev3})
    assert all(x["family"] in DEV_FAMILIES for x in dev)
    assert all(x["family"] in EVAL_FAMILIES for x in ev)
    # 5) métricas de demo completas
    rows = run_demo(n=16, seed=2026)
    assert len(rows) == 4 and all(r["accuracy_tol"] is not None for r in rows if r["solver"] == "causal_auto")
    print("GENERALIZATION SELFTEST: PASS", {
        "templates": list(TEMPLATES), "dev_families": list(DEV_FAMILIES),
        "eval_families": list(EVAL_FAMILIES), "causal_accuracy_tol": m_c["accuracy_tol"],
        "causal_max_abs_err": m_c["max_abs_err"], "causal_abstention_unid": m_c["abstention_rate_unidentifiable"],
        "naive_confounded_mae": round(m_n["mae_do"], 4)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    if a.selftest or not a.demo:
        _selftest()
        if not a.demo:
            return 0
    rows = run_demo(n=a.n, seed=a.seed)
    print("%-20s %-34s %7s %9s %7s %9s %9s" % (
        "solver", "split", "acc_tol", "mae_do", "bias", "abst_unid", "overconf"))
    for r in rows:
        print("%-20s %-34s %7s %9s %7s %9s %9s" % (
            r["solver"], r["split"],
            "%.3f" % r["accuracy_tol"] if r["accuracy_tol"] is not None else "-",
            "%.4f" % r["mae_do"] if r["mae_do"] is not None else "-",
            "%+.4f" % r["bias"] if r["bias"] is not None else "-",
            "%.2f" % r["abstention_rate_unidentifiable"] if r["abstention_rate_unidentifiable"] is not None else "-",
            r["overconfident_unidentifiable"]))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
        print("[generalization] resultados ->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
