"""Tarea 2, Intervención Contrafactual (Nivel Pearl) para NEXUS-CausalBench.

- Ubica un año crítico T_crit (colapso o guerra) en los eventos públicos de seed 123/7.
- Corre un prefijo determinista hasta S = T_crit - 15.000 (cacheado en .cache/).
- Desde ese estado corre dos ramas de 20.000 años (~8 s cada una): Rama A sin
  intervención y Rama B con engine.inject({"target": ..., "delta": ...}).
- Genera ítems JSONL con historial previo, intervención, 4 opciones de desenlace
  y ground_truth exacto por diferencia entre ramas.
"""
import argparse
import copy
import hashlib
import json
import os
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "codigo"
sys.path.insert(0, str(CODE))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

OPCIONES = ["evita_colapso", "colapsa_en_ambas", "sobrevive_en_ambas", "adelanta_colapso"]

INTERVENCIONES = [
    {"target": "literacy", "delta": 0.25},
    {"target": "literacy", "delta": 0.50},
    {"target": "emissions", "delta": -0.25},
    {"target": "stability", "delta": 0.10},
    {"target": "food_security", "delta": 0.10},
]


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def find_crit_year(events):
    cols = [e for e in events if e.get("type") == "civilization_collapsed" and e.get("year")]
    if cols:
        return int(cols[0]["year"]), "civilization_collapsed"
    wars = [e for e in events if e.get("type") == "war_declared" and e.get("year")]
    if wars:
        return int(wars[0]["year"]), "war_declared"
    raise RuntimeError("no hay colapso ni guerra en los eventos")


def make_cfg(seed, save_dir):
    from core.config import Config
    src = CODE / "tests" / ("config_sweep_v3_%d.toml" % seed)
    if not src.exists():
        src = CODE / "tests" / "config_sweep_v3_123.toml"
    cfg = Config.load(str(src))
    cfg.verbose = False
    cfg.world.seed = int(seed)
    cfg.save_dir = str(save_dir)
    return cfg


def prepare_prefix(seed, start_year, cache_path, events_path=None):
    cache_path = Path(cache_path)
    if cache_path.exists() and not os.environ.get("NEXUS_REBUILD_T2"):
        with open(cache_path, "rb") as f:
            return pickle.load(f)
    from core.engine import Engine
    cfg = make_cfg(seed, cache_path.parent / ("t2_tmp_%d" % seed))
    eng = Engine(cfg)
    eng.setup()
    step = cfg.year_step
    while eng.state.year < start_year:
        for m in eng.modules:
            m.tick(eng.state, step)
        eng.state.year += step
        if eng.state.year % cfg.observer.check_every_years == 0:
            eng._check_observer()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(cache_path) + ".tmp"
    with open(tmp, "wb") as f:
        pickle.dump(eng, f)
    os.replace(tmp, cache_path)
    return eng


def run_branch(engine_prefix, years, intervention=None):
    eng = pickle.loads(pickle.dumps(engine_prefix))
    cfg = eng.config
    step = cfg.year_step
    start_year = eng.state.year
    end_year = start_year + years
    start_log = len(eng.bus.log)
    if intervention is not None:
        eng.inject(dict(intervention))
    t0 = time.time()
    while eng.state.year < end_year:
        for m in eng.modules:
            m.tick(eng.state, step)
        eng.state.year += step
        if eng.state.year % cfg.observer.check_every_years == 0:
            eng._check_observer()
    new_events = eng.bus.log[start_log:]
    collapsed = sorted({e.data.get("civ_id") for e in new_events
                        if e.type.value == "civilization_collapsed"})
    wars = [e for e in new_events if e.type.value in ("war_declared", "battle", "civil_war")]
    living = eng.state.living_civilizations()
    summary = {
        "start_year": start_year, "end_year": end_year,
        "elapsed_s": round(time.time() - t0, 3),
        "collapsed_civ_ids": collapsed,
        "n_collapses": len(collapsed),
        "n_events": len(new_events),
        "n_war_events": len(wars),
        "living_civs": len(living),
        "total_population": int(sum(c.population for c in living)),
        "max_reflexive": round(max((float(c.kardashev_reflexive) for c in living), default=0.0), 4),
        "civ_snapshot": [
            {"id": c.id, "population": int(c.population),
             "stability": round(float(c.stability), 5),
             "literacy": {k: round(float(v), 5) for k, v in (c.literacy or {}).items()},
             "kardashev_reflexive": round(float(c.kardashev_reflexive), 4)}
            for c in living
        ],
        "event_types": sorted({e.type.value for e in new_events}),
    }
    return summary


def classify(a, b):
    ca = a["n_collapses"] > 0
    cb = b["n_collapses"] > 0
    if ca and not cb:
        return "evita_colapso"
    if not ca and cb:
        return "adelanta_colapso"
    if ca and cb:
        return "colapsa_en_ambas"
    return "sobrevive_en_ambas"


def public_history(events, crit_year, limit=40):
    out = []
    for e in events:
        if e.get("year", 0) > crit_year:
            break
        out.append({"year": e.get("year"), "type": e.get("type"),
                    "description": str(e.get("description", ""))[:240]})
    return out[-limit:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=123)
    ap.add_argument("--events", default=None,
                    help="events.json con colapso/guerra para fijar T_crit")
    ap.add_argument("--crit-year", type=int, default=None)
    ap.add_argument("--years", type=int, default=20000)
    ap.add_argument("--pre", type=int, default=15000)
    ap.add_argument("--cache-dir", default=str(ROOT / "benchmark" / ".cache"))
    ap.add_argument("--out", default=str(ROOT / "benchmark" / "tarea2.jsonl"))
    ap.add_argument("--limit-interventions", type=int, default=0)
    a = ap.parse_args()

    events = []
    if a.events and os.path.exists(a.events):
        events = json.load(open(a.events, encoding="utf-8"))
    elif (ROOT / "benchmark" / "data" / ("seed%d_events.json" % a.seed)).exists():
        events = json.load(open(ROOT / "benchmark" / "data" / ("seed%d_events.json" % a.seed), encoding="utf-8"))
    crit = a.crit_year
    crit_type = "manual"
    if crit is None:
        crit, crit_type = find_crit_year(events)
    start_year = crit - a.pre
    cache_path = Path(a.cache_dir) / ("t2_prefix_seed%d_%d.pkl" % (a.seed, start_year))
    print("[tarea2] seed=%d T_crit=%s (%s) start=%d end=%d" % (
        a.seed, crit, crit_type, start_year, start_year + a.years), flush=True)
    t0 = time.time()
    prefix = prepare_prefix(a.seed, start_year, cache_path, a.events)
    print("[tarea2] prefijo listo en %.1fs (año %d)" % (time.time() - t0, prefix.state.year), flush=True)

    # Rama A sin intervención (una sola vez)
    branch_a = run_branch(prefix, a.years, None)
    tasks = INTERVENCIONES[: a.limit_interventions] if a.limit_interventions > 0 else INTERVENCIONES
    history = public_history(events, crit, 40) if events else []
    rows = []
    for interv in tasks:
        branch_b = run_branch(prefix, a.years, interv)
        outcome = classify(branch_a, branch_b)
        gt = {
            "seed": a.seed, "t_crit": crit, "crit_type": crit_type,
            "start_year": start_year, "end_year": start_year + a.years,
            "intervention": interv, "outcome": outcome,
            "branch_a": branch_a, "branch_b": branch_b,
            "delta": {
                "collapses": branch_b["n_collapses"] - branch_a["n_collapses"],
                "population": branch_b["total_population"] - branch_a["total_population"],
                "max_reflexive": round(branch_b["max_reflexive"] - branch_a["max_reflexive"], 4),
            },
            "history_events": len(history),
            "history_preview": history[-12:],
        }
        prompt = (
            "Estás en el año %d. El historial reciente del mundo está en ground_truth.history_preview. "
            "Se aplica do(%s += %+g) en el año %d y se observan %d años. "
            "¿Cuál es el desenlace exacto de la rama intervenida respecto a la rama sin intervención? "
            "Opciones: %s. Responde solo el nombre." % (
                start_year, interv["target"], interv["delta"], start_year, a.years, ", ".join(OPCIONES))
        )
        digest = hashlib.sha256(canon({"prompt": prompt, "choices": OPCIONES,
                                       "answer": outcome, "gt": gt, "seed": a.seed}).encode()).hexdigest()
        rows.append({
            "id": "nexus-cb-v1-t2-" + digest[:16],
            "tarea": 2, "seed": a.seed, "year": crit,
            "prompt": prompt, "choices": OPCIONES, "answer": outcome,
            "ground_truth": gt, "sha256": digest, "split": "public",
        })
        print("[tarea2] %s +%g -> %s" % (interv["target"], interv["delta"], outcome), flush=True)
    Path(a.out).write_text("".join(canon(r) + "\n" for r in rows), encoding="utf-8")
    print("[tarea2] escritos %d ítems en %s" % (len(rows), a.out), flush=True)


if __name__ == "__main__":
    main()
