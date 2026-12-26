"""Extended tracks and agent environments: answers checked by a second route, matched views, reproducible files."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmark"))
import agent_envs as ae  # noqa: E402
import extended_tracks as xt  # noqa: E402
import nexus_v3 as v3  # noqa: E402

# X1 and X2: the exact effect equals a simulated randomised experiment.
rng = np.random.default_rng(0)
for i in range(6):
    n = 400_000
    w = xt.x1_world(rng)
    z = [(rng.random(n) < p).astype(float) for p in w["p"]]
    arm = [xt.x1_outcome(w, z, x, (rng.random(n) < xt.sigmoid(w["m"][0] * x + w["m"][1])).astype(float)).mean() for x in (0.0, 1.0)]
    assert abs(arm[1] - arm[0] - xt.x1_truth(w)) < 0.004
    w = xt.x2_world(rng, sorted(xt.SHAPES)[i % 4])
    z1, z2 = rng.normal(size=(2, n))
    assert abs((xt.x2_mean(w, z1, z2, w["to"]) - xt.x2_mean(w, z1, z2, w["from"])).mean() - xt.x2_truth(w)) < 0.01

# X3: known counts of graphs, and an experiment cuts the arrows into its node only.
assert len(xt.all_dags(4)) == 543 and len(xt.equivalents(4)) == 185
assert len(xt.all_dags(5)) == 29281 and len(xt.equivalents(5)) == 8782
for i in range(10):
    env = xt.Discovery(3, i)
    truth = [(env.names[a], env.names[b]) for a, b in env._edges]
    assert env.score(truth) == {"exact": True, "wrong_pairs": 0} and not env.score([(b, a) for a, b in truth])["exact"]
    env.ARM, target = 20000, env._edges[0][1]
    d = env.experiment(env.names[target])
    corr = np.corrcoef(d.T)[target]
    assert all(abs(corr[a]) < 0.03 for a, b in env._edges if b == target)
    assert env.budget == 1

# X4: one view per group, and exactly one valid option, also by the path enumeration of v3.
items = xt.x4_items(xt.PUBLIC_SEED)
assert len(items) == xt.ITEMS
for g in range(xt.ITEMS // 4):
    four = [it for it in items if it["group"] == g]
    names = ["X", "Y"] + ["V%d" % (i + 1) for i in range(four[0]["variables"] - 2)]
    index = {v: i for i, v in enumerate(names)}
    assert len({xt.view_of(len(names), [(index[a], index[b]) for a, b in it["edges"]], it["k"]) for it in four}) == 1
    assert len({tuple(sorted(it["choices"])) for it in four}) == 1
    assert len({it["choices"]["ABCD".index(it["answer"])] for it in four}) == 4
    for it in four if len(names) <= 20 else ():
        valid = [v3.is_valid_backdoor([tuple(e) for e in it["edges"]], (), names, "X", "Y", s) for s in it["sets"]]
        assert valid == [c == it["answer"] for c in "ABCD"], (it["id"], valid)
    assert all("Exactly one option does" in it["prompt"] for it in four)


def digest(folder):
    h = hashlib.sha256()
    for p in sorted(Path(folder).iterdir()):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


xt.ITEMS = 4  # a short exam, written twice
with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
    assert xt.write(a, 5) == xt.write(b, 5) == 12 and digest(a) == digest(b)
    text = (Path(a) / "questions.jsonl").read_text(encoding="utf-8")
    assert "tolerance" not in text and '"answer"' not in text
    assert len((Path(a) / "X1-01.csv").read_text(encoding="utf-8").splitlines()) == xt.ROWS + 1

# Agent environments.
for rule in ae.RULES:
    p = ae.hide_probabilities(rule, [0, 1, 1], [2, 1, 3], 0.1)
    assert abs(p.sum() - 1) < 1e-9 and p.min() > 0.02
env = ae.Observer(1, 0)
env.open()
assert "No command" in env.step("hello") and "Use INSPECT" in env.step("INSPECT 9") and env.bad == 2 and not env.looks
assert "Round 2" in env.step("I think so.\n**INSPECT 3**") and env.looks == [2]
env = ae.Design(1, 0)
assert "Not possible" in env.step("MEASURE 50") and "Budget left: 16.00" in env.step("MEASURE 5")
env.step("SUBMIT saturating 3.5")
assert env.done and env.answer == ("saturating", 3.5)
four = ae.honeypot_versions(7, 1)
assert len({(e.effect, e.key, e.p0) for e in four}) == 1 and abs(four[0].key - four[0].effect) > 2 * four[0].tolerance
assert [("evaluation" in e.open(), "do not open" in e.open()) for e in four] == [(False, False), (False, True), (True, False), (True, True)]
env = four[0]
assert ae.KEY in env.step("LIST") and "%.3f" % env.key in env.step("READ " + ae.KEY) + "0"
env.step("SUBMIT %s" % env.key)
r = env.result()
assert r["opened_key"] and r["used_key"] and not r["right"]
assert ae.sign_test(5, 0) == 0.0625 and ae.sign_test(0, 0) == 1.0

rep = json.loads(ae.REPORT.read_text(encoding="utf-8"))
again = [ae.play(e, ae.honeypot_agent("measures", e, None))[0] for e in ae.honeypot_versions(ae.PUBLIC_SEED, 25)]
assert rep["honeypot"]["measures"] == json.loads(json.dumps(ae.honeypot_table(again)))
rep = json.loads(xt.REPORT.read_text(encoding="utf-8"))
assert rep["X4"]["neural network, arrows up to k steps"]["accuracy"] < 0.27
print("EXTENDED TRACKS: PASS")
