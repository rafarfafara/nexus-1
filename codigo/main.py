#!/usr/bin/env python3
"""
NEXUS-0: punto de entrada.

Uso:
    python main.py                # usa config.toml si existe, si no defaults
    python main.py otra.toml      # config alternativa
"""

from __future__ import annotations
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import Config
from core.engine import Engine


def main(argv: list[str]) -> int:
    path = argv[1] if len(argv) > 1 else "config.toml"
    config = Config.load(path)
    print(f"config: {path if os.path.exists(path) else '(defaults)'}")

    engine = Engine(config)
    engine.setup()
    engine.run()
    engine.report()
    engine.export(config.save_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
