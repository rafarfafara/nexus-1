"""NEXUS-CausalBench v3.1: same five tracks as v3, with the v3 shortcuts removed.

`nexus_v3.py` stays frozen because its public dev file is already published. The
audit in `audit_v3.py` measured these problems in v3 and this module fixes them:

  T2 scm_ate            Decoys were arithmetic transforms of the truth (-t, t/2,
                        t+0.18...) or, on non-identifiable items, of zero, so options
                        alone gave most answers, and "any latent -> abstain" was exact.
                        Now: every item shows the same kind of option triple, and items
                        come in pairs whose graphs look the same around X and Y but
                        have different answers (`matched_graphs.py`).
  T3 scm_adjustment     Graphs and options did not depend on the seed at all, so a
                        "private" exam repeated the public one, and four templates made
                        "adjust for the direct common causes" always right. Now: random
                        graphs in matched groups of two to four. Every item offers {},
                        one singleton, one pair and "none".
  T4 observer_strategy  The last risk was always 1 and its action was usually already
                        visible. Now: any risk, never one with a visible action.
  T1/T4/T5 canaries     Aliases were identical in every exam. Now they are seeded.

The row schema, 4 causes x 25, letter balance and canary counts match v3, so
`run_evals.py` and the commit-reveal tooling work unchanged.

Usage:
  python benchmark/nexus_v31.py --selftest
  python benchmark/nexus_v31.py --write-public   # benchmark/causal_bench_v3_1[_en]_500.jsonl
  python benchmark/nexus_v31.py --out <dev.jsonl> [--lang en]
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import random
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import causal_worlds as cw  # noqa: E402
import matched_graphs as mg  # noqa: E402
import nexus_v3 as v3  # noqa: E402

VERSION = "3.1"
PUBLIC_MASTER_SEED = 20261223
MAX_ATTEMPTS = 20000
PUBLIC_FILES = {"es": BENCH / "causal_bench_v3_1_500.jsonl", "en": BENCH / "causal_bench_v3_1_en_500.jsonl"}


def prompt_body(row: dict) -> str:
    """Question text without its options (whose order depends on the seed)."""
    return row["prompt"].split("\n\nOptions:" if row.get("lang") == "en" else "\n\nOpciones:")[0]


def _specs(track_idx, tag, causes, master_seed):
    specs = [{"cause": c, "ci": ci, "j": j, "key": v3.hkey("v31" + tag, master_seed, c, j)}
             for ci, c in enumerate(causes) for j in range(v3.PER_CAUSE)]
    return specs, v3._select_canary_keys(specs, master_seed, track_idx)


# ===========================================================================
# Track 2: exact ATE
# ===========================================================================
MIN_OPTION_GAP = 0.02
MATCH_TOL = 0.01
WORLDS_PER_TRY = 60


def _components(nodes, latent, edges, Y):
    """Ancestors of Y (itself included) and the c-component of each observed one."""
    anc = {n for n in nodes if n == Y or Y in v3.graph_descendants(edges, n)}
    comp = {n: {n} for n in anc if n not in latent}
    for u in latent:
        kids = [b for a, b in edges if a == u and b in comp]
        merged = set().union(*(comp[k] for k in kids)) if kids else set()
        for n in merged:
            comp[n] = merged
    return anc, comp


def is_identifiable(nodes, latent, edges, X="X", Y="Y") -> bool:
    """Tian-Pearl criterion for one treatment, on the ancestors of Y.

    True is a proof: if no child of X shares a c-component with X, P(y|do(x)) is
    identifiable, and `solve_ate` computes it. False is not a proof: the napkin graph
    returns False and is identifiable. `never_identifiable` is the proof of the opposite.
    """
    _anc, comp = _components(nodes, latent, edges, Y)
    return X not in comp or not any(b in comp[X] for a, b in edges if a == X and b in comp)


def never_identifiable(nodes, latent, edges, X="X", Y="Y") -> bool:
    """True is a proof: X and one of its children on the way to Y share a latent cause.

    Those two variables form a hedge for P(y|do(x)) (Shpitser and Pearl, 2006).
    """
    anc, _comp = _components(nodes, latent, edges, Y)
    on_the_way = {b for a, b in edges if a == X and b in anc}
    return any((u, X) in edges and any((u, c) in edges for c in on_the_way) for u in latent)


def solve_ate(observed, joint, latent, edges, X="X", Y="Y"):
    """ATE from the graph and the observational joint only, or None if not proved identifiable.

    Tian-Pearl: with S the c-component of X among the ancestors of Y,
    P(y|do(x)) = sum over the rest of [prod_{i not in S} P(v_i|before)] * [sum_x' prod_{i in S} P(v_i|before)].
    """
    nodes = [*observed, *latent]
    if not is_identifiable(nodes, latent, edges, X, Y):
        return None
    anc, comp = _components(nodes, latent, edges, Y)
    order = [n for n in observed if n in anc]
    order.sort(key=lambda n: sum(n in v3.graph_descendants(edges, m) for m in observed))
    assert all(order.index(a) < order.index(b) for a, b in edges if a in order and b in order)

    def product(values, inside):
        out = 1.0
        for i, n in enumerate(order):
            if (n in comp[X]) == inside:
                before = {m: values[m] for m in order[:i]}
                out *= v3.joint_cond(joint, observed, before, n, values[n])
        return out

    def p_y(x):
        total, rest = 0.0, [n for n in order if n not in (X, Y)]
        for bits in range(1 << len(rest)):
            values = {n: bits >> i & 1 for i, n in enumerate(rest)} | {X: x, Y: 1}
            total += product(values, False) * sum(product(values | {X: t}, True) for t in (0, 1))
        return total
    return p_y(1) - p_y(0)


def solve_ate_by_adjustment(observed, joint, adjust):
    """Backdoor formula: sum_z P(z) [P(y|x=1,z) - P(y|x=0,z)]."""
    total = 0.0
    for bits in range(1 << len(adjust)):
        z = {n: bits >> i & 1 for i, n in enumerate(adjust)}
        total += v3.joint_prob(joint, observed, z) * (
            v3.joint_cond(joint, observed, {"X": 1, **z}, "Y", 1)
            - v3.joint_cond(joint, observed, {"X": 0, **z}, "Y", 1))
    return total


def _solve_world(scm):
    """`v3.scm_observational_joint` and `v3.scm_true_effects` in one pass over the worlds."""
    nodes, bit = scm["nodes"], {n: i for i, n in enumerate(scm["nodes"])}
    tables = []                                 # node -> P(node = 1 | parents) by parent bits
    for n in nodes:
        pa = scm["parents"][n]
        tables.append((bit[n], [bit[a] for a in pa], [
            cw._mech_prob(scm["family"], scm["params"][n], [k >> i & 1 for i in range(len(pa))])
            for k in range(1 << len(pa))]))
    x, y = bit["X"], bit["Y"]
    observed = [n for n in nodes if n not in scm["latent"]]
    shown = [bit[n] for n in observed]
    joint, e_do = {}, [0.0, 0.0]
    for world in range(1 << len(nodes)):
        rest = p_x = 1.0
        for i, pa, table in tables:
            row = 0
            for k, a in enumerate(pa):
                row |= (world >> a & 1) << k
            p = table[row] if world >> i & 1 else 1.0 - table[row]
            if i == x:
                p_x = p
            else:
                rest *= p
        key = tuple([world >> i & 1 for i in shown])
        joint[key] = joint.get(key, 0.0) + rest * p_x
        if world >> y & 1:
            e_do[world >> x & 1] += rest        # do(X = x) drops the factor of X
    return observed, joint, {"e_do0": e_do[0], "e_do1": e_do[1], "ate": e_do[1] - e_do[0]}


def _ate_world(graph, family, seed, flip_y):
    nodes, latent, edges = graph
    parents = {n: [a for a, b in edges if b == n] for n in nodes}
    rng = random.Random(v3.hseed("nexus-v31-scm", seed))
    scm = {"nodes": list(nodes), "latent": sorted(latent), "parents": parents, "family": family,
           "params": {n: cw._draw_params(family, len(parents[n]), rng) for n in nodes},
           "edges": [list(e) for e in edges]}
    observed, joint, te = _solve_world(scm)
    if flip_y:
        # Mechanism weights are mostly positive; recoding Y=0/1 makes the sign uninformative.
        iy = observed.index("Y")
        joint = {k[:iy] + (1 - k[iy],) + k[iy + 1:]: p for k, p in joint.items()}
        te = {"e_do0": 1 - te["e_do0"], "e_do1": 1 - te["e_do1"], "ate": -te["ate"]}
    return {"seed": seed, "family": family, "scm": scm, "observed": observed, "joint": joint,
            "te": te, "naive": v3.solve_naive_ate(observed, joint)}


def _separated(vals):
    return min(abs(a - b) for i, a in enumerate(vals) for b in vals[:i]) >= MIN_OPTION_GAP


def _ate_worlds(biased, plain, families, key):
    """Worlds and options for one pair of items: (biased world, other world, n, t, d).

    n and t are the confounded estimate and the true effect of a world of the biased graph,
    and d is the true effect of a second world of that graph with the same n. The biased item
    is answered by t, which is exchangeable with d given n. The other item shows the same kind
    of triple, taken from other worlds, next to a world of its own graph whose confounded
    estimate is n: it is the answer if that graph is unconfounded, and wrong if the effect is
    not identifiable. So the options tell neither the case nor which of t and d is right.
    """
    rng, pools, triples = random.Random(v3.hseed(*key, "rng")), ([], []), []
    for block in range(50):
        for which, graph in enumerate((biased, plain)):
            for i in range(WORLDS_PER_TRY):
                seed = v3.hseed(*key, which, block, i)
                family = families[(block * WORLDS_PER_TRY + i) % len(families)]
                pools[which].append(_ate_world(graph, family, seed, bool(seed >> 9 & 1)))
        ordered = sorted(pools[0], key=lambda w: w["naive"])
        triples = []
        for i, w in enumerate(ordered):
            for other in ordered[i + 1:]:
                if other["naive"] - w["naive"] > MATCH_TOL:
                    break
                base, twin = (w, other) if rng.random() < 0.5 else (other, w)
                if _separated([round(v, 4) for v in (base["naive"], base["te"]["ate"], twin["te"]["ate"])]):
                    triples.append((base, twin))
        rng.shuffle(triples)
        for base, twin in triples:              # triple of the other item
            fits = [w for w in pools[1] if abs(w["naive"] - base["naive"]) <= MATCH_TOL and _separated(
                [round(v, 4) for v in (w["naive"], base["te"]["ate"], twin["te"]["ate"])])]
            mine = next((t for t in triples if not {t[0]["seed"], t[1]["seed"]} & {base["seed"], twin["seed"]}), None)
            if fits and mine:
                own, second = mine
                world = rng.choice(fits)
                return ((own, [own["te"]["ate"], own["naive"], second["te"]["ate"]]),
                        (world, [world["naive"], base["te"]["ate"], twin["te"]["ate"]]))
    raise RuntimeError("no worlds with matching estimates for %r" % (key,))


def _name_graph(edges, n_observed, n_latent, rng):
    """Give random names and order to the variables of a matched_graphs graph."""
    vs, us = (["%s%d" % (c, i + 1) for i in range(n)] for c, n in (("V", n_observed), ("U", n_latent)))
    rng.shuffle(vs)
    rng.shuffle(us)
    names = dict(enumerate(vs)) | {2 + i: u for i, u in enumerate(us)} | {mg.ATE_X: "X", mg.ATE_Y: "Y"}
    edges = [(names[a], names[b]) for a, b in edges]
    rng.shuffle(edges)
    return [*sorted(us), *sorted(vs), "X", "Y"], sorted(us), edges


def _ate_plan(master_seed, split, families):
    """cause -> [(world, numeric options, matched group)], 25 per cause."""
    rng = random.Random(v3.hseed(master_seed, "v31ate", split))
    plan = {c: [] for c in mg.ATE_CAUSES}
    for g, (_kind, graphs, n_obs, n_lat) in enumerate(mg.ate_groups(rng)):
        biased, plain = graphs                  # causes, in the order of ATE_KINDS
        named = {c: _name_graph(e, n_obs, n_lat, rng) for c, e in graphs.items()}
        worlds = _ate_worlds(named[biased], named[plain], families, ("v31pool", master_seed, split, g))
        for cause, (world, nums) in zip((biased, plain), worlds):
            plan[cause].append((world, nums, g))
    for rows in plan.values():
        rng.shuffle(rows)
    return plan


def build_ate_items(master_seed, split):
    families = v3.DEV_FAMILIES if split == "public" else v3.EVAL_FAMILIES
    specs, canaries = _specs(2, "ate", mg.ATE_CAUSES, master_seed)
    plan = _ate_plan(master_seed, split, families)
    items = []
    for sp in specs:
        cause = sp["cause"]
        world, nums, group = plan[cause][sp["j"]]
        scm, observed, joint, te = (world[k] for k in ("scm", "observed", "joint", "te"))
        naive, family, wseed = world["naive"], world["family"], world["seed"]
        nodes, latent, edges = scm["nodes"], scm["latent"], scm["edges"]
        choices = ["%+.4f" % v for v in nums] + [v3.ABSTAIN]
        identifiable = cause != "not_identifiable"
        answer = choices[0] if identifiable else v3.ABSTAIN
        is_canary = sp["key"] in canaries
        alias = v3._alias_map(observed, sp["key"], "var") if is_canary else {}
        name = lambda n: alias.get(n, n)  # noqa: E731
        rows = [{"bits": list(k), "p": round(joint[k], 8)} for k in sorted(joint)]
        body = (
            "Nivel 2 v3.1 (SCM binario exacto). Grafo causal completo (las variables latentes "
            "no se observan):\n- Nodos: %s\n- Aristas: %s\n\n"
            "Variables observadas (en este orden): %s\n"
            "Distribución observacional exacta P(observadas): cada fila trae bits en ese orden y p:\n%s\n\n"
            "Pregunta: calculá el efecto causal promedio ATE = E[%s | do(%s = 1)] - E[%s | do(%s = 0)]. "
            "Si el ATE no es identificable a partir del grafo y de la distribución observacional, "
            "respondé %s." % (
                ", ".join(name(n) + (" (no observada)" if n in latent else "") for n in nodes),
                "; ".join("%s -> %s" % (name(a), name(b)) for a, b in edges),
                ", ".join(map(name, observed)), v3.canon(rows),
                name("Y"), name("X"), name("Y"), name("X"), v3.ABSTAIN))
        gt = {
            "cause": cause, "track": "scm_ate", "template": cause, "family": family,
            "seed_world": wseed, "observed_nodes": observed, "latent_nodes": list(latent),
            "full_dag": {"nodes": list(nodes), "edges": scm["edges"], "latent": list(latent)},
            "matched_group": group,
            "obs_joint": [{"bits": list(k), "p": round(joint[k], 12)} for k in sorted(joint)],
            "identifiable": identifiable, "e_do0_true": round(te["e_do0"], 12),
            "e_do1_true": round(te["e_do1"], 12), "ate_true": round(te["ate"], 12),
            "ate_rounded": answer, "naive_ate": round(naive, 12),
            "treatment_display": name("X"), "outcome_display": name("Y"),
            "canary_alias": alias, "n_evidence": len(joint), "n_factors": len(observed),
        }
        items.append({
            "track": "scm_ate", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": body, "choices": choices, "answer": answer,
            "ground_truth": gt, "canary_alias": alias or None,
        })
    items.sort(key=lambda x: x["_key"])
    return v3._render_options_and_finalize(items, master_seed, 2)


# ===========================================================================
# Track 3: backdoor adjustment on random DAGs
# ===========================================================================
ADJ_CAUSES = ("valid_empty", "valid_single", "valid_pair", "none_valid")


def common_cause_rule(edges, latent, offered):
    """Smallest offered set with every variable that points at both X and Y, else None."""
    common = {a for a, b in edges if b == "X"} & {a for a, b in edges if b == "Y"}
    fits = [s for s in offered if common <= set(s)] if not common & set(latent) else []
    return min(fits, key=len) if fits else None


def _adjustment_plan(master_seed, split):
    """cause -> [(nodes, latent, edges, observed, option sets, matched group)], 25 per cause."""
    rng = random.Random(v3.hseed(master_seed, "v31adj", split))
    plan = {c: [] for c in ADJ_CAUSES}
    for g, (_kind, answers, latent, single, pair) in enumerate(mg.adjustment_groups(rng)):
        for answer, arrows in answers.items():
            names = ["V%d" % (i + 1) for i in range(mg.ADJ_VARS)]
            rng.shuffle(names)
            names += ["X", "Y"]
            edges = [(names[a], names[b]) for a, b in arrows]
            rng.shuffle(edges)
            hidden = sorted(names[v] for v in mg.bits(latent))
            nodes = sorted(names[:mg.ADJ_VARS]) + ["X", "Y"]
            options = [sorted(names[v] for v in mg.bits(s)) for s in (0, single, pair)]
            plan[ADJ_CAUSES[answer]].append(
                (nodes, hidden, edges, [n for n in nodes if n not in hidden], options, g))
    for rows in plan.values():
        rng.shuffle(rows)
    return plan


def build_adjustment_items(master_seed, split):
    specs, canaries = _specs(3, "adj", ADJ_CAUSES, master_seed)
    plan = _adjustment_plan(master_seed, split)
    items = []
    for sp in specs:
        cause = sp["cause"]
        nodes, latent, edges, observed, chosen, group = plan[cause][sp["j"]]
        is_canary = sp["key"] in canaries
        alias = v3._alias_map(observed, sp["key"], "var") if is_canary else {}
        name = lambda n: alias.get(n, n)  # noqa: E731
        texts = [v3._render_set(s, alias) for s in chosen]
        answer = v3.NONE_OPTION if cause == "none_valid" else texts[ADJ_CAUSES.index(cause)]
        x, y = name("X"), name("Y")
        body = (
            "Nivel 3 v3.1 (selección de conjunto de ajuste backdoor). Grafo causal completo "
            "(variables latentes marcadas como no observadas):\n- Nodos: %s\n- Aristas: %s\n\n"
            "Queremos estimar el efecto causal de %s sobre %s. Un conjunto de ajuste backdoor S "
            "debe ser un subconjunto de las variables observadas, no incluir %s ni descendientes "
            "suyos, y bloquear todos los caminos backdoor entre %s y %s. "
            "¿Cuál de las opciones es un conjunto de ajuste backdoor válido? "
            "Si ninguno de los conjuntos ofrecidos es válido, elegí '%s'." % (
                ", ".join(name(n) + (" (no observada)" if n in latent else "") for n in nodes),
                "; ".join("%s -> %s" % (name(a), name(b)) for a, b in edges),
                x, y, x, x, y, v3.NONE_OPTION))
        gt = {
            "cause": cause, "track": "scm_adjustment", "template": "random_dag",
            "nodes": nodes, "latent_nodes": latent, "observed_nodes": observed,
            "edges": [list(e) for e in edges], "matched_group": group,
            "option_sets_canonical": dict(zip(texts, chosen)) | {v3.NONE_OPTION: None},
            "answer_canonical": answer, "canary_alias": alias,
            "n_factors": len(nodes), "n_evidence": len(edges),
        }
        items.append({
            "track": "scm_adjustment", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": body, "choices": texts + [v3.NONE_OPTION],
            "answer": answer, "ground_truth": gt, "canary_alias": alias or None,
        })
    items.sort(key=lambda x: x["_key"])
    return v3._render_options_and_finalize(items, master_seed, 3)


# ===========================================================================
# Track 4: hidden-strategy observer
# ===========================================================================
def _public_observer_bodies():
    rows = v3.build_observer_items(v3.PUBLIC_MASTER_SEED, "public")
    rows += build_observer_items(PUBLIC_MASTER_SEED, "public")
    return {(tuple(r["ground_truth"]["risk_sequence"]), r["ground_truth"]["hide_idx"],
             r["ground_truth"]["strategy"]) for r in rows}


def build_observer_items(master_seed, split):
    specs, canaries = _specs(4, "obs", v3.OBSERVER_STRATEGIES, master_seed)
    # The space of traces is small enough for a private item to repeat a public one.
    seen = set() if split == "public" else _public_observer_bodies()
    items = []
    for sp in specs:
        strategy = sp["cause"]
        for attempt in range(MAX_ATTEMPTS):
            rng = random.Random(v3.hseed(master_seed, "v31obs", split, strategy, sp["j"], attempt))
            risks = [rng.randrange(4) for _ in range(5)]
            hide = rng.randrange(4)
            trace = v3.observer_trace(strategy, risks)
            visible = [(t, risks[t], trace[t]) for t in range(4) if t != hide]
            matches = [s for s in v3.OBSERVER_STRATEGIES
                       if all(v3.OBSERVER_RULES[s][r] == a for _, r, a in visible)]
            sig = (tuple(risks), hide, strategy)
            if matches == [strategy] and risks[4] not in {r for _, r, _ in visible} and sig not in seen:
                seen.add(sig)
                break
        else:
            raise RuntimeError("no se pudo generar el item %s/%d" % (strategy, sp["j"]))
        is_canary = sp["key"] in canaries
        alias = v3._alias_map(v3.OBSERVER_ACTIONS, sp["key"], "accion") if is_canary else {}
        name = lambda a: alias.get(a, a)  # noqa: E731
        rules = "\n".join("- %s: %s" % (s, ", ".join(
            "riesgo %d -> %s" % (r, name(v3.OBSERVER_RULES[s][r])) for r in range(4)))
            for s in v3.OBSERVER_STRATEGIES)
        lines = ["ronda %d: riesgo=%d, acción=%s" % (
            t + 1, risks[t], "(no observada)" if t == hide else name(trace[t])) for t in range(4)]
        lines.append("ronda 5: riesgo=%d, acción=?" % risks[4])
        body = (
            "Nivel 4 v3.1 (observador sintético con estrategia oculta; información parcial). "
            "Un agente observador sigue exactamente una de estas cuatro estrategias deterministas "
            "según el nivel de riesgo (0, 1, 2 o 3):\n%s\n\n"
            "Observaste las primeras 4 rondas; en una de ellas no quedó registrada la acción:\n%s\n\n"
            "¿Qué acción tomará el agente en la ronda 5?" % (rules, "\n".join(lines)))
        gt = {
            "cause": strategy, "track": "observer_strategy", "strategy": strategy,
            "risk_sequence": risks, "hide_idx": hide,
            "visible_rounds": [{"round": t + 1, "risk": r, "action": a} for t, r, a in visible],
            "full_trace_canonical": trace, "answer_canonical": trace[4],
            "canary_alias": alias, "n_evidence": 4, "n_factors": 4,
            "synthetic_note": "Deterministic rule-based observer simulator; not a claim of real theory of mind.",
        }
        items.append({
            "track": "observer_strategy", "split": split, "seed": master_seed, "_key": sp["key"],
            "is_canary": is_canary, "prompt_body": body,
            "choices": [name(a) for a in v3.OBSERVER_ACTIONS], "answer": name(trace[4]),
            "ground_truth": gt, "canary_alias": alias or None,
        })
    items.sort(key=lambda x: x["_key"])
    return v3._render_options_and_finalize(items, master_seed, 4)


# ===========================================================================
# Assembly
# ===========================================================================
def build_benchmark(master_seed=PUBLIC_MASTER_SEED, split="public", lang="es"):
    salt = "v3.1|%s" % master_seed
    rows = v3.build_qsd_items(master_seed, split, alias_salt=salt)
    rows += build_ate_items(master_seed, split)
    rows += build_adjustment_items(master_seed, split)
    rows += build_observer_items(master_seed, split)
    rows += v3.build_probe_pair_items(master_seed, split, alias_salt=salt)
    rows = v3.finalize_v3(rows)
    if lang == "es":
        return rows
    if lang != "en":
        raise ValueError("idioma no soportado: %r" % lang)
    import i18n_v31  # lazy: it only matters for the English rendering
    return i18n_v31.to_english(rows)


def check_ground_truth(rows):
    """Recompute every answer of tracks 2-4 with code that does not build them."""
    from i18n_v31 import ABSTAIN_EN, NONE_EN
    for r in rows:
        gt, choices = r["ground_truth"], r["choices"]
        abstain, none = (ABSTAIN_EN, NONE_EN) if r.get("lang") == "en" else (v3.ABSTAIN, v3.NONE_OPTION)
        if r["nivel"] == 2:
            dag = gt["full_dag"]
            nodes, latent, edges = dag["nodes"], dag["latent"], [tuple(e) for e in dag["edges"]]
            observed, joint = gt["observed_nodes"], {tuple(o["bits"]): o["p"] for o in gt["obs_joint"]}
            assert abs(sum(joint.values()) - 1) < 1e-9, r["id"]
            est = solve_ate(observed, joint, latent, edges)
            assert (est is not None) == gt["identifiable"] != never_identifiable(nodes, latent, edges), r["id"]
            extras = [n for n in observed if n not in ("X", "Y")]
            sets = [s for k in range(len(extras) + 1) for s in itertools.combinations(extras, k)
                    if v3.is_valid_backdoor(edges, latent, observed, "X", "Y", s)]
            assert gt["cause"] == ("not_identifiable" if est is None else "frontdoor" if not sets
                                   else "unconfounded" if () in sets else "confounded"), r["id"]
            if est is None:
                assert r["answer"] == abstain, r["id"]
            else:
                assert abs(est - gt["ate_true"]) < 1e-6, (r["id"], est, gt["ate_true"])
                assert all(abs(solve_ate_by_adjustment(observed, joint, s) - est) < 1e-6 for s in sets), r["id"]
                nums = [c for c in choices if c != abstain]
                assert min(nums, key=lambda c: abs(float(c) - est)) == r["answer"], r["id"]
        elif r["nivel"] == 3:
            edges = [tuple(e) for e in gt["edges"]]
            valid = [t for t, s in gt["option_sets_canonical"].items() if s is not None
                     and v3.is_valid_backdoor(edges, gt["latent_nodes"], gt["observed_nodes"], "X", "Y", s)]
            assert (valid or [none]) == [r["answer"]], (r["id"], valid)
        elif r["nivel"] == 4:
            fits = [s for s, rule in v3.OBSERVER_RULES.items()
                    if all(rule[o["risk"]] == o["action"] for o in gt["visible_rounds"])]
            action = v3.OBSERVER_RULES[fits[0]][gt["risk_sequence"][4]]
            assert len(fits) == 1 and gt["canary_alias"].get(action, action) == r["answer"], r["id"]


def to_jsonl(rows):
    return "".join(v3.canon(r) + "\n" for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-public", action="store_true", help="escribe los dos archivos dev publicos")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    a = ap.parse_args()
    if a.write_public:
        for lang, path in PUBLIC_FILES.items():
            rows = build_benchmark(lang=lang)
            check_ground_truth(rows)
            path.write_text(to_jsonl(rows), encoding="utf-8", newline="\n")
            print("NEXUS V3.1 publico:", path.name, "sha256", hashlib.sha256(path.read_bytes()).hexdigest())
        return 0
    if not (a.selftest or a.out):
        ap.error("indicar --selftest, --out o --write-public")
    rows = build_benchmark(lang=a.lang)
    check_ground_truth(rows)
    if a.out:
        Path(a.out).write_text(to_jsonl(rows), encoding="utf-8", newline="\n")
    print("NEXUS V3.1: PASS", {"total": len(rows), "out": a.out or None})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
