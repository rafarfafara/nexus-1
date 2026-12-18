#!/usr/bin/env python3
"""
NEXUS-0: corrida larga con exportacion completa de datos.

Uso:
    python3 run_mega.py [config.toml] [dir_salida]

A diferencia de main.py, esto exporta history.json/events.json/
civilizations.json/figures.json/world.json a dir_salida para poder
construir graficos despues sin volver a correr la simulacion.
"""

from __future__ import annotations
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from core.engine import Engine


def main(argv: list[str]) -> int:
    config_path = argv[1] if len(argv) > 1 else "config.toml"
    out_dir = argv[2] if len(argv) > 2 else "mega_output"

    config = Config.load(config_path)
    print(f"config: {config_path}")
    print(f"stop_at: {config.stop_at:,} años" if config.stop_at > 0
          else f"max_years: {config.max_years:,} años")

    t0 = time.time()
    engine = Engine(config)
    engine.setup()
    engine.run()
    engine.report()
    engine.export(out_dir)
    print(f"\ntiempo real total (incluye setup): {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
