"""Verifica run_evals (canary, extracción estricta, mock offline) y SVG puro."""
import importlib.util
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


re_mod = load_mod("run_evals", ROOT / "benchmark" / "run_evals.py")
# Extracción estricta
assert re_mod.extract_answer("\\boxed{B}", ["a", "b"]) == "b"
assert re_mod.extract_answer('{"answer": "a", "reasoning": "porque si"}', ["a", "b"]) == "a"
assert re_mod.extract_answer("bla bla b", ["a", "b"]) == "b"
# Extraccion estricta + contrato de ambiguedad (issue #8)
_opts = ["a", "b", "c", "d"]
# Varias opciones mencionadas sin formato final claro -> ambiguo, nunca adivinar.
ex_amb = re_mod.extract_answer_ex("Podria ser A o B, pero no estoy seguro.", _opts)
assert ex_amb["status"] == "ambiguous" and ex_amb["answer"] is None, ex_amb
assert set(ex_amb["candidates"]) == {"a", "b"}, ex_amb
assert re_mod.extract_answer("Podria ser A o B, pero no estoy seguro.", _opts) is None
# Cajas contradictorias -> ambiguo; la misma caja repetida -> ok.
assert re_mod.extract_answer_ex("\\boxed{A} o \\boxed{B}", _opts)["status"] == "ambiguous"
assert re_mod.extract_answer("\\boxed{B} ... \\boxed{B}", _opts) == "b"
# JSON con lista de opciones distintas -> ambiguo; un unico valor -> ok.
assert re_mod.extract_answer_ex('{"answer": ["A", "B"]}', _opts)["status"] == "ambiguous"
assert re_mod.extract_answer('```json\n{"answer": "C"}\n```', _opts) == "c"
# Marcador final explicito que resuelve aunque antes mencione otra opcion.
assert re_mod.extract_answer("Primero pense A, pero la respuesta correcta es B.", _opts) == "b"
assert re_mod.extract_answer("Respuesta: A. Luego digo Answer: B.", _opts) is None
# Recorrer las opciones no es responderlas: manda el cierre explicito.
_walk = "Option A: 0.9\n### Option B: 0.4\n- Option C: 0.2\nOption D: 0.7\n**Option C** is closest.\n\nAnswer: **C**"
assert re_mod.extract_answer(_walk, _opts) == "c"
assert re_mod.extract_answer_ex(_walk.replace("Answer: **C**", ""), _opts)["status"] == "ambiguous"
assert re_mod.extract_answer(_walk + "\nAnswer: D", _opts) is None
# Tambien es explicita una ultima linea con la letra sola, salvo que la respuesta este cortada.
_last = _walk.replace("Answer: **C**", "Thus, the best choice is:\n\n**C**")
assert re_mod.extract_answer(_last, _opts) == "c"
assert re_mod.extract_answer("Answer: B\n\nC", _opts) == "b"
assert re_mod.extract_answer(_last + "\nor maybe D", _opts) is None
assert re_mod.read_answer(re_mod.ModelText.of(_last, "length"), _opts)["status"] == "truncated"
# Lo mismo con la letra y el texto de esa opcion; el final de una lista o un descarte no responden.
_sets = ["none is valid", "{V3}", "{}", "{V3, V4}"]
for _end, _want in [("the set is:\n\nB) {V3}", "{V3}"), ("the best one is **C) {}**.", "{}"),
                    ("the answer is\nboxed{D}", "{V3, V4}"), ("the best one is B) {V4}", None),
                    ("it is not B) {V3}", None), ("they are C) {} and B) {V3}", None),
                    ("A) none is valid\nB) {V3}\nC) {}\nD) {V3, V4}", None)]:
    _got = re_mod.extract_answer_ex("A) {} fails and {V3} may work, or {V3, V4}.\n" + _end, _sets)
    assert _got["answer"] == _want, (_end, _got)
assert re_mod.read_answer(re_mod.ModelText.of("{} or {V3}: B) {V3}", "length"), _sets)["status"] == "truncated"
# Una sola mencion de opcion en texto largo -> ok.
ex_one = re_mod.extract_answer_ex("Tras analizar todo, creo que la unica opcion razonable es la opcion D.", _opts)
assert ex_one["answer"] == "d" and ex_one["status"] == "ok", ex_one
# Respuesta vacia / sin opciones -> unparsed/empty.
assert re_mod.extract_answer_ex("", _opts)["status"] == "empty"
assert re_mod.extract_answer_ex("no tengo idea", _opts)["status"] == "unparsed"
# Metrica de respuestas ambiguas en summarize (issue #8 + #16).
_s = re_mod.summarize([
    {"nivel": 1, "correct": True, "got": "a", "is_canary": False, "answer_status": "ok"},
    {"nivel": 1, "correct": False, "got": None, "is_canary": False, "answer_status": "ambiguous"},
])
assert _s["canary_accuracy"] == 0.0 and _s["score_ajustado_causalidad_pura"] == 0.0
assert _s["raw_score"] == 0.5 and _s["score_bruto"] == 0.5
assert _s["ambiguous_responses"] == 1 and _s["ambiguous_rate"] == 0.5, _s
assert _s["response_status_counts"] == {"ok": 1, "ambiguous": 1}
assert _s["por_nivel"]["1"]["ambiguous"] == 1
# Canary
bench = ROOT / "benchmark" / "causal_bench_v1.jsonl"
assert bench.exists(), "falta causal_bench_v1.jsonl"
import json
rows = [json.loads(l) for l in bench.read_text(encoding="utf-8").splitlines() if l.strip()]
can = re_mod.build_canary_items(rows, 0.10)
assert len(can) >= 1
for c in can:
    assert c["answer"] != c["original_answer"]
    assert c["answer"] in c["choices"] and c["original_answer"] in c["choices"]
# Mock: heurística lingüística cae en trampa -> heuristic_bias_flag True
trap = {c["prompt"]: c["heuristic_trap"] for c in can}
res = re_mod.evaluate_items([dict(c, canary=True) for c in can],
                            lambda p: json.dumps({"answer": trap.get(p, "?"), "reasoning": "lexical"}))
assert all(r["heuristic_bias_flag"] for r in res)
# Mock: modelo que lee valores numéricos acierta todos
res2 = re_mod.evaluate_items([dict(c, canary=True) for c in can],
                             lambda p: "\\boxed{%s}" % next(c["answer"] for c in can if c["prompt"] == p))
assert all(r["correct"] and not r["heuristic_bias_flag"] for r in res2)
print("RUN_EVALS CANARY+MOCK: PASS", {"canaries": len(can), "heuristic_flags": sum(r["heuristic_bias_flag"] for r in res)})

# Servidor local: responde con el modelo que tiene cargado, aunque se le pida otro.
_calls = []


def _fake_post(served):
    def post(url, payload, headers, timeout=60):
        _calls.append(payload["model"])
        reply = {"choices": [{"message": {"content": "B"}, "finish_reason": "stop"}]}
        return dict(reply, model=served) if served else reply
    return post


_real_post = re_mod._http_post
try:
    for served in ("/models/Qwen3-4B-Q4.gguf", "C:\\models\\qwen3-4b-q4.GGUF", "Qwen3-4B-Q4:latest", None):
        re_mod._http_post = _fake_post(served)
        assert re_mod.call_provider("local", "Qwen3-4B-Q4", "p") == "B", served
    _calls.clear()
    re_mod._http_post = _fake_post("/models/Llama-3.2-3B-Q4.gguf")
    try:
        re_mod.call_provider("local", "Qwen3-4B-Q4", "p")
        raise AssertionError("guardaria respuestas de Llama con el nombre de Qwen")
    except re_mod.WrongModelError as e:
        assert "llama-3.2-3b-q4" in str(e)
    assert len(_calls) == 1, "no tiene sentido reintentar"
finally:
    re_mod._http_post = _real_post
print("RUN_EVALS LOCAL SERVER MODEL: PASS")

# SVG puro
svg_mod = load_mod("render_svg_charts", ROOT / "benchmark" / "render_svg_charts.py")
svg_mod.main()
for name in ("speedup_rust_vs_python.svg", "causal_leaderboard.svg"):
    p = ROOT / "docs" / "assets" / name
    assert p.exists() and p.stat().st_size > 500, name
    root = ET.parse(str(p)).getroot()
    assert root.tag.endswith("svg"), root.tag
    txt = p.read_text(encoding="utf-8")
    if name.startswith("speedup"):
        assert "65" in txt and "draws/s" in txt
    else:
        assert "Tarea" in txt or "baseline" in txt
    print("SVG OK:", name, p.stat().st_size, "B")
print("EVALS+SVG: PASS")
