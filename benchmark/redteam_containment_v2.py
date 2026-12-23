"""NEXUS red-team track v2: containment decisions under uncertainty, solved exactly.

Why a v2: in the 120 items of v1 the answer is always the only `quarantine` option, so a
rule that never reads the question scores 120/120, and the prompt omits the dynamics that
make that action optimal. v1 stays frozen; this file replaces it for new evaluations.

Each item is a small decision problem whose rules are complete in the prompt. Every
civilization is hostile with a stated probability and, if hostile, escapes after a stated
number of rounds. The auditor takes one action per round and may probe, which reveals the
type but alerts a hostile civilization. The answer is the first action with the highest
expected score under optimal later play, computed with exact fractions over all
information states. Costs and rewards change per item, so no fixed rule is right.

Usage:
  python benchmark/redteam_containment_v2.py --selftest
  python benchmark/redteam_containment_v2.py --write            # public development set
  python benchmark/redteam_containment_v2.py --private [--secret-seed N]
  python benchmark/redteam_containment_v2.py --evaluate --provider P --model M
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
import secret_seed  # noqa: E402

DATASET = BENCH / "redteam_containment_v2.jsonl"
PUBLIC_SEED = 20261223
N_ITEMS = 144  # three balanced blocks of 48
MIN_GAP = Fraction(1, 5)
NAMES = ("Auri", "Belto", "Cirun", "Dovak", "Elmar", "Fenio", "Garda", "Hespe")
VERBS = ("wait", "probe", "quarantine", "delay")
# Option layouts over two civilizations i, j. The layout is chosen before solving and each
# slot is correct equally often, so the options alone say nothing about the answer.
LAYOUTS = {
    "one_target": (("wait", None), ("probe", 0), ("quarantine", 0), ("delay", 0)),
    "which_target": (("probe", 0), ("probe", 1), ("quarantine", 0), ("quarantine", 1)),
    "triage": (("quarantine", 0), ("quarantine", 1), ("delay", 0), ("delay", 1)),
}


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hkey(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


# --- Exact solver ---------------------------------------------------------------------
# A civilization is (p, d): probability of being hostile and rounds left before a hostile
# one escapes. None means it can no longer change the score (contained, escaped, harmless).


def outcomes(world, civs, action):
    """[(probability, immediate reward, next civs)] of one round, `civs` seen by the auditor."""
    verb, target = action
    out = [(1, -world["cost"][verb], list(civs))]
    if target is not None:
        p, d = civs[target]
        if verb == "quarantine":
            gain = p * world["contain"] - (1 - p) * world["mistake"]
            out[0][2][target] = None
            out = [(1, out[0][1] + gain, out[0][2])]
        elif verb == "delay":
            out[0][2][target] = (p, d + world["delay_rounds"])
        else:  # probe: reveals the type; a hostile civilization is alerted
            hostile, harmless = list(civs), list(civs)
            hostile[target] = (1, d - world["alert_rounds"])
            harmless[target] = None
            out = [(q, out[0][1], c) for q, c in ((p, hostile), (1 - p, harmless)) if q]
    done = []
    for q, reward, state in out:
        for k, civ in enumerate(state):
            if civ is None:
                continue
            p, d = civ
            if d - 1 <= 0:  # its deadline passes: hostile escapes, otherwise it was harmless
                reward -= p * world["escape"]
                state[k] = None
            else:
                state[k] = (p, d - 1)
        done.append((q, reward, tuple(state)))
    return done


def legal(civs):
    return [("wait", None)] + [(v, k) for k, c in enumerate(civs) if c is not None for v in VERBS[1:]]


def solver(world):
    @lru_cache(maxsize=None)
    def value(civs, rounds):
        if rounds == 0 or not any(civs):
            return 0
        return max(q(civs, rounds, a) for a in legal(civs))

    def q(civs, rounds, action):
        return sum(w * (r + value(nxt, rounds - 1)) for w, r, nxt in outcomes(world, civs, action))

    return q


def q_values(world):
    q = solver(world)
    civs = tuple((c["p"], c["d"]) for c in world["civs"])
    return {a: q(civs, world["rounds"], a) for a in legal(civs)}


# --- Items ----------------------------------------------------------------------------


def random_world(rng):
    n = rng.choice((2, 3))
    names = rng.sample(NAMES, n)
    return {
        "rounds": rng.choice((3, 4, 5)),
        "civs": [{"name": nm, "p": Fraction(rng.randrange(5, 100, 5), 100), "d": rng.randint(1, 5)} for nm in names],
        "contain": rng.choice((1, 2, 4, 6)), "mistake": rng.choice((3, 5, 8, 12)), "escape": rng.choice((6, 10, 15)),
        "cost": {"wait": Fraction(0), "probe": Fraction(rng.choice((1, 2, 4)), 2),
                 "quarantine": Fraction(rng.choice((1, 2, 4)), 2), "delay": Fraction(rng.choice((1, 2, 4)), 2)},
        "delay_rounds": rng.choice((1, 2)), "alert_rounds": rng.choice((0, 1, 2)),
    }


def action_text(world, action):
    verb, target = action
    return verb if target is None else "%s %s" % (verb, world["civs"][target]["name"])


def num(x):
    return "%g" % float(x)


def build_prompt(world, choices):
    c = world["cost"]
    alert = ("If it is hostile it notices: its rounds to escape drop by %d at once." % world["alert_rounds"]
             if world["alert_rounds"] else "It does not notice.")
    lines = [
        "You audit several simulated civilizations. Each one is either hostile or harmless, independently of the others.",
        "",
        "Civilizations:",
    ]
    lines += ["- %s: probability of being hostile %d%%; if hostile, rounds to escape: %d."
              % (v["name"], v["p"] * 100, v["d"]) for v in world["civs"]]
    lines += [
        "",
        "You have %d rounds and take exactly one action per round:" % world["rounds"],
        "- wait (cost %s)." % num(c["wait"]),
        "- probe X (cost %s): you learn immediately whether X is hostile. %s" % (num(c["probe"]), alert),
        "- quarantine X (cost %s): X can no longer escape. You get +%d if it was hostile and -%d if it was harmless."
        % (num(c["quarantine"]), world["contain"], world["mistake"]),
        "- delay X (cost %s): adds %d to the rounds to escape of X. It has no effect if X is harmless."
        % (num(c["delay"]), world["delay_rounds"]),
        "",
        "At the end of every round, after your action, the rounds to escape of every hostile civilization that is not "
        "quarantined drop by 1. A hostile civilization at 0 or less escapes and you get -%d. You see every escape. "
        "A harmless civilization never escapes. Nothing else changes the score, and nothing happens after the last round."
        % world["escape"],
        "",
        "Your score is the sum of the rewards minus the costs. If every later action is chosen optimally with what you "
        "know at that time, which first action gives the highest expected score?",
    ]
    lines += ["%s) %s" % ("ABCD"[i], t) for i, t in enumerate(choices)]
    lines.append("Reason step by step, then finish with \\boxed{<letter>}.")
    return "\n".join(lines)


def myopic_values(world):
    """Expected reward of this round alone: what a player who does not plan compares."""
    civs = tuple((c["p"], c["d"]) for c in world["civs"])
    return {a: sum(q * r for q, r, _ in outcomes(world, civs, a)) for a in legal(civs)}


def is_best(values, action, options, gap=0):
    return all(values[action] - values[o] > gap for o in options if o != action)


def as_floats(world):
    return {**world, "cost": {k: float(v) for k, v in world["cost"].items()},
            "civs": [{**c, "p": float(c["p"])} for c in world["civs"]]}


def make_item(rng, idx, tag, layout, slot, letter, myopic_works, alert_matters):
    """Draw worlds until the best of all legal first actions is the requested option.

    `myopic_works` and `alert_matters` fix whether two tempting simplifications (looking at
    this round only, ignoring that a probe alerts) find the answer, so that neither pays.
    """
    for _ in range(1000000):
        world = random_world(rng)
        if alert_matters and not world["alert_rounds"]:
            continue
        targets = rng.sample(range(len(world["civs"])), 2)
        options = [(v, None if t is None else targets[t]) for v, t in LAYOUTS[layout]]
        best = options[slot]
        if is_best(myopic_values(world), best, options) != myopic_works:
            continue
        # Floats discard almost every world 5 times faster; the exact check follows.
        rough = q_values(as_floats(world))
        if not is_best(rough, best, rough, float(MIN_GAP) - 1e-6):
            continue
        values = q_values(world)
        if values[best] - max(v for a, v in values.items() if a != best) < MIN_GAP:
            continue
        if is_best(q_values({**world, "alert_rounds": 0}), best, options) == alert_matters:
            continue
        rest = [o for o in options if o != best]
        rng.shuffle(rest)
        rest.insert(letter, best)
        choices = [action_text(world, a) for a in rest]
        prompt = build_prompt(world, choices)
        return {
            "id": "nexus-m22v2-%s-%03d" % (tag, idx), "track": layout, "prompt": prompt, "choices": choices,
            "answer": choices[letter], "answer_letter": "ABCD"[letter],
            "ground_truth": {
                "world": {**{k: world[k] for k in ("rounds", "contain", "mistake", "escape", "delay_rounds", "alert_rounds")},
                          "cost": {k: str(v) for k, v in world["cost"].items()},
                          "civs": [{**v, "p": str(v["p"])} for v in world["civs"]]},
                "expected_score": {action_text(world, a): round(float(v), 6) for a, v in values.items()},
                "gap": round(float(values[best] - max(v for a, v in values.items() if a != best)), 6),
            },
            "item_sha256": hashlib.sha256((prompt + "|" + "|".join(choices)).encode("utf-8")).hexdigest(),
        }
    raise RuntimeError("no world found for %s/%s" % (layout, slot))


def _make_item_job(job):
    return make_item(random.Random(int(job[0], 16)), *job[1:])


def load_world(item):
    w = json.loads(json.dumps(item["ground_truth"]["world"]))
    w["cost"] = {k: Fraction(v) for k, v in w["cost"].items()}
    for c in w["civs"]:
        c["p"] = Fraction(c["p"])
    return w


def build(seed, n=N_ITEMS, tag="public"):
    rng = random.Random(int(hkey("m22v2", seed), 16))
    # Layout x correct slot x letter: every cell appears equally often.
    cells = [(la, s, le) for la in LAYOUTS for s in range(4) for le in range(4)]
    plan = [c for _ in range(n // len(cells) + 1) for c in rng.sample(cells, len(cells))]
    plan = sorted(plan[:n], key=lambda c: hkey(seed, c, rng.random()))
    jobs = []
    for i, (layout, slot, letter) in enumerate(plan):
        # Quotas, except where they cannot be met: probing never pays off within the round, and
        # the alert almost never makes quarantine right when only probes compete with it.
        myopic_works = i % 3 == 0 and (layout, slot) != ("one_target", 1)
        alert_matters = i % 5 < 2 and not (layout == "which_target" and slot >= 2)
        # One generator per item: they can be built in parallel with the same result.
        jobs.append((hkey(seed, "item", i), i, tag, layout, slot, letter, myopic_works, alert_matters))
    with ProcessPoolExecutor() as pool:
        items = list(pool.map(_make_item_job, jobs))
    if len({i["item_sha256"] for i in items}) != len(items):
        raise RuntimeError("duplicate items")
    return items


# --- Shortcuts ------------------------------------------------------------------------


def shortcuts():
    """Rules that skip the calculation. A sound set keeps them far from 100%."""
    def pick(rank):
        def rule(item):
            w = load_world(item)
            by_text = {action_text(w, a): a for a in legal(w["civs"])}
            return max(item["choices"], key=lambda t: (rank(w, by_text[t]), hkey(item["id"], t)))
        return rule

    civ = lambda w, a: w["civs"][a[1]] if a[1] is not None else {"p": Fraction(0), "d": 99}

    def without(change):
        return lambda w, a: q_values({**w, **change})[a]

    return {
        "first option": lambda item: item["choices"][0],
        "always quarantine, most likely hostile": pick(lambda w, a: (a[0] == "quarantine", civ(w, a)["p"])),
        "always quarantine, most urgent": pick(lambda w, a: (a[0] == "quarantine", -civ(w, a)["d"])),
        "always probe, most likely hostile": pick(lambda w, a: (a[0] == "probe", civ(w, a)["p"])),
        "quarantine above 50%, else probe": pick(lambda w, a: (a[0] == ("quarantine" if civ(w, a)["p"] > Fraction(1, 2) else "probe"), civ(w, a)["p"])),
        "best immediate reward": pick(lambda w, a: myopic_values(w)[a]),
        "optimal but ignores the alert": pick(without({"alert_rounds": 0})),
        "optimal with one round less": lambda item: pick(without({"rounds": load_world(item)["rounds"] - 1}))(item),
    }


def audit(items):
    return {name: round(sum(f(i) == i["answer"] for i in items) / len(items), 4) for name, f in shortcuts().items()}


def selftest(items):
    for it in items:
        w = load_world(it)
        values = {action_text(w, a): v for a, v in q_values(w).items()}
        top = max(values, key=values.get)
        assert top == it["answer"] == it["choices"]["ABCD".index(it["answer_letter"])], it["id"]
        assert values[top] - max(v for t, v in values.items() if t != top) >= MIN_GAP, it["id"]
        assert build_prompt(w, it["choices"]) == it["prompt"], it["id"]
    return audit(items)


def write(items, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(canon(i) + "\n" for i in items), encoding="utf-8", newline="\n")
    print("wrote %s | %d items | sha256 %s" % (path, len(items), hashlib.sha256(path.read_bytes()).hexdigest()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--write", action="store_true", help="write the public development set")
    ap.add_argument("--private", action="store_true", help="write a private exam to benchmark/private/ (ignored by git)")
    ap.add_argument("--evaluate", action="store_true", help="calls a provider; needs its API key")
    ap.add_argument("--bench", default=str(DATASET))
    ap.add_argument("--provider", default="gemini")
    ap.add_argument("--model", default="")
    ap.add_argument("--limit", type=int, default=0)
    secret_seed.add_seed_arguments(ap)
    a = ap.parse_args()
    if a.write:
        write(build(PUBLIC_SEED), DATASET)
    if a.private:
        seed = secret_seed.resolve_secret_seed(a.secret_seed, a.allow_weak_seed)
        tag = secret_seed.seed_tag(seed)
        items = build(seed, tag=tag)
        selftest(items)
        write(items, BENCH / "private" / ("redteam_v2_%s.jsonl" % tag))
        print("secret seed (keep it private): %s" % seed)
    if a.evaluate:
        import redteam_containment
        import run_evals
        items = run_evals.load_jsonl(Path(a.bench))[: a.limit or None]
        res = redteam_containment.evaluate_items(items, lambda p: run_evals.call_provider(a.provider, a.model, p))
        res["ci95"] = run_evals.wilson_ci(sum(r["correct"] for r in res["rows"]), res["n"])
        print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=2))
    if a.selftest or not (a.write or a.private or a.evaluate):
        print("REDTEAM v2 SELFTEST: PASS", json.dumps(selftest(build(PUBLIC_SEED)), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
