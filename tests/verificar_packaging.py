"""Verify Python wheel (nexus-causal) and Rust crate (nexus1-core) packaging.

Builds the wheel, installs it into an isolated temp target and runs the CLI
selftest/demo from outside the repository, then validates/packages the crate.
Requires setuptools+wheel (pip installs them in CI) and cargo for the Rust step.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "nexus-causal"
RS = ROOT / "nexus-core"

# 1) Vendored engine / worlds / data must match their sources.
r = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_python_package.py"), "--check"],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "PACKAGE SYNC: OK" in r.stdout, (r.stdout, r.stderr)

# 2) Metadata sanity.
pp = (PY / "pyproject.toml").read_text(encoding="utf-8")
assert 'name = "nexus-causal"' in pp and 'version = "2.1.0"' in pp
assert 'nexus-causal = "nexus_causal.cli:main"' in pp
assert (PY / "README_PYPI.md").exists() and "pip install nexus-causal" in (PY / "README_PYPI.md").read_text(encoding="utf-8")
ct = (RS / "Cargo.toml").read_text(encoding="utf-8")
assert 'name = "nexus1-core"' in ct and 'version = "1.0.0"' in ct
assert 'name = "nexus_core"' in ct and 'license = "Apache-2.0"' in ct
assert 'repository = "https://github.com/rafarfafara/nexus-1"' in ct
rs_readme = (RS / "README.md").read_text(encoding="utf-8")
assert "nexus1-core" in rs_readme and "nexus-core" in rs_readme and "crates.io" in rs_readme

# 3) Build the wheel and inspect its contents.
tmp = Path(tempfile.mkdtemp(prefix="nexus_pkg_test_"))
dist = tmp / "dist"
r = subprocess.run([sys.executable, "-m", "pip", "wheel", str(PY), "--no-deps",
                    "--no-build-isolation", "-w", str(dist)], cwd=str(tmp),
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.stdout[-800:], r.stderr[-800:])
wheels = list(dist.glob("nexus_causal-2.1.0-*.whl"))
assert len(wheels) == 1, [w.name for w in wheels]
whl = wheels[0]
with zipfile.ZipFile(whl) as z:
    names = z.namelist()
    assert "nexus_causal/worlds.py" in names
    assert "nexus_causal/cli.py" in names
    assert sum(1 for n in names if "/_engine/core/" in n and n.endswith(".py")) >= 60
    assert sum(1 for n in names if "/_engine/modules/" in n and n.endswith(".py")) >= 24
    assert "nexus_causal/_engine/config_smoke_v3_999.toml" in names
    assert "nexus_causal/data/causal_bench_v2_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_500_answer_masked.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_1_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_1_500_answer_masked.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_2_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_2_500_answer_masked.jsonl" in names
    assert "nexus_causal/data/causal_bench_v3_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v3_500_answer_masked.jsonl" in names
    assert "nexus_causal/data/causal_bench_v3_1_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v3_1_en_500.jsonl" in names
    assert "nexus_causal/data/causal_bench_v2_500_blind.jsonl" not in names
    ep = [n for n in names if n.endswith("entry_points.txt")][0]
    assert "nexus-causal = nexus_causal.cli:main" in z.read(ep).decode("utf-8")

# 4) Isolated install, imported and executed from a neutral directory.
site = tmp / "site"
r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--no-deps", "--target", str(site), str(whl)],
                   cwd=str(tmp), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
env = dict(os.environ, PYTHONPATH=str(site), PYTHONIOENCODING="utf-8", PYTHONHASHSEED="0")
r = subprocess.run([sys.executable, "-c",
                    "import nexus_causal; from nexus_causal import generate_items, solver_causal, evaluate; "
                    "assert nexus_causal.__file__.startswith(r'%s'); "
                    "items=generate_items(8, seed=7, split='dev'); "
                    "assert evaluate(items, solver_causal)['accuracy_tol']==1.0; "
                    "print('IMPORT_OK', nexus_causal.__version__)" % str(site)],
                   cwd=str(tmp), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "IMPORT_OK 2.1.0" in r.stdout, (r.stdout[-500:], r.stderr[-800:])
r = subprocess.run([sys.executable, "-m", "nexus_causal.cli", "selftest"], cwd=str(tmp), env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "NEXUS-CAUSAL SELFTEST: PASS" in r.stdout, (r.stdout[-600:], r.stderr[-800:])
r = subprocess.run([sys.executable, "-m", "nexus_causal.cli", "demo", "--n", "4"], cwd=str(tmp), env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "causal_auto" in r.stdout and "naive_conditioning" in r.stdout, r.stdout[-400:]

# 5) Rust crate package verification (if cargo is available in PATH / ~/.cargo/bin).
cargo = shutil.which("cargo")
if not cargo:
    for cand in (Path.home() / ".cargo" / "bin" / "cargo.exe", Path.home() / ".cargo" / "bin" / "cargo"):
        if cand.exists():
            cargo = str(cand)
            break
rust_mode = "SKIP"
if cargo:
    cenv = dict(os.environ)
    cenv["PATH"] = str(Path(cargo).parent) + os.pathsep + cenv.get("PATH", "")
    r = subprocess.run([cargo, "package", "--allow-dirty"], cwd=str(RS), env=cenv,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, (r.stdout[-800:], r.stderr[-800:])
    crate = RS / "target" / "package" / "nexus1-core-1.0.0.crate"
    assert crate.exists() and 5000 < crate.stat().st_size < 5 * 1024 * 1024, crate
    rust_mode = "cargo package OK (%d B)" % crate.stat().st_size
print("PACKAGING: PASS", {"wheel": whl.name, "wheel_bytes": whl.stat().st_size,
                          "crate": rust_mode, "sha256": hashlib.sha256(whl.read_bytes()).hexdigest()[:16]})
