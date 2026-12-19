"""Build nexus-core for wasm32-unknown-unknown and publish docs/assets/nexus_core.wasm.

No external dependencies beyond a Rust toolchain with the wasm32-unknown-unknown
target. The output wasm is committed so GitHub Pages can serve it without a build.

Usage:
    python scripts/build_wasm.py
    python scripts/build_wasm.py --check   # fail if docs asset is stale/missing
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CRATE = ROOT / "nexus-core"
TARGET = "wasm32-unknown-unknown"
SRC = CRATE / "target" / TARGET / "release" / "nexus_core.wasm"
DST = ROOT / "docs" / "assets" / "nexus_core.wasm"
SHA = ROOT / "docs" / "assets" / "nexus_core.wasm.sha256"


def find_cargo() -> str:
    found = shutil.which("cargo")
    if found:
        return found
    for cand in (Path.home() / ".cargo" / "bin" / "cargo.exe",
                 Path.home() / ".cargo" / "bin" / "cargo"):
        if cand.exists():
            return str(cand)
    raise SystemExit("cargo not found; install Rust and the wasm32-unknown-unknown target")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only check the committed asset")
    a = ap.parse_args()
    if a.check:
        if not DST.exists() or not SHA.exists():
            print("WASM ASSET: MISSING")
            return 1
        want = SHA.read_text(encoding="utf-8").strip().split()[0]
        got = sha256(DST)
        ok = want == got and DST.read_bytes()[:4] == b"\x00asm"
        print("WASM ASSET:", "OK" if ok else "STALE", {"bytes": DST.stat().st_size, "sha256": got[:16]})
        return 0 if ok else 1
    cargo = find_cargo()
    env = dict(os.environ)
    env["PATH"] = str(Path(cargo).parent) + os.pathsep + env.get("PATH", "")
    print("[wasm] building", CRATE.name, "->", TARGET)
    r = subprocess.run([cargo, "build", "--target", TARGET, "--release"], cwd=str(CRATE), env=env)
    if r.returncode != 0:
        return r.returncode
    if not SRC.exists():
        print("missing wasm output:", SRC)
        return 2
    DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, DST)
    digest = sha256(DST)
    SHA.write_text("%s  nexus_core.wasm\n" % digest, encoding="utf-8")
    print("[wasm] wrote", DST.relative_to(ROOT), DST.stat().st_size, "bytes sha256", digest[:16])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
