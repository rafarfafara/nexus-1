"""nexus-causal — interfaz tipo Gymnasium sobre NEXUS-0.

Prototipo: envuelve el motor existente sin modificarlo. La distribución PyPI real
requiere vendorizar `codigo/`; aquí se resuelve por `NEXUS_ENGINE_PATH` o el
directorio hermano `../codigo` del repositorio de trabajo.

Uso en 5 líneas:
    from nexus_causal import make
    env = make("counterfactual-8m", seed=999)
    obs = env.reset()
    obs, events, dag = env.step({"co2_ppm": 800})
    print(env.ground_truth()[-1])
"""
from __future__ import annotations

import os
import sys
from typing import Any

__all__ = ["make", "Env"]

_DEFAULT_CONFIG = os.environ.get(
    "NEXUS_CONFIG",
    os.path.join(os.path.dirname(__file__), "..", "..", "codigo", "tests", "config_smoke_v3_999.toml"),
)


class Env:
    def __init__(self, world_id: str, seed: int, config: str | None = None):
        self.world_id = world_id
        self.seed = seed
        self.config_path = config or _DEFAULT_CONFIG
        engine_path = os.environ.get("NEXUS_ENGINE_PATH")
        if not engine_path:
            engine_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "codigo"))
        if engine_path not in sys.path:
            sys.path.insert(0, engine_path)
        from core.config import Config
        from core.engine import Engine

        cfg = Config.load(self.config_path)
        cfg.world.seed = seed
        cfg.verbose = False
        self.cfg = cfg
        self.engine = Engine(cfg)
        self.engine.setup()
        self.tick = 0

    def reset(self) -> dict[str, Any]:
        self.tick = 0
        return self._observe()

    def _observe(self) -> dict[str, Any]:
        s = self.engine.state
        return {
            "year": s.year,
            "species": len(s.living_species()),
            "agents": len(s.agents),
            "civilizations": len(getattr(s, "civilizations", [])),
            "events": len(self.engine.bus.log),
        }

    def step(self, intervention: dict[str, Any] | None = None):
        if intervention:
            # Intervención mínima y documentada: se aplica al estado, no al código.
            for k, v in intervention.items():
                if hasattr(self.engine.state, k):
                    setattr(self.engine.state, k, v)
                elif hasattr(getattr(self.engine.state, "world", None), k):
                    setattr(self.engine.state.world, k, v)
        before = len(self.engine.bus.log)
        for m in self.engine.modules:
            m.tick(self.engine.state, self.cfg.year_step)
        self.engine.state.year += self.cfg.year_step
        self.tick += 1
        new_events = [e.to_dict() for e in self.engine.bus.log[before:]]
        return self._observe(), new_events, self.ground_truth()

    def ground_truth(self) -> list[dict[str, Any]]:
        """DAG causal del paso: causa, ecuación, pesos, rama RNG."""
        return [
            {k: d[k] for k in ("event_id", "parent_event_ids", "equation", "weights",
                               "rng_branch", "factors", "emerged") if k in d}
            for d in (e.to_dict() for e in self.engine.bus.log)
        ]


def make(world_id: str = "counterfactual-8m", seed: int = 999, config: str | None = None) -> Env:
    return Env(world_id, seed, config)
