"""Score restricted solvers on items they were not trained on, and look for leaks between splits."""
from __future__ import annotations

import collections
import re

import numpy as np

from .solvers import SOLVERS, option_tokens, predict
from .views import STANDARD


def check_items(items):
    for i, it in enumerate(items):
        if not isinstance(it.get("question"), str) or len(it.get("choices", ())) < 2 or it.get("answer") not in range(len(it["choices"])):
            raise ValueError("item %d needs 'question' (text), 'choices' (two or more) and 'answer' (index)" % i)
    return items


def chance(items):
    return float(np.mean([1 / len(it["choices"]) for it in items]))


def interval(ok, groups, n_boot=1000, seed=0):
    """95% interval that resamples whole groups: items that share a group are not independent."""
    _, g = np.unique(np.asarray(groups, dtype=str), return_inverse=True)
    total, right = np.bincount(g), np.bincount(g, ok)
    pick = np.random.default_rng(seed).integers(0, len(total), (n_boot, len(total)))
    acc = right[pick].sum(1) / total[pick].sum(1)
    return [round(float(x), 4) for x in np.percentile(acc, [2.5, 97.5])]


def folds(groups, k=5, seed=0):
    """Each group goes whole to one fold; big groups first, so the folds have similar sizes."""
    names, g = np.unique(np.asarray(groups, dtype=str), return_inverse=True)
    size = np.bincount(g)
    order = np.lexsort((np.random.default_rng(seed).permutation(len(size)), -size))
    load, where = np.zeros(min(k, len(size))), np.zeros(len(size), int)
    for i in order:
        where[i] = load.argmin()
        load[where[i]] += size[i]
    return where[g]


def groups_of(items):
    return [str(it.get("group", i)) for i, it in enumerate(items)]


def run_solver(items, view, solver="linear", train=None, k=5, seed=0):
    """Correct or not, per item. With `train`, fit there; otherwise cross-validate by group."""
    make = SOLVERS[solver] if isinstance(solver, str) else solver
    answers = np.array([it["answer"] for it in items])
    if train is not None:
        both = option_tokens(list(train) + list(items), view)
        model = make().fit(both[:len(train)], [it["answer"] for it in train], seed)
        return predict(model.scores(both[len(train):]), seed) == answers
    tokens, fold = option_tokens(items, view), folds(groups_of(items), k, seed)
    if fold.max() == 0:
        raise ValueError("cross-validation needs at least two groups")
    ok = np.zeros(len(items), bool)
    for f in range(fold.max() + 1):
        tr, te = np.flatnonzero(fold != f), np.flatnonzero(fold == f)
        model = make().fit([tokens[i] for i in tr], answers[tr], seed)
        ok[te] = predict(model.scores([tokens[i] for i in te]), seed) == answers[te]
    return ok


def summary(ok, items):
    return {"accuracy": round(float(np.mean(ok)), 4), "ci95": interval(ok, groups_of(items)), "n": len(items)}


def _shingles(text):
    w = re.findall(r"\w+", text.lower())
    return frozenset(w) | frozenset(zip(w, w[1:]))


def leaks(train, test):
    """Does the nearest training question give the test answer away, copied or reversed?"""
    index = collections.defaultdict(list)
    tr = [_shingles(it["question"]) for it in train]
    for i, s in enumerate(tr):
        for t in s:
            index[t].append(i)
    exact = {it["question"].strip().lower() for it in train}
    weight = {t: 1 / len(v) for t, v in index.items()}
    copy, other = [], []
    for it in test:
        votes = collections.Counter()
        for t in _shingles(it["question"]):
            if len(index[t]) <= 200:  # a word that most questions have finds no neighbour
                for i in index[t]:
                    votes[i] += weight[t]
        if not votes:
            copy.append(False), other.append(False)
            continue
        near = train[votes.most_common(1)[0][0]]
        same = str(near["choices"][near["answer"]]) == str(it["choices"][it["answer"]])
        copy.append(same)
        other.append(not same and len(it["choices"]) == 2)
    return {"exact_duplicates": round(float(np.mean([it["question"].strip().lower() in exact for it in test])), 4),
            "copy the answer of the nearest training question": summary(np.array(copy), test),
            "reverse the answer of the nearest training question": summary(np.array(other), test)}


def audit(items, train=None, views=None, rules=None, k=5, seed=0):
    """Run every view and rule. `views`: {name: (view, solver)}; `rules`: {name: item -> option index}."""
    check_items(items)
    if train is not None:
        check_items(train)
    names = groups_of(items)
    sizes = np.unique(names, return_counts=True)[1]
    out = {"n": len(items), "groups": len(sizes), "chance": round(chance(items), 4),
           "majority_position": round(float(np.bincount([it["answer"] for it in items]).max() / len(items)), 4),
           "evaluation": "trained on the training split" if train is not None else "%d-fold, whole groups held out" % min(k, len(sizes)),
           "solvers": {}}
    for name, (view, solver) in (STANDARD if views is None else views).items():
        out["solvers"][name] = summary(run_solver(items, view, solver, train, k, seed), items)
    for name, rule in (rules or {}).items():
        out["solvers"]["rule: " + name] = summary(np.array([rule(it) == it["answer"] for it in items]), items)
    if train is not None:
        out["leaks"] = leaks(train, items)
    floor = max(out["chance"], out["majority_position"])
    found = {**out["solvers"], **{n: r for n, r in out.get("leaks", {}).items() if isinstance(r, dict)}}
    out["flagged"] = sorted((n for n, r in found.items() if r["ci95"][0] > floor + 0.02), key=lambda n: -found[n]["accuracy"])
    return out


def markdown(report, title="Audit"):
    pct = lambda r: "%.1f%% [%.1f, %.1f]" % (100 * r["accuracy"], *(100 * x for x in r["ci95"]))
    rows = ["# %s" % title, "", "%d items in %d groups. Chance %.1f%%. Evaluation: %s." % (
        report["n"], report["groups"], 100 * report["chance"], report["evaluation"]), "",
        "| Solver | Accuracy [95% interval] | |", "|---|---:|---|"]
    for name, r in {**report["solvers"], **report.get("leaks", {})}.items():
        if isinstance(r, dict):
            rows.append("| %s | %s | %s |" % (name, pct(r), "above chance" if name in report["flagged"] else ""))
    rows += ["", "A solver above chance shows that part of the score needs less than the full question. "
             "None above chance does not prove that no shortcut exists."]
    return "\n".join(rows) + "\n"
