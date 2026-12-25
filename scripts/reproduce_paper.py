"""Run every check behind the paper and write one report. No network, no keys, no language model.

  python scripts/reproduce_paper.py [--json report.json] [--jobs 4]

It needs Python 3.10 or later, numpy, and Rust's cargo: one check uses the Rust core, which is built here the
first time (it has no dependencies). With pdftotext installed, the PDF is checked too. The report
records the commit, the machine, and the last line of each check. It is meant to be attached to an audit (AUDIT.md).
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKS = {
    "answers and audit of v3.1": "tests/verificar_nexus_v31.py", "English version": "tests/verificar_v31_en.py", "answers of v3": "tests/verificar_nexus_v3.py",
    "corrections of v2.1": "tests/verificar_ataques.py", "answer reader": "tests/verificar_evaluador.py", "local models": "tests/verificar_local_models.py",
    "other benchmarks": "tests/verificar_external_audit.py", "bounds for local solvers": "tests/verificar_local_bounds.py",
    "extended tracks and agents": "tests/verificar_extended_tracks.py", "games of the local models": "tests/verificar_agent_traces.py", "written reasoning": "tests/verificar_reasoning_audit.py",
    "real cases": "tests/verificar_causal_cases.py", "private rounds": "tests/verificar_rounds.py", "integrations": "tests/verificar_integrations.py",
    "figures quoted in the paper": "tests/verificar_paper_causalbench.py"}


def build_core():
    lib = ROOT / "nexus-core" / "target" / "release" / {"win32": "nexus_core.dll", "darwin": "libnexus_core.dylib"}.get(sys.platform, "libnexus_core.so")
    if lib.exists():
        return
    if not shutil.which("cargo"):
        print("cargo is not installed: the check of the answer reader will fail")
        return
    print("Building the Rust core once, without network...", flush=True)
    subprocess.run(["cargo", "build", "--release", "--offline", "--quiet", "--manifest-path", str(ROOT / "nexus-core" / "Cargo.toml")], check=True)


def run(job):
    name, path = job
    start = time.time()
    r = subprocess.run([sys.executable, str(ROOT / path)], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"})
    lines = (r.stdout if r.returncode == 0 else r.stderr or r.stdout).strip().splitlines()
    return name, {"script": path, "passed": r.returncode == 0, "seconds": round(time.time() - start, 1), "last_line": lines[-1][:300] if lines else ""}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    git = lambda *c: subprocess.run(["git", *c], cwd=ROOT, capture_output=True, text=True).stdout.strip()  # noqa: E731
    build_core()
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        checks = {}
        for name, r in pool.map(run, CHECKS.items()):
            checks[name] = r
            print("%-4s %6.1f s  %-34s %s" % ("ok" if r["passed"] else "FAIL", r["seconds"], name, r["last_line"]), flush=True)
    pdf = ROOT / "preprint" / "NEXUS-CausalBench_Paper.pdf"
    report = {"commit": git("rev-parse", "HEAD") or None, "changed_files": len(git("status", "--short").splitlines()), "python": platform.python_version(),
              "system": platform.platform(), "paper_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "checks": checks}
    if a.json:
        a.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    failed = [n for n, r in checks.items() if not r["passed"]]
    print("REPRODUCTION:", "PASS" if not failed else "FAIL " + ", ".join(failed))
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
