"""Experimento del operador reactivo.

No es parte del motor: es un driver de experimento. Corre el engine en
proceso y actúa como un operador que SOLO responde cuando la civilización
habla: inyecta `acknowledge` tras REFLEX_REVELATION y `accept_proposal`
tras NEXUS_PROPOSAL. No fuerce estados, no escribe campos emergentes.

Uso:
  python scripts/operator_agent.py config.toml --stop-at 15000000 --save-dir ./data/op
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import Config
from core.engine import Engine
from core.types import EventType


class ResponsiveOperator:
    def __init__(self, engine: Engine, civ_id: int = 1):
        self.engine = engine
        self.civ_id = civ_id
        self.pending_ack = False
        self.pending_accept = False
        self.ack_at = None
        self.accept_at = None
        engine.bus.on(EventType.REFLEX_REVELATION, self._on_revelation)
        engine.bus.on(EventType.NEXUS_PROPOSAL, self._on_proposal)

    def _on_revelation(self, event) -> None:
        if event.data.get("civ_id") == self.civ_id and not self.pending_ack:
            self.pending_ack = True
            print(f"[operador] {event.year:,}: la civ {self.civ_id} se reveló "
                  f"(vía {event.data.get('mode')}); preparando acknowledge", flush=True)

    def _on_proposal(self, event) -> None:
        if event.data.get("civ_id") == self.civ_id and not self.pending_accept:
            self.pending_accept = True
            print(f"[operador] {event.year:,}: propuesta "
                  f"'{event.data.get('proposal', {}).get('kind')}'; preparando aceptación", flush=True)

    def step(self) -> None:
        if self.pending_ack:
            self.engine.inject({"type": "acknowledge", "civ_id": self.civ_id,
                                "description": "El Observador responde a la revelación"})
            self.ack_at = self.engine.state.year
            self.pending_ack = False
        if self.pending_accept:
            self.engine.inject({"type": "accept_proposal", "civ_id": self.civ_id,
                                "description": "El Observador acepta la propuesta"})
            self.accept_at = self.engine.state.year
            self.pending_accept = False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--stop-at", type=int, default=15_000_000)
    ap.add_argument("--save-dir", default=None)
    args = ap.parse_args()

    cfg = Config.load(args.config)
    cfg.stop_at = args.stop_at
    cfg.verbose = False
    if args.save_dir:
        cfg.save_dir = args.save_dir
    engine = Engine(cfg)
    engine.setup()
    operator = ResponsiveOperator(engine)

    year_step = cfg.year_step
    while engine.state.year < args.stop_at:
        for module in engine.modules:
            module.tick(engine.state, year_step)
        engine.state.year += year_step
        if engine.state.year % cfg.observer.check_every_years == 0:
            engine._check_observer()
            operator.step()
        if engine.state.year % 1_000_000 == 0:
            print(f"  [{engine.state.year:>12,}] civs={engine.state.total_civilizations} "
                  f"K_reflex={engine.state.kardashev_reflexive:.1f} "
                  f"ack={operator.ack_at} accept={operator.accept_at}", flush=True)

    engine.report()
    engine.export(cfg.save_dir)
    print(f"[operador] acknowledge en {operator.ack_at}, "
          f"accept_proposal en {operator.accept_at}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
