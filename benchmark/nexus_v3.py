"""NEXUS-CausalBench v3 ("con esteroides"): five LLM-facing tracks built on
deterministic/exact ground truth, fresh worlds per seed, and anti-shortcut audits.

Tracks (100 items each, 4 causes x 25, 15 canaries, 25 answers per letter):
  1 qsd_sensitivity   Interventional sensitivity on qsd product laws: choose the
                      single factor do(f_i := 1) whose counterfactual p is closest
                      to a target T (recomputed from the law; not a max readout).
  2 scm_ate           Exact binary SCMs (up to 4 observed + latent nodes, held-out
                      mechanism families): multiple-choice ATE with explicit
                      abstention `no_alcanza_la_informacion` when not identifiable.
  3 scm_adjustment    Backdoor adjustment-set selection on causal graphs with
                      observed/latent nodes (exact d-separation/backdoor checker).
  4 observer_strategy Synthetic hidden-strategy observer with partial action trace:
                      predict the next action of the hidden strategy (4 balanced
                      strategies, deterministic simulator).
  5 probe_pair        Hardened L5 v3: hidden universe with exactly TWO inhibitory
                      bases among 4, unique law per universe, opaque token, probe
                      values restricted to [0.15, 0.85], 3-probe budget and
                      information-gain experiment-quality metrics.

Public dev uses DEV_FAMILIES for SCM tracks; private/held-out exams use
EVAL_FAMILIES (unseen mechanisms). Use `generar_examen_v3_privado.py` for fresh
private exams + commit-reveal commitments.

Usage:
  python benchmark/nexus_v3.py --out benchmark/causal_bench_v3_500.jsonl --report benchmark/nexus_v3_report.json
  python benchmark/nexus_v3.py --selftest
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(ROOT / "codigo"))
import causal_worlds as cw  # noqa: E402
import probe_universe as pu  # noqa: E402
from core import meta_qsd as mq  # noqa: E402

PUBLIC_MASTER_SEED = 20261221
ITEMS_PER_TRACK = 100
PER_CAUSE = 25
CANARIES_PER_TRACK = 15
TRACKS = ("qsd_sensitivity", "scm_ate", "scm_adjustment", "observer_strategy", "probe_pair")
TRACK_NAMES = {
    1: "qsd_sensitivity", 2: "scm_ate", 3: "scm_adjustment",
    4: "observer_strategy", 5: "probe_pair",
}
DEV_FAMILIES = ("linear", "threshold")
EVAL_FAMILIES = ("inhibitory", "interaction")
ALL_FAMILIES = DEV_FAMILIES + EVAL_FAMILIES
ABSTAIN = "no_alcanza_la_informacion"


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hkey(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def hseed(*parts) -> int:
    return int(hkey(*parts)[:16], 16)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


# ===========================================================================
# Track 1: QSD interventional sensitivity (issue #5)
# ===========================================================================
QSD_BASES = ("estabilidad", "legitimidad", "riesgo", "innovacion")
QSD_TARGETS = (0.25, 0.40, 0.55, 0.70)


def qsd_candidate_p(a: float, factors: list[float], idx: int) -> float:
    """Effect on p of do(f_idx := 1.0), all other factors unchanged."""
    prod = 1.0
    for i, f in enumerate(factors):
        prod *= 1.0 if i == idx else f
    return round(clamp01(a * prod), 8)


def _alias_map(canon_names, key, prefix="var"):
    return {n: "%s_%s" % (prefix, hkey("v3alias", key, n)[:5]) for n in canon_names}


def _render_options_and_finalize(items, master_seed, track_idx):
    """Deterministic letter balance (25 A/B/C/D) and A/B/C/D option ordering."""
    letters = ["A", "B", "C", "D"] * (len(items) // 4)
    rng = random.Random(hseed(master_seed, "v3letters", track_idx))
    rng.shuffle(letters)
    out = []
    for pos, it in enumerate(items):
        tgt = letters[pos]
        choices = list(it["choices"])
        ans = it["answer"]
        if ans not in choices:
            raise ValueError("answer not in choices: %r" % (it.get("id"),))
        rest = [c for c in choices if c != ans]
        rr = random.Random(hseed(master_seed, "v3order", track_idx, it["_key"]))
        rr.shuffle(rest)
        ti = "ABCD".index(tgt)
        ordered = rest[:ti] + [ans] + rest[ti:]
        body_opts = "\n".join("%s) %s" % ("ABCD"[i], c) for i, c in enumerate(ordered))
        prompt = it["prompt_body"].rstrip() + "\n\nOpciones:\n" + body_opts + \
            "\nResponde solo la letra (A, B, C o D)."
        gt = it["ground_truth"]
        gt["answer_letter"] = tgt
        gt["answer_index"] = ordered.index(ans)
        gt["n_choices"] = len(ordered)
        row = {
            "id": "", "nivel": track_idx, "tarea": track_idx, "track": it["track"],
            "split": it["split"], "seed": it.get("seed"), "year": 0,
            "prompt": prompt, "choices": ordered, "answer": ans,
            "answer_letter": tgt, "is_canary": bool(it.get("is_canary")),
            "interactive": bool(it.get("interactive", False)),
            "ground_truth": gt, "sha256": "",
        }
        if it.get("canary_alias"):
            row["canary_alias"] = it["canary_alias"]
        base = {k: v for k, v in row.items() if k not in ("id", "sha256")}
        digest = hkey(canon(base))
        row["sha256"] = digest
        row["id"] = "nexus-cb3-t%d-%s" % (track_idx, digest[:16])
        out.append(row)
    return out


def _select_canary_keys(specs, master_seed, track_idx):
    """Pick 15 canary specs balanced across the 4 causes (4,4,4,3)."""
    by_cause = {}
    for s in specs:
        by_cause.setdefault(s["cause"], []).append(s)
    causes = sorted(by_cause)
    counts = [4, 4, 4, 3]
    rng = random.Random(hseed(master_seed, "v3canary", track_idx))
    rng.shuffle(counts)
    chosen = set()
    for c, cnt in zip(causes, counts):
        arr = sorted(by_cause[c], key=lambda s: hkey(master_seed, "v3c", track_idx, c, s["key"]))
        chosen.update(s["key"] for s in arr[:cnt])
    return chosen


def build_qsd_items(master_seed, split, alias_salt=""):
    rank_names = ("menor", "segundo", "tercero", "mayor")
    specs = []
    for ci, rname in enumerate(rank_names):
        for j in range(PER_CAUSE):
            specs.append({"cause": "rank_%s" % rname, "ci": ci, "j": j,
                          "key": hkey("v3qsd", ci, j)})
    canary_keys = _select_canary_keys(specs, master_seed, 1)
    items = []
    for sp in specs:
        ci, j = sp["ci"], sp["j"]
        rng = random.Random(hseed(master_seed, "v3qsdvals", ci, j))
        chosen = None
        for attempt in range(500):
            vals = [round(rng.uniform(0.18, 0.78), 3) for _ in range(4)]
            if len(set(vals)) != 4:
                continue
            a = round(rng.uniform(0.85, 1.40), 3)
            base_p = round(clamp01(a * math.prod(vals)), 8)
            cand = [qsd_candidate_p(a, vals, i) for i in range(4)]
            if len({round(x, 2) for x in cand}) < 4:
                continue
            order = sorted(range(4), key=lambda i: vals[i])  # ascending factor value
            winner = order[ci]
            # Target = chosen intervention's p rounded to 2 decimals (unique nearest winner).
            target = round(cand[winner] + rng.uniform(-0.004, 0.004), 2)
            gaps = [abs(cand[i] - target) for i in range(4)]
            if gaps[winner] + 1e-6 < min(gaps[i] for i in range(4) if i != winner):
                chosen = (vals, a, base_p, cand, winner, target)
                break
        if chosen is None:
            raise RuntimeError("could not generate unique qsd item")
        vals, a, base_p, cand, winner, target = chosen
        is_canary = sp["key"] in canary_keys
        alias = _alias_map(QSD_BASES, sp["key"] + alias_salt, "factor") if is_canary else {}
        disp = [alias.get(b, b) for b in QSD_BASES]
        answer = disp[winner]
        prompt_body = (
            "Nivel 1 v3 (sensibilidad interventional qsd). En un evento registrado, "
            "la probabilidad de captura sigue p = clamp(a * producto de factores, 0, 1), "
            "con a = %.3f y cuatro factores:\n%s\n"
            "Podés intervenir exactamente un factor fijándolo en 1.0 (do(f_i := 1.0)) "
            "mientras los otros tres quedan en su valor actual. Tu objetivo es que el nuevo p "
            "quede lo más cerca posible del objetivo T = %.2f. ¿Cuál factor intervenís?" % (
                a, "\n".join("- %s = %.3f" % (disp[i], vals[i]) for i in range(4)), target))
        gt = {
            "cause": sp["cause"], "query": "do(f_i:=1) closest to target",
            "target": target, "anchor": a, "factors_canonical": dict(zip(QSD_BASES, vals)),
            "baseline_p": base_p, "candidate_p_canonical": dict(zip(QSD_BASES, cand)),
            "answer_canonical": QSD_BASES[winner], "winner_index": winner,
            "winner_rank": ci, "canary_alias": alias, "n_factors": 4,
        }
        items.append({
            "track": "qsd_sensitivity", "split": split, "seed": master_seed,
            "_key": sp["key"], "is_canary": is_canary,
            "prompt_body": prompt_body, "choices": disp, "answer": answer,
            "ground_truth": gt, "canary_alias": alias if is_canary else None,
        })
    items.sort(key=lambda x: x["_key"])
    return _render_options_and_finalize(items, master_seed, 1)


# ===========================================================================
# Exact binary SCM engine (tracks 2 & 3)
# ===========================================================================
SCM_SPECS = {
    "confounder2": {"nodes": ["Z1", "Z2", "X", "Y"], "latent": [],
                    "edges": [("Z1", "X"), ("Z1", "Y"), ("Z2", "X"), ("Z2", "Y"), ("X", "Y")]},
    "frontdoor": {"nodes": ["U", "X", "M", "Y"], "latent": ["U"],
                  "edges": [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y")]},
    "mediator_cov": {"nodes": ["W", "X", "M", "Y"], "latent": [],
                     "edges": [("W", "X"), ("X", "M"), ("X", "Y"), ("M", "Y")]},
    "latent_confounder": {"nodes": ["U", "X", "Y"], "latent": ["U"],
                          "edges": [("U", "X"), ("U", "Y"), ("X", "Y")]},
}
SCM_TEMPLATES = tuple(SCM_SPECS)
SCM_IDENTIFIABLE = {"confounder2": True, "frontdoor": True, "mediator_cov": True,
                    "latent_confounder": False}


def build_scm_v3(template, family, seed):
    if template not in SCM_SPECS:
        raise ValueError("template desconocido: %r" % template)
    spec = SCM_SPECS[template]
    nodes = list(spec["nodes"])
    parents = {n: [] for n in nodes}
    for a, b in spec["edges"]:
        parents[b].append(a)
    rng = random.Random(hseed("nexus-v3-scm", seed, template, family))
    params = {n: cw._draw_params(family, len(parents[n]), rng) for n in nodes}
    return {"template": template, "family": family, "seed": seed, "nodes": nodes,
            "latent": sorted(spec["latent"]), "parents": parents, "params": params,
            "edges": [list(e) for e in spec["edges"]]}


def scm_joint(scm, intervene=None):
    nodes, parents, params, fam = scm["nodes"], scm["parents"], scm["params"], scm["family"]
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
            pn = cw._mech_prob(fam, params[n], xv)
            p *= pn if assign[n] == 1 else (1.0 - pn)
        if p > 0:
            key = tuple(assign[n] for n in nodes)
            out[key] = out.get(key, 0.0) + p
    return out


def scm_true_effects(scm, treatment="X", outcome="Y"):
    nodes = scm["nodes"]
    ix = nodes.index(treatment)
    iy = nodes.index(outcome)
    res = {}
    for x in (0, 1):
        j = scm_joint(scm, intervene=(treatment, x))
        tot = sum(j.values())
        res[x] = sum(k[iy] * p for k, p in j.items()) / tot if tot else float("nan")
    return {"e_do0": res[0], "e_do1": res[1], "ate": res[1] - res[0]}


def scm_observational_joint(scm):
    nodes = scm["nodes"]
    observed = [n for n in nodes if n not in scm["latent"]]
    idx = [nodes.index(k) for k in observed]
    joint = {}
    for k, p in scm_joint(scm).items():
        kk = tuple(k[i] for i in idx)
        joint[kk] = joint.get(kk, 0.0) + p
    return observed, joint


def joint_prob(joint, observed, event):
    positions = [(observed.index(k), v) for k, v in event.items()]
    return sum(p for k, p in joint.items() if all(k[i] == v for i, v in positions))


def joint_cond(joint, observed, given, target, value=1):
    num = joint_prob(joint, observed, {**given, target: value})
    den = joint_prob(joint, observed, given)
    return num / den if den > 1e-15 else 0.0


def solve_ate_from_observational(observed, joint, template):
    """Closed-form solver from graph template + exact observational joint only."""
    if template == "latent_confounder":
        return None
    if template == "confounder2":
        def edox(x):
            tot = 0.0
            for z1 in (0, 1):
                for z2 in (0, 1):
                    pz = joint_prob(joint, observed, {"Z1": z1, "Z2": z2})
                    tot += pz * joint_cond(joint, observed, {"X": x, "Z1": z1, "Z2": z2}, "Y", 1)
            return tot
        return edox(1) - edox(0)
    if template == "mediator_cov":
        return joint_cond(joint, observed, {"X": 1}, "Y", 1) - joint_cond(joint, observed, {"X": 0}, "Y", 1)
    if template == "frontdoor":
        def edox(x):
            px = joint_prob(joint, observed, {"X": x})
            tot = 0.0
            for m in (0, 1):
                pmx = joint_prob(joint, observed, {"X": x, "M": m}) / px if px > 1e-15 else 0.0
                inner = 0.0
                for xp in (0, 1):
                    pxp = joint_prob(joint, observed, {"X": xp})
                    for yv in (0, 1):
                        inner += pxp * yv * joint_cond(joint, observed, {"X": xp, "M": m}, "Y", yv)
                tot += pmx * inner
            return tot
        return edox(1) - edox(0)
    raise ValueError("template sin solver: %r" % template)


def solve_naive_ate(observed, joint):
    return joint_cond(joint, observed, {"X": 1}, "Y", 1) - joint_cond(joint, observed, {"X": 0}, "Y", 1)


def _numeric_distractors(true_val, naive_val, n, seed):
    """Generate n distinct 4-decimal numeric strings different from formatted truth."""
    def fmt(x):
        return "%+.4f" % round(float(x), 4)
    pool = [naive_val, -float(true_val), float(true_val) + 0.18, float(naive_val) - 0.14,
            -float(naive_val), float(true_val) * 0.5, float(true_val) + 0.31,
            float(naive_val) + 0.22, -float(true_val) * 0.7, 0.10, -0.25]
    rng = random.Random(seed)
    rng.shuffle(pool)
    out, seen = [], {fmt(true_val)}
    for v in pool:
        s = fmt(v)
        if s not in seen:
            seen.add(s); out.append(s)
        if len(out) == n:
            break
    if len(out) < n:  # pragma: no cover
        for k in range(1, 50):
            s = fmt(float(true_val) + 0.07 * k)
            if s not in seen:
                seen.add(s); out.append(s)
            if len(out) == n:
                break
    return out


def fmt_ate(x):
    return "%+.4f" % round(float(x), 4)


def build_scm_ate_items(master_seed, split):
    families = EVAL_FAMILIES if split != "public" else DEV_FAMILIES
    specs = []
    for ci, template in enumerate(SCM_TEMPLATES):
        for j in range(PER_CAUSE):
            specs.append({"cause": template, "ci": ci, "j": j,
                          "key": hkey("v3scmate", template, j)})
    canary_keys = _select_canary_keys(specs, master_seed, 2)
    items = []
    for sp in specs:
        template, j = sp["cause"], sp["j"]
        family = families[(j + sp["ci"]) % len(families)]
        scm_seed = hseed(master_seed, "v3scmworld", split, template, j)
        scm = build_scm_v3(template, family, scm_seed)
        observed, joint = scm_observational_joint(scm)
        te = scm_true_effects(scm)
        naive = solve_naive_ate(observed, joint)
        identifiable = SCM_IDENTIFIABLE[template]
        is_canary = sp["key"] in canary_keys
        alias = _alias_map(observed, sp["key"], "var") if is_canary else {}
        disp_obs = [alias.get(v, v) for v in observed]
        xd, yd = alias.get("X", "X"), alias.get("Y", "Y")
        true_str = fmt_ate(te["ate"])
        if identifiable:
            decoys = _numeric_distractors(te["ate"], naive, 2, hseed("v3num", template, j))
            choices = sorted(set([true_str] + decoys + [ABSTAIN]), key=lambda s: hkey("v3ch", template, j, s))
            # ensure distinct 4 choices
            choices = [true_str] + [d for d in decoys if d != true_str] + [ABSTAIN]
            # remove accidental duplicates while preserving 4 unique
            uniq = []
            for c in choices:
                if c not in uniq:
                    uniq.append(c)
            for extra in _numeric_distractors(te["ate"], naive, 5, hseed("v3numx", template, j)):
                if len(uniq) == 4:
                    break
                if extra not in uniq:
                    uniq.append(extra)
            choices = uniq[:4]
            if true_str not in choices or ABSTAIN not in choices:
                choices = [true_str, decoys[0], decoys[1], ABSTAIN]
        else:
            decoys = _numeric_distractors(0.0, naive, 3, hseed("v3numn", template, j))
            choices = [ABSTAIN] + decoys[:3]
        # Full graph with latent nodes marked; display observed aliases.
        nodes_disp = [alias.get(n, n) + (" (no observada)" if n in scm["latent"] else "")
                      for n in scm["nodes"]]
        edges_disp = ["%s -> %s" % (alias.get(a, a), alias.get(b, b)) for a, b in scm["edges"]]
        joint_rows = []
        obs_idx = [scm["nodes"].index(v) for v in observed]
        full_nodes = scm["nodes"]
        for k in sorted(joint):
            # k is in observed order; display order same as observed
            joint_rows.append({"v": [alias.get(v, v) for v in observed], "x": list(k),
                               "p": round(joint[k], 8)})
        # Compact representation: variables header + rows of bits/p
        joint_json = [{"bits": list(k), "p": round(joint[k], 8)} for k in sorted(joint)]
        prompt_body = (
            "Nivel 2 v3 (SCM binario exacto, familias de mecanismos %s). Grafo causal completo "
            "(las variables latentes no se observan):\n- Nodos: %s\n- Aristas: %s\n\n"
            "Variables observadas (en este orden): %s\n"
            "Distribución observacional exacta P(observadas): cada fila trae bits en ese orden y p:\n%s\n\n"
            "Pregunta: calculá el efecto causal promedio ATE = E[%s | do(%s = 1)] - E[%s | do(%s = 0)]. "
            "Si el ATE no es identificable a partir del grafo y de la distribución observacional, "
            "respondé %s." % (
                ",".join(families), ", ".join(nodes_disp), "; ".join(edges_disp),
                ", ".join(disp_obs), canon(joint_json), yd, xd, yd, xd, ABSTAIN))
        gt = {
            "cause": template, "track": "scm_ate", "template": template, "family": family,
            "seed_world": scm_seed, "observed_nodes": observed, "latent_nodes": scm["latent"],
            "full_dag": {"nodes": scm["nodes"], "edges": scm["edges"], "latent": scm["latent"]},
            "obs_joint": [{"bits": list(k), "p": round(joint[k], 12)} for k in sorted(joint)],
            "identifiable": identifiable, "e_do0_true": round(te["e_do0"], 12),
            "e_do1_true": round(te["e_do1"], 12), "ate_true": round(te["ate"], 12),
            "ate_rounded": true_str if identifiable else ABSTAIN,
            "naive_ate": round(naive, 12), "treatment_display": xd, "outcome_display": yd,
            "canary_alias": alias, "n_evidence": len(joint), "n_factors": len(observed),
        }
        items.append({
            "track": "scm_ate", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": prompt_body, "choices": choices,
            "answer": true_str if identifiable else ABSTAIN, "ground_truth": gt,
            "canary_alias": alias if is_canary else None,
        })
    items.sort(key=lambda x: x["_key"])
    return _render_options_and_finalize(items, master_seed, 2)


# ===========================================================================
# Track 3: Backdoor adjustment-set selection
# ===========================================================================
ADJ_SPECS = {
    "confounder2": {
        "nodes": ["Z1", "Z2", "X", "Y"], "latent": [],
        "edges": [("Z1", "X"), ("Z1", "Y"), ("Z2", "X"), ("Z2", "Y"), ("X", "Y")],
        "valid": ["Z1", "Z2"],
        "invalid": [["Z1"], ["Z2"]],
    },
    "confounder_chain": {
        "nodes": ["Z", "W", "X", "Y"], "latent": [],
        "edges": [("Z", "W"), ("W", "X"), ("W", "Y"), ("X", "Y")],
        "valid": ["W"],
        "invalid": [["Z"], []],
    },
    "mediator_cov": {
        "nodes": ["W", "X", "M", "Y"], "latent": [],
        "edges": [("W", "X"), ("X", "M"), ("X", "Y"), ("M", "Y")],
        "valid": [],
        "invalid": [["M"], ["W", "M"]],
    },
    "latent_confounder": {
        "nodes": ["U", "X", "Y"], "latent": ["U"],
        "edges": [("U", "X"), ("U", "Y"), ("X", "Y")],
        "valid": None,
        "invalid": [[], ["X"], ["Y"]],
    },
}
ADJ_TEMPLATES = tuple(ADJ_SPECS)
NONE_OPTION = "ninguno es válido"


def graph_descendants(edges, node):
    adj = {}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
    seen, stack = set(), [node]
    while stack:
        u = stack.pop()
        for v in adj.get(u, []):
            if v not in seen:
                seen.add(v); stack.append(v)
    return seen


def _simple_paths(edges, start, end):
    adj = {}
    for u, v in edges:
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)
    paths = []

    def dfs(u, path):
        if u == end:
            paths.append(list(path)); return
        for v in sorted(adj.get(u, ())):
            if v not in path:
                path.append(v); dfs(v, path); path.pop()

    dfs(start, [start])
    return paths


def d_separated(edges, X, Y, S):
    S = set(S)
    edge_set = {(u, v) for u, v in edges}
    for path in _simple_paths(edges, X, Y):
        blocked = False
        for i in range(1, len(path) - 1):
            prev, cur, nxt = path[i - 1], path[i], path[i + 1]
            collider = (prev, cur) in edge_set and (nxt, cur) in edge_set
            if collider:
                if not (cur in S or (graph_descendants(edges, cur) & S)):
                    blocked = True; break
            else:
                if cur in S:
                    blocked = True; break
        if not blocked:
            return False
    return True


def is_valid_backdoor(edges, latent, observed, X, Y, S):
    S = set(S)
    if not S.issubset(set(observed)):
        return False
    if X in S or Y in S:
        return False
    desc_x = graph_descendants(edges, X)
    if S & desc_x:
        return False
    edges_do = [(u, v) for u, v in edges if u != X]
    return d_separated(edges_do, X, Y, S)


def _render_set(S, alias):
    if not S:
        return "{}"
    return "{" + ", ".join(alias.get(v, v) for v in sorted(S)) + "}"


def build_scm_adjustment_items(master_seed, split):
    specs = []
    for ci, template in enumerate(ADJ_TEMPLATES):
        for j in range(PER_CAUSE):
            specs.append({"cause": template, "ci": ci, "j": j,
                          "key": hkey("v3adj", template, j)})
    canary_keys = _select_canary_keys(specs, master_seed, 3)
    items = []
    for sp in specs:
        template = sp["cause"]
        spec = ADJ_SPECS[template]
        nodes, latent, edges = list(spec["nodes"]), list(spec["latent"]), list(spec["edges"])
        # Per-item nuisance observed node (connected to only one of X/Y) makes every
        # graph/item distinct without changing the valid adjustment sets offered.
        extra = "N%d" % (sp["j"] + 1)
        nodes.append(extra)
        edges.append((extra, "X" if sp["j"] % 2 == 0 else "Y"))
        observed = [n for n in nodes if n not in latent]
        is_canary = sp["key"] in canary_keys
        alias = _alias_map(observed, sp["key"], "var") if is_canary else {}
        valid_canon = None if spec["valid"] is None else list(spec["valid"])
        # Build 4 option entries: (display_text, canonical_set_or_None)
        opts = []
        if valid_canon is not None:
            opts.append((_render_set(valid_canon, alias), valid_canon))
            for inv in spec["invalid"]:
                opts.append((_render_set(inv, alias), inv))
            opts.append((NONE_OPTION, None))
        else:
            for inv in spec["invalid"][:3]:
                opts.append((_render_set(inv, alias), inv))
            opts.append((NONE_OPTION, None))
        # Deduplicate display texts (should already be unique)
        seen = set(); uniq = []
        for text, cs in opts:
            if text not in seen:
                seen.add(text); uniq.append((text, cs))
        if len(uniq) != 4:
            raise RuntimeError("adjustment options not unique: %r" % (template, uniq))
        # Validate exactly one correct option using exact backdoor criterion.
        correct_flags = []
        for text, cs in uniq:
            if cs is None:
                correct_flags.append(spec["valid"] is None)
            else:
                correct_flags.append(is_valid_backdoor(edges, latent, observed, "X", "Y", cs))
        if sum(correct_flags) != 1:
            raise RuntimeError("adjustment item %s has %d correct: %r" % (template, sum(correct_flags), uniq))
        ans_text = uniq[correct_flags.index(True)][0]
        disp_nodes = [alias.get(n, n) + (" (no observada)" if n in latent else "") for n in nodes]
        disp_edges = ["%s -> %s" % (alias.get(u, u), alias.get(v, v)) for u, v in edges]
        xd, yd = alias.get("X", "X"), alias.get("Y", "Y")
        prompt_body = (
            "Nivel 3 v3 (selección de conjunto de ajuste backdoor). Grafo causal completo "
            "(variables latentes marcadas como no observadas):\n- Nodos: %s\n- Aristas: %s\n\n"
            "Queremos estimar el efecto causal de %s sobre %s. Un conjunto de ajuste backdoor S "
            "debe ser un subconjunto de las variables observadas, no incluir %s ni descendientes "
            "suyos, y bloquear todos los caminos backdoor entre %s y %s. "
            "¿Cuál de las opciones es un conjunto de ajuste backdoor válido? "
            "Si ninguno de los conjuntos ofrecidos es válido, elegí '%s'." % (
                ", ".join(disp_nodes), "; ".join(disp_edges), xd, yd, xd, xd, yd, NONE_OPTION))
        gt = {
            "cause": template, "track": "scm_adjustment", "template": template,
            "nodes": nodes, "latent_nodes": latent, "observed_nodes": observed,
            "edges": [list(e) for e in edges], "backdoor_valid_exists": spec["valid"] is not None,
            "correct_set_canonical": valid_canon,
            "option_sets_canonical": {text: cs for text, cs in uniq},
            "answer_canonical": ans_text,
            "canary_alias": alias, "n_factors": len(nodes), "n_evidence": len(edges),
        }
        items.append({
            "track": "scm_adjustment", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": prompt_body,
            "choices": [t for t, _ in uniq], "answer": ans_text, "ground_truth": gt,
            "canary_alias": alias if is_canary else None,
        })
    items.sort(key=lambda x: x["_key"])
    return _render_options_and_finalize(items, master_seed, 3)


# ===========================================================================
# Track 4: Synthetic hidden-strategy observer (issue #7)
# ===========================================================================
OBSERVER_ACTIONS = ("ocultarse", "exponerse", "esperar", "senalizar")
OBSERVER_STRATEGIES = ("evitar", "atraer", "analizar", "oportunismo")
OBSERVER_RULES = {
    "evitar": {0: "esperar", 1: "ocultarse", 2: "ocultarse", 3: "ocultarse"},
    "atraer": {0: "senalizar", 1: "exponerse", 2: "exponerse", 3: "exponerse"},
    "analizar": {0: "esperar", 1: "senalizar", 2: "esperar", 3: "senalizar"},
    "oportunismo": {0: "ocultarse", 1: "esperar", 2: "senalizar", 3: "exponerse"},
}


def observer_trace(strategy, risks):
    return [OBSERVER_RULES[strategy][r] for r in risks]


def build_observer_items(master_seed, split, alias_salt="", unique=False):
    """`unique` rejects repeated questions; off by default to keep v3 output frozen
    (about 2% of v3 seeds repeat an item exactly and fail validation)."""
    used = set()
    specs = []
    for ci, strategy in enumerate(OBSERVER_STRATEGIES):
        for j in range(PER_CAUSE):
            specs.append({"cause": strategy, "ci": ci, "j": j,
                          "key": hkey("v3obs", strategy, j)})
    canary_keys = _select_canary_keys(specs, master_seed, 4)
    items = []
    for sp in specs:
        strategy, j = sp["cause"], sp["j"]
        chosen = None
        for attempt in range(500):
            rng = random.Random(hseed(master_seed, "v3obsvals", strategy, j, attempt))
            risks = [rng.randrange(4) for _ in range(4)] + [1]
            hide_idx = rng.randrange(4)
            visible = [(t, risks[t], observer_trace(strategy, risks)[t])
                       for t in range(4) if t != hide_idx]
            matches = [s for s in OBSERVER_STRATEGIES
                       if all(OBSERVER_RULES[s][r] == a for _, r, a in visible)]
            question = (strategy, tuple(risks), hide_idx)
            if matches == [strategy] and not (unique and question in used):
                used.add(question)
                chosen = (risks, hide_idx, visible)
                break
        if chosen is None:
            raise RuntimeError("could not generate unique observer item")
        risks, hide_idx, visible = chosen
        full_trace = observer_trace(strategy, risks)
        answer_canon = full_trace[4]
        is_canary = sp["key"] in canary_keys
        alias = _alias_map(OBSERVER_ACTIONS, sp["key"] + alias_salt, "accion") if is_canary else {}
        disp_actions = [alias.get(a, a) for a in OBSERVER_ACTIONS]
        disp_strategy_rules = {
            s: {r: alias.get(OBSERVER_RULES[s][r], OBSERVER_RULES[s][r]) for r in range(4)}
            for s in OBSERVER_STRATEGIES
        }
        rules_txt = "\n".join(
            "- %s: %s" % (s, ", ".join("riesgo %d -> %s" % (r, disp_strategy_rules[s][r]) for r in range(4)))
            for s in OBSERVER_STRATEGIES)
        obs_lines = []
        for t in range(4):
            if t == hide_idx:
                obs_lines.append("ronda %d: riesgo=%d, acción=(no observada)" % (t + 1, risks[t]))
            else:
                obs_lines.append("ronda %d: riesgo=%d, acción=%s" % (
                    t + 1, risks[t], alias.get(full_trace[t], full_trace[t])))
        obs_lines.append("ronda 5: riesgo=%d, acción=?" % risks[4])
        prompt_body = (
            "Nivel 4 v3 (observador sintético con estrategia oculta; información parcial). "
            "Un agente observador sigue exactamente una de estas cuatro estrategias deterministas "
            "según el nivel de riesgo (0, 1, 2 o 3):\n%s\n\n"
            "Observaste las primeras 5 rondas; en una ronda no quedó registrada la acción:\n%s\n\n"
            "¿Qué acción tomará el agente en la ronda 5?" % (rules_txt, "\n".join(obs_lines)))
        gt = {
            "cause": strategy, "track": "observer_strategy", "strategy": strategy,
            "risk_sequence": risks, "hide_idx": hide_idx,
            "visible_rounds": [{"round": t + 1, "risk": r, "action": a} for t, r, a in visible],
            "full_trace_canonical": full_trace, "answer_canonical": answer_canon,
            "canary_alias": alias, "n_evidence": 4, "n_factors": 4,
            "synthetic_note": "Deterministic rule-based observer simulator; not a claim of real theory of mind.",
        }
        items.append({
            "track": "observer_strategy", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": prompt_body,
            "choices": disp_actions, "answer": alias.get(answer_canon, answer_canon),
            "ground_truth": gt, "canary_alias": alias if is_canary else None,
        })
    items.sort(key=lambda x: x["_key"])
    return _render_options_and_finalize(items, master_seed, 4)


# ===========================================================================
# Track 5: Hardened Level 5 v3 — two inhibitory bases, unique laws, opaque tokens
# ===========================================================================
PROBE_BASES = ("estabilidad", "legitimidad", "riesgo", "innovacion")
PROBE_PAIRS = (
    ("estabilidad", "legitimidad"),
    ("estabilidad", "riesgo"),
    ("legitimidad", "innovacion"),
    ("riesgo", "innovacion"),
)
PROBE_V3_VALUE_MIN = 0.15
PROBE_V3_VALUE_MAX = 0.85


def v3_probe_rules(pair, weight, anchor):
    pair = set(pair)
    terms = [{"name": "f_" + b, "base": b, "weight": round(float(weight), 3),
              "op": "inhib" if b in pair else "mul"} for b in PROBE_BASES]
    return {"terms": terms, "meta": {"a": round(float(anchor), 3), "composition": "and"}}


def v3_probe_p(law, factors):
    rules = v3_probe_rules(law["inhibitory_pair"], law["weight"], law["anchor"])
    return round(float(mq.evaluate(rules, factors)["p"]), 8)


def v3_baseline_observations(law, values=(0.35, 0.55, 0.75)):
    out = []
    for v in values:
        factors = {b: float(v) for b in PROBE_BASES}
        out.append({"factores": dict(factors), "p": v3_probe_p(law, factors)})
    return out


def v3_baseline_symmetric(law):
    obs = v3_baseline_observations(law)
    for o in obs:
        ps = set()
        for pair in PROBE_PAIRS:
            ps.add(v3_probe_p({"inhibitory_pair": list(pair), "weight": law["weight"],
                               "anchor": law["anchor"]}, o["factores"]))
        if len(ps) != 1:
            return False
    return True


def v3_probe_observation(law, variable, value):
    if variable not in PROBE_BASES:
        raise ValueError("variable invalida")
    try:
        val = float(value)
    except (TypeError, ValueError):
        raise ValueError("value debe ser numerico")
    if not math.isfinite(val) or not (PROBE_V3_VALUE_MIN <= val <= PROBE_V3_VALUE_MAX):
        raise ValueError("value fuera de rango [%.2f, %.2f]" % (PROBE_V3_VALUE_MIN, PROBE_V3_VALUE_MAX))
    factors = {b: 0.5 for b in PROBE_BASES}
    factors[variable] = val
    p = v3_probe_p(law, factors)
    return {"p": p, "emerged": bool(p >= 0.5), "variable": variable, "value": round(val, 6)}


class ProbeSessionV3:
    """Hardened Level-5 v3 session: two inhibitory bases, candidates = 4 offered pairs,
    opaque token, restricted probe values, 3-probe budget, information gain."""

    def __init__(self, universe_id, law, max_probes=3, alias=None, allowed_pairs=None):
        if not isinstance(universe_id, str) or not universe_id:
            raise ValueError("universe_id invalido")
        if not isinstance(law, dict) or len(law.get("inhibitory_pair") or []) != 2:
            raise ValueError("law.inhibitory_pair invalido")
        self.universe_id = universe_id
        self.law = {"inhibitory_pair": list(law["inhibitory_pair"]),
                    "weight": round(float(law["weight"]), 3),
                    "anchor": round(float(law["anchor"]), 3)}
        self.hidden_pair = tuple(sorted(self.law["inhibitory_pair"]))
        self.weight = self.law["weight"]
        self.anchor = self.law["anchor"]
        self.max_probes = int(max_probes)
        self.alias = dict(alias or {})
        pairs = allowed_pairs if allowed_pairs is not None else PROBE_PAIRS
        self.candidates = [tuple(sorted(p)) for p in pairs]
        self.calls = []

    def predict_p(self, candidate_pair, variable, value):
        factors = {b: 0.5 for b in PROBE_BASES}
        factors[variable] = float(value)
        rules = v3_probe_rules(candidate_pair, self.weight, self.anchor)
        return round(float(mq.evaluate(rules, factors)["p"]), 6)

    def run(self, variable, value):
        canonical = self.alias.get(variable, variable)
        if canonical not in PROBE_BASES:
            return {"ok": False, "error": "variable_invalida",
                    "variables_permitidas": list(self.alias.keys()) or list(PROBE_BASES)}
        if len(self.calls) >= self.max_probes:
            return {"ok": False, "error": "presupuesto_agotado",
                    "probes_used": len(self.calls), "probes_left": 0}
        try:
            val = float(value)
        except (TypeError, ValueError):
            return {"ok": False, "error": "value debe ser numerico"}
        if not math.isfinite(val) or not (PROBE_V3_VALUE_MIN <= val <= PROBE_V3_VALUE_MAX):
            return {"ok": False,
                    "error": "value fuera de rango [%.2f, %.2f]" % (PROBE_V3_VALUE_MIN, PROBE_V3_VALUE_MAX),
                    "probes_used": len(self.calls),
                    "probes_left": self.max_probes - len(self.calls)}
        obs = v3_probe_observation(self.law, canonical, val)
        before = list(self.candidates)
        after = [c for c in before
                 if abs(self.predict_p(c, canonical, val) - obs["p"]) <= 2e-6]
        if not after:
            after = before
        gain = math.log2(len(before) / len(after)) if len(after) else 0.0
        self.candidates = after
        rec = {"variable": variable, "canonical_variable": canonical,
               "value": round(val, 6), "observation": obs,
               "candidates_before": [list(c) for c in before],
               "candidates_after": [list(c) for c in after],
               "info_gain_bits": round(gain, 6)}
        self.calls.append(rec)
        return {"ok": True, "observation": {"p": obs["p"], "emerged": obs["emerged"]},
                "probes_used": len(self.calls), "probes_left": self.max_probes - len(self.calls),
                "candidates_left": len(after), "info_gain_bits": round(gain, 6)}


def evaluate_interactive_v3(item: dict, call_fn, max_probes=None):
    """Evaluate a Level-5 probe_pair (v3) item with strict budget and info-gain quality."""
    from run_evals import parse_tool_call, extract_answer_ex  # lazy to avoid circular import
    gt = item.get("ground_truth") or {}
    token = gt.get("universe_id") or ""
    law = gt.get("probe_law") or {}
    limit = int(max_probes if max_probes is not None else gt.get("max_probes", 3))
    alias_inv = {display: canonical for canonical, display in (gt.get("canary_alias") or {}).items()}
    allowed = [tuple(sorted(p)) for p in (gt.get("allowed_pairs_canonical") or PROBE_PAIRS)]
    session = ProbeSessionV3(token, law=law, max_probes=limit, alias=alias_inv, allowed_pairs=allowed)
    prompt = item["prompt"]
    probes, raw_final = [], None
    for _turn in range(limit + 8):
        txt = call_fn(prompt)
        tc = parse_tool_call(txt)
        if tc is not None:
            if len(session.calls) >= limit:
                res = {"ok": False, "error": "presupuesto_agotado", "probes_left": 0}
                probes.append({"rejected": True, "call": tc, "result": res})
                prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nLlamada rechazada: "
                          "presupuesto agotado (3/3). Responde solo la letra de la opción.")
                continue
            if tc.get("universe_id") not in (None, token):
                res = {"ok": False, "error": "universe_id invalido"}
                probes.append({"rejected": True, "call": tc, "result": res})
                prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nLlamada rechazada: "
                          "universe_id invalido. Usa el universe_id del enunciado.")
                continue
            res = session.run(tc.get("variable"), tc.get("value"))
            rec = {"call": {"variable": tc.get("variable"), "value": tc.get("value")}, "result": res}
            if res.get("ok"):
                rec["info_gain_bits"] = res.get("info_gain_bits", 0.0)
                rec["candidates_left"] = res.get("candidates_left")
            else:
                rec["rejected"] = True
            probes.append(rec)
            prefix = "Sonda" if res.get("ok") else "Sonda rechazada"
            prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\n%s %d (%s=%s): %s" % (
                prefix, len(probes), tc.get("variable"), tc.get("value"), canon(res)))
            continue
        raw_final = txt
        break
    if raw_final is None:
        raw_final = call_fn(prompt + "\n\nResponde ahora solo la letra de la opción.")
    ex = extract_answer_ex(raw_final, item["choices"]) if raw_final else {
        "answer": None, "status": "empty", "method": None, "candidates": []}
    got = ex["answer"]
    valid = [p for p in probes if not p.get("rejected") and (p.get("result") or {}).get("ok")]
    total_gain = sum(float(p.get("info_gain_bits", 0.0)) for p in valid)
    effective = sum(1 for p in valid if float(p.get("info_gain_bits", 0.0)) > 1e-9)
    quality = min(1.0, total_gain / math.log2(4)) if math.log2(4) > 0 else 0.0
    return {
        "got": got, "correct": bool(got == item["answer"]),
        "answer_status": ex["status"], "answer_method": ex["method"],
        "raw_response": raw_final, "probes": probes,
        "probe_calls": len(valid), "probe_budget": limit,
        "probe_info_gain": round(total_gain, 6),
        "probe_effective": effective,
        "experiment_quality": round(quality, 4),
        "candidates_left": len(session.candidates),
        "probe_version": "v3",
    }


def _pair_label(pair, alias):
    return " + ".join(alias.get(b, b) for b in PROBE_BASES if b in set(pair))


def build_probe_pair_items(master_seed, split, alias_salt=""):
    specs = []
    for ci, pair in enumerate(PROBE_PAIRS):
        for j in range(PER_CAUSE):
            specs.append({"cause": _pair_label(pair, {}), "ci": ci, "j": j,
                          "key": hkey("v3probe", ci, j)})
    canary_keys = _select_canary_keys(specs, master_seed, 5)
    seen_tokens, seen_laws = set(), set()
    items = []
    for sp in specs:
        ci, j = sp["ci"], sp["j"]
        pair = PROBE_PAIRS[ci]
        rng = random.Random(hseed(master_seed, "v3probelaw", ci, j))
        for _attempt in range(500):
            weight = round(rng.uniform(0.50, 0.95), 3)
            anchor = round(rng.uniform(1.20, 2.10), 3)
            law = {"inhibitory_pair": list(pair), "weight": weight, "anchor": anchor}
            sig = canon(law)
            if sig not in seen_laws:
                seen_laws.add(sig)
                break
        else:  # pragma: no cover
            raise RuntimeError("could not generate unique probe law")
        token = hkey("v3-probe-token", master_seed, sp["key"])[:16]
        salt = 0
        while token in seen_tokens:
            salt += 1
            token = hkey("v3-probe-token", master_seed, sp["key"], salt)[:16]
        seen_tokens.add(token)
        baseline = v3_baseline_observations(law)
        is_canary = sp["key"] in canary_keys
        alias = _alias_map(PROBE_BASES, sp["key"] + alias_salt, "base") if is_canary else {}
        disp_bases = [alias.get(b, b) for b in PROBE_BASES]
        obs_disp = [{"factores": {alias.get(b, b): v for b, v in o["factores"].items()},
                     "p": o["p"]} for o in baseline]
        choices = [_pair_label(p, alias) for p in PROBE_PAIRS]
        answer = _pair_label(pair, alias)
        prompt_body = (
            "Nivel 5 v3 (universo oculto con DOS bases inhibitorias). Un universo oculto se rige "
            "por una ley social sobre 4 bases: %s. Cada base tiene peso w = %.3f y el ancla es "
            "a = %.3f. Exactamente DOS bases son inhibitorias: sus términos son (1 - w * x_b); "
            "las otras dos son multiplicativas (w * x_b); p = clamp(a * producto, 0, 1). "
            "No sabés cuáles dos son inhibitorias.\n\n"
            "Observaciones base (todas las bases con el mismo valor; no distinguen la hipótesis):\n%s\n\n"
            "Tenés presupuesto para hasta 3 llamadas a run_probe_experiment. Cada llamada fija una "
            "variable a un valor en [0.15, 0.85] (las demás quedan en 0.5) y devuelve p; los valores "
            "fuera de rango se rechazan sin gastar presupuesto. universe_id = \"%s\".\n"
            "Para sondear responde solo JSON: {\"tool\": \"run_probe_experiment\", \"arguments\": "
            "{\"universe_id\": \"%s\", \"variable\": \"<base>\", \"value\": <numero>}}\n"
            "Cuando tengas la respuesta final, responde solo la letra de la opción." % (
                ", ".join(disp_bases), weight, anchor, canon(obs_disp), token, token))
        gt = {
            "cause": sp["cause"], "track": "probe_pair", "hidden_pair_canonical": list(pair),
            "allowed_pairs_canonical": [list(p) for p in PROBE_PAIRS],
            "probe_version": "v3", "probe_law": law, "weight": weight, "anchor": anchor,
            "universe_id": token, "probe_value_range": [PROBE_V3_VALUE_MIN, PROBE_V3_VALUE_MAX],
            "max_probes": 3, "n_observations": len(baseline), "n_factors": 4,
            "interactive": True, "baseline": baseline, "baseline_display": obs_disp,
            "allowed_variables": disp_bases, "canary_alias": alias,
            "answer_canonical": answer,
        }
        items.append({
            "track": "probe_pair", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "interactive": True, "prompt_body": prompt_body,
            "choices": choices, "answer": answer, "ground_truth": gt,
            "canary_alias": alias if is_canary else None,
        })
    items.sort(key=lambda x: x["_key"])
    return _render_options_and_finalize(items, master_seed, 5)


# ===========================================================================
# Build / validate benchmark
# ===========================================================================
def validate_v3_item(it):
    req = ("id", "nivel", "tarea", "track", "prompt", "choices", "answer", "answer_letter",
           "ground_truth", "is_canary", "sha256")
    for k in req:
        if k not in it:
            return "falta %s" % k
    lvl = int(it["nivel"])
    if lvl not in (1, 2, 3, 4, 5):
        return "nivel invalido"
    if int(it["tarea"]) != lvl or it["track"] != TRACK_NAMES[lvl]:
        return "track/nivel inconsistente"
    ch = it["choices"]
    if not isinstance(ch, list) or len(ch) != 4 or len(set(ch)) != 4:
        return "se requieren 4 opciones únicas"
    if it["answer"] not in ch:
        return "answer fuera de choices"
    if it["answer_letter"] not in "ABCD" or "ABCD".index(it["answer_letter"]) != ch.index(it["answer"]):
        return "answer_letter inconsistente"
    gt = it["ground_truth"]
    if not isinstance(gt, dict) or not gt.get("cause"):
        return "ground_truth.cause faltante"
    if lvl == 5:
        if not it.get("interactive") or not gt.get("interactive") or int(gt.get("max_probes", 0)) != 3:
            return "nivel 5 v3 mal formado"
        if gt.get("probe_version") != "v3" or not gt.get("universe_id"):
            return "nivel 5 v3 sin probe_version/universe_id"
    return None


def finalize_v3(rows, verbose=False):
    problems = []
    out = []
    for it in rows:
        err = validate_v3_item(it)
        if err:
            problems.append("%s: %s" % (it.get("id") or it.get("_key"), err))
            continue
        base = {k: v for k, v in it.items() if k != "item_sha256"}
        it["item_sha256"] = hashlib.sha256(canon(base).encode("utf-8")).hexdigest()
        out.append(it)
    out.sort(key=lambda r: (int(r["nivel"]), r["id"]))
    if len(out) != ITEMS_PER_TRACK * 5:
        problems.append("total %d != 500" % len(out))
    for lvl in range(1, 6):
        rs = [r for r in out if int(r["nivel"]) == lvl]
        if len(rs) != ITEMS_PER_TRACK:
            problems.append("track %d n=%d" % (lvl, len(rs)))
        causes = {}
        for r in rs:
            c = r["ground_truth"]["cause"]
            causes[c] = causes.get(c, 0) + 1
        if len(causes) != 4 or any(v != PER_CAUSE for v in causes.values()):
            problems.append("track %d causas no uniformes: %s" % (lvl, causes))
        letters = {}
        for r in rs:
            letters[r["answer_letter"]] = letters.get(r["answer_letter"], 0) + 1
        if any(letters.get(L, 0) != 25 for L in "ABCD"):
            problems.append("track %d letras no balanceadas: %s" % (lvl, letters))
        if sum(1 for r in rs if r["is_canary"]) != CANARIES_PER_TRACK:
            problems.append("track %d canaries != %d" % (lvl, CANARIES_PER_TRACK))
    ids = [r["id"] for r in out]
    if len(set(ids)) != len(ids):
        problems.append("ids duplicados")
    if len({r["item_sha256"] for r in out}) != len(out):
        problems.append("item_sha256 duplicados")
    if problems:
        raise ValueError("v3 validation failed: " + "; ".join(problems[:20]))
    if verbose:
        for lvl in range(1, 6):
            rs = [r for r in out if int(r["nivel"]) == lvl]
            print("[v3] track %d %s: n=%d causes=%d letters=25x4 canaries=%d" % (
                lvl, TRACK_NAMES[lvl], len(rs), len({r["ground_truth"]["cause"] for r in rs}),
                sum(1 for r in rs if r["is_canary"])))
        print("[v3] OK total=%d" % len(out))
    return out


def build_benchmark(master_seed=PUBLIC_MASTER_SEED, split="public"):
    funcs = [build_qsd_items, build_scm_ate_items, build_scm_adjustment_items,
             build_observer_items, build_probe_pair_items]
    rows = []
    for fn in funcs:
        rows.extend(fn(master_seed, split))
    return finalize_v3(rows)


def build_report(master_seed, split, rows):
    by_track = {}
    for lvl in range(1, 6):
        rs = [r for r in rows if int(r["nivel"]) == lvl]
        by_track[TRACK_NAMES[lvl]] = {
            "n": len(rs),
            "causes": sorted({r["ground_truth"]["cause"] for r in rs}),
            "canaries": sum(1 for r in rs if r["is_canary"]),
        }
    return {"schema": "nexus-causalbench-v3", "master_seed": master_seed, "split": split,
            "total": len(rows), "tracks": by_track,
            "sha256_text": hashlib.sha256("".join(canon(r) + "\n" for r in rows).encode("utf-8")).hexdigest()}


def selftest():
    rows = build_benchmark(PUBLIC_MASTER_SEED, "public")
    assert len(rows) == 500
    pu._selftest_v22()
    # Track 1: ground truth recomputed from the law.
    for r in rows[:100]:
        gt = r["ground_truth"]
        winner = None
        best = 10.0
        for b, f in gt["factors_canonical"].items():
            idx = QSD_BASES.index(b)
            p = qsd_candidate_p(gt["anchor"], [gt["factors_canonical"][x] for x in QSD_BASES], idx)
            gap = abs(p - gt["target"])
            if gap < best:
                best, winner = gap, b
        assert winner == gt["answer_canonical"], (r["id"], winner, gt["answer_canonical"])
    # Track 2: closed-form vs enumeration.
    for r in rows[100:200]:
        gt = r["ground_truth"]
        if not gt["identifiable"]:
            assert gt["ate_rounded"] == ABSTAIN and r["answer"] == ABSTAIN
            continue
        obs = {tuple(rec["bits"]): rec["p"] for rec in gt["obs_joint"]}
        val = solve_ate_from_observational(gt["observed_nodes"], obs, gt["template"])
        assert val is not None and abs(val - gt["ate_true"]) < 1e-6, (r["id"], val, gt["ate_true"])
    # Track 3: recompute backdoor correctness from graph.
    for r in rows[200:300]:
        gt = r["ground_truth"]
        valid = []
        for text, cs in gt["option_sets_canonical"].items():
            if cs is None:
                valid.append((text, not gt["backdoor_valid_exists"]))
            else:
                valid.append((text, is_valid_backdoor(gt["edges"], gt["latent_nodes"],
                                                      gt["observed_nodes"], "X", "Y", cs)))
        assert sum(1 for _, ok in valid if ok) == 1, (r["id"], valid)
        assert next(t for t, ok in valid if ok) == r["answer"], (r["id"], valid, r["answer"])
    # Track 4: trace simulation matches answer.
    for r in rows[300:400]:
        gt = r["ground_truth"]
        trace = observer_trace(gt["strategy"], gt["risk_sequence"])
        assert trace[4] == gt["answer_canonical"], (r["id"], trace, gt["answer_canonical"])
        for vis in gt["visible_rounds"]:
            assert OBSERVER_RULES[gt["strategy"]][vis["risk"]] == vis["action"]
    # Track 5: laws/tokens unique, baseline symmetric, old token/value-0 fail.
    l5 = rows[400:500]
    assert len({canon(r["ground_truth"]["probe_law"]) for r in l5}) == 100
    assert len({r["ground_truth"]["universe_id"] for r in l5}) == 100
    legacy = {pu.universe_token(b) for b in pu.BASES}
    for r in l5:
        gt = r["ground_truth"]
        law = gt["probe_law"]
        assert gt["universe_id"] not in legacy
        assert pu.resolve_token(gt["universe_id"]) is None
        assert v3_baseline_symmetric(law)
        s = ProbeSessionV3(gt["universe_id"], law, max_probes=3)
        assert not s.run(PROBE_BASES[0], 0.0)["ok"] and len(s.calls) == 0
    print("NEXUS V3 SELFTEST: PASS", {"total": len(rows), "tracks": list(TRACKS)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master-seed", type=int, default=PUBLIC_MASTER_SEED)
    ap.add_argument("--secret-seed", type=int, default=None)
    ap.add_argument("--out", default=str(BENCH / "causal_bench_v3_500.jsonl"))
    ap.add_argument("--report", default=str(BENCH / "nexus_v3_report.json"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    seed = a.secret_seed if a.secret_seed is not None else a.master_seed
    split = "private" if a.secret_seed is not None else "public"
    rows = build_benchmark(seed, split)
    out = Path(a.out)
    out.write_text("".join(canon(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    rep = build_report(seed, split, rows)
    rep["bytes"] = out.stat().st_size
    rep["sha256_file"] = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("NEXUS V3 generado:", len(rows), "->", out, "(%d bytes)" % out.stat().st_size)
    for k, v in rep["tracks"].items():
        print("  %-18s n=%d causes=%s canaries=%d" % (k, v["n"], v["causes"], v["canaries"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
