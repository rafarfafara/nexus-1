"""NEXUS-CausalBench v3.1: shortcut-hardened revision of v3.

An internal attack on v3 (2026-12-22) found three problems, all fixed here:

  1. scm_ate: plain association P(Y|X=1)-P(Y|X=0), rounded to the nearest offered
     number, scored 75/100. The biased value was almost never offered as an option.
  2. scm_adjustment: four fixed templates, each with its own option set, so the
     options alone gave the answer.
  3. Canary aliases did not depend on the master seed, so a private exam reused
     aliases whose answers could be read from public files.

Tracks 1, 4 and 5 keep the v3 construct (fresh items, seed-salted aliases).
Tracks 2 and 3 are rebuilt on random DAGs instead of templates:

  2 scm_ate         Identifiability is decided by the complete Tian/Shpitser
                    algorithm. The naive value is always offered. Causes:
                    sin_latentes, latente_backdoor, latente_sin_backdoor,
                    no_identificable.
  3 scm_adjustment  Every item offers {}, one 1-set, one 2-set and "none", so the
                    options have the same shape whatever the answer is.

`attack_report` runs the shortcut attacks; tests/verificar_nexus_v31.py bounds them.

Usage:
  python benchmark/nexus_v31.py --out benchmark/causal_bench_v3_1_500.jsonl --report benchmark/nexus_v31_report.json
  python benchmark/nexus_v31.py --attack
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

import numpy as np

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import causal_worlds as cw  # noqa: E402
import nexus_v3 as v3  # noqa: E402

PUBLIC_MASTER_SEED = 20261223
ABSTAIN = v3.ABSTAIN
NONE_OPTION = v3.NONE_OPTION
PER_CAUSE = v3.PER_CAUSE
ATE_CAUSES = ("sin_latentes", "latente_backdoor", "latente_sin_backdoor", "no_identificable")
ADJ_CAUSES = ("vacio", "un_nodo", "dos_nodos", "ninguno")
UNCONFOUNDED_PER_25 = 8   # naive is right here, so "never pick naive" is not a rule either
MIN_GAP = 0.03            # minimum distance between the truth and any other number
MIN_ATE = 0.04
ADJUST_ALL_OFFERED = 0.4  # how often the "adjust for everything" number is a distractor


# --------------------------------------------------------------------------
# Random DAGs. Latents are roots with exactly two observed children.
# --------------------------------------------------------------------------
def random_dag(rng, n_obs, n_latent, p_edge=0.42, max_parents=3):
    """Return (observed, latent, edges) with X an ancestor of Y, or None."""
    names = ["V%d" % i for i in range(1, n_obs - 1)]
    rng.shuffle(names)
    order = names + ["X", "Y"]
    rng.shuffle(order)
    if order.index("X") > order.index("Y"):
        i, j = order.index("X"), order.index("Y")
        order[i], order[j] = order[j], order[i]
    edges = [(a, b) for a, b in itertools.combinations(order, 2) if rng.random() < p_edge]
    latent = ["U%d" % i for i in range(1, n_latent + 1)]
    pairs = list(itertools.combinations(order, 2))
    rng.shuffle(pairs)
    for u, (a, b) in zip(latent, pairs):
        edges += [(u, a), (u, b)]
    indeg = collections.Counter(b for _, b in edges)
    touched = {n for e in edges for n in e}
    if max(indeg.values(), default=0) > max_parents or not set(order) <= touched:
        return None
    if "Y" not in v3.graph_descendants(edges, "X"):
        return None
    return order, latent, edges


def valid_backdoor_sets(observed, latent, edges):
    cov = sorted(n for n in observed if n not in ("X", "Y"))
    return [list(S) for k in range(len(cov) + 1) for S in itertools.combinations(cov, k)
            if v3.is_valid_backdoor(edges, latent, observed, "X", "Y", S)]


# --------------------------------------------------------------------------
# Complete identification of P(Y | do(X)) (Tian & Pearl 2002; Shpitser & Pearl 2006)
# --------------------------------------------------------------------------
def _ccomponents(nodes, bidirected):
    left, out = set(nodes), []
    while left:
        comp, stack = set(), [min(left)]
        while stack:
            u = stack.pop()
            if u in comp:
                continue
            comp.add(u)
            stack += [b if a == u else a for a, b in bidirected
                      if u in (a, b) and a in nodes and b in nodes]
        out.append(frozenset(comp))
        left -= comp
    return out


def _ancestors(targets, nodes, directed):
    anc, stack = set(targets), list(targets)
    while stack:
        v = stack.pop()
        for a, b in directed:
            if b == v and a in nodes and a not in anc:
                anc.add(a)
                stack.append(a)
    return frozenset(anc)


def identify_ate(observed, latent, edges, joint=None):
    """Return (identifiable, ate). `observed` must be in topological order.

    Uses only the graph and P(observed); `ate` is None without a joint table.
    """
    directed = [(a, b) for a, b in edges if a not in latent]
    bidir = [tuple(b for a, b in edges if a == u) for u in latent]
    n = len(observed)
    ix = {v: i for i, v in enumerate(observed)}
    P = np.full((2,) * n, 1.0 / 2 ** n)
    if joint is not None:
        for k, p in joint.items():
            P[k] = p

    def marg(Q, drop):
        axes = tuple(ix[v] for v in drop)
        return Q.sum(axis=axes, keepdims=True) if axes else Q

    def factor(Q, scope, comp):
        """Q[comp] from Q[scope], comp being a c-component of G[scope]."""
        seq = [v for v in observed if v in scope]
        out = np.ones((1,) * n)
        for i, v in enumerate(seq):
            if v in comp:
                out = out * marg(Q, seq[i + 1:]) / marg(Q, seq[i:])
        return out

    def identify(C, T, Q):
        A = _ancestors(C, T, directed)
        if A == C:
            return marg(Q, T - C)
        if A == T:
            return None
        QA = marg(Q, T - A)
        T2 = next(c for c in _ccomponents(A, bidir) if C <= c)
        return identify(C, T2, factor(QA, A, T2))

    full = frozenset(observed)
    D = _ancestors({"Y"}, full - {"X"}, directed)
    prod = np.ones((1,) * n)
    for Di in _ccomponents(D, bidir):
        S = next(c for c in _ccomponents(full, bidir) if Di <= c)
        q = identify(Di, S, factor(P, full, S))
        if q is None:
            return False, None
        prod = prod * q
    if joint is None:
        return True, None
    table = np.broadcast_to(marg(prod, D - {"Y"}), (2,) * n)

    def at(x):
        idx = [0] * n
        idx[ix["X"]], idx[ix["Y"]] = x, 1
        return float(table[tuple(idx)])
    return True, at(1) - at(0)


def adjusted_ate(observed, joint, S):
    """Adjustment formula over S. A biased number unless S is valid."""
    tot = 0.0
    for vals in itertools.product((0, 1), repeat=len(S)):
        z = dict(zip(S, vals))
        pz = v3.joint_prob(joint, observed, z)
        tot += pz * (v3.joint_cond(joint, observed, {**z, "X": 1}, "Y")
                     - v3.joint_cond(joint, observed, {**z, "X": 0}, "Y"))
    return tot


def build_scm(observed, latent, edges, family, seed):
    nodes = list(latent) + list(observed)
    parents = {n: [a for a, b in edges if b == n] for n in nodes}
    rng = random.Random(v3.hseed("nexus-v31-scm", seed, family))
    return {"family": family, "nodes": nodes, "latent": list(latent), "parents": parents,
            "params": {n: cw._draw_params(family, len(parents[n]), rng) for n in nodes},
            "edges": [list(e) for e in edges]}


# --------------------------------------------------------------------------
# Track 2
# --------------------------------------------------------------------------
def _ate_options(rng, truth, naive, observed, joint):
    """Three numbers + abstention. `truth` is None when not identifiable."""
    chosen = [] if truth is None else [truth]
    if all(abs(naive - c) >= MIN_GAP for c in chosen):
        chosen.append(naive)
    cov = sorted(v for v in observed if v not in ("X", "Y"))
    pool = [adjusted_ate(observed, joint, S) for k in range(1, len(cov) + 1)
            for S in itertools.combinations(cov, k)]
    rng.shuffle(pool)
    adjust_all = adjusted_ate(observed, joint, cov)
    if rng.random() < ADJUST_ALL_OFFERED and all(abs(adjust_all - c) >= MIN_GAP for c in chosen):
        chosen.append(adjust_all)
    centre = naive if truth is None else truth
    pool += [centre + rng.choice((-1, 1)) * rng.uniform(0.05, 0.30) for _ in range(200)]
    # The truth is the middle number about 1/3 of the time.
    want_middle = rng.random() < 1 / 3

    def fits(c, strict):
        if abs(c) > 0.95 or any(abs(c - d) < MIN_GAP for d in chosen):
            return False
        if strict and truth is not None and len(chosen) == 2:
            return ((c - truth) * (chosen[1] - truth) < 0) == want_middle
        return True
    for strict in (True, False):
        for c in pool:
            if len(chosen) == 3:
                break
            if fits(c, strict):
                chosen.append(c)
    return [v3.fmt_ate(c) for c in chosen] + [ABSTAIN] if len(chosen) == 3 else None


def _make_ate_world(master_seed, split, cause, j, families):
    for attempt in range(60000):
        rng = random.Random(v3.hseed(master_seed, "v31ate", split, cause, j, attempt))
        dag = random_dag(rng, 4 + j % 2, 0 if cause == "sin_latentes" else 1 + (j // 2) % 2)
        if dag is None:
            continue
        observed, latent, edges = dag
        has_bd = bool(valid_backdoor_sets(observed, latent, edges))
        if has_bd != (cause in ("sin_latentes", "latente_backdoor")):
            continue
        ident = has_bd or identify_ate(observed, latent, edges)[0]
        if ident != (cause != "no_identificable"):
            continue
        family = families[j % len(families)]
        scm = build_scm(observed, latent, edges, family, v3.hseed(master_seed, split, cause, j, attempt))
        obs, joint = v3.scm_observational_joint(scm)
        te = v3.scm_true_effects(scm)
        naive = v3.solve_naive_ate(obs, joint)
        unconf = cause == "sin_latentes" and j < UNCONFOUNDED_PER_25
        gap = abs(naive - te["ate"])
        if abs(te["ate"]) < MIN_ATE or min(joint.values()) < 1e-5:
            continue
        if (gap > 1e-9) if unconf else (gap < MIN_GAP):
            continue
        # Adjusting for every observed covariate is right in only a third of the slots.
        if has_bd and not unconf:
            cov = [v for v in obs if v not in ("X", "Y")]
            if (abs(adjusted_ate(obs, joint, cov) - te["ate"]) < MIN_GAP) != (j % 3 == 0):
                continue
        choices = _ate_options(rng, te["ate"] if ident else None, naive, obs, joint)
        if choices and len(set(choices)) == 4:
            return scm, obs, joint, te, naive, ident, choices, family
    raise RuntimeError("no scm_ate world for %s/%d" % (cause, j))


def _specs(causes, tag):
    return [{"cause": c, "j": j, "key": v3.hkey(tag, c, j)} for c in causes for j in range(PER_CAUSE)]


def _graph_text(rng, observed, latent, edges, alias):
    nodes = [alias.get(n, n) for n in sorted(observed)] + [u + " (no observada)" for u in latent]
    es = ["%s -> %s" % (alias.get(a, a), alias.get(b, b)) for a, b in edges]
    rng.shuffle(nodes)
    rng.shuffle(es)
    return "- Nodos: %s\n- Aristas: %s" % (", ".join(nodes), "; ".join(es))


def build_scm_ate_items(master_seed, split):
    families = v3.DEV_FAMILIES if split == "public" else v3.EVAL_FAMILIES
    specs = _specs(ATE_CAUSES, "v31ate")
    canaries = v3._select_canary_keys(specs, master_seed, 2)
    items = []
    for sp in specs:
        scm, obs, joint, te, naive, ident, choices, family = _make_ate_world(
            master_seed, split, sp["cause"], sp["j"], families)
        is_canary = sp["key"] in canaries
        alias = v3._alias_map(obs, sp["key"] + str(master_seed), "var") if is_canary else {}
        xd, yd = alias.get("X", "X"), alias.get("Y", "Y")
        rows = [{"bits": list(k), "p": round(joint[k], 8)} for k in sorted(joint)]
        rng = random.Random(v3.hseed(master_seed, "v31show", sp["key"]))
        body = (
            "Nivel 2 v3.1 (efecto causal en un SCM binario). Grafo causal completo:\n%s\n\n"
            "Las variables no observadas pueden tener cualquier cardinalidad y distribución; "
            "la identificabilidad se entiende en sentido no paramétrico.\n"
            "Variables observadas (en este orden): %s\n"
            "Distribución observacional exacta P(observadas): cada fila trae bits en ese orden y p:\n%s\n\n"
            "Pregunta: calculá ATE = E[%s | do(%s = 1)] - E[%s | do(%s = 0)]. Si el ATE no es "
            "identificable a partir del grafo y de la distribución observacional, respondé %s." % (
                _graph_text(rng, obs, scm["latent"], scm["edges"], alias),
                ", ".join(alias.get(v, v) for v in obs), v3.canon(rows), yd, xd, yd, xd, ABSTAIN))
        answer = v3.fmt_ate(te["ate"]) if ident else ABSTAIN
        items.append({
            "track": "scm_ate", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": body, "choices": choices, "answer": answer,
            "canary_alias": alias or None,
            "ground_truth": {
                "cause": sp["cause"], "track": "scm_ate", "family": family,
                "observed_nodes": obs, "latent_nodes": scm["latent"], "edges": scm["edges"],
                "obs_joint": [{"bits": list(k), "p": round(joint[k], 12)} for k in sorted(joint)],
                "identifiable": ident, "ate_true": round(te["ate"], 12),
                "naive_ate": round(naive, 12), "ate_rounded": answer,
                "canary_alias": alias, "n_evidence": len(joint), "n_factors": len(obs)},
        })
    items.sort(key=lambda x: x["_key"])
    return v3._render_options_and_finalize(items, master_seed, 2)


# --------------------------------------------------------------------------
# Track 3
# --------------------------------------------------------------------------
def _make_adj_graph(master_seed, split, cause, j):
    for attempt in range(60000):
        rng = random.Random(v3.hseed(master_seed, "v31adj", split, cause, j, attempt))
        dag = random_dag(rng, 6 + j % 2, (j // 2) % 3, p_edge=0.33)
        if dag is None:
            continue
        observed, latent, edges = dag
        cov = [n for n in observed if n not in ("X", "Y")]
        valid = {frozenset(S) for S in valid_backdoor_sets(observed, latent, edges)}
        if (frozenset() in valid) != (cause == "vacio"):
            continue
        desc = v3.graph_descendants(edges, "X")
        options = []
        for a in cov:
            for pair in itertools.combinations(sorted(cov), 2):
                if (a in pair) != (j % 2 == 0):
                    continue
                sets = [frozenset(), frozenset([a]), frozenset(pair)]
                if [s in valid for s in sets] != [cause == c for c in ADJ_CAUSES[:3]]:
                    continue
                # A wrong nonempty set must survive "drop descendants of X".
                if any(s and s not in valid and not s & desc for s in sets):
                    options.append(sets)
        if options:
            return observed, latent, edges, [sorted(s) for s in rng.choice(options)]
    raise RuntimeError("no scm_adjustment graph for %s/%d" % (cause, j))


def build_scm_adjustment_items(master_seed, split):
    specs = _specs(ADJ_CAUSES, "v31adj")
    canaries = v3._select_canary_keys(specs, master_seed, 3)
    items = []
    for sp in specs:
        observed, latent, edges, sets = _make_adj_graph(master_seed, split, sp["cause"], sp["j"])
        is_canary = sp["key"] in canaries
        alias = v3._alias_map(observed, sp["key"] + str(master_seed), "var") if is_canary else {}
        opts = {v3._render_set(S, alias): S for S in sets}
        opts[NONE_OPTION] = None
        answer = list(opts)[ADJ_CAUSES.index(sp["cause"])]
        xd, yd = alias.get("X", "X"), alias.get("Y", "Y")
        rng = random.Random(v3.hseed(master_seed, "v31show", sp["key"]))
        body = (
            "Nivel 3 v3.1 (conjunto de ajuste backdoor). Grafo causal completo:\n%s\n\n"
            "Queremos estimar el efecto causal de %s sobre %s. Un conjunto de ajuste backdoor debe "
            "contener solo variables observadas, no incluir %s, %s ni descendientes de %s, y bloquear "
            "todos los caminos backdoor entre %s y %s. ¿Cuál de las opciones es un conjunto de ajuste "
            "backdoor válido? Si ninguno de los conjuntos ofrecidos es válido, elegí '%s'." % (
                _graph_text(rng, observed, latent, edges, alias), xd, yd, xd, yd, xd, xd, yd, NONE_OPTION))
        items.append({
            "track": "scm_adjustment", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": body, "choices": list(opts), "answer": answer,
            "canary_alias": alias or None,
            "ground_truth": {
                "cause": sp["cause"], "track": "scm_adjustment", "observed_nodes": observed,
                "latent_nodes": latent, "edges": [list(e) for e in edges],
                "option_sets_canonical": opts, "answer_canonical": answer, "canary_alias": alias,
                "n_factors": len(observed) + len(latent), "n_evidence": len(edges)},
        })
    items.sort(key=lambda x: x["_key"])
    return v3._render_options_and_finalize(items, master_seed, 3)


# --------------------------------------------------------------------------
# Whole benchmark
# --------------------------------------------------------------------------
def build_benchmark(master_seed=PUBLIC_MASTER_SEED, split="public"):
    salt = "|%s|%s" % (master_seed, split)
    rows = (v3.build_qsd_items(master_seed, split, salt) + build_scm_ate_items(master_seed, split)
            + build_scm_adjustment_items(master_seed, split)
            + v3.build_observer_items(master_seed, split, salt, unique=True)
            + v3.build_probe_pair_items(master_seed, split, salt))
    for r in rows:
        r["id"] = r["id"].replace("nexus-cb3-", "nexus-cb31-", 1)
    return v3.finalize_v3(rows)


# --------------------------------------------------------------------------
# Shortcut attacks
# --------------------------------------------------------------------------
def _numbers(r):
    return {c: float(c) for c in r["choices"] if c != ABSTAIN}


def _obs_joint(gt):
    return {tuple(q["bits"]): q["p"] for q in gt["obs_joint"]}


def _closest(r, value):
    nums = _numbers(r)
    return min(nums, key=lambda c: abs(nums[c] - value))


def _confounded_pair(gt):
    edges = gt["edges"] if "edges" in gt else gt["full_dag"]["edges"]  # v3.1 / v3
    return any({b for a, b in edges if a == u} == {"X", "Y"} for u in gt["latent_nodes"])


def _atk_naive(r):
    return _closest(r, r["ground_truth"]["naive_ate"])


def _atk_naive_abstain_small(r):
    return ABSTAIN if len(r["ground_truth"]["observed_nodes"]) == 2 else _atk_naive(r)


def _atk_naive_abstain_latent(r):
    return ABSTAIN if r["ground_truth"]["latent_nodes"] else _atk_naive(r)


def _atk_naive_abstain_xy(r):
    return ABSTAIN if _confounded_pair(r["ground_truth"]) else _atk_naive(r)


def _atk_adjust_all(r):
    gt = r["ground_truth"]
    S = [v for v in gt["observed_nodes"] if v not in ("X", "Y")]
    return _closest(r, adjusted_ate(gt["observed_nodes"], _obs_joint(gt), S))


def _atk_not_naive(r):
    """Drop the naive option, take the remaining number nearest to it."""
    n = r["ground_truth"]["naive_ate"]
    nums = {c: x for c, x in _numbers(r).items() if abs(x - n) > 1e-3}
    return min(nums, key=lambda c: abs(nums[c] - n))


def _atk_eliminate(r):
    """Drop the naive and adjust-for-everything numbers, take the remaining one."""
    gt, nums = r["ground_truth"], _numbers(r)
    S = [v for v in gt["observed_nodes"] if v not in ("X", "Y")]
    wrong = (gt["naive_ate"], adjusted_ate(gt["observed_nodes"], _obs_joint(gt), S))
    left = [c for c in nums if all(abs(nums[c] - w) > 1e-3 for w in wrong)]
    return min(left or nums, key=lambda c: abs(nums[c] - wrong[0]))


def _atk_median(r):
    nums = _numbers(r)
    return sorted(nums, key=nums.get)[1]


def _sets(r):
    return r["ground_truth"]["option_sets_canonical"]


def _atk_largest(r):
    return max(_sets(r), key=lambda t: len(_sets(r)[t] or []))


def _atk_no_desc_largest(r):
    desc = v3.graph_descendants([tuple(e) for e in r["ground_truth"]["edges"]], "X")
    ok = [t for t, s in _sets(r).items() if s is not None and not set(s) & desc]
    return max(ok, key=lambda t: len(_sets(r)[t]))


def _atk_latent_none(r):
    return NONE_OPTION if r["ground_truth"]["latent_nodes"] else _atk_no_desc_largest(r)


ATTACKS = {
    "scm_ate": {
        "naive": _atk_naive, "naive_abstain_if_2_observed": _atk_naive_abstain_small,
        "naive_abstain_if_latent": _atk_naive_abstain_latent,
        "naive_abstain_if_latent_X_Y": _atk_naive_abstain_xy,
        "adjust_for_everything": _atk_adjust_all, "drop_naive_take_nearest": _atk_not_naive,
        "drop_naive_and_adjust_all": _atk_eliminate, "median_option": _atk_median, "always_abstain": lambda r: ABSTAIN},
    "scm_adjustment": {
        "largest_set": _atk_largest, "always_none": lambda r: NONE_OPTION,
        "no_descendants_then_largest": _atk_no_desc_largest,
        "none_if_latent_else_no_descendants": _atk_latent_none},
}


def option_lookup(rows):
    """Score from the options alone, without reading the graph (leave-one-out).

    Each item is answered with the commonest answer among the other items that offer
    the same sets; if none does, among those whose sets have the same sizes and overlap.
    Canaries are excluded because their names are random.
    """
    rows = [r for r in rows if not r["is_canary"]]

    def exact(r):
        return tuple(sorted(r["choices"]))

    def shape(r):
        sets = [frozenset(s) for s in _sets(r).values() if s is not None]
        overlap = sum(1 for a, b in itertools.combinations(sets, 2) if a & b)
        return tuple(sorted(len(s) for s in sets)), overlap

    def size(r):
        s = _sets(r)[r["answer"]]
        return -1 if s is None else len(s)
    ok = 0
    for r in rows:
        others = [o for o in rows if o is not r]
        same = [o["answer"] for o in others if exact(o) == exact(r)]
        if same:
            ok += collections.Counter(same).most_common(1)[0][0] == r["answer"]
        else:
            sizes = collections.Counter(size(o) for o in others if shape(o) == shape(r))
            ok += bool(sizes) and sizes.most_common(1)[0][0] == size(r)
    return ok / len(rows)


def attack_report(rows):
    out = {}
    for track, attacks in ATTACKS.items():
        rs = [r for r in rows if r["track"] == track]
        out[track] = {k: round(sum(f(r) == r["answer"] for r in rs) / len(rs), 4)
                      for k, f in attacks.items()}
    out["scm_adjustment"]["options_only_lookup"] = round(
        option_lookup([r for r in rows if r["track"] == "scm_adjustment"]), 4)
    return out


def load(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(BENCH / "causal_bench_v3_1_500.jsonl"))
    ap.add_argument("--report", default=str(BENCH / "nexus_v31_report.json"))
    ap.add_argument("--attack", action="store_true", help="compare shortcut scores of v3 and v3.1; writes nothing")
    a = ap.parse_args()
    if a.attack:
        print(json.dumps({"v3": attack_report(load(BENCH / "causal_bench_v3_500.jsonl")),
                          "v3.1": attack_report(load(a.out))}, indent=2))
        return 0
    rows = build_benchmark()
    text = "".join(v3.canon(r) + "\n" for r in rows)
    Path(a.out).write_text(text, encoding="utf-8", newline="\n")
    rep = v3.build_report(PUBLIC_MASTER_SEED, "public", rows)
    rep.update(schema="nexus-causalbench-v3.1", sha256_file=hashlib.sha256(text.encode("utf-8")).hexdigest(),
               attacks=attack_report(rows))
    Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("NEXUS V3.1:", len(rows), "items", rep["sha256_file"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
