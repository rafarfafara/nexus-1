"""nexus-causal: Gymnasium-like interface over NEXUS-0 plus exact causal worlds.

The wheel vendors the minimal deterministic engine (`_engine/core`,
`_engine/modules`), the exact binary SCM generator (`worlds.py`) and the public
NEXUS-CausalBench v2 dev/blind JSONL files (`data/`) so `pip install
nexus-causal` works without cloning this repository or compiling Rust.

Usage:
    from nexus_causal import make
    env = make("counterfactual 8m", seed=999)
    obs = env.reset()
    obs, events, dag = env.step({"co2_ppm": 800})
    print(env.ground_truth()[-1])
"""
from __future__ import annotations

import os
import sys
from typing import Any

__version__ = "1.0.0"
__all__ = ["make", "Env", "__version__", "generate_items", "solver_causal", "solver_naive", "evaluate"]

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_PACKAGED_ENGINE = os.path.join(_PKG_DIR, "_engine")
_DEFAULT_CONFIG = os.environ.get(
    "NEXUS_CONFIG",
    os.path.join(_PACKAGED_ENGINE, "config_smoke_v3_999.toml"),
)


class Env:
    def __init__(self, world_id: str, seed: int, config: str | None = None):
        self.world_id = world_id
        self.seed = seed
        self.config_path = config or _DEFAULT_CONFIG
        engine_path = os.environ.get("NEXUS_ENGINE_PATH")
        if not engine_path:
            if os.path.isdir(os.path.join(_PACKAGED_ENGINE, "core")):
                engine_path = _PACKAGED_ENGINE
            else:
                engine_path = os.path.abspath(os.path.join(_PKG_DIR, "..", "..", "codigo"))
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
            # Minimal, documented intervention: applied to state, never to code.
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
        """Causal DAG of the step: cause, equation, weights, RNG branch."""
        return [
            {k: d[k] for k in ("event_id", "parent_event_ids", "equation", "weights",
                               "rng_branch", "factors", "emerged") if k in d}
            for d in (e.to_dict() for e in self.engine.bus.log)
        ]


def make(world_id: str = "counterfactual-8m", seed: int = 999, config: str | None = None) -> Env:
    return Env(world_id, seed, config)


def __getattr__(name):
    # Lazy re-exports so `make` works without importing the worlds module eagerly.
    if name in ("generate_items", "solver_causal", "solver_naive", "evaluate"):
        from . import worlds
        return getattr(worlds, name)
    raise AttributeError(name)
