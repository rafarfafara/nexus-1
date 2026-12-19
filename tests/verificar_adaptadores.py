"""Verifica adaptadores Inspect AI (mock) y YAML de lm-evaluation-harness."""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "causal_bench_v1.jsonl"
assert BENCH.exists(), "falta causal_bench_v1.jsonl"
rows = [json.loads(l) for l in BENCH.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(rows) >= 10
for t in (1, 2, 3, 4):
    assert any(r.get("tarea") == t for r in rows), "falta tarea %d" % t

# --- Inspect AI module ---
spec = importlib.util.spec_from_file_location("inspect_nexus", str(ROOT / "benchmark" / "inspect_nexus.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
for filt, t in (("tarea1", 1), ("tarea2", 2), ("tarea3", 3), ("tarea4", 4)):
    task = mod.nexus_causal_bench(task_filter=filt)
    assert len(task.dataset) == sum(1 for r in rows if r["tarea"] == t), (filt, len(task.dataset))
    assert task.dataset, filt
    s = task.dataset[0]
    assert isinstance(s.input, str) and s.input
    assert isinstance(s.choices, list) and len(s.choices) >= 2
    assert s.target in s.choices
    assert s.input == next(r["prompt"] for r in rows if r["tarea"] == t and r["id"] == s.id)
    assert s.metadata.get("ground_truth") is not None
all_task = mod.nexus_causal_bench(task_filter="all")
assert len(all_task.dataset) == len(rows)
print("INSPECT MOCK: PASS", {"total": len(rows), "real_inspect": getattr(mod, "REAL_INSPECT", False)})

# --- lm-eval YAML ---
yaml_path = ROOT / "benchmark" / "lm_eval_nexus.yaml"
text = yaml_path.read_text(encoding="utf-8")
try:
    import yaml  # type: ignore
    cfg = yaml.safe_load(text)
    assert cfg["task"] == "nexus_causal_bench"
    assert cfg["dataset_path"] == "json"
    assert cfg["output_type"] == "multiple_choice"
    assert cfg["doc_to_text"] == "{{prompt}}"
    assert cfg["doc_to_target"] == "{{answer}}"
    assert cfg["doc_to_choice"] == "{{choices}}"
    metrics = [m["metric"] for m in cfg["metric_list"]]
    assert "acc" in metrics and "acc_norm" in metrics
    used_yaml = True
except ImportError:
    # Parser mínimo para entornos sin PyYAML: valida claves y estructura declarativa.
    used_yaml = False
    for key in ("task:", "dataset_path:", "output_type:", "doc_to_text:", "doc_to_target:",
                "doc_to_choice:", "metric_list:", "metric: acc", "metric: acc_norm"):
        assert key in text, "falta %r en YAML" % key
    assert "{{prompt}}" in text and "{{answer}}" in text and "{{choices}}" in text
    assert "causal_bench_v1.jsonl" in text
    # doc_to_* deben referenciar campos existentes
    sample = rows[0]
    for field in ("prompt", "answer", "choices"):
        assert field in sample
assert "task: nexus_causal_bench" in text
print("LM-EVAL YAML: PASS", {"yaml_lib": used_yaml, "bytes": len(text)})
print("ADAPTADORES: PASS")
