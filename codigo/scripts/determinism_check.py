"""
Determinismo del pipeline de memoria en simulación completa.

Corre una sim corta (misma seed y config que tests/config_memory_test.toml,
stop_at configurable) y vuelca un resumen canónico de TODO lo que la
memoria produjo: métricas por civ + hash del log de eventos. Dos corridas
con los mismos parámetros deben producir bytes idénticos en el resumen,
eso es el test de determinismo bit a bit.

Uso:
    python scripts/determinism_check.py out.json --stop-at 1600000
"""

from __future__ import annotations
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# sum() y la libm cambian el ultimo bit de algunos float segun la version de Python y el
# sistema operativo. Se redondea solo para el hash: el estado de la simulacion no se toca.
EVENT_FLOAT_DIGITS = 9


def stable(x):
    """Copia de `x` con cada float redondeado a EVENT_FLOAT_DIGITS cifras significativas."""
    if isinstance(x, float):
        return float("%.*g" % (EVENT_FLOAT_DIGITS, x))
    if isinstance(x, dict):
        return {k: stable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [stable(v) for v in x]
    return x


def run_summary(stop_at: int, seed: int = 42, checkpoint: str | None = None,
                budget: float | None = None) -> dict:
    import pickle
    import time
    from core.config import Config
    from core.engine import Engine
    from core.memory_engine import distortion_rate, recall_half_life_years

    if checkpoint and os.path.exists(checkpoint):
        with open(checkpoint, "rb") as f:
            engine = pickle.load(f)
        cfg = engine.config
        cfg.stop_at = stop_at
    else:
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = seed
        cfg.stop_at = stop_at
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()

    t0 = time.time()
    while engine.state.year < stop_at and (budget is None or time.time() - t0 < budget):
        for m in engine.modules:
            m.tick(engine.state, cfg.year_step)
        engine.state.year += cfg.year_step

    if engine.state.year < stop_at:
        # tanda agotada: guardar y reportar que no terminó
        tmp = checkpoint + ".tmp"
        with open(tmp, "wb") as f:
            pickle.dump(engine, f)
        os.replace(tmp, checkpoint)
        return {"incomplete": True, "year": engine.state.year}

    state = engine.state
    snapshot = {
        "year": state.year,
        "total_civilizations": state.total_civilizations,
        "events_hash": hashlib.sha256(
            json.dumps(stable([e.to_dict() for e in engine.bus.log]),
                       sort_keys=True, default=str).encode("utf-8")
        ).hexdigest(),
        "events_float_digits": EVENT_FLOAT_DIGITS,
        "archives": [],
    }
    for cid in sorted(state.memory_archives):
        arch = state.memory_archives[cid]
        civ = state.civilizations.get(cid)
        mems = []
        for m in sorted(civ.collective_memory, key=lambda x: (x.year, x.description)):
            mems.append({
                "year": m.year,
                "type": m.type.value,
                "intensity": round(m.intensity, 6),
                "decay": round(m.decay, 6),
                "fingerprint": (m.metadata.get("fingerprint") or b"").hex(),
                "retellings": m.metadata.get("retellings", 0),
                "distortion_bits": m.metadata.get("distortion_bits", 0),
                "institutionalized": bool(m.metadata.get("institutionalized")),
                "sacralized": bool(m.metadata.get("sacralized")),
            })
        snapshot["archives"].append({
            "civ_id": cid,
            "popular": mems,
            "official": len(arch.official),
            "myths": len(arch.myths),
            "monuments": [(mo.kind, mo.founded_year) for mo in arch.monuments],
            "retellings": arch.total_retellings,
            "distortion_events": arch.distortion_events,
            "digitalized_year": arch.digitalized_year,
            "divergence_peak": round(arch.divergence_peak, 6),
        })
    return snapshot


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--stop-at", type=int, default=1_600_000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--checkpoint", default=None)
    ap.add_argument("--budget", type=float, default=None)
    args = ap.parse_args()

    snap = run_summary(args.stop_at, args.seed, args.checkpoint, args.budget)
    if snap.get("incomplete"):
        print(f"tanda incompleta: año {snap['year']:,} (checkpoint guardado)", flush=True)
        return 2
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=1, sort_keys=True, ensure_ascii=False)
    print(f"resumen en {args.out}: año {snap['year']:,}, "
          f"civs {snap['total_civilizations']}, archives {len(snap['archives'])}, "
          f"events_hash {snap['events_hash'][:16]}...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
