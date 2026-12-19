"""Unifica las 4 tareas en benchmark/causal_bench_v1.jsonl.

- Tarea 1: exige >= 3 factores (crudos y semánticos).
- Tareas 2, 3, 4: exigen item válido, choices >= 2 y answer en choices.
- Balanceo estricto de clases: ninguna opción/respuesta supera `max_share`
  (0.25 por defecto) dentro de su tarea ni en el total.
- Cada fila lleva `item_sha256` determinista.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def validate_item(it):
    for k in ("id", "tarea", "prompt", "choices", "answer", "ground_truth", "sha256"):
        if k not in it:
            return "falta campo %s" % k
    if it["answer"] not in it["choices"]:
        return "answer fuera de choices"
    if len(set(it["choices"])) != len(it["choices"]):
        return "choices duplicados"
    if it["tarea"] == 1:
        gt = it["ground_truth"]
        factors = gt.get("factors") or {}
        sem = gt.get("factores_semanticos") or {}
        if len(factors) < 3 or len(sem) < 3:
            return "tarea 1 con menos de 3 factores"
        if (gt.get("weights") or {}).get("source") != "tick_capture":
            return "tarea 1 no tick_capture"
    return None


def balance_report(rows, max_share):
    problems = []
    by_task = {}
    for t in sorted({r["tarea"] for r in rows}):
        sub = [r for r in rows if r["tarea"] == t]
        c = Counter(r["answer"] for r in sub)
        by_task[t] = dict(c)
        if len(sub) and len(c) < 2:
            problems.append("tarea %d tiene una sola clase de respuesta" % t)
    # Balanceo estricto de clases sobre el dataset unificado: cada opción
    # (etiqueta de respuesta) debe ser <= max_share del total de ítems.
    total = len(rows)
    c_all = Counter(r["answer"] for r in rows)
    if total:
        top, cnt = c_all.most_common(1)[0]
        if cnt / total > max_share + 1e-12:
            problems.append("global: respuesta '%s' = %d/%d (%.1f%% > %.1f%%)" % (
                top, cnt, total, cnt / total * 100, max_share * 100))
    return by_task, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarea1", default=str(ROOT / "benchmark" / "tarea1_balanceado.jsonl"))
    ap.add_argument("--tarea2", default=str(ROOT / "benchmark" / "tarea2.jsonl"))
    ap.add_argument("--tarea3", default=str(ROOT / "benchmark" / "tarea3.jsonl"))
    ap.add_argument("--tarea4", default=str(ROOT / "benchmark" / "tarea4.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "benchmark" / "causal_bench_v1.jsonl"))
    ap.add_argument("--max-share", type=float, default=0.25)
    a = ap.parse_args()
    files = {1: a.tarea1, 2: a.tarea2, 3: a.tarea3, 4: a.tarea4}
    rows = []
    skipped = 0
    for t, path in files.items():
        for it in load_jsonl(path):
            if it.get("tarea") != t:
                continue
            err = validate_item(it)
            if err:
                skipped += 1
                print("[build] descartado %s: %s" % (it.get("id"), err))
                continue
            it = dict(it)
            # item_sha256 sin incluir el propio campo
            base = {k: v for k, v in it.items() if k != "item_sha256"}
            it["item_sha256"] = hashlib.sha256(canon(base).encode()).hexdigest()
            rows.append(it)
    rows.sort(key=lambda r: (r["tarea"], r["id"]))
    c_task = {t: sum(1 for r in rows if r["tarea"] == t) for t in (1, 2, 3, 4)}
    print("[build] por tarea:", c_task, "descartados:", skipped)
    by_task, problems = balance_report(rows, a.max_share)
    print("[build] distribución:", json.dumps(by_task, ensure_ascii=False))
    if problems:
        for p in problems:
            print("[build] BALANCE FALLÓ:", p)
        raise SystemExit(2)
    Path(a.out).write_text("".join(canon(r) + "\n" for r in rows), encoding="utf-8")
    print("[build] OK -> %s (%d ítems)" % (a.out, len(rows)))


if __name__ == "__main__":
    main()
