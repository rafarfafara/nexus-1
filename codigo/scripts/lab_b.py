"""
Brazo B del laboratorio: régimen mitológico.

Misma mecánica, parámetros del régimen de memoria más densos, para explorar
la ventana donde los mitos SÍ emergen. Nota experimental importante: el
MemoryModule consume rng SOLO via fork() (ramas independientes derivadas por
SHA-256, no consumen el stream global) — cambiar la frecuencia de sus checks
NO altera la historia global de la simulación. Misma seed -> misma historia
física, distinta dinámica de memoria. Comparación limpia.

Parámetros del régimen B (se re-aplican en cada tanda, también al reanudar
desde checkpoint — el pickle no guarda globals de módulo):
  * MYTH_RETELL_NORM: 25 -> 8 retransmisiones normalizan el umbral de mito
  * RETRANSMISSION_CHECK_YEARS: 20K -> 5K (la oralidad circula más seguido)
  * myth_formation_chance (tuned): 0.10 -> 0.60
"""

from __future__ import annotations
import argparse
import os
import pickle
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def apply_regime() -> None:
    import core.memory_engine as me
    import modules.m20_memory as m20
    me.MYTH_RETELL_NORM = 8.0
    m20.RETRANSMISSION_CHECK_YEARS = 5_000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="lab_b_checkpoint.pkl")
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
        print(f"[B][checkpoint] reanudando año {engine.state.year:,}", flush=True)
    else:
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = args.seed
        cfg.stop_at = args.stop_at
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()
        # regime knobs que viven en config.tuned
        for m in engine.modules:
            if m.__class__.__name__ == "MemoryModule":
                m.myth_formation_chance = 0.60
        print(f"[B][nuevo] seed {args.seed} -> stop {args.stop_at:,}", flush=True)
    apply_regime()

    stop = cfg.stop_at
    while engine.state.year < stop and (time.time() - t0) < args.budget:
        for m in engine.modules:
            m.tick(engine.state, cfg.year_step)
        engine.state.year += cfg.year_step
        if engine.state.year % 500_000 == 0:
            print(f"  [{time.time()-t0:6.1f}s] año {engine.state.year:>12,} | "
                  f"civs={engine.state.total_civilizations} "
                  f"mitos={sum(len(a.myths) for a in engine.state.memory_archives.values())}", flush=True)

    print(f"[B][tanda] año {engine.state.year:,} | civs {engine.state.total_civilizations} | "
          f"mitos {sum(len(a.myths) for a in engine.state.memory_archives.values())} | "
          f"guerras {engine.bus.summary().get('war_declared', 0)}", flush=True)

    if engine.state.year >= stop:
        cfg.save_dir = "./data_lab_b"
        engine.report()
        engine.export(cfg.save_dir)
        if os.path.exists(args.checkpoint):
            os.remove(args.checkpoint)
        print("[B][fin] exportado a data_lab_b/", flush=True)
    else:
        with open(args.checkpoint, "wb") as f:
            pickle.dump(engine, f)
        print(f"[B][checkpoint] guardado (año {engine.state.year:,})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
