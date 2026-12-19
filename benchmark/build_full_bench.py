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


# ---------------------------------------------------------------------------
# NEXUS-CausalBench v2 ("La Prueba Máxima"): 5 niveles x 100 items
# Aplica las 4 reglas anti-trampa: canaries embebidos (15% por nivel),
# filtro >=3 factores/evidencias, balanceo exacto A/B/C/D y causas uniformes.

V2_LETTERS = ("A", "B", "C", "D")
V2_LEVELS = (1, 2, 3, 4, 5)
V2_ITEMS_PER_LEVEL = 100
V2_PER_CAUSE = 25
V2_CANARIES_PER_LEVEL = 15


def validate_item_v2(it):
    for k in ("id", "nivel", "tarea", "prompt", "choices", "answer", "ground_truth",
              "sha256", "is_canary"):
        if k not in it:
            return "falta campo %s" % k
    try:
        lvl = int(it["nivel"])
    except Exception:
        return "nivel invalido"
    if lvl not in V2_LEVELS:
        return "nivel fuera de 1..5"
    if int(it.get("tarea", 0) or 0) != lvl:
        return "tarea != nivel"
    ch = it["choices"]
    if not isinstance(ch, list) or len(ch) != 4 or len(set(ch)) != 4:
        return "se requieren 4 opciones unicas"
    if it["answer"] not in ch:
        return "answer fuera de choices"
    letter = it.get("answer_letter")
    if letter not in V2_LETTERS or V2_LETTERS.index(letter) != ch.index(it["answer"]):
        return "answer_letter no coincide con la posicion de answer"
    gt = it["ground_truth"]
    if not isinstance(gt, dict) or not gt.get("cause"):
        return "ground_truth.cause faltante"
    nfac = int(gt.get("n_factors", 0) or 0)
    nevi = int(gt.get("n_evidence", 0) or 0)
    nobs = int(gt.get("n_observations", 0) or 0)
    if lvl in (1, 3) and nfac < 3:
        return "nivel %d con menos de 3 factores activos" % lvl
    if lvl in (2, 4) and nevi < 3:
        return "nivel %d con menos de 3 evidencias" % lvl
    if lvl == 5:
        if nobs < 3 or not gt.get("interactive") or int(gt.get("max_probes", 0)) != 3:
            return "nivel 5 sin 3 observaciones/presupuesto de 3 sondas"
        if not it.get("interactive"):
            return "nivel 5 debe tener interactive=true"
    if lvl == 5:
        if not gt.get("universe_id"):
            return "nivel 5 sin universe_id"
    return None


def v2_summary(rows):
    by_lvl = {}
    problems = []
    for lvl in V2_LEVELS:
        lv = [r for r in rows if int(r.get("nivel", 0)) == lvl]
        causes = Counter(str((r.get("ground_truth") or {}).get("cause")) for r in lv)
        letters = Counter(r.get("answer_letter") for r in lv)
        canaries = sum(1 for r in lv if r.get("is_canary"))
        by_lvl[lvl] = {"n": len(lv), "causes": dict(causes), "letters": dict(letters),
                       "canaries": canaries}
        if len(lv) != V2_ITEMS_PER_LEVEL:
            problems.append("nivel %d: %d items != %d" % (lvl, len(lv), V2_ITEMS_PER_LEVEL))
        if len(causes) != 4 or any(v != V2_PER_CAUSE for v in causes.values()):
            problems.append("nivel %d: causas no uniformes %s" % (lvl, dict(causes)))
        if any(letters.get(L, 0) != V2_ITEMS_PER_LEVEL // 4 for L in V2_LETTERS):
            problems.append("nivel %d: letras no balanceadas %s" % (lvl, dict(letters)))
        if canaries != V2_CANARIES_PER_LEVEL:
            problems.append("nivel %d: canaries %d != %d" % (lvl, canaries, V2_CANARIES_PER_LEVEL))
    if len(rows) != V2_ITEMS_PER_LEVEL * len(V2_LEVELS):
        problems.append("total %d != 500" % len(rows))
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("ids duplicados")
    return by_lvl, problems


def finalize_v2(rows, verbose=False):
    """Valida las reglas anti-trampa, calcula item_sha256 y devuelve filas finales."""
    problems = []
    out = []
    for it in rows:
        it = dict(it)
        err = validate_item_v2(it)
        if err:
            problems.append("%s: %s" % (it.get("id"), err))
            continue
        base = {k: v for k, v in it.items() if k != "item_sha256"}
        it["item_sha256"] = hashlib.sha256(canon(base).encode("utf-8")).hexdigest()
        out.append(it)
    out.sort(key=lambda r: (int(r["nivel"]), r["id"]))
    by_lvl, probs = v2_summary(out)
    problems.extend(probs)
    if problems:
        for p in problems[:40]:
            print("[build-v2] FALLO:", p)
        raise SystemExit(2)
    if verbose:
        for lvl in V2_LEVELS:
            d = by_lvl[lvl]
            print("[build-v2] nivel %d: n=%d causas=%s letras=%s canaries=%d" % (
                lvl, d["n"], d["causes"], d["letters"], d["canaries"]))
        print("[build-v2] OK total=%d canaries=%d" % (
            len(out), sum(d["canaries"] for d in by_lvl.values())))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarea1", default=str(ROOT / "benchmark" / "tarea1_balanceado.jsonl"))
    ap.add_argument("--tarea2", default=str(ROOT / "benchmark" / "tarea2.jsonl"))
    ap.add_argument("--tarea3", default=str(ROOT / "benchmark" / "tarea3.jsonl"))
    ap.add_argument("--tarea4", default=str(ROOT / "benchmark" / "tarea4.jsonl"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--max-share", type=float, default=0.25)
    ap.add_argument("--v2", action="store_true", help="valida y finaliza el benchmark de 5 niveles")
    ap.add_argument("--input", default=str(ROOT / "benchmark" / "causal_bench_v2_500.jsonl"))
    a = ap.parse_args()
    if a.out is None:
        a.out = str(ROOT / "benchmark" / ("causal_bench_v2_500.jsonl" if a.v2 else "causal_bench_v1.jsonl"))
    if a.v2:
        rows = load_jsonl(a.input)
        out = finalize_v2(rows, verbose=True)
        Path(a.out).write_text("".join(canon(r) + "\n" for r in out), encoding="utf-8")
        print("[build-v2] escrito en", a.out)
        return 0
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
