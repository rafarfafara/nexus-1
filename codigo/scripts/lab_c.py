"""
Brazo C del laboratorio: régimen mitológico EN CALIENTE, todos los
mecanismos desde el año 0.

Misma seed que el brazo B (7) => misma historia física; la comparación
B vs C aísla exactamente el efecto de tener arqueología y destrucción
activas desde el inicio en vez de agregadas a posteriori. El régimen
de memoria denso es idéntico al B (mismo apply_regime).

Diferencias respecto a lab_b.py:
  * checkpoint propio (lab_c_checkpoint.pkl)
  * export a data_lab_c (el banco B original queda preservado en data_lab_b_orig)
  * informa también excavaciones y destrucciones en el progreso
"""

from __future__ import annotations
import argparse
import os
import pickle
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.lab_b import apply_regime


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="lab_c_checkpoint.pkl")
    ap.add_argument("--budget", type=float, default=240.0)
    ap.add_argument("--stop-at", type=int, default=6_000_000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    from core.config import Config
    from core.engine import Engine

    t0 = time.time()
    if os.path.exists(args.checkpoint):
        with open(args.checkpoint, "rb") as f:
            engine = pickle.load(f)
        cfg = engine.config
        cfg.stop_at = args.stop_at
        print(f"[C][checkpoint] reanudando año {engine.state.year:,}", flush=True)
    else:
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = args.seed
        cfg.stop_at = args.stop_at
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()
        for m in engine.modules:
            if m.__class__.__name__ == "MemoryModule":
                m.myth_formation_chance = 0.60
        print(f"[C][nuevo] seed {args.seed} -> stop {args.stop_at:,} | régimen B + arqueología + destrucción desde año 0", flush=True)
    apply_regime()

    stop = cfg.stop_at
    while engine.state.year < stop and (time.time() - t0) < args.budget:
        for m in engine.modules:
            m.tick(engine.state, cfg.year_step)
        engine.state.year += cfg.year_step
        if engine.state.year % 500_000 == 0:
            archs = engine.state.memory_archives.values()
            print(f"  [{time.time()-t0:6.1f}s] año {engine.state.year:>12,} | "
                  f"civs={engine.state.total_civilizations} "
                  f"mitos={sum(len(a.myths) for a in archs)} "
                  f"excav={sum(a.excavated_count for a in archs)} "
                  f"destr={sum(a.destroyed_count for a in archs)}", flush=True)

    archs = list(engine.state.memory_archives.values())
    print(f"[C][tanda] año {engine.state.year:,} | civs {engine.state.total_civilizations} | "
          f"mitos {sum(len(a.myths) for a in archs)} | "
          f"excavadas {sum(a.excavated_count for a in archs)} | "
          f"destruidos {sum(a.destroyed_count for a in archs)} | "
          f"guerras {engine.bus.summary().get('war_declared', 0)}", flush=True)

    if engine.state.year >= stop:
        cfg.save_dir = "./data_lab_c"
        engine.report()
        engine.export(cfg.save_dir)
        if os.path.exists(args.checkpoint):
            os.remove(args.checkpoint)
        print("[C][fin] exportado a data_lab_c/", flush=True)
    else:
        with open(args.checkpoint, "wb") as f:
            pickle.dump(engine, f)
        print(f"[C][checkpoint] guardado (año {engine.state.year:,})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
