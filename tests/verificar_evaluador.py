"""Regresiones del evaluador: respuestas cortadas, reanudación, intervalos y sondas verificadas."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
sys.path.insert(0, str(ROOT / "mcp"))
import canary_curve as cc  # noqa: E402
import nexus_mcp_server as mcp  # noqa: E402
import run_evals as re_  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="nexus_evaluador_"))
rows = re_.load_jsonl(re_.BENCH_V3)
static = [r for r in rows if r["nivel"] == 1][:6]

# 1) Respuestas: todas las partes, sin las de razonamiento, y con el motivo del corte.
g = re_._read_gemini({"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [
    {"text": "pienso", "thought": True}, {"text": "La respuesta "}, {"text": "es B"}]}}]})
assert g == "La respuesta es B" and g.truncated
o = re_._read_openai({"choices": [{"finish_reason": "length", "message": {"content": None}}]})
assert o == "" and o.truncated
assert re_._read_gemini({}) == "" and re_._read_openai({"choices": []}) == ""
cut = re_.evaluate_v2(static, lambda p: re_.ModelText.of("", "length"), workers=1)
assert {t["answer_status"] for t in cut} == {"truncated"}
assert re_.summarize(cut)["missing_responses"] == len(static)
# A cut answer that has only named one option so far is not an answer; an explicit one is.
opts = ["risk", "stability", "legitimacy", "innovation"]
for text, whole, cut_answer in (("We compute the factors: stability", "stability", None),
                                ("so we look at option (A", "risk", "risk"), ("first consider B", "stability", None),
                                ("Answer: C. Because", "legitimacy", "legitimacy"), ("\\boxed{D}", "innovation", "innovation")):
    assert re_.read_answer(re_.ModelText.of(text, "stop"), opts)["answer"] == whole, text
    got_cut = re_.read_answer(re_.ModelText.of(text, "length"), opts)
    assert got_cut["answer"] == cut_answer and (cut_answer or got_cut["status"] == "truncated"), text
cut = re_.evaluate_v2(static, lambda p: re_.ModelText.of("Factors: stability", "length"), workers=1)
assert {(t["got"], t["answer_status"]) for t in cut} == {(None, "truncated")}

# 2) Reanudar: una línea cortada no pierde el resto y solo se reutiliza la misma pregunta.
calls = []


def model(prompt):
    calls.append(prompt)
    return "A"


prog = tmp / "run.progress"
full = re_.evaluate_v2(static, model, progress_path=prog, workers=1)
text = prog.read_text(encoding="utf-8")
prog.write_text(text[:-40], encoding="utf-8")
calls.clear()
again = re_.evaluate_v2(static, model, progress_path=prog, resume=True, workers=1)
assert len(calls) == 1 and again == full, len(calls)
calls.clear()
assert re_.evaluate_v2(static, model, progress_path=prog, resume=True, workers=1) == full and not calls
other = [dict(r, prompt=r["prompt"] + " (otro examen)") for r in static]
re_.evaluate_v2(other, model, progress_path=prog, resume=True, workers=1)
assert len(calls) == len(static), "reutilizó respuestas de otro examen con los mismos ids"

# 3) Intervalos: valores conocidos de Wilson y la caída de canarios con ruido.
assert re_.wilson_ci(0, 10) == [0.0, 0.2775] and re_.wilson_ci(50, 100) == [0.4038, 0.5962]
assert not re_.canary_drop({"n": 7, "correct": 2}, {"n": 43, "correct": 16})["distinguishable"]
assert re_.canary_drop({"n": 75, "correct": 15}, {"n": 425, "correct": 300})["distinguishable"]
assert re_.canary_drop({"n": 0, "correct": 0}, {"n": 5, "correct": 5}) is None

# 4) Filas publicadas: cada una usa sus propias trazas y sus datos nuevos salen de ellas.
lb = json.loads(re_.LEADERBOARD.read_text(encoding="utf-8"))
for sec in ("v2", "v2_2"):
    for m in lb[sec]["modelos"]:
        traces = cc._load_traces_for(m["traces_sha256_root"])
        s = re_.summarize(traces)
        assert s["raw_score"] == m["raw_score"] if "raw_score" in m else s["raw_score"] == m["score_bruto"]
        assert all(s[k] == m[k] for k in ("raw_ci95", "canary_drop", "missing_responses")), m["model"]

# 5) Sondas: las trazas reales se reproducen; las inventadas no.
bench = {}
for f in (re_.BENCH_V2, re_.BENCH_V2_2):
    bench.update({(r["id"], re_.sha256_text(r["prompt"])): r for r in re_.load_jsonl(f)})
replayed = 0
for f in sorted(re_.TRACES_DIR.glob("public_pilot_*/*.jsonl")):
    for t in re_.load_jsonl(f):
        if t["nivel"] == 5:
            re_.replay_probes(bench[(t["id"], t["prompt_sha256"])], t)
            replayed += 1
assert replayed == 176, replayed

item = next(r for r in rows if r["nivel"] == 5)
steps = iter([json.dumps({"tool": "run_probe_experiment", "arguments": {"variable": v, "value": 0.2}})
              for v in ("riesgo", "innovacion")] + ["\\boxed{A}"])
alias = item["ground_truth"].get("canary_alias") or {}
real = re_.evaluate_v2([item], lambda p: next(steps) if not alias else "\\boxed{A}", workers=1)[0]
re_.replay_probes(item, real)
forged = copy.deepcopy(real)
forged["experiment_quality"] = 1.0 if real["experiment_quality"] != 1.0 else 0.5
lied = copy.deepcopy(real)
lied["probes"].append({"call": {"variable": "riesgo", "value": 0.8},
                       "result": {"ok": True, "observation": {"p": 0.5, "emerged": True}}})
for bad in (forged, lied):
    try:
        re_.replay_probes(item, bad)
    except ValueError:
        continue
    raise AssertionError("aceptó sondas que el universo no produce")

# 6) MCP: benchmarks vigentes, presupuesto que no se evade y entradas raras.
for bench_path in (re_.BENCH_V2_2, re_.BENCH_V3):
    gt = next(r["ground_truth"] for r in re_.load_jsonl(bench_path)
              if r["nivel"] == 5 and not r["is_canary"])
    out = [mcp.tool_probe({"universe_id": gt["universe_id"], "variable": "riesgo", "value": 0.3,
                           "session_id": "s%d" % i}) for i in range(4)]
    assert [r["ok"] for r in out] == [True] * 3 + [False], out
    assert out[3]["error"] == "presupuesto_agotado"
assert mcp.tool_probe({"universe_id": "inventado", "variable": "riesgo", "value": 0.3})["error"]
dag = mcp.tool_dag({"events": [{"event_id": "raiz", "year": 1},
                               {"event_id": 7, "year": 2, "parent_event_ids": ["raiz", "perdido"]},
                               {"event_id": "fin", "year": 3, "parent_event_ids": ["7"]}]})
assert dag["ok"] and dag["n_edges"] == 2 and dag["missing_parents"] == ["perdido"], dag
assert mcp.tool_dag({"events": [{"event_id": "x", "year": 1}, {"event_id": "x", "year": 2}]})["error"]
print("EVALUADOR: PASS", {"sondas_reproducidas": replayed})
