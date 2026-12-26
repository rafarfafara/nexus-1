"""Real cases: the estimators recover a known effect, the confounded sample keeps it, and the report is sound.

The trial data are not in the repository, so the script itself is run with --package by hand.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "realworld"))
import causal_cases as cc  # noqa: E402

rng = np.random.default_rng(0)
n = 200_000
c = np.column_stack([rng.normal(size=n), rng.normal(size=n), rng.random(n) < 0.3]).astype(float)
t = (rng.random(n) < 0.7).astype(float)
y = 1.0 * t + 0.5 * t * c[:, 0] - 1.0 * c[:, 0] + 0.6 * c[:, 1] + rng.normal(size=n)
keep = np.flatnonzero(cc.confound(rng, t, c))
tk, yk, ck = t[keep], y[keep], c[keep]
assert abs(cc.difference(t, y)[0] - 1.0) < 0.02 and cc.difference(tk, yk)[0] > 1.5  # the sample is confounded
assert np.abs(ck.mean(0) - c.mean(0)).max() < 0.03  # and still represents the same people
near = ck[:, 0] < -1
want = 1 / (1 + np.exp(2.2 * ck[:, 0] - 1.6 * ck[:, 1]))
assert abs(tk[near].mean() - want[near].mean()) < 0.02
assert abs(cc.doubly_robust(tk, yk, ck, "all") - 1.0) < 0.05
assert abs(cc.doubly_robust(tk, yk, ck, "treated") - (1 + 0.5 * ck[tk == 1, 0].mean())) < 0.12  # 200 to 900 effective controls: standard error 0.04

rep = json.loads(cc.REPORT.read_text(encoding="utf-8"))
jobs, health = rep["jobs"], rep["health"]
assert jobs["experiment"] == 1794.3 and jobs["rows"] == 16177  # published by Dehejia and Wahba: 1,794
assert jobs["estimates"]["difference of means"]["value"] < -8000
low, high = jobs["estimates"]["reference: doubly robust, all the covariates"]["ci95"]
assert low < jobs["experiment"] < high
assert abs(health["estimates"]["difference of means"]["bias"]) > 10 * abs(health["estimates"]["reference: doubly robust, all the covariates"]["bias"])
print("CAUSAL CASES: PASS")
