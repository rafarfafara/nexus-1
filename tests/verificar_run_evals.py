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
