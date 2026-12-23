"""Verify NEXUS-CausalBench v3.1: frozen data, exact answers, an independent check
of identifiability, shortcut attacks (public and private) and canary-alias leaks."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402

PRIVATE_SEEDS = (2, 991, 555444)  # seed 2 made a duplicated track-4 item before the fix

# The committed file is exactly what the generator produces.
text = (B / "causal_bench_v3_1_500.jsonl").read_text(encoding="utf-8")
rows = v31.build_benchmark()
assert "".join(v3.canon(r) + "\n" for r in rows) == text, "public file is not reproducible"
rows = [json.loads(line) for line in text.splitlines()]
exams = {s: v31.build_benchmark(s, "private") for s in PRIVATE_SEEDS}


# ---------- Answers recomputed from what the prompt shows ----------
def check_answers(rs):
    for r in (r for r in rs if r["track"] == "scm_ate"):
        gt = r["ground_truth"]
        joint = {tuple(q["bits"]): q["p"] for q in gt["obs_joint"]}
        ident, ate = v31.identify_ate(gt["observed_nodes"], gt["latent_nodes"], gt["edges"], joint)
        assert ident == gt["identifiable"] == (r["answer"] != v3.ABSTAIN), r["id"]
        if ident:
            assert abs(ate - gt["ate_true"]) < 1e-7, (r["id"], ate, gt["ate_true"])
            # The 8-decimal table printed in the prompt is precise enough to pick the answer.
            shown = {k: round(p, 8) for k, p in joint.items()}
            ate8 = v31.identify_ate(gt["observed_nodes"], gt["latent_nodes"], gt["edges"], shown)[1]
            assert v31._closest(r, ate8) == r["answer"], r["id"]
        nums = sorted(v31._numbers(r).values())
        assert len(nums) == 3 and min(b - a for a, b in zip(nums, nums[1:])) > 0.029, r["id"]
        assert v3.fmt_ate(gt["naive_ate"]) in r["choices"], (r["id"], "naive value must be offered")
    for r in (r for r in rs if r["track"] == "scm_adjustment"):
        gt = r["ground_truth"]
        edges = [tuple(e) for e in gt["edges"]]
        ok = [t for t, s in gt["option_sets_canonical"].items() if s is not None
              and v3.is_valid_backdoor(edges, gt["latent_nodes"], gt["observed_nodes"], "X", "Y", s)]
        assert (ok or [v3.NONE_OPTION]) == [r["answer"]], (r["id"], ok)
        assert sorted(len(s) for s in gt["option_sets_canonical"].values() if s is not None) == [0, 1, 2]


for rs in (rows, *exams.values()):
    check_answers(rs)


# ---------- Identifiability, checked without the ID algorithm ----------
def tangent_residual(observed, latent, edges, rng, card=6):
    """How much the ATE can move while P(observed) stays fixed, to first order.

    Random model with `card`-valued latents. If the gradient of the ATE is not in the
    row space of the Jacobian of P(observed), the ATE is not identifiable. Derivatives
    use the complex step, which is exact for polynomials.
    """
    nodes = list(latent) + list(observed)
    sizes = [card] * len(latent) + [2] * len(observed)
    pos = {v: i for i, v in enumerate(nodes)}
    grids = np.indices(sizes)
    parents = {v: [a for a, b in edges if b == v] for v in observed}
    shapes = [(card,)] * len(latent) + [tuple(sizes[pos[p]] for p in parents[v]) for v in observed]
    lens = [int(np.prod(s)) for s in shapes]
    theta = np.concatenate([rng.uniform(0.1, 0.4, k) if i < len(latent) else rng.uniform(0.15, 0.85, k)
                            for i, k in enumerate(lens)])

    def model(t):
        parts = np.split(t, np.cumsum(lens)[:-1])
        base = 1.0
        for i in range(len(latent)):
            base = base * (parts[i] / parts[i].sum())[grids[i]]
        cond = {}
        for i, v in enumerate(observed, len(latent)):
            p1 = parts[i].reshape(shapes[i])[tuple(grids[pos[p]] for p in parents[v])]
            cond[v] = np.where(grids[pos[v]] == 1, p1, 1 - p1)
        joint = base
        for v in observed:
            joint = joint * cond[v]
        joint = joint.sum(axis=tuple(range(len(latent)))).ravel()
        do = base
        for v in observed:
            if v != "X":
                do = do * cond[v]
        y1 = grids[pos["Y"]] == 1
        x = grids[pos["X"]]
        return joint, (do * (y1 & (x == 1))).sum() - (do * (y1 & (x == 0))).sum()
    J, g = [], []
    for i in range(len(theta)):
        t = theta.astype(complex)
        t[i] += 1e-30j
        joint, ate = model(t)
        J.append(joint.imag / 1e-30)
        g.append(ate.imag / 1e-30)
    J, g = np.array(J), np.array(g)
    coef = np.linalg.lstsq(J, g, rcond=1e-10)[0]
    return float(np.linalg.norm(J @ coef - g) / np.linalg.norm(g))


rng = np.random.default_rng(0)
worst_id, worst_non = 0.0, 1.0
for r in rows:
    gt = r["ground_truth"]
    if r["track"] == "scm_ate" and gt["latent_nodes"]:
        res = tangent_residual(gt["observed_nodes"], gt["latent_nodes"], gt["edges"], rng)
        if gt["identifiable"]:
            worst_id = max(worst_id, res)
        else:
            worst_non = min(worst_non, res)
assert worst_id < 1e-6 < 1e-4 < worst_non, (worst_id, worst_non)
# Textbook graphs.
assert v31.identify_ate(["X", "M", "Y"], ["U"], [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y")])[0]
assert not v31.identify_ate(["X", "Y"], ["U"], [("U", "X"), ("U", "Y"), ("X", "Y")])[0]
assert not v31.identify_ate(["X", "M", "Y"], ["U"], [("U", "X"), ("U", "M"), ("X", "M"), ("M", "Y")])[0]

# ---------- Shortcut attacks ----------
LIMIT = {"scm_ate": 0.52, "scm_adjustment": 0.40}  # v3 scored 0.75 and 1.00
top = {}
for name, rs in [("public", rows), *exams.items()]:
    for track, scores in v31.attack_report(rs).items():
        best = max(scores, key=scores.get)
        assert scores[best] <= LIMIT[track], (name, track, best, scores[best])
        top[track] = max(top.get(track, 0), scores[best])
# The attacks do have teeth: they break v3.
old = v31.attack_report(v31.load(B / "causal_bench_v3_500.jsonl"))
assert old["scm_ate"]["naive_abstain_if_2_observed"] == 0.75
assert old["scm_adjustment"]["options_only_lookup"] == 1.0

# ---------- Canary aliases must not repeat between exams ----------
def alias_names(rs):
    return {a for r in rs if r["is_canary"] for a in r["canary_alias"].values()}


sets = [alias_names(rs) for rs in (rows, *exams.values())]
for i, a in enumerate(sets):
    for b in sets[i + 1:]:
        assert len(a & b) <= 3, len(a & b)  # 5 hex digits: a few chance collisions at most
        # A canary shows 4+ names; one shared name identifies nothing.
for i, a in enumerate((rows, *exams.values())):
    for b in list((rows, *exams.values()))[i + 1:]:
        seen = {frozenset(r["canary_alias"].values()) for r in a if r["is_canary"]}
        assert not any(frozenset(r["canary_alias"].values()) in seen for r in b if r["is_canary"])

# ---------- Private exam CLI defaults to v3.1 ----------
with tempfile.TemporaryDirectory(prefix="nexus_v31_") as d:
    d = Path(d)
    out = ["--out", d / "exam.jsonl", "--key-out", d / "key.json", "--commitment-out", d / "c.json"]
    r = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--secret-seed", "2",
                        "--assert-fresh", *map(str, out)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
    commit = json.loads((d / "c.json").read_text(encoding="utf-8"))
    assert commit["generator"] == "nexus-v3.1"
    assert '"answer"' not in (d / "exam.jsonl").read_text(encoding="utf-8")

# ---------- End to end through run_evals ----------
import run_evals  # noqa: E402
static = [r for r in rows if not r["interactive"]]
letter = {r["prompt"]: r["answer_letter"] for r in static}
s = run_evals.summarize(run_evals.evaluate_v2(static, lambda p: "\\boxed{%s}" % letter[p], workers=4))
assert s["score_bruto"] == 1.0 and s["canary_accuracy"] == 1.0
assert run_evals.leaderboard_section_for_bench("causal_bench_v3_1_500.jsonl") == "v3_1"
assert run_evals.leaderboard_section_for_bench("causal_bench_v3_500.jsonl") == "v3"
print("NEXUS V3.1: PASS", {"items": len(rows), "best_shortcut": top, "id_residual_max": worst_id,
                           "non_id_residual_min": round(worst_non, 5)})
