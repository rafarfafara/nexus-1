"""Adaptador histórico (v1) para UK AISI Inspect AI. Para v3.1: integrations/inspect_nexus.py.

Con `inspect_ai` instalado usa Task/Sample/solver/scorer reales. Sin la
dependencia (entorno local sin crates/paquetes pesados) provee stubs
compatibles para que el módulo cargue y el test mock valide prompts/respuestas.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "causal_bench_v1.jsonl"
SYSTEM_MSG = (
    "Responde la pregunta de NEXUS-CausalBench analizando la evidencia causal. "
    "Devuelve solo el nombre de la opción elegida."
)


def load_rows(path=BENCH):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def filter_rows(rows, task_filter="all"):
    if task_filter in ("all", None, ""):
        return list(rows)
    tf = str(task_filter).lower().replace("_", "").replace("-", "")
    m = {"tarea1": 1, "tarea2": 2, "tarea3": 3, "tarea4": 4, "1": 1, "2": 2, "3": 3, "4": 4}
    if tf not in m:
        raise ValueError("task_filter inválido: %s" % task_filter)
    t = m[tf]
    return [r for r in rows if int(r.get("tarea", 0)) == t]


try:  # API real de inspect_ai si está instalada
    from inspect_ai import Task, task  # type: ignore
    from inspect_ai.dataset import Sample  # type: ignore
    from inspect_ai.solver import system_message, generate  # type: ignore
    from inspect_ai.scorer import choice  # type: ignore
    REAL_INSPECT = True

    def _make_dataset(rows):
        return [Sample(input=r["prompt"], choices=r["choices"], target=r["answer"],
                       id=r["id"], metadata={"ground_truth": r["ground_truth"],
                                             "tarea": r["tarea"], "seed": r.get("seed")})
                for r in rows]
except Exception:  # stubs ligeros para test local sin inspect_ai
    REAL_INSPECT = False

    class Task:  # type: ignore
        def __init__(self, dataset=None, solver=None, scorer=None, name="nexus_causal_bench"):
            self.dataset = dataset
            self.solver = solver
            self.scorer = scorer
            self.name = name

    class Sample(dict):  # type: ignore
        def __init__(self, input=None, choices=None, target=None, id=None, metadata=None):
            super().__init__(input=input, choices=choices, target=target, id=id, metadata=metadata or {})
            self.input = input
            self.choices = choices
            self.target = target
            self.id = id
            self.metadata = metadata or {}

    def task(fn):
        return fn

    def system_message(msg):
        return ("system_message", msg)

    def generate():
        return ("generate",)

    def choice():
        return ("choice",)

    def _make_dataset(rows):
        return [Sample(input=r["prompt"], choices=r["choices"], target=r["answer"],
                       id=r["id"], metadata={"ground_truth": r["ground_truth"],
                                             "tarea": r["tarea"], "seed": r.get("seed")})
                for r in rows]


@task
def nexus_causal_bench(task_filter: str = "all"):
    # En Inspect AI real se puede usar hf_dataset("json", data_files=...); aquí
    # cargamos el JSONL local con stdlib para evitar dependencias pesadas.
    rows = filter_rows(load_rows(BENCH), task_filter)
    dataset = _make_dataset(rows)
    return Task(
        dataset=dataset,
        solver=[system_message(SYSTEM_MSG), generate()],
        scorer=choice(),
        name="nexus_causal_bench_%s" % task_filter,
    )


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-filter", default="all")
    a = ap.parse_args()
    t = nexus_causal_bench(a.task_filter)
    print("REAL_INSPECT=%s task=%s n=%d" % (REAL_INSPECT, t.name, len(t.dataset)))
    if t.dataset:
        s = t.dataset[0]
        print("sample id=%s choices=%s target=%s" % (s.id, s.choices, s.target))
