"""Campana de ramas contrafactuales reales para el Nivel 2 (Pearl).

Genera una tabla reproducible de resultados de ramas del motor NEXUS-0:
- Prefijo P0: seed 123 en el anio 604000 (cacheado por generar_tarea2).
- Prefijo P1: el mismo estado avanzado 5.000 anios hasta 609000.
- Horizonte de cada rama: 15.000 anios (T + 15.000).
- Rama A: sin intervencion. Rama B: engine.inject({"target", "delta"}).

Salidas por rama: primer anio de colapso, numero de colapsos, eventos, guerra y
poblacion viva. La campana usa 2 procesos (la maquina tiene 2 CPUs logicas) y
guarda cada resultado en benchmark/.cache/nivel2_campaign.jsonl (ignorado por
git). La tabla final seleccionada se copia a benchmark/data/nivel2_ramas_pool.json.
"""
from __future__ import annotations

import argparse
import copy
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "codigo"
BENCH = ROOT / "benchmark"
DATA = BENCH / "data"
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(BENCH))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HORIZON = 15000
P0_YEAR = 604000
P1_YEAR = 609000
CACHE_P0 = BENCH / ".cache" / "t2_prefix_seed123_604000.pkl"
OUT_JSONL = BENCH / ".cache" / "nivel2_campaign.jsonl"

_G = {}


def classify_first(a, b):
    """a, b: primer anio de colapso (int) o None. Devuelve la clase de desenlace."""
    if a is not None and b is None:
        return "evita_colapso"
    if a is None and b is None:
        return "sobrevive_en_ambas"
    if a is not None and b is not None:
        return "adelanta_colapso" if b < a else "colapsa_en_ambas"
    return "adelanta_colapso"


def _summary(eng, start_log, t0):
    log = eng.bus.log[start_log:]
    cols = sorted(int(e.year) for e in log if e.type.value == "civilization_collapsed")
    wars = sum(1 for e in log if e.type.value in ("war_declared", "battle", "civil_war"))
    living = eng.state.living_civilizations()
    return {
        "first_collapse": cols[0] if cols else None,
        "n_collapses": len(cols),
        "n_war_events": wars,
        "n_events": len(log),
        "living_civs": len(living),
        "total_population": int(sum(c.population for c in living)),
        "max_reflexive": round(max((float(c.kardashev_reflexive) for c in living), default=0.0), 4),
        "elapsed_s": round(time.time() - t0, 2),
    }


def run_branch(eng_prefix, years, intervention=None, copy_engine=True):
    eng = pickle.loads(pickle.dumps(eng_prefix)) if copy_engine else eng_prefix
    cfg = eng.config
    step = cfg.year_step
    start = eng.state.year
    end = start + years
    n0 = len(eng.bus.log)
    if intervention is not None:
        eng.inject(dict(intervention))
    t0 = time.time()
    while eng.state.year < end:
        for m in eng.modules:
            m.tick(eng.state, step)
        eng.state.year += step
        if eng.state.year % cfg.observer.check_every_years == 0:
            eng._check_observer()
    out = _summary(eng, n0, t0)
    out["start_year"] = start
    out["end_year"] = end
    return out


def advance_prefix(eng, target_year):
    e = pickle.loads(pickle.dumps(eng))
    cfg = e.config
    step = cfg.year_step
    while e.state.year < target_year:
        for m in e.modules:
            m.tick(e.state, step)
        e.state.year += step
        if e.state.year % cfg.observer.check_every_years == 0:
            e._check_observer()
    return e


def _worker_init():
    from generar_tarea2 import prepare_prefix
    p0 = prepare_prefix(123, P0_YEAR, CACHE_P0)
    p1 = advance_prefix(p0, P1_YEAR)
    # serializar una sola vez por prefijo: cada rama solo hace loads (paridad exacta)
    _G["P0_B"] = pickle.dumps(p0)
    _G["P1_B"] = pickle.dumps(p1)


def _worker_run(task):
    key, prefix, target, delta = task
    eng = pickle.loads(_G[prefix + "_B"])
    iv = None if target is None else {"target": target, "delta": delta}
    res = run_branch(eng, HORIZON, iv, copy_engine=False)
    res.update({"key": key, "prefix": prefix, "target": target, "delta": delta})
    return res


def candidate_tasks():
    tasks = []

    def add(prefix, target, delta):
        key = "%s|%s|%s" % (prefix, target, ("%+.4f" % delta) if delta is not None else "none")
        tasks.append((key, prefix, target, delta))

    add("P0", None, None)
    add("P1", None, None)
    # evita_colapso: P1 con estabilidad positiva (0.05 .. 0.33; 0.05..0.17 ya en cache)
    for i in range(29):
        add("P1", "stability", round(0.05 + 0.01 * i, 4))
    # adelanta_colapso: P0 y P1 con estabilidad negativa
    for i in range(9):
        add("P0", "stability", round(-0.05 - 0.01 * i, 4))
    for i in range(19):
        add("P1", "stability", round(-0.05 - 0.01 * i, 4))
    # sobrevive_en_ambas: P0 con intervenciones no-estabilidad y estabilidad suave
    sobre = []
    for tgt in ("literacy", "food_security"):
        for d in (0.1, 0.2, 0.3, 0.4, -0.1, -0.2):
            sobre.append((tgt, d))
    for d in (-0.1, -0.2, -0.3, -0.4, 0.1, 0.2):
        sobre.append(("emissions", d))
    for i in range(9):
        sobre.append(("stability", round(0.02 + 0.01 * i, 4)))
    for tgt, d in sobre[:27]:
        add("P0", tgt, d)
    # colapsa_en_ambas: P1 con intervenciones no-estabilidad
    colapsa = []
    for tgt in ("literacy", "food_security"):
        for d in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5):
            colapsa.append((tgt, d))
    for d in (-0.05, -0.1, -0.15, -0.2, -0.25, 0.1, 0.15, 0.2, 0.3):
        colapsa.append(("emissions", d))
    for tgt, d in colapsa[:27]:
        add("P1", tgt, d)
    return tasks


def export_pool(cache_path: Path, out_path: Path, per_class: int = 25):
    """Exporta la tabla seleccionada (hasta per_class por desenlace) al fixture versionado."""
    done = {}
    for line in cache_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            r = json.loads(line)
            done[r["key"]] = r
    baselines = {}
    for r in done.values():
        if r.get("target") is None:
            baselines[r["prefix"]] = {k: r[k] for k in (
                "prefix", "start_year", "end_year", "first_collapse", "n_collapses",
                "n_war_events", "n_events", "living_civs", "total_population", "max_reflexive")}
    branches = []
    from collections import defaultdict
    by_out = defaultdict(list)
    for r in sorted(done.values(), key=lambda x: x["key"]):
        if r.get("target") is None:
            continue
        outcome = classify_first(baselines.get(r["prefix"], {}).get("first_collapse"),
                                 r.get("first_collapse"))
        rec = {
            "key": r["key"], "prefix": r["prefix"], "start_year": r["start_year"],
            "end_year": r["end_year"], "target": r["target"], "delta": r["delta"],
            "outcome": outcome,
            "branch": {k: r[k] for k in (
                "first_collapse", "n_collapses", "n_war_events", "n_events",
                "living_civs", "total_population", "max_reflexive")},
        }
        by_out[outcome].append(rec)
    for outcome in sorted(by_out):
        branches.extend(by_out[outcome][:per_class])
    branches.sort(key=lambda x: x["key"])
    pool = {"source": "NEXUS-0 engine branches, seed 123, prefixes P0=604000 y P1=609000, horizonte 15000",
            "horizon": HORIZON, "baselines": baselines, "branches": branches,
            "cuotas": {k: len(v) for k, v in sorted(by_out.items())}}
    out_path.write_text(json.dumps(pool, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("[export-pool] ramas=%d cuotas_disponibles=%s -> %s" % (len(branches), dict(by_out), out_path))
    return pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=str(OUT_JSONL))
    ap.add_argument("--max-tasks", type=int, default=0)
    ap.add_argument("--export-pool", default="")
    ap.add_argument("--export-only", action="store_true")
    a = ap.parse_args()
    if a.export_only:
        export_pool(Path(a.out), Path(a.export_pool or (DATA / "nivel2_ramas_pool.json")))
        return 0
    tasks = candidate_tasks()
    if a.max_tasks:
        tasks = tasks[: a.max_tasks]
    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                try:
                    r = json.loads(line)
                    done[r["key"]] = r
                except Exception:
                    pass
    pending = [t for t in tasks if t[0] not in done]
    print("[campana] tareas=%d pendientes=%d workers=%d" % (len(tasks), len(pending), a.workers), flush=True)
    if pending:
        ctx = mp.get_context("spawn")
        with ctx.Pool(a.workers, initializer=_worker_init) as pool:
            with open(out_path, "a", encoding="utf-8") as fh:
                for i, res in enumerate(pool.imap_unordered(_worker_run, pending, chunksize=1), 1):
                    done[res["key"]] = res
                    fh.write(json.dumps(res, ensure_ascii=False, sort_keys=True) + "\n")
                    fh.flush()
                    print("[%d/%d] %s -> first_collapse=%s elapsed=%ss" % (
                        i, len(pending), res["key"], res["first_collapse"], res["elapsed_s"]), flush=True)
    # resumen por clase
    a_by_prefix = {}
    for r in done.values():
        if r.get("target") is None:
            a_by_prefix[r["prefix"]] = r["first_collapse"]
    from collections import Counter
    cnt = Counter()
    for r in done.values():
        if r.get("target") is None:
            continue
        r["outcome"] = classify_first(a_by_prefix.get(r["prefix"]), r["first_collapse"])
        cnt[r["outcome"]] += 1
    print("[campana] ramas=%d clases=%s" % (len(done) - len(a_by_prefix), dict(cnt)), flush=True)
    if a.export_pool:
        export_pool(out_path, Path(a.export_pool))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
