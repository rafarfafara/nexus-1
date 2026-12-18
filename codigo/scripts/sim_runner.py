"""
Runner con checkpoint para corridas largas en tandas (Bash foreground tiene
tope de ~300s por llamada; la sim no tiene resume nativo).

Uso:
    python scripts/sim_runner.py tests/config_memory_test.toml --checkpoint ckpt.pkl --budget 240

Si el checkpoint existe, carga y sigue desde el año guardado. Al terminar
la tanda (stop_at alcanzado o presupuesto de segundos agotado) vuelca el
engine completo con pickle y reporta progreso de memoria.
"""

from __future__ import annotations
import argparse
import os
import pickle
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--checkpoint", default="checkpoint.pkl")
    ap.add_argument("--budget", type=float, default=240.0, help="segundos máximos de corrida")
    ap.add_argument("--stop-at", type=int, default=None, help="año de parada (override config)")
    args = ap.parse_args()

    from core.config import Config
    from core.engine import Engine

    t0 = time.time()

    if os.path.exists(args.checkpoint):
        with open(args.checkpoint, "rb") as f:
            engine = pickle.load(f)
        cfg = engine.config
        if args.stop_at:
            cfg.stop_at = args.stop_at
        print(f"[checkpoint] reanudando en año {engine.state.year:,} "
              f"(civs={engine.state.total_civilizations})", flush=True)
    else:
        cfg = Config.load(args.config)
        if args.stop_at:
            cfg.stop_at = args.stop_at
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()
        print(f"[nuevo] año 0 -> stop_at {cfg.stop_at:,}", flush=True)

    stop = cfg.stop_at if cfg.stop_at > 0 else cfg.max_years
    while engine.state.year < stop and (time.time() - t0) < args.budget:
        for m in engine.modules:
            m.tick(engine.state, cfg.year_step)
        engine.state.year += cfg.year_step
        # El runner llama los ticks a mano en vez de usar engine.run(); sin
        # esta linea el canal del Observador (intervenciones pre-programadas
        # y observer_commands.json) nunca se procesa en corridas largas.
        if engine.state.year % cfg.observer.check_every_years == 0:
            engine._check_observer()
        if engine.state.year % 500_000 == 0:
            print(f"  [{time.time()-t0:6.1f}s] año {engine.state.year:>12,} | "
                  f"agents={len(engine.state.agents):>6} civs={engine.state.total_civilizations} "
                  f"memorias={len(engine.state.memory_archives)}", flush=True)

    elapsed = time.time() - t0
    print(f"[tanda] {elapsed:.1f}s -> año {engine.state.year:,} "
          f"({engine.state.year / max(elapsed, 0.1):,.0f} años/s)", flush=True)
    print(f"  civs totales: {engine.state.total_civilizations} | vivas: {len(engine.state.living_civilizations())} "
          f"| inteligencia: {engine.bus.summary().get('intelligence_emerged', 0)}", flush=True)

    mem_summary = engine.bus.summary()
    print(f"  eventos memoria: agent_memory={mem_summary.get('agent_memory', 0)} "
          f"agent_relationship={mem_summary.get('agent_relationship', 0)} "
          f"agent_learned={mem_summary.get('agent_learned', 0)} "
          f"memory_divergence={mem_summary.get('memory_divergence', 0)}", flush=True)

    if engine.state.year >= stop:
        print("[fin] stop_at alcanzado — exportando", flush=True)
        engine.report()
        engine.export(cfg.save_dir)
        if os.path.exists(args.checkpoint):
            os.remove(args.checkpoint)
    else:
        # Escritura atomica: un proceso muerte a mitad de dump no debe dejar
        # un checkpoint truncado que impida reanudar la corrida.
        tmp = args.checkpoint + ".tmp"
        with open(tmp, "wb") as f:
            pickle.dump(engine, f)
        os.replace(tmp, args.checkpoint)
        print(f"[checkpoint] guardado en {args.checkpoint} (año {engine.state.year:,})", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
