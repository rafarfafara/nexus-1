"""Auditoría forense pre-release de NEXUS-1 (Pieza 9).

Un solo comando: EXIT 0 si el repo rastreado por Git está limpio, seguro,
sin binarios pesados ni rutas personales, con cifras consistentes y suite OK.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 5 * 1024 * 1024

# Patrones construidos por concatenación para que este script no se auto-marque.
SECRET_PATTERNS = [
    ("sk-", re.compile(r"(?<![A-Za-z0-9])s" + r"k-[A-Za-z0-9_-]{16,}")),
    ("gsk_", re.compile(r"\bgs" + r"k_[A-Za-z0-9]{16,}")),
    ("AIza", re.compile(r"AI" + r"za[0-9A-Za-z_-]{20,}")),
    ("hf_", re.compile(r"\bhf" + r"_[A-Za-z0-9]{20,}")),
    ("ghp_", re.compile(r"\bgh" + r"p_[A-Za-z0-9]{20,}")),
]
PATH_PATTERNS = [
    ("ruta_usuario", "C:" + "\\" + "Users" + "\\"),
    ("ruta_nube", "One" + "Drive"),
    ("ruta_local", "Plan" + " " + "Sarmiento"),
]


def git_ls():
    out = subprocess.check_output(["git", "-c", "core.quotepath=false", "ls-files"],
                                  cwd=str(ROOT), text=True, encoding="utf-8", errors="replace")
    return [l for l in out.splitlines() if l.strip()]


def check_secrets_and_paths(files):
    problems = []
    for rel in files:
        p = ROOT / rel
        if not p.is_file():
            continue
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            # binario: sólo escanear si es texto pequeño o pyc no rastreado
            txt = raw.decode("latin-1", errors="ignore")
        else:
            txt = raw.decode("utf-8", errors="ignore")
        for name, rx in SECRET_PATTERNS:
            if rx.search(txt):
                problems.append("secreto %s en %s" % (name, rel))
        for name, lit in PATH_PATTERNS:
            if lit in txt:
                problems.append("ruta personal %s en %s" % (name, rel))
    return problems


def check_sizes_and_binaries(files):
    problems = []
    for rel in files:
        p = ROOT / rel
        if not p.is_file():
            continue
        sz = p.stat().st_size
        if sz > MAX_BYTES:
            problems.append("archivo >5MB en git: %s (%.2f MB)" % (rel, sz / 1048576))
        low = rel.lower()
        if low.endswith((".pkl", ".log", ".dll", ".exe", ".so", ".dylib")):
            problems.append("binario/log/pkl rastreado en git: %s (%.1f KB)" % (rel, sz / 1024))
        if "/__pycache__/" in low or low.startswith("__pycache__/"):
            problems.append("cache Python rastreada: %s" % rel)
        if low.startswith("nexus-core/target/"):
            problems.append("artefacto compilado Rust rastreado: %s" % rel)
    return problems


MASKED_SECRET_KEYS = ("answer", "answer_letter", "ground_truth", "is_canary",
                      "canary_alias", "item_sha256", "sha256")


def check_private_and_masked(files):
    """Issue #9: never track benchmark/private/* (answer keys) or deprecated blind
    files, and verify tracked answer-masked files contain no secret/answer fields."""
    problems = []
    for rel in files:
        low = rel.replace("\\", "/").lower().lstrip("./")
        if low == "benchmark/private" or low.startswith("benchmark/private/"):
            problems.append("clave privada rastreada en git: %s" % rel)
        if low.endswith("causal_bench_v2_500_blind.jsonl"):
            problems.append("archivo blind deprecado rastreado en git: %s" % rel)
        if low.endswith("_answer_masked.jsonl"):
            p = ROOT / rel
            if not p.is_file():
                continue
            try:
                rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            except Exception as e:
                problems.append("answer-masked ilegible %s: %s" % (rel, e))
                continue
            for r in rows:
                leaked = [k for k in MASKED_SECRET_KEYS if k in r]
                if leaked:
                    problems.append("answer-masked %s filtra %s en id=%s" % (rel, leaked, r.get("id")))
                    break
                if r.get("split") != "public_answer_masked":
                    problems.append("answer-masked %s con split inesperado en id=%s" % (rel, r.get("id")))
                    break
    return problems


def check_cross_numbers():
    problems = []
    bench = ROOT / "benchmark" / "causal_bench_v1.jsonl"
    if not bench.exists():
        return ["falta benchmark/causal_bench_v1.jsonl"]
    rows = [json.loads(l) for l in bench.read_text(encoding="utf-8").splitlines() if l.strip()]
    counts = {t: sum(1 for r in rows if int(r.get("tarea", 0)) == t) for t in (1, 2, 3, 4)}
    total = len(rows)
    docs = {}
    for rel in ("documentacion/README_COMPLETO_EN.md", "preprint/nexus1.tex", "benchmark/leaderboard.json"):
        p = ROOT / rel
        docs[rel] = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""
        if not docs[rel]:
            problems.append("falta doc %s" % rel)
    # Cifras nucleares que deben aparecer en README y preprint
    must = ["274", "88a6519a", "17c2d030", "271.6", "65.5"]
    for rel in ("documentacion/README_COMPLETO_EN.md", "preprint/nexus1.tex"):
        txt = docs[rel]
        for m in must:
            if m not in txt:
                problems.append("%s no menciona cifra %s" % (rel, m))
        if str(total) not in txt:
            problems.append("%s no menciona total de preguntas %d" % (rel, total))
        for t in (1, 2, 3, 4):
            if str(counts[t]) not in txt and ("Tarea %d" % t) in txt and counts[t] > 0:
                # no exigimos cada conteo en README; sí en leaderboard
                pass
    try:
        lb = json.loads(docs["benchmark/leaderboard.json"])
    except Exception as e:
        problems.append("leaderboard.json inválido: %s" % e)
        lb = {}
    tc = lb.get("conteos_por_tarea") or {}
    for t, c in counts.items():
        if int(tc.get(str(t), tc.get("tarea%d" % t, -1))) != c:
            problems.append("leaderboard.json conteo tarea %d=%s != %d" % (t, tc.get(str(t)), c))
    if int(lb.get("total_preguntas", -1)) != total:
        problems.append("leaderboard.json total_preguntas=%s != %d" % (lb.get("total_preguntas"), total))
    # Aceleración y hashes en leaderboard si están presentes
    if lb.get("golden_hash_flag_off") not in (None, "88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197"):
        problems.append("golden_hash_flag_off inconsistente en leaderboard.json")
    if lb.get("speedup_rust_vs_python") not in (None, 271.6, 271.61):
        problems.append("speedup inconsistente en leaderboard.json")
    return problems


def run_suite():  # pragma: no cover - ejecutado por CLI completa
    problems = []
    # 1) verificadores raíz (progreso linea por linea para que quede en el log)
    tests = sorted((ROOT / "tests").glob("verificar_*.py"))
    print("suite: %d verificadores" % len(tests), flush=True)
    for p in tests:
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, str(p)], cwd=str(ROOT),
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        dt = time.perf_counter() - t0
        if r.returncode == 0:
            print("  ok %s (%.1fs)" % (p.name, dt), flush=True)
        else:
            print("  FALLO %s rc=%s (%.1fs)" % (p.name, r.returncode, dt), flush=True)
            problems.append("falló %s rc=%s" % (p.name, r.returncode))
    # 2) unittest de la suite histórica (flags OFF)
    env = dict(os.environ)
    for k in ("NEXUS_CAUSAL_DAG", "NEXUS_POWER_VECTOR", "NEXUS_META_QSD",
              "NEXUS_POWER_RUST", "NEXUS_META_QSD_RUST"):
        env.pop(k, None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONHASHSEED"] = "0"
    print("unittest codigo/tests (incluye test_memory_integration, lento)...", flush=True)
    t0 = time.perf_counter()
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
                       cwd=str(ROOT / "codigo"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    print("unittest rc=%s (%.1fs)" % (r.returncode, time.perf_counter() - t0), flush=True)
    if r.returncode != 0:
        problems.append("unittest codigo/tests rc=%s: %s" % (r.returncode, r.stderr.decode("utf-8", "ignore")[-400:]))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-suite", action="store_true", help="omite ejecución de tests (solo auditoría estática)")
    a = ap.parse_args()
    files = git_ls()
    problems = []
    problems += check_secrets_and_paths(files)
    problems += check_sizes_and_binaries(files)
    problems += check_private_and_masked(files)
    problems += check_cross_numbers()
    if not a.no_suite:
        problems += run_suite()
    if problems:
        print("PRE-RELEASE CHECK: FAIL (%d problemas)" % len(problems))
        for p in problems[:120]:
            print(" -", p)
        return 1
    print("PRE-RELEASE CHECK: PASS | archivos rastreados:", len(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
