"""NEXUS-CausalBench v3.1: same five tracks as v3, with the v3 shortcuts removed.

`nexus_v3.py` stays frozen because its public dev file is already published. The
audit in `audit_v3.py` measured these problems in v3 and this module fixes them:

  T2 scm_ate            Decoys were arithmetic transforms of the truth (-t, t/2,
                        t+0.18...) or, on non-identifiable items, of zero, so options
                        alone gave most answers; "any latent -> abstain" was exact and
                        the confounded estimate was rarely offered. Now: nine graphs,
                        latents on both sides, the confounded estimate is always an
                        option, and every item shows the same kind of option triple.
  T3 scm_adjustment     Graphs and options did not depend on the seed at all, so a
                        "private" exam repeated the public one. Now: random DAGs. Every
                        item offers {}, one singleton, one pair and "none", hence the
                        shape of the options carries no information.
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
import random
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import causal_worlds as cw  # noqa: E402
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
# Per cause: (nodes, latent, edges, adjustment set | "frontdoor" | None).
ATE_GRAPHS = {
    "confounded": [
        (["Z1", "Z2", "X", "Y"], [],
         [("Z1", "X"), ("Z1", "Y"), ("Z2", "X"), ("Z2", "Y"), ("X", "Y")], ["Z1", "Z2"]),
        (["U", "Z", "X", "Y"], ["U"],
         [("U", "X"), ("Z", "X"), ("Z", "Y"), ("X", "Y")], ["Z"]),
    ],
    "frontdoor": [
        (["U", "X", "M", "Y"], ["U"],
         [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y")], "frontdoor"),
        (["U", "W", "X", "M", "Y"], ["U"],
         [("U", "X"), ("U", "Y"), ("W", "X"), ("X", "M"), ("M", "Y")], "frontdoor"),
    ],
    "unconfounded": [
        (["W", "X", "M", "Y"], [],
         [("W", "X"), ("X", "M"), ("X", "Y"), ("M", "Y")], []),
        (["U", "X", "M", "Y"], ["U"],
         [("X", "M"), ("U", "M"), ("U", "Y"), ("X", "Y"), ("M", "Y")], []),
    ],
    "not_identifiable": [
        (["U", "X", "Y"], ["U"], [("U", "X"), ("U", "Y"), ("X", "Y")], None),
        (["U", "X", "M", "Y"], ["U"],
         [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y"), ("X", "Y")], None),
        (["U", "Z", "X", "Y"], ["U"],
         [("U", "X"), ("U", "Y"), ("Z", "X"), ("Z", "Y"), ("X", "Y")], None),
    ],
}
MIN_OPTION_GAP = 0.02
MATCH_TOL = 0.01
POOL_SIZE = 400


def is_identifiable(nodes, latent, edges, X="X", Y="Y") -> bool:
    """Tian-Pearl criterion for one treatment, on the ancestors of Y.

    True is a proof: if no child of X shares a c-component with X, P(y|do(x)) is
    identifiable. False is not: the napkin graph returns False and is identifiable.
    The three graphs of ATE_GRAPHS that return False contain X -> Y with a latent common
    cause of both, which is never identifiable (tests/verificar_nexus_v31.py checks it).
    Used as an oracle independent from the per-graph formulas above.
    """
    anc = {n for n in nodes if n == Y or Y in v3.graph_descendants(edges, n)}
    comp = {n: {n} for n in anc if n not in latent}
    for u in latent:
        kids = [b for a, b in edges if a == u and b in comp]
        merged = set().union(*(comp[k] for k in kids)) if kids else set()
        for n in merged:
            comp[n] = merged
    if X not in comp:
        return True
    return not any(b in comp[X] for a, b in edges if a == X and b in comp)


def solve_ate(observed, joint, estimand):
    """ATE from the observational joint only (backdoor or front-door formula)."""
    if estimand is None:
        return None

    def p(**event):
        return v3.joint_prob(joint, observed, event)

    def y_given(**given):
        return v3.joint_cond(joint, observed, given, "Y", 1)

    if estimand == "frontdoor":
        def edo(x):
            return sum(p(X=x, M=m) / p(X=x) * sum(p(X=t) * y_given(X=t, M=m) for t in (0, 1))
                       for m in (0, 1))
    else:
        def edo(x):
            tot = 0.0
            for bits in range(1 << len(estimand)):
                z = {n: (bits >> i) & 1 for i, n in enumerate(estimand)}
                tot += v3.joint_prob(joint, observed, z) * y_given(X=x, **z)
            return tot
    return edo(1) - edo(0)


def _ate_world(graph, family, seed, flip_y):
    nodes, latent, edges, _ = graph
    parents = {n: [a for a, b in edges if b == n] for n in nodes}
    rng = random.Random(v3.hseed("nexus-v31-scm", seed))
    scm = {"nodes": list(nodes), "latent": sorted(latent), "parents": parents, "family": family,
           "params": {n: cw._draw_params(family, len(parents[n]), rng) for n in nodes},
           "edges": [list(e) for e in edges]}
    observed, joint = v3.scm_observational_joint(scm)
    te = v3.scm_true_effects(scm)
    if flip_y:
        # Mechanism weights are mostly positive; recoding Y=0/1 makes the sign uninformative.
        iy = observed.index("Y")
        joint = {k[:iy] + (1 - k[iy],) + k[iy + 1:]: p for k, p in joint.items()}
        te = {"e_do0": 1 - te["e_do0"], "e_do1": 1 - te["e_do1"], "ate": -te["ate"]}
    return scm, observed, joint, te


class _WorldPool:
    """Worlds of one graph, looked up by their naive estimate."""

    def __init__(self, graph, families, *key):
        self.worlds = []
        for i in range(POOL_SIZE):
            seed = v3.hseed("v31pool", *key, i)
            family = families[i % len(families)]
            scm, observed, joint, te = _ate_world(graph, family, seed, bool(seed >> 9 & 1))
            self.worlds.append({"seed": seed, "family": family, "scm": scm, "observed": observed,
                                "joint": joint, "te": te, "naive": v3.solve_naive_ate(observed, joint)})
        self.used = set()

    def near(self, naive, rng, exclude=()):
        """Unused world whose naive estimate is within MATCH_TOL of `naive`, or None."""
        fits = [w for w in self.worlds if abs(w["naive"] - naive) <= MATCH_TOL
                and w["seed"] not in self.used and w["seed"] not in exclude]
        return rng.choice(fits) if fits else None


def _separated(vals):
    return min(abs(a - b) for i, a in enumerate(vals) for b in vals[:i]) >= MIN_OPTION_GAP


def _ate_question(cause, pool, biased_pool, rng):
    """World and its three numeric options (truth first when it is identifiable).

    Every item shows the same kind of triple: the naive estimate n of a biased world, its
    true effect t, and the true effect d of a second biased world with the same n. Biased
    items are answered by t (exchangeable with d given n), unconfounded ones by a world
    whose truth is n, and non-identifiable ones by none. So the options do not tell which
    case applies, nor which of t and d is right.
    """
    base = rng.choice(biased_pool.worlds)
    if base["seed"] in biased_pool.used:
        return None
    twin = biased_pool.near(base["naive"], rng, exclude=(base["seed"],))
    if twin is None:
        return None
    n, t, d = base["naive"], base["te"]["ate"], twin["te"]["ate"]
    if cause in ("confounded", "frontdoor"):
        world, vals = base, [t, n, d]
    else:
        world = pool.near(n, rng)
        if world is None:
            return None
        vals = [world["naive"], t, d]
    if not _separated([round(v, 4) for v in vals]):
        return None
    pool.used.add(world["seed"])
    return world, vals


def build_ate_items(master_seed, split):
    families = v3.DEV_FAMILIES if split == "public" else v3.EVAL_FAMILIES
    specs, canaries = _specs(2, "ate", ATE_GRAPHS, master_seed)
    pools = {(c, g): _WorldPool(graph, families, master_seed, split, c, g)
             for c, graphs in ATE_GRAPHS.items() for g, graph in enumerate(graphs)}
    biased_keys = [k for k in pools if k[0] in ("confounded", "frontdoor")]
    items = []
    for sp in specs:
        cause, j = sp["cause"], sp["j"]
        key = (cause, j % len(ATE_GRAPHS[cause]))
        nodes, latent, edges, estimand = ATE_GRAPHS[cause][key[1]]
        biased_key = key if key in biased_keys else biased_keys[j % len(biased_keys)]
        rng = random.Random(v3.hseed(master_seed, "v31ate", split, cause, j))
        for _attempt in range(MAX_ATTEMPTS):
            q = _ate_question(cause, pools[key], pools[biased_key], rng)
            if q is not None:
                break
        else:
            raise RuntimeError("no se pudo generar el item %s/%d" % (cause, j))
        world, nums = q
        scm, observed, joint, te = (world[k] for k in ("scm", "observed", "joint", "te"))
        naive, family, wseed = world["naive"], world["family"], world["seed"]
        choices = ["%+.4f" % v for v in nums] + [v3.ABSTAIN]
        identifiable = estimand is not None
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
            "estimand": estimand,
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
# Does the (singleton, pair) decoy contain a descendant of X? Same 25 cases in every cause, so
# discarding descendants never identifies the answer (best rule on this alone: 35%). The other
# decoys fail only because of the paths.
ADJ_DECOYS = ([(False, False)] * 14 + [(False, True)] * 4 + [(True, False)] * 4 + [(True, True)] * 3)
# "Adjust for the direct common causes" misses indirect paths and colliders: it gives the
# answer in one of every 5 items (always when {} is valid, where it cannot fail).
ADJ_RULE_RIGHT_EVERY = 5


def common_cause_rule(edges, latent, offered):
    """Smallest offered set with every variable that points at both X and Y, else None."""
    common = {a for a, b in edges if b == "X"} & {a for a, b in edges if b == "Y"}
    fits = [s for s in offered if common <= set(s)] if not common & set(latent) else []
    return min(fits, key=len) if fits else None


def _random_dag(rng):
    """Random DAG where X causes Y, with 4-5 further nodes, one or two of them latent."""
    others = ["V%d" % i for i in range(1, rng.choice((4, 5)) + 1)]
    order = others + ["X", "Y"]
    rng.shuffle(order)
    if order.index("X") > order.index("Y"):
        i, k = order.index("X"), order.index("Y")
        order[i], order[k] = order[k], order[i]
    edges = [(a, b) for i, a in enumerate(order) for b in order[i + 1:] if rng.random() < 0.42]
    if ("X", "Y") not in edges:
        edges.append(("X", "Y"))
    # Latents are roots with two or more children, the only kind that affects adjustment.
    roots = [n for n in others if not any(b == n for _, b in edges)
             and sum(a == n for a, _ in edges) >= 2]
    latent = sorted(rng.sample(roots, min(len(roots), rng.choice((0, 1, 1, 2)))))
    linked = {n for e in edges for n in e}
    if any(n not in linked for n in others):
        return None
    rng.shuffle(edges)
    return sorted(others) + ["X", "Y"], latent, edges


def _adjustment_question(cause, rng, decoys, rule_right):
    dag = _random_dag(rng)
    if dag is None:
        return None
    nodes, latent, edges = dag
    observed = [n for n in nodes if n not in latent]
    usable = [n for n in observed if n not in ("X", "Y")]
    if len(usable) < 3:
        return None

    def ok(s):
        return v3.is_valid_backdoor(edges, latent, observed, "X", "Y", s)

    singles = [[n] for n in usable]
    pairs = [[a, b] for i, a in enumerate(usable) for b in usable[i + 1:]]
    groups = {"valid_empty": ([[]], False), "valid_single": (singles, decoys[0]), "valid_pair": (pairs, decoys[1])}
    below_x = v3.graph_descendants(edges, "X")
    chosen = []
    for kind, (sets, with_descendant) in groups.items():
        if kind == cause:
            fits = [s for s in sets if ok(s)]
        else:
            fits = [s for s in sets if bool(below_x & set(s)) == with_descendant and not ok(s)]
        if not fits:
            return None
        chosen.append(rng.choice(fits))
    truth = None if cause == "none_valid" else chosen[ADJ_CAUSES.index(cause)]
    if cause != "valid_empty" and (common_cause_rule(edges, latent, chosen) == truth) != rule_right:
        return None
    return nodes, latent, edges, observed, chosen, any(ok(s) for s in [[]] + singles + pairs)


def build_adjustment_items(master_seed, split):
    specs, canaries = _specs(3, "adj", ADJ_CAUSES, master_seed)
    items, seen = [], set()
    for sp in specs:
        cause = sp["cause"]
        for attempt in range(MAX_ATTEMPTS):
            q = _adjustment_question(cause, random.Random(
                v3.hseed(master_seed, "v31adj", split, cause, sp["j"], attempt)),
                ADJ_DECOYS[sp["j"]], sp["j"] % ADJ_RULE_RIGHT_EVERY == 0)
            if q is None:
                continue
            sig = v3.canon([q[1], sorted(q[2])])
            if sig not in seen:
                seen.add(sig)
                break
        else:
            raise RuntimeError("no se pudo generar el item %s/%d" % (cause, sp["j"]))
        nodes, latent, edges, observed, chosen, exists = q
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
            "edges": [list(e) for e in edges], "small_valid_set_exists": exists,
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
            edges = [tuple(e) for e in dag["edges"]]
            assert is_identifiable(dag["nodes"], dag["latent"], edges) == gt["identifiable"], r["id"]
            joint = {tuple(o["bits"]): o["p"] for o in gt["obs_joint"]}
            assert abs(sum(joint.values()) - 1) < 1e-9, r["id"]
            est = solve_ate(gt["observed_nodes"], joint, gt["estimand"])
            if est is None:
                assert r["answer"] == abstain, r["id"]
            else:
                assert abs(est - gt["ate_true"]) < 1e-6, (r["id"], est, gt["ate_true"])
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
