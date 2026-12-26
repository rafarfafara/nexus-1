"""Two real cases whose answer is known from a randomised experiment.

  jobs    a job-training programme in the United States (LaLonde 1986; sample of Dehejia and Wahba 1999).
          The experiment gives the answer. The question replaces its control group with a national survey.
  health  cash incentives to learn an HIV test result in Malawi (Thornton 2008). The experiment gives the
          answer. The question uses rows of the same trial, dropped so that treatment depends on distance and age.

The data are not copied here. They come from the package `causaldata` 0.1.5 (MIT) on PyPI:

  pip download causaldata==0.1.5 --no-deps --no-binary :all:
  python realworld/causal_cases.py --package causaldata-0.1.5.tar.gz [--json realworld/causal_cases_report.json] [--out DIR]

Needs numpy and pandas (to read .dta files). It uses no language model.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
from pathlib import Path

import numpy as np

REPORT = Path(__file__).resolve().parent / "causal_cases_report.json"
SHA256 = "5604fb84000c6a8ae3e93630b3624e9f2af4f8700e4465ec3586998b3522fd1c"
JOBS = ["age", "educ", "black", "hisp", "marr", "nodegree", "re74", "re75"]
HEALTH = ["distvct", "age", "hiv2004"]
SEED = 20261225


def table(package, name):
    import pandas as pd
    raw = Path(package).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise SystemExit("this is not the source file of causaldata 0.1.5")
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        return pd.read_stata(io.BytesIO(t.extractfile("causaldata-0.1.5/causaldata/%s/%s.dta" % (name, name)).read()))


def difference(t, y):
    a, b = y[t == 1], y[t == 0]
    return float(a.mean() - b.mean()), float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def design(c, squares):
    """Standardised covariates, with squares of those that are not binary, and a constant."""
    z = (c - c.mean(0)) / c.std(0)
    more = [z[:, j] ** 2 for j in range(c.shape[1]) if squares and len(np.unique(c[:, j])) > 2]
    zero = [(c[:, j] == 0).astype(float) for j in range(c.shape[1]) if squares and 0.05 < (c[:, j] == 0).mean() < 0.95 and len(np.unique(c[:, j])) > 2]
    return np.column_stack([np.ones(len(c)), z] + more + zero)


def least_squares(f, y, w=None):
    w = np.ones(len(y)) if w is None else w
    return np.linalg.solve((f * w[:, None]).T @ f + 1e-6 * len(y) * np.eye(f.shape[1]), (f * w[:, None]).T @ y)


def propensity(f, t, steps=30):
    b = np.zeros(f.shape[1])
    for _ in range(steps):  # Newton, with a small ridge
        p = np.clip(1 / (1 + np.exp(-np.clip(f @ b, -30, 30))), 1e-9, 1 - 1e-9)
        h = (f * (p * (1 - p))[:, None]).T @ f + 1e-3 * np.eye(f.shape[1])
        b += np.linalg.solve(h, f.T @ (t - p) - 1e-3 * b)
    return 1 / (1 + np.exp(-np.clip(f @ b, -30, 30)))


def regression(t, y, c):
    return float(least_squares(np.column_stack([design(c, False), t]), y)[-1])


def doubly_robust(t, y, c, target):
    """Outcome regression in each arm plus weighting by the propensity. `target`: "treated" or "all"."""
    f = design(c, True)
    p = np.clip(propensity(f, t), 0.001, 0.999)
    mu = {a: f @ least_squares(f[t == a], y[t == a]) for a in (0, 1)}
    if target == "treated":
        w = np.where(t == 1, 0.0, p / (1 - p))
        return float((y - mu[0])[t == 1].mean() - (w * (y - mu[0])).sum() / w.sum())
    return float((mu[1] - mu[0]).mean() + (t / p * (y - mu[1])).sum() / (t / p).sum() - ((1 - t) / (1 - p) * (y - mu[0])).sum() / ((1 - t) / (1 - p)).sum())


def interval(rng, n, f, times=200):
    draws = [f(rng.integers(0, n, n)) for _ in range(times)]
    return [round(float(v), 3) for v in np.quantile(draws, [0.025, 0.975])]


def jobs(package, rng):
    trial, survey = table(package, "nsw_mixtape"), table(package, "cps_mixtape")
    truth, se = difference(trial["treat"].to_numpy(), trial["re78"].to_numpy(float))
    treated = trial[trial["treat"] == 1]
    get = lambda col: np.concatenate([treated[col].to_numpy(float), survey[col].to_numpy(float)])
    t, y, c = get("treat"), get("re78"), np.column_stack([get(v) for v in JOBS])
    how = {"difference of means": lambda i: difference(t[i], y[i])[0],
           "regression on age and education only": lambda i: regression(t[i], y[i], c[i][:, :2]),
           "regression on all the covariates": lambda i: regression(t[i], y[i], c[i]),
           "reference: doubly robust, all the covariates": lambda i: doubly_robust(t[i], y[i], c[i], "treated")}
    every = np.arange(len(t))
    return {"question": "effect of the programme on 1978 earnings, in dollars, for those who took part", "experiment": round(truth, 1), "experiment_se": round(se, 1),
            "rows": len(t), "estimates": {k: {"value": round(f(every), 1), "ci95": interval(rng, len(t), f, 100)} for k, f in how.items()}}, \
        {**{v: c[:, j] for j, v in enumerate(JOBS)}, "treat": t, "re78": y}


def confound(rng, t, c):
    """Drop rows of a trial so that treatment depends on the covariates. Conditional effects do not change."""
    z = (c - c.mean(0)) / c.std(0)
    want = 1 / (1 + np.exp(2.2 * z[:, 0] - 1.6 * z[:, 1]))  # near and older people end up treated
    ratio = np.where(t == 1, want / t.mean(), (1 - want) / (1 - t.mean()))
    return rng.random(len(t)) < ratio / ratio.max()


def health(package, rng, times=300):
    d = table(package, "thornton_hiv")[["any", "got", "tinc"] + HEALTH].dropna()
    d = d[d["hiv2004"] >= 0]
    t, y, c = d["any"].to_numpy(float), d["got"].to_numpy(float), d[HEALTH].to_numpy(float)
    truth, se = difference(t, y)
    how = {"difference of means": lambda i: difference(t[i], y[i])[0],
           "regression on age only": lambda i: regression(t[i], y[i], c[i][:, 1:2]),
           "regression on all the covariates": lambda i: regression(t[i], y[i], c[i]),
           "reference: doubly robust, all the covariates": lambda i: doubly_robust(t[i], y[i], c[i], "all")}
    got = {k: [] for k in how}
    target = []
    for _ in range(times):
        keep = np.flatnonzero(confound(rng, t, c))
        target.append(len(keep))
        for k, f in how.items():
            got[k].append(f(keep))
    keep = np.flatnonzero(confound(rng, t, c))
    return {"question": "effect of offering any money on the share of people who collect their HIV test result", "experiment": round(truth, 4),
            "experiment_se": round(se, 4), "trial_rows": len(t), "rows_kept, mean": round(float(np.mean(target))), "samples": times,
            "estimates": {k: {"mean": round(float(np.mean(v)), 4), "bias": round(float(np.mean(v)) - truth, 4), "spread": round(float(np.std(v)), 4)} for k, v in got.items()}}, \
        {**{v: c[keep, j] for j, v in enumerate(HEALTH)}, "any": t[keep], "got": y[keep]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--package", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--out", type=Path, help="write the two questions and their CSV files")
    a = ap.parse_args()
    res = {}
    for i, (name, case) in enumerate((("jobs", jobs), ("health", health))):
        res[name], rows = case(a.package, np.random.default_rng([SEED, i]))
        if a.out:
            a.out.mkdir(parents=True, exist_ok=True)
            np.savetxt(a.out / (name + ".csv"), np.column_stack(list(rows.values())), "%.6g", ",", header=",".join(rows), comments="")
            (a.out / (name + ".txt")).write_text("Estimate the %s, from the file %s.csv. The data are not from a randomised experiment. "
                                                 "Answer with one number.\n" % (res[name]["question"], name), encoding="utf-8")
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
