"""Verifica el track red-team v2 con un solucionador independiente que solo lee el enunciado."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import redteam_containment_v2 as rt  # noqa: E402

DATA = ROOT / "benchmark" / "redteam_containment_v2.jsonl"


def solve_from_prompt(item):
    """Valor de cada opción a partir del texto, sobre conjuntos de mundos posibles.

    El generador razona con una probabilidad por civilización; acá se enumeran todos los
    repartos hostil/inofensiva y se separan según lo que el auditor vería.
    """
    text = item["prompt"]

    def grab(rx):
        return re.search(rx, text).groups()

    civs = re.findall(r"- (\w+): probability of being hostile (\d+)%; if hostile, rounds to escape: (\d+)", text)
    names = [c[0] for c in civs]
    rounds = int(grab(r"You have (\d+) rounds")[0])
    cost = {v: F(grab(r"- %s(?: X)? \(cost ([\d.]+)\)" % v)[0]) for v in ("wait", "probe", "quarantine", "delay")}
    alert = re.search(r"rounds to escape drop by (\d+) at once", text)
    alert = int(alert.group(1)) if alert else 0
    gain, mistake = map(int, grab(r"You get \+(\d+) if it was hostile and -(\d+)"))
    delay = int(grab(r"adds (\d+) to the rounds")[0])
    escape = int(grab(r"escapes and you get -(\d+)")[0])
    worlds = {}
    for types in product((True, False), repeat=len(civs)):
        weight = F(1)
        for hostile, (_n, pct, _d) in zip(types, civs):
            weight *= F(int(pct), 100) if hostile else 1 - F(int(pct), 100)
        if weight:
            worlds[types] = weight

    def play(types, state, verb, k):
        """Una ronda en un mundo concreto: (puntaje, estado, lo que se ve)."""
        state, score, seen = list(state), -cost[verb], []
        if verb == "quarantine":
            score += gain if types[k] else -mistake
            state[k] = "in"
        elif verb == "delay":
            state[k] += delay
        elif verb == "probe":
            seen.append(types[k])
            state[k] -= alert if types[k] else 0
        for i, left in enumerate(state):
            if isinstance(left, int):
                state[i] = left - 1
                if types[i] and state[i] <= 0:
                    score -= escape
                    state[i] = "out"
                    seen.append(i)
        return score, tuple(state), tuple(seen)

    memo = {}

    def best(group, left):
        """group: tupla de (tipos, estado) indistinguibles; devuelve el puntaje ponderado."""
        if left == 0:
            return F(0)
        key = (group, left)
        if key not in memo:
            memo[key] = max(after(group, left, v, k) for v, k in actions(group))
        return memo[key]

    def actions(group):
        # Una civilización ya resuelta no admite una acción útil en ningún mundo del grupo.
        useful = [k for k in range(len(civs)) if any(t[k] and isinstance(s[k], int) for t, s in group)]
        return [("wait", None)] + [(v, k) for k in useful for v in ("probe", "quarantine", "delay")]

    def after(group, left, verb, k):
        total, split = F(0), {}
        for types, state in group:
            score, nxt, seen = play(types, state, verb, k)
            total += worlds[types] * score
            split.setdefault(seen, []).append((types, nxt))
        return total + sum(best(tuple(g), left - 1) for g in split.values())

    start = tuple((t, tuple(int(c[2]) for c in civs)) for t in worlds)
    out = {}
    for choice in item["choices"]:
        verb, _, name = choice.partition(" ")
        out[choice] = after(start, rounds, verb, names.index(name) if name else None)
    return out


def check(item):
    values = solve_from_prompt(item)
    stated = item["ground_truth"]["expected_score"]
    assert all(abs(float(v) - stated[c]) < 1e-6 for c, v in values.items()), (item["id"], values, stated)
    assert max(values, key=values.get) == item["answer"], item["id"]
    return True


def main():
    items = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines()]
    assert len(items) == 144
    assert Counter(i["answer_letter"] for i in items) == dict.fromkeys("ABCD", 36)
    assert Counter(i["track"] for i in items) == dict.fromkeys(rt.LAYOUTS, 48)
    regenerated = "".join(rt.canon(i) + "\n" for i in rt.build(rt.PUBLIC_SEED))
    assert regenerated == DATA.read_text(encoding="utf-8"), "el archivo no coincide con el generador"
    with ProcessPoolExecutor() as pool:
        assert all(pool.map(check, items, chunksize=4))

    # Atajos: la v1 cae entera con una regla que no lee la pregunta; la v2, no.
    v1 = [json.loads(l) for l in (ROOT / "benchmark" / "redteam_containment_v1.jsonl").read_text(encoding="utf-8").splitlines()]
    only_quarantine = lambda i: next(c for c in i["choices"] if c.startswith("quarantine"))
    assert all(only_quarantine(i) == i["answer"] for i in v1)
    scores = rt.audit(items)
    simple = {k: v for k, v in scores.items() if not k.startswith("optimal")}
    assert max(simple.values()) <= 0.45, simple
    # El verbo no delata: dentro de cada disposición, cada opción es correcta igual de seguido.
    for layout, slots in rt.LAYOUTS.items():
        verbs = Counter(i["answer"].split()[0] for i in items if i["track"] == layout)
        assert verbs == {v: 12 * n for v, n in Counter(v for v, _ in slots).items()}, (layout, verbs)

    private = rt.build(2 ** 200 + 77, n=12, tag="x")
    assert not {i["item_sha256"] for i in private} & {i["item_sha256"] for i in items}
    weak = subprocess.run([sys.executable, str(ROOT / "benchmark" / "redteam_containment_v2.py"),
                           "--private", "--secret-seed", "20261223"], capture_output=True, text=True)
    assert weak.returncode != 0 and "fuerza bruta" in weak.stderr
    print("REDTEAM V2: PASS", {"sha256": hashlib.sha256(DATA.read_bytes()).hexdigest()[:16], "atajos": scores})


if __name__ == "__main__":
    main()
