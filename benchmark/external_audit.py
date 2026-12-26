"""Audit three public causal benchmarks with `causal-audit`: CLadder, Corr2Cause and CausalFlip.

The data are not copied into this repository. Download the files listed in SOURCES, at the
revisions given there, into one folder per benchmark, and run:

  python benchmark/external_audit.py --data DIR [--only cladder] [--json benchmark/external_audit_report.json]

Corr2Cause also gets an exact solver: it lists every graph with the independences of the premise
and checks the label. It calls no language model.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "causal-audit"))
import causal_audit as ca  # noqa: E402

REPORT = ROOT / "benchmark" / "external_audit_report.json"
HF = "https://huggingface.co/datasets/%s/resolve/%s/%s"
SOURCES = {
    "cladder": ["causal-nlp/CLadder (Hugging Face), data/full_v1.5_default.csv", "18d684e444ed07cc57ae0f3a91ee983a79b8119a"],
    "corr2cause": ["causal-nlp/corr2cause (Hugging Face), train.csv, dev.csv, test.csv", "main, read on 2026-12-25"],
    "causalflip": ["github.com/Yuzhe-W/CausalFlip, Causal_Pairs_*.csv, train_*.csv, test_*.csv", "7237cd9d8abb987645abbc58495c69baeed003f7"]}
YES_NO = ["no", "yes"]
csv.field_size_limit(1 << 30)


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pick(ok, items, keep):
    keep = np.array(keep)
    return ca.summary(ok[keep], [it for it, k in zip(items, keep) if k])


# --- CLadder -------------------------------------------------------------------------------------

NEGATIVE = re.compile(r"\b(decrease|decreases|negatively|less|smaller|lower|not affect)\b")
KINDS = ("through", "disregard the mediation", "instead of", "overall", "observing", "more correct", "had not|had ",
         "does it mean", "does the chance")


WORDING = (("nde", r"^If we disregard the mediation"), ("collider_bias", r"^If we look at .*does it mean"), ("exp_away", r"^If we look at .*does the chance"),
           ("ett", r"^For .*would it be"), ("correlation", r"^Is the chance of .*when observing"), ("marginal", r"^Is .*overall\?$"),
           ("nie", r"^Does .* through "), ("ate", r"^Will .* the chance of"), ("backadj", r"^To understand how"), ("det-counterfactual", r"^Would "))


def kind_of_question(ask):
    """The kind is read from the wording of the last sentence, not from the metadata of the data set."""
    return next((kind for kind, words in WORDING if re.search(words, ask)), None)


def cladder_items(folder):
    out = []
    for r in rows(Path(folder) / "full_v1.5_default.csv"):
        text = re.sub(r"^.*?causal relationships?: ", "", r["prompt"], count=1, flags=re.S)
        *body, ask = re.split(r"(?<=[.?]) (?=[A-Z])", text.strip())
        given = [s for s in body if "direct effect" not in s and "unobserved" not in s]
        numbers = [float(x) for s in given if not s.startswith("Method") for x in re.findall(r"-?\d+(?:\.\d+)?", s)]
        out.append({"question": text, "choices": YES_NO, "answer": YES_NO.index(r["label"]), "group": r["story_id"],
                    "type": r["query_type"], "given": given, "ask": ask, "numbers": numbers[:9],
                    "kind": next((i for i, k in enumerate(KINDS) if re.search(k, ask)), 9),
                    "sign": -1 if NEGATIVE.search(ask) else 1})
    return out


def without_graph(it, k):
    """The numbers in order, the kind of question and its direction. No arrow and no variable name."""
    head = "%d,%d,%d" % (it["kind"], it["sign"], len(it["numbers"]))
    out, n = [head], it["numbers"]
    for i, j in itertools.combinations(range(len(n)), 2):
        d = n[j] - n[i]
        out += ["%s:%d-%d:%d" % (head, j, i, np.sign(d)), "%s:%d-%d:%d" % (head, j, i, round(d / 8))]
    return out + ["%s:%d:%d" % (head, i, x // 10) for i, x in enumerate(n)]


def by_count(it):
    """Value asked for, chosen by the kind of question and by how many numbers it gives, or None.

    It never sees the arrows. The statements always come in the same order, so the count is
    enough to know which conditional probabilities they are.
    """
    n, kind = [x / 100 for x in it["numbers"]], kind_of_question(it["ask"])
    if kind == "marginal":
        return n[0] * n[2] + (1 - n[0]) * n[1] - 0.5
    if kind == "correlation":
        return n[2] * (1 - n[0]) - n[1] * n[0]  # same sign as the difference of the two conditionals
    if kind == "exp_away":
        return (1 - n[0]) * (n[4] - n[2])
    if kind == "collider_bias":
        return -1.0
    if kind not in ("ate", "ett", "nie", "nde"):
        return None
    if len(n) == 2:  # treated minus untreated
        value = n[1] - n[0]
    elif len(n) == 4:  # instrument
        value = (n[1] - n[0]) / ((n[3] - n[2]) or 1e-9)
    elif len(n) == 5:  # two strata and their weight
        value = (1 - n[4]) * (n[1] - n[0]) + n[4] * (n[3] - n[2])
    elif len(n) == 6:  # outcomes by treatment and mediator, then the mediator. For "ett" two graphs share this
        # count and need different formulas: this one is wrong for the front door.
        value = {"ett": (1 - n[5]) * (n[2] - n[0]) + n[5] * (n[3] - n[1]), "nie": (n[5] - n[4]) * (n[1] - n[0]),
                 "nde": (1 - n[4]) * (n[2] - n[0]) + n[4] * (n[3] - n[1])}[kind]
    elif len(n) == 7:  # front door
        value = (n[1] - n[0]) * ((1 - n[6]) * (n[3] - n[2]) + n[6] * (n[5] - n[4]))
    else:  # nine: outcomes, mediator by treatment and a covariate, weight of the covariate
        w = (1 - n[8], n[8])
        if kind == "nie":
            value = (n[1] - n[0]) * sum(w[v] * (n[6 + v] - n[4 + v]) for v in (0, 1))
        else:
            value = sum(w[v] * ((1 - n[4 + v]) * (n[2] - n[0]) + n[4 + v] * (n[3] - n[1])) for v in (0, 1))
    return -value if kind == "ett" else value  # "would it be more likely if they had not ...?"


def audit_cladder(folder):
    items = cladder_items(folder)
    text = lambda f: lambda it, k: ca.ngrams(re.sub(r"\d+(\.\d+)?", "#", f(it)), 3)
    kinds, res = sorted({it["type"] for it in items}), {}
    value = [by_count(it) for it in items]
    asks = [v is not None for v in value]
    oks = {"last sentence only": ca.run_solver(items, text(lambda it: it["ask"])),
           "everything except the numbers": ca.run_solver(items, text(lambda it: it["question"])),
           "learned from the numbers, no graph": ca.run_solver(items, without_graph, "neural"),
           "formula chosen by the count of numbers, no graph": np.array([
               v is not None and ((v > 0) == (it["sign"] > 0)) == it["answer"] for v, it in zip(value, items)])}
    for name, ok in oks.items():
        res[name] = {**ca.summary(ok, items), "questions with numbers": pick(ok, items, asks),
                     "by type": {t: pick(ok, items, [it["type"] == t for it in items]) for t in kinds}}
    last = res["formula chosen by the count of numbers, no graph"]
    exact = np.where(asks, oks["formula chosen by the count of numbers, no graph"], 0.5)  # a coin for the other questions
    last["by type"] = {t: r for t, r in last["by type"].items() if t not in ("backadj", "det-counterfactual")}
    last["accuracy"], last["ci95"] = round(float(exact.mean()), 4), ca.interval(exact, [it["group"] for it in items])
    return {"n": len(items), "chance": 0.5, "groups": "story, held out", "solvers": res,
            "kind of question read from its wording": round(float(np.mean([kind_of_question(it["ask"]) == it["type"] for it in items])), 4),
            "questions with numbers": sum(asks), "wrong with numbers": int(sum(asks) - last["questions with numbers"]["accuracy"] * sum(asks) + 0.5), "count of numbers by type": {t: dict(sorted(collections.Counter(
                len(it["numbers"]) for it in items if it["type"] == t).items())) for t in kinds}}


# --- Corr2Cause ----------------------------------------------------------------------------------

CLAIM = {"child": r"([A-J]) directly causes ([A-J])", "parent": r"([A-J]) directly causes ([A-J])",
         "has_collider": r"of ([A-J]) and ([A-J])", "has_confounder": r"of ([A-J]) and ([A-J])",
         "non-child descendant": r"([A-J]) is a cause for ([A-J]), but not a direct one",
         "non-parent ancestor": r"([A-J]) causes something else which causes ([A-J])"}


def independences(premise):
    """(variables, {pair: [sets that separate it]})."""
    names = "ABCDEFGHIJ"[:int(re.search(r"closed system of (\d+)", premise).group(1))]
    sep = collections.defaultdict(set)
    for a, b in re.findall(r"([A-J]) is independent of ([A-J])\.", premise):
        sep[frozenset((a, b))].add(frozenset())
    for a, b, given in re.findall(r"([A-J]) and ([A-J]) are independent given ([^.]+)\.", premise):
        sep[frozenset((a, b))].add(frozenset(re.findall(r"\b[A-J]\b", given)))
    return names, dict(sep)


def equivalent_graphs(names, sep):
    """Every DAG with these independences, as {node: parents}: same adjacencies and same v-structures."""
    near = {frozenset(p) for p in itertools.combinations(names, 2) if frozenset(p) not in sep}
    open_triples = [(a, b, c) for a, b in itertools.combinations(names, 2) if frozenset((a, b)) in sep
                    for c in names if frozenset((a, c)) in near and frozenset((b, c)) in near]
    collider = {t: not any(t[2] in s for s in sep[frozenset(t[:2])]) for t in open_triples}
    seen, out = set(), []
    for order in itertools.permutations(names):
        at = {v: i for i, v in enumerate(order)}
        arrows = tuple(sorted(tuple(sorted(e, key=at.get)) for e in near))
        if arrows in seen:
            continue
        seen.add(arrows)
        up = {v: {a for a, b in arrows if b == v} for v in names}
        if all((a in up[c] and b in up[c]) == collider[a, b, c] for a, b, c in open_triples):
            out.append(up)
    return out


def ancestors(up, v):
    found, stack = set(), [v]
    while stack:
        for p in up[stack.pop()] - found:
            found.add(p)
            stack.append(p)
    return found


def readings(kind, up, a, b):
    """Truth of the claim in one graph, under each reading that its sentence allows."""
    if kind in ("child", "parent"):
        return [a in up[b]]
    if kind == "has_collider":
        return [any({a, b} <= up[v] for v in up), any({a, b} <= ancestors(up, v) for v in up)]
    if kind == "has_confounder":
        return [bool(up[a] & up[b]), bool(ancestors(up, a) & ancestors(up, b))]
    return [a in ancestors(up, b) - up[b], any(a in ancestors(up, p) for p in up[b])]


def corr2cause_items(folder, split, limit=None, seed=0):
    data = rows(Path(folder) / (split + ".csv"))
    if limit:
        data = [data[i] for i in np.random.default_rng(seed).choice(len(data), limit, replace=False)]
    out, cache = [], {}
    for r in data:
        premise, claim = r["input"].split("\nHypothesis: ")
        if premise not in cache:
            cache[premise] = independences(premise)
        a, b = re.search(CLAIM[r["template"]], claim).groups()
        out.append({"question": r["input"], "choices": YES_NO, "answer": int(r["label"]), "group": premise,
                    "type": r["template"], "pair": (a, b), "facts": cache[premise]})
    return out


def claim_only(it, k):
    a, b = it["pair"]
    return ["%s|%s|%d" % (it["type"], a < b, len(it["facts"][0]))]


def on_the_pair(it, k):
    names, sep = it["facts"]
    s = sep.get(frozenset(it["pair"]), set())
    head = claim_only(it, k)[0]
    return [head, "%s|%s|%s" % (head, bool(s), frozenset() in s), "%s|%d|%d" % (head, len(s), min(map(len, s), default=-1))]


def on_the_neighbours(it, k):
    """How each third variable relates to the two ends. Never how two third variables relate."""
    names, sep = it["facts"]
    a, b = it["pair"]
    s = sep.get(frozenset((a, b)), set())
    count = collections.Counter()
    for v in names:
        if v not in (a, b):
            ends = tuple("adjacent" if frozenset((v, e)) not in sep else "marginal" if frozenset() in sep[frozenset((v, e))] else "separated" for e in (a, b))
            use = "none" if not s else "all" if all(v in z for z in s) else "never" if not any(v in z for z in s) else "some"
            count[ends + (use,)] += 1
    rows_ = on_the_pair(it, k)
    small = [rows_[1] + "|%s:%d" % ("/".join(key), n) for key, n in sorted(count.items())]
    return rows_ + small + ["&".join(small)]


def f1(ok, items):
    y = np.array([it["answer"] for it in items], bool)
    p = np.where(ok, y, ~y)
    hit = (p & y).sum()
    return round(float(2 * hit / (p.sum() + y.sum())), 4) if hit else 0.0


def audit_corr2cause(folder, train_size=30000):
    train, res = corr2cause_items(folder, "train", train_size), {}
    test = corr2cause_items(folder, "test")
    for name, view, solver in (("claim only", claim_only, "table"), ("statements about the pair", on_the_pair, "linear"),
                               ("pair and its neighbours", on_the_neighbours, "linear"),
                               ("pair and its neighbours, neural", on_the_neighbours, "neural")):
        ok = ca.run_solver(test, view, solver, train)
        res[name] = {**ca.summary(ok, test), "f1": f1(ok, test)}
    no = np.array([it["answer"] == 0 for it in test])
    res["always no"] = {**ca.summary(no, test), "f1": 0.0}
    labels = {}
    for split in ("dev", "test"):
        items = test if split == "test" else corr2cause_items(folder, split)
        graphs = {it["group"]: equivalent_graphs(*it["facts"]) for it in items}
        wrong = collections.Counter()
        for it in items:
            truth = [all(col) for col in zip(*(readings(it["type"], up, *it["pair"]) for up in graphs[it["group"]]))]
            wrong["every reading"] += all(t != bool(it["answer"]) for t in truth)
            wrong["first reading"] += truth[0] != bool(it["answer"])
        labels[split] = {"n": len(items), "premises": len(graphs), "label wrong under every reading": wrong["every reading"],
                         "label wrong under the first reading": wrong["first reading"]}
    late = {split: [sum(r["label"] == "1" for r in part), len(part)] for split in ("train", "dev", "test")
            for part in [[r for r in rows(Path(folder) / (split + ".csv")) if r["template"] == "child"]]}
    return {"n": len(test), "chance": 0.5, "groups": "premise", "solvers": res, "labels": labels,
            "claims that a later letter directly causes an earlier one, true / all": late}


# --- CausalFlip ----------------------------------------------------------------------------------

def audit_causalflip(folder):
    out = {}
    for kind in ("confounder", "chain", "collider"):
        split = {}
        for s in ("train", "test"):
            split[s] = [{"question": r["data"], "choices": ["No", "Yes"], "answer": ["No", "Yes"].index(r["label"]), "group": "|".join((r["X"], r["Y"], r["Z"]))}
                        for r in rows(Path(folder) / ("%s_%s.csv" % (s, kind)))]
        items = [{"question": r["Causal_Relation_%d" % i], "choices": ["No", "Yes"], "answer": ["No", "Yes"].index(r["Conclusion_%d" % i]),
                  "group": "|".join((r["X"], r["Y"], r["Z"])), "form": i, "names": [r["X"], r["Y"], r["Z"]]}
                 for r in rows(Path(folder) / ("Causal_Pairs_%s.csv" % kind.capitalize())) for i in (1, 2)]
        names = lambda it, k: ["%d:%s" % (it["form"], t) for v, x in zip("XYZ", it["names"]) for t in ["%s:%s" % (v, w) for w in ca.ngrams(x)] + ca.ngrams(x)]
        ok = ca.run_solver(items, lambda it, k: [str(it["form"])], "table")
        res = {"form of the question only": ca.summary(ok, items),
               "form and event names, unseen events": ca.summary(ca.run_solver(items, names, "linear"), items)}
        by = {it["group"]: it["answer"] for it in split["train"]}
        found = np.array([it["group"] in by for it in split["test"]])
        res["official split: reverse the training answer for the same events"] = ca.summary(
            np.array([by.get(it["group"], 9) == 1 - it["answer"] for it in split["test"]]), split["test"])
        out[kind] = {"n": len(items), "test questions whose events are in train": int(found.sum()), "solvers": res,
                     "leaks": ca.leaks(split["train"], split["test"])}
    return {"chance": 0.5, "groups": "event triple", "structures": out}


AUDITS = {"cladder": audit_cladder, "corr2cause": audit_corr2cause, "causalflip": audit_causalflip}


def digest(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(Path(folder).glob("*.csv"))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--only", choices=list(AUDITS))
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = {}
    for name in [a.only] if a.only else AUDITS:
        res[name] = {"source": SOURCES[name], "sha256": digest(a.data / name), **AUDITS[name](a.data / name)}
    print(json.dumps(res, indent=1))
    if a.json:
        old = json.loads(a.json.read_text(encoding="utf-8")) if a.json.exists() else {}
        a.json.write_text(json.dumps({**old, **res}, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
