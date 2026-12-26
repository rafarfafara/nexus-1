"""Matched groups of causal graphs for NEXUS-CausalBench v3.1 (Tracks 2 and 3).

All the items of a group share one *local view* and have different answers. The local view
is every arrow that touches X or Y, which variables descend from X, which are latent, the
options, and the number of variables and arrows. Items of a group differ only in arrows
between other variables. A solver limited to the local view gives the same answer to the
whole group, so it is right at most once per group: its expected accuracy cannot exceed
(number of groups) / 100, whatever its rule. That is 31% in Track 3 and 50% in Track 2.

Inside this module a set of variables is a bit mask. `nexus_v3.is_valid_backdoor`, which
enumerates paths, is not used here, so that `nexus_v31.check_ground_truth` can compare both.
"""
from __future__ import annotations

import collections
import functools
import itertools


def bits(mask):
    while mask:
        yield (mask & -mask).bit_length() - 1
        mask &= mask - 1


def mask_of(items):
    return sum(1 << i for i in set(items))


def closure(start, links):
    """Everything reachable from `start`, itself included."""
    seen = todo = start
    while todo:
        new = 0
        for v in bits(todo):
            new |= links[v]
        todo = new & ~seen
        seen |= todo
    return seen


def adjacency(n, edges):
    parents, children = [0] * n, [0] * n
    for a, b in edges:
        parents[b] |= 1 << a
        children[a] |= 1 << b
    return parents, children


def blocks_backdoors(parents, x, y, s):
    """S separates X from Y once the arrows out of X are cut (moralized ancestral graph)."""
    cut = [p if v == x else p & ~(1 << x) for v, p in enumerate(parents)]
    linked = [0] * len(parents)
    for v in bits(closure(s | 1 << x | 1 << y, cut)):
        family = cut[v] | 1 << v
        for u in bits(family):
            linked[u] |= family & ~s
    return not closure(1 << x, linked) >> y & 1


# ===========================================================================
# Track 3: is {}, a singleton or a pair a valid backdoor set?
# ===========================================================================
ADJ_VARS = 5
# kind: (groups per exam, answers, X-descendant in the singleton, in the pair, direct common cause).
# Answers: 0 = {}, 1 = singleton, 2 = pair, 3 = none. Every answer totals 25 items.
ADJ_KINDS = {
    "all_four": (13, (0, 1, 2, 3), False, False, False),
    "bad_singleton": (3, (0, 2, 3), True, False, False),
    "bad_pair": (3, (0, 1, 3), False, True, False),
    "common_cause": (6, (1, 2, 3), False, False, True),
    "bad_pair_two": (3, (0, 1), False, True, False),
    "bad_singleton_two": (3, (0, 2), True, False, False),
}


def _adjustment_group(rng, kind, tries=250):
    """{answer: arrows}, latent mask, singleton and pair of one random local view, or None."""
    _, want, bad_single, bad_pair, common = ADJ_KINDS[kind]
    n = ADJ_VARS
    x, y, variables = n, n + 1, range(n)
    latent = mask_of(rng.sample(variables, rng.choice((0, 1, 1, 2))))
    roles = [rng.choice(("", "", "", "", "X", "X", "Y", "Y")) for _ in variables]
    if bad_single or bad_pair:
        roles[rng.randrange(n)] = "child"
    if common:
        roles[rng.randrange(n)] = "XY"
    observed = [v for v in variables if not latent >> v & 1]
    into_x = mask_of(v for v in variables if "X" in roles[v])
    into_y = mask_of(v for v in variables if "Y" in roles[v])
    children = mask_of(v for v in variables if roles[v] == "child")
    if not into_x or not into_y or children & latent:
        return None
    single = 1 << rng.choice(observed)
    pair = mask_of(rng.sample(observed, 2))
    if into_x & into_y & ~(single & pair):      # every offered set but {} has the common causes
        return None
    n_inner, slots = rng.choice((3, 4, 5)), list(itertools.combinations(variables, 2))
    local = [(v, x) for v in bits(into_x)] + [(v, y) for v in bits(into_y)] \
        + [(x, v) for v in bits(children)] + [(x, y)]
    found = {}                                  # descendants of X -> answer -> arrows
    for attempt in range(tries):
        if attempt == 60 and len(set().union(*found.values())) < len(want) - 1:
            return None
        rank = list(variables)
        rng.shuffle(rank)
        inner = [(a, b) if rank[a] < rank[b] else (b, a) for a, b in rng.sample(slots, n_inner)]
        parents, kids = adjacency(n + 2, inner + local)
        below = closure(1 << x, kids) & ~(1 << x)
        if below & into_x or any(parents[u] or bin(kids[u]).count("1") < 2 for u in bits(latent)) \
                or any(not (parents[v] | kids[v]) for v in variables) \
                or bool(below & single) != bad_single or bool(below & pair) != bad_pair:
            continue
        valid = [not s & below and blocks_backdoors(parents, x, y, s) for s in (0, single, pair)]
        answer = valid.index(True) if any(valid) else 3
        if sum(valid) > 1 or answer not in want:
            continue
        group = found.setdefault(below, {})
        group.setdefault(answer, inner + local)
        if len(group) == len(want):
            return group, latent, single, pair
    return None


def adjustment_groups(rng, max_attempts=200000):
    """The matched groups of one exam: [(kind, {answer: arrows}, latent, singleton, pair)]."""
    out = []
    for kind, (count, *_rest) in ADJ_KINDS.items():
        for _ in range(count):
            for _attempt in range(max_attempts):
                group = _adjustment_group(rng, kind)
                if group:
                    out.append((kind, *group))
                    break
            else:
                raise RuntimeError("no matched group of kind %s" % kind)
    return out


# ===========================================================================
# Track 2: is the effect of X on Y identifiable, and how?
# ===========================================================================
# Variables 0-1 are observed, 2-3 latent. These are the two pairs of causes that share many
# local views; only one view admits the four causes.
ATE_X, ATE_Y = 4, 5
ATE_CAUSES = ("confounded", "frontdoor", "unconfounded", "not_identifiable")
ATE_KINDS = {
    "identifiable_or_not": (25, ("frontdoor", "not_identifiable")),
    "biased_or_not": (25, ("confounded", "unconfounded")),
}


def _ate_cause(edges, n_observed, n_latent):
    """Cause of a graph, or None when X does not affect Y or these criteria do not decide."""
    x, y = ATE_X, ATE_Y
    parents, kids = adjacency(6, edges)
    below = closure(1 << x, kids) & ~(1 << x)
    if not below >> y & 1:
        return None
    toward_y = closure(1 << y, parents)
    on_the_way = kids[x] & toward_y
    latents = [u for u in range(2, 2 + n_latent)]
    if any(kids[u] >> x & 1 and kids[u] & on_the_way for u in latents):
        return "not_identifiable"               # X and one of its children share a latent cause
    if blocks_backdoors(parents, x, y, 0):
        return "unconfounded"
    usable = [v for v in range(n_observed) if not below >> v & 1]
    if any(blocks_backdoors(parents, x, y, mask_of(s))
           for r in range(1, len(usable) + 1) for s in itertools.combinations(usable, r)):
        return "confounded"
    component, grew = 1 << x, True              # c-component of X among the ancestors of Y
    while grew:
        merged = component
        for u in latents:
            if kids[u] & toward_y & component:
                merged |= kids[u] & toward_y
        component, grew = merged, merged != component
    return None if component & on_the_way else "frontdoor"


def _is_acyclic(parents):
    left = (1 << len(parents)) - 1
    while left:
        roots = mask_of(v for v in bits(left) if not parents[v] & left)
        if not roots:
            return False
        left &= ~roots
    return True


@functools.lru_cache(maxsize=1)
def ate_views():
    """local view -> cause -> graphs, for every graph with 1-2 observed and 0-2 latent extras."""
    x, y = ATE_X, ATE_Y
    observed_roles = ((), ("in", x), ("in", y), ("in", x, y), ("out", x), ("mediator",), ("out", y))
    latent_roles = ((), ("in", x), ("in", y), ("in", x, y))

    def arrows(v, role):
        if not role:
            return []
        if role[0] == "mediator":
            return [(x, v), (v, y)]
        return [(v, t) if role[0] == "in" else (t, v) for t in role[1:]]

    views = collections.defaultdict(lambda: collections.defaultdict(list))
    for n_obs, n_lat in itertools.product((1, 2), (0, 1, 2)):
        between = [(2 + u, v) for u in range(n_lat) for v in range(n_obs)]
        among = ([()] + ([((0, 1),), ((1, 0),)] if n_obs == 2 else []))
        for obs in itertools.combinations_with_replacement(observed_roles, n_obs):
            for lat in itertools.combinations_with_replacement(latent_roles, n_lat):
                for direct in ((), ((x, y),)):
                    local = [e for v, r in enumerate(obs) for e in arrows(v, r)] \
                        + [e for u, r in enumerate(lat) for e in arrows(2 + u, r)] + list(direct)
                    for extra in among:
                        for k in range(len(between) + 1):
                            for more in itertools.combinations(between, k):
                                edges = local + list(extra) + list(more)
                                parents, kids = adjacency(6, edges)
                                used = [*range(n_obs), *range(2, 2 + n_lat)]
                                if any(bin(kids[u]).count("1") < 2 for u in used[n_obs:]) \
                                        or any(not (parents[v] | kids[v]) for v in used[:n_obs]) \
                                        or not _is_acyclic(parents):
                                    continue
                                cause = _ate_cause(edges, n_obs, n_lat)
                                if cause:
                                    below = closure(1 << x, kids)
                                    views[(n_obs, n_lat, obs, lat, direct, len(edges), below)][cause].append(edges)
    return {k: dict(v) for k, v in views.items()}


def ate_groups(rng):
    """The matched groups of one exam: [(kind, {cause: arrows}, n_observed, n_latent)]."""
    out = []
    for kind, (count, causes) in ATE_KINDS.items():
        fits = [k for k, g in ate_views().items() if set(causes) <= set(g)]
        chosen = []
        while len(chosen) < count:              # use every view before repeating one
            chosen += rng.sample(fits, len(fits))
        for view in chosen[:count]:
            graphs = ate_views()[view]
            out.append((kind, {c: rng.choice(graphs[c]) for c in causes}, view[0], view[1]))
    return out


if __name__ == "__main__":
    import random
    import time
    t0 = time.perf_counter()
    for kind_, (_n, causes_) in ATE_KINDS.items():
        print(kind_, sum(set(causes_) <= set(g) for g in ate_views().values()), "local views")
    print("views %.2fs" % (time.perf_counter() - t0))
    t0 = time.perf_counter()
    print(len(adjustment_groups(random.Random(3))), "adjustment groups %.2fs" % (time.perf_counter() - t0))
