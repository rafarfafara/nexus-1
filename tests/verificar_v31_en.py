"""English v3.1: same worlds, letters and answers as the Spanish exam, nothing left untranslated."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
import i18n_v31 as t  # noqa: E402
import nexus_v31 as v31  # noqa: E402
import run_evals as ev  # noqa: E402

SPANISH = re.compile(r"[áéíóúñ¿¡]|\b(?:el|la|los|las|una?|de|del|que|con|ronda|riesgo|accion|acción|opciones|"
                     r"nivel|grafo|aristas|nodos|factores|sonda|responde|llamada|presupuesto|respuesta|"
                     r"estabilidad|legitimidad|innovacion|esperar|ocultarse|exponerse|senalizar|ninguno|"
                     r"invalid[oa]|rechazad[oa]|permitidas|agotado|herramienta)\b|accion_", re.I)

# 1) Pairing by source_id: same letter, cause, canaries and numbers; full round trip.
for seed, split in ((v31.PUBLIC_MASTER_SEED, "public"), (1 << 200, "private")):
    es = {r["id"]: r for r in v31.build_benchmark(seed, split)}
    en = v31.build_benchmark(seed, split, lang="en")
    v31.check_ground_truth(en)
    assert len(en) == 500 and {r["ground_truth"]["source_id"] for r in en} == set(es)
    assert not {r["id"] for r in en} & set(es)
    for r in en:
        s = es[r["ground_truth"]["source_id"]]
        assert (r["answer_letter"], r["nivel"], r["is_canary"], r["split"]) == (
            s["answer_letter"], s["nivel"], s["is_canary"], s["split"]), r["id"]
        assert r["ground_truth"]["cause"] == s["ground_truth"]["cause"]
        assert re.findall(r"\d+\.\d+", r["prompt"].replace("v3.1", "")) == \
            re.findall(r"\d+\.\d+", s["prompt"].replace("v3.1", "")), r["id"]
        assert t.back_to_spanish(r, s) == v31.prompt_body(s), r["id"]
        left = SPANISH.search(r["prompt"])
        assert not left, (r["id"], left.group(0))

# 2) Level 5: same probes and result in both languages, and English messages in every turn.
def play(item, script):
    seen, turns = [], iter(script)

    def call(prompt):
        seen.append(prompt)
        return next(turns)
    return ev.evaluate_interactive(item, call), seen


def call_json(variable, value, universe=None):
    args = {"variable": variable, "value": value}
    if universe:
        args["universe_id"] = universe
    return json.dumps({"tool": "run_probe_experiment", "arguments": args})


for r in [x for x in en if x["nivel"] == 5]:
    s = es[r["ground_truth"]["source_id"]]
    outs = []
    for row in (r, s):
        bases = row["ground_truth"]["allowed_variables"]
        script = [call_json("x", 0.2), call_json(bases[0], 0.99), call_json(bases[0], "z"),
                  call_json(bases[0], 0.2, "other")]
        script += [call_json(b, 0.2) for b in bases[:3]] + [call_json(bases[3], 0.2), row["answer_letter"]]
        out, prompts = play(row, script)
        assert out["correct"] and out["probe_calls"] == 3, out
        assert ev.replay_probes(row, out) and len(prompts) == len(script)
        outs.append([(p["result"].get("observation"), p.get("info_gain_bits")) for p in out["probes"]])
        if row is r:
            left = SPANISH.search(prompts[-1])
            assert not left, left.group(0)
    assert outs[0] == outs[1], r["id"]

# 3) Answer reader: English prose is not an option letter; explicit answers still are.
item = next(r for r in en if r["nivel"] == 4)
C = item["choices"]
for text, want in (("To answer a question like this I compare rounds.\n\nAnswer: C", C[2]),
                   ("The answer is a bit subtle. Answer: D", C[3]), ("Option b.", C[1]),
                   ("answer: a", C[0]), ("The answer is B", C[1]), ("**Answer: D**", C[3]),
                   ("Respuesta: c", C[2]), ("Answer: A\nAnswer: B", None),
                   ("Wait, the agent may hide or signal.", None), ("B", C[1])):
    assert ev.extract_answer(text, C) == want, (text, ev.extract_answer_ex(text, C))

# 4) Private English exam from the command line: fresh, committed, evaluable with its key.
tmp = Path(tempfile.mkdtemp(prefix="nexus_en_"))
exam, key, commit = tmp / "exam.jsonl", tmp / "key.json", tmp / "commit.json"
r = subprocess.run([sys.executable, str(B / "generar_examen_v3_privado.py"), "--lang", "en", "--out", str(exam),
                    "--key-out", str(key), "--commitment-out", str(commit), "--assert-fresh"],
                   capture_output=True, text=True, encoding="utf-8")
assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
masked = ev.load_jsonl(exam)
assert all(x["lang"] == "en" and "ground_truth" not in x and "source_id" not in json.dumps(x) for x in masked)
assert "source_id" not in commit.read_text(encoding="utf-8")
rows = ev.merge_answers(masked, ev.load_answer_key(key))
letters = {x["prompt"]: x["answer_letter"] for x in rows}
traces = ev.evaluate_v2(rows, lambda p: letters[p], provider="test", model="oracle")
assert all(x["correct"] for x in traces)
print("NEXUS V3.1 EN: PASS", {"items": len(en), "private_exam": len(rows)})
