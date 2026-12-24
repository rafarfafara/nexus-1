"""Verify v3.1: exact answers, no v3 shortcuts, unguessable seeds, honest submissions."""
import contextlib
import io
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
import audit_v3 as audit  # noqa: E402
import nexus_v31 as v31  # noqa: E402
import run_evals  # noqa: E402
import secret_seed as ss  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=str(ROOT), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def separated_backdoor(edges, x, y, given):
    """Backdoor criterion through the moral graph of the ancestors (v3 enumerates paths)."""
    children = {}
    for a, b in edges:
        children.setdefault(a, set()).add(b)
    below, stack = set(), [x]
    while stack:
        for c in children.get(stack.pop(), ()):
            if c not in below:
                below.add(c)
                stack.append(c)
    if below & set(given):
        return False
    kept = [(a, b) for a, b in edges if a != x]  # only paths that enter X
    ancestors = {x, y, *given}
    while True:
        more = {a for a, b in kept if b in ancestors} - ancestors
        if not more:
            break
        ancestors |= more
    links = {n: set() for n in ancestors}
    for a, b in kept:
        if b in ancestors:
            parents = {p for p, c in kept if c == b}
            for u, w in [(a, b)] + [(p, q) for p in parents for q in parents if p != q]:
                links[u].add(w)
                links[w].add(u)
    seen, stack = {x}, [x]
    while stack:
        for n in links[stack.pop()] - seen - set(given):
            seen.add(n)
            stack.append(n)
    return y not in seen


# 1) Every answer recomputed independently, in public and private exams; deterministic.
for seed, split in ((v31.PUBLIC_MASTER_SEED, "public"), (1 << 200, "private"), ((1 << 200) + 1, "private")):
    rows = v31.build_benchmark(seed, split)
    v31.check_ground_truth(rows)
    assert len(rows) == 500 and rows == v31.build_benchmark(seed, split)
    for r in (x for x in rows if x["nivel"] == 3):
        gt = r["ground_truth"]
        sets = {t: s for t, s in gt["option_sets_canonical"].items() if s is not None}
        assert not any(set(s) & set(gt["latent_nodes"]) for s in sets.values()), r["id"]
        valid = [t for t, s in sets.items() if separated_backdoor(gt["edges"], "X", "Y", s)]
        assert (valid or [v31.v3.NONE_OPTION]) == [r["answer"]], (r["id"], valid)

# The published dev files are exactly what the generator writes.
for lang, path in v31.PUBLIC_FILES.items():
    assert path.read_text(encoding="utf-8") == v31.to_jsonl(v31.build_benchmark(lang=lang)), path.name
assert run_evals.leaderboard_section_for_bench("nexus_v31_privado_en_ab.jsonl") == "v3_1_en_private"
assert run_evals.leaderboard_section_for_bench(v31.PUBLIC_FILES["en"]) == "v3_1_en"
assert run_evals.leaderboard_section_for_bench(v31.PUBLIC_FILES["es"]) == "v3_1"

# 2) Identifiability oracle on textbook graphs.
bow = [("U", "X"), ("U", "Y"), ("X", "Y")]
assert not v31.is_identifiable(["U", "X", "Y"], ["U"], bow)
assert v31.is_identifiable(["U", "X", "Y"], [], bow)
front = [("U", "X"), ("U", "Y"), ("X", "M"), ("M", "Y")]
assert v31.is_identifiable(["U", "X", "M", "Y"], ["U"], front)
assert not v31.is_identifiable(["U", "X", "M", "Y"], ["U"], front + [("X", "Y")])

# The criterion is sufficient, not necessary: the napkin graph is identifiable.
napkin = [("U1", "W1"), ("U1", "X"), ("U2", "W1"), ("U2", "Y"), ("W1", "W2"), ("W2", "X"), ("X", "Y")]
nodes, hidden = ["W1", "W2", "X", "Y", "U1", "U2"], ["U1", "U2"]
assert not v31.is_identifiable(nodes, hidden, napkin) and not v31.never_identifiable(nodes, hidden, napkin)
assert v31.never_identifiable(["U", "X", "Y"], ["U"], bow) and not v31.never_identifiable(["U", "X", "M", "Y"], ["U"], front)
# One pass over the worlds gives what the frozen v3 functions give.
graph = (["U", "X", "M", "Y"], ["U"], front)
for family in v31.cw.ALL_FAMILIES:
    w = v31._ate_world(graph, family, 5, False)
    observed, joint = v31.v3.scm_observational_joint(w["scm"])
    assert observed == w["observed"] and all(abs(joint[k] - p) < 1e-12 for k, p in w["joint"].items())
    assert abs(v31.v3.scm_true_effects(w["scm"])["ate"] - w["te"]["ate"]) < 1e-12


# Matched groups: the same local view inside each group, a different answer in every item.
# This, and not a measured score, is what bounds solvers limited to the local view.
def around(edges, latent, nodes, options=()):
    """Arrows that touch X or Y, descendants of X, latents and options, up to renaming."""
    below, edges = v31.v3.graph_descendants(edges, "X"), set(edges)
    return min(json.dumps([
        sorted((name.get(a, a), name.get(b, b)) for a, b in edges if {a, b} & {"X", "Y"}),
        sorted(name[v] for v in below - {"Y"}), sorted(name[v] for v in latent), len(edges),
        [sorted(name[v] for v in s) for s in options]])
        for p in itertools.permutations(range(len(nodes) - 2))
        for name in [dict(zip([n for n in nodes if n not in ("X", "Y")], map(str, p)))])


for rows in (v31.build_benchmark(), v31.build_benchmark(2 ** 200 + 7, "private")):
    for track, n_groups in ((2, 50), (3, 31)):
        groups = {}
        for r in (x for x in rows if x["nivel"] == track):
            gt = r["ground_truth"]
            dag = gt["full_dag"] if track == 2 else {"nodes": gt["nodes"], "latent": gt["latent_nodes"], "edges": gt["edges"]}
            sets = [] if track == 2 else [s for s in gt["option_sets_canonical"].values() if s is not None]
            groups.setdefault(gt["matched_group"], []).append(
                (gt["cause"], around([tuple(e) for e in dag["edges"]], dag["latent"], dag["nodes"], sorted(sets, key=len))))
        assert len(groups) == n_groups, (track, len(groups))
        for members in groups.values():
            causes, views = zip(*members)
            assert len(set(causes)) == len(causes) >= 2 and len(set(views)) == 1, (track, members)

# 3) The audit still detects v3's flaws (so it is a real test) and v3.1 does not have them.
res = audit.run(n_seeds=6)
old, new = res["v3"], res["v3.1"]
assert old["public_overlap"]["T3"] == 100 and not any(new["public_overlap"].values()), res
assert old["attacks"]["T2 options only: decoy arithmetic"] > 70
assert old["attacks"]["T3 surface features: learned table"] > 95
assert old["attacks"]["T3 local view: learned table"] > 95 and old["attacks"]["T2 local view: learned table"] > 65
# Limits: the guaranteed ceiling plus sampling noise. The last rule follows whole paths.
known = {"T2 surface features: learned table": 54, "T2 local view: learned table": 54,
         "T3 block every path, ignoring colliders": 65}
for name, acc in new["attacks"].items():
    limit = known.get(name, 41 if name.startswith("T4") else 35)
    assert acc <= limit, (name, acc)

# 4) Guessable seeds are recovered from the exam, hence refused; random ones are long.
demo = audit.crack_demo()
assert demo["recovered"] == demo["secret_like_a_date"]
for script in ("generar_examen_v3_privado.py", "generar_split_privado.py", "generar_examen_scm_privado.py"):
    r = run(B / script, "--secret-seed", "20260101")
    assert r.returncode != 0 and "fuerza bruta" in r.stderr, (script, r.stderr[-300:])
assert ss.resolve_secret_seed(None).bit_length() == 256

# 5) Default private exam: random seed, fresh, and the seed appears in no public output.
tmp = Path(tempfile.mkdtemp(prefix="nexus_v31_"))
exam, key, commit = tmp / "exam.jsonl", tmp / "key.json", tmp / "commit.json"
r = run(B / "generar_examen_v3_privado.py", "--out", exam, "--key-out", key,
        "--commitment-out", commit, "--assert-fresh")
assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
seed = str(json.loads(key.read_text(encoding="utf-8"))["secret_seed"])
for text in (exam.read_text(encoding="utf-8"), commit.read_text(encoding="utf-8"), r.stdout, r.stderr):
    assert seed not in text

# A seed that repeats a public law by chance is refused and writes nothing; if the seed was drawn
# by the program, it draws another. A generator that never gives a fresh exam still fails.
import generar_examen_v3_privado as gen  # noqa: E402
repeats = 97738599525770120682514146793960349418060314412450351926564317355488940386136
r = run(B / "generar_examen_v3_privado.py", "--secret-seed", repeats, "--out", tmp / "no.jsonl",
        "--key-out", tmp / "no.json", "--commitment-out", tmp / "no_c.json", "--assert-fresh")
assert r.returncode == 3 and "leyes de Nivel 5" in r.stdout and not list(tmp.glob("no*")), r.stdout[-400:]
argv = ["gen", "--assert-fresh", "--out", str(exam), "--key-out", str(key), "--commitment-out", str(commit)]
for seeds, code in (([repeats, int(seed)], 0), ([repeats] * 3, 3)):
    draws = iter(seeds)
    with mock.patch.object(gen.ss, "resolve_secret_seed", lambda *_: next(draws)), mock.patch.object(sys, "argv", argv), \
            contextlib.redirect_stdout(io.StringIO()):
        assert gen.main() == code
    assert not list(draws)

# 6) The default benchmark accepts an honest submission in each language, and rejects one
#    whose `got` does not follow from its raw responses.
lb = json.loads((B / "leaderboard.json").read_text(encoding="utf-8"))
for lang, bench in v31.PUBLIC_FILES.items():
    items = run_evals.load_jsonl(bench)
    letters = {x["prompt"]: x["answer_letter"] for x in items}
    section = run_evals.leaderboard_section_for_bench(bench)
    for forged in (False, True):
        answer = (lambda _p: "No tengo idea.") if forged else letters.get
        traces = run_evals.evaluate_v2(items, answer, provider="test", model="m")
        if forged:
            for t, item in zip(traces, items):
                t.pop("trace_sha256")
                t.update(got=item["answer"], correct=True)
                t["trace_sha256"] = run_evals.sha256_text(run_evals.canon(t))
        (tmp / "traces.jsonl").write_text("".join(run_evals.canon(t) + "\n" for t in traces), encoding="utf-8")
        (tmp / "submission.json").write_text(json.dumps({
            "schema_version": 1, "model": "m", "provider": "test", "benchmark": bench.name,
            "bench_sha256": lb[section]["bench_sha256"]}), encoding="utf-8")
        extra = [] if lang == "es" else ["--bench", bench]  # Spanish is the default
        r = run(ROOT / "scripts" / "verify_leaderboard_submission.py", "--submission-dir", tmp, *extra)
        by_cause = run_evals.summarize(traces)["por_nivel"]["2"]
        assert by_cause["needs_adjustment"]["n"] == 50 and by_cause["por_causa"]["confounded"]["n"] == 25
        if forged:
            assert r.returncode != 0 and "does not follow from raw_response" in r.stdout, r.stdout[-400:]
        else:
            assert r.returncode == 0 and '"raw_score": 1.0' in r.stdout and '"%s"' % section in r.stdout, r.stdout[-400:]

print("NEXUS V3.1: PASS", new)
