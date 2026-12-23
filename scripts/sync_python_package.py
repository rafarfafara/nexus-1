"""Sync vendored engine, exact-world module and benchmark data into nexus-causal.

The published Python package must work after `pip install nexus-causal` without
cloning this repository. This script copies the minimal engine (`codigo/core` and
`codigo/modules`), the smoke config, `benchmark/causal_worlds.py` and the public
v2.0 / v2.1 / v2.2 / v3 datasets into `nexus-causal/nexus_causal/`. Legacy blind filename is
removed (it is now explicitly `answer_masked`, NOT held-out).

Usage:
  python scripts/sync_python_package.py
  python scripts/sync_python_package.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "nexus-causal" / "nexus_causal"
ENGINE_SRC = ROOT / "codigo"
ENGINE_DST = PKG / "_engine"
DATA_DST = PKG / "data"

COPIES = [
    (ROOT / "benchmark" / "causal_worlds.py", PKG / "worlds.py"),
    (ROOT / "codigo" / "tests" / "config_smoke_v3_999.toml", ENGINE_DST / "config_smoke_v3_999.toml"),
    (ROOT / "benchmark" / "causal_bench_v2_500.jsonl", DATA_DST / "causal_bench_v2_500.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v2_500_answer_masked.jsonl", DATA_DST / "causal_bench_v2_500_answer_masked.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v2_1_500.jsonl", DATA_DST / "causal_bench_v2_1_500.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v2_1_500_answer_masked.jsonl", DATA_DST / "causal_bench_v2_1_500_answer_masked.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v2_2_500.jsonl", DATA_DST / "causal_bench_v2_2_500.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v2_2_500_answer_masked.jsonl", DATA_DST / "causal_bench_v2_2_500_answer_masked.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v3_500.jsonl", DATA_DST / "causal_bench_v3_500.jsonl"),
    (ROOT / "benchmark" / "causal_bench_v3_500_answer_masked.jsonl", DATA_DST / "causal_bench_v3_500_answer_masked.jsonl"),
    *((ROOT / "benchmark" / name, DATA_DST / name) for name in (
        "causal_bench_v3_1_500.jsonl", "causal_bench_v3_1_500_answer_masked.jsonl",
        "causal_bench_v3_1_en_500.jsonl", "causal_bench_v3_1_en_500_answer_masked.jsonl")),
    (ROOT / "benchmark" / "leaderboard.json", DATA_DST / "leaderboard.json"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def engine_files() -> list[tuple[Path, Path]]:
    out = []
    for sub in ("core", "modules"):
        src_root = ENGINE_SRC / sub
        dst_root = ENGINE_DST / sub
        for p in sorted(src_root.glob("*.py")):
            out.append((p, dst_root / p.name))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    pairs = engine_files() + COPIES
    stale = []
    for src, dst in pairs:
        if not src.exists():
            stale.append("missing source %s" % src.relative_to(ROOT))
            continue
        if a.check:
            if not dst.exists() or sha(src) != sha(dst):
                stale.append(str(dst.relative_to(ROOT)))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    old_blind = DATA_DST / "causal_bench_v2_500_blind.jsonl"
    if a.check:
        if old_blind.exists():
            stale.append("deprecated blind file still present: %s" % old_blind.relative_to(ROOT))
        if stale:
            print("PACKAGE SYNC: STALE (%d files)" % len(stale))
            for s in stale[:30]:
                print(" -", s)
            return 1
        print("PACKAGE SYNC: OK (%d files)" % len(pairs))
        return 0
    if old_blind.exists():
        old_blind.unlink()
    print("PACKAGE SYNC: copied %d files into %s" % (len(pairs), PKG.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
