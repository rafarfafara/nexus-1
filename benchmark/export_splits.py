"""Separa NEXUS-CausalBench v2 en dev público (con respuestas) y test ciego.

Salidas:
  - benchmark/causal_bench_v2_500.jsonl        (dev público: prompts + respuestas + ground truth;
                                                es un conjunto de DESARROLLO, no un test held-out)
  - benchmark/causal_bench_v2_500_blind.jsonl  (test ciego: solo id, nivel, prompt, choices,
                                                metadatos públicos y blind_sha256; SIN answer,
                                                answer_letter, ground_truth, is_canary ni hashes
                                                derivados de campos secretos)
  - benchmark/private/v2_answer_key.json       (clave de respuestas; benchmark/private/ está
                                                ignorado por git y no se publica)

Uso:
  python benchmark/export_splits.py
  python benchmark/export_splits.py --blind-out <ruta.jsonl> --key-out <ruta.json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"

BLIND_KEYS = ("id", "nivel", "tarea", "seed", "year", "prompt", "choices", "interactive")
SECRET_KEYS = ("answer", "answer_letter", "ground_truth", "is_canary", "canary_alias",
               "item_sha256", "sha256")


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def make_blind_row(row: dict) -> dict:
    r = {k: row[k] for k in BLIND_KEYS if k in row}
    r["split"] = "public_blind"
    r["blind_sha256"] = sha256_text(canon(r))
    return r


def export_splits(dev_path: Path, blind_path: Path, key_path: Path):
    rows = [json.loads(l) for l in Path(dev_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rows:
        raise SystemExit("dev split vacío: %s" % dev_path)
    blind_rows, key_items = [], {}
    for row in rows:
        rid = row["id"]
        if rid in key_items:
            raise SystemExit("id duplicado: %s" % rid)
        b = make_blind_row(row)
        blind_rows.append(b)
        key_items[rid] = {
            "nivel": row.get("nivel"),
            "answer": row["answer"],
            "answer_letter": row.get("answer_letter"),
            "is_canary": bool(row.get("is_canary")),
            "canary_alias": row.get("canary_alias"),
            "cause": (row.get("ground_truth") or {}).get("cause"),
            "item_sha256": row.get("item_sha256"),
            "ground_truth": row.get("ground_truth"),
        }
    blind_rows.sort(key=lambda r: (int(r["nivel"]), r["id"]))
    dev_sha = sha256_text(Path(dev_path).read_text(encoding="utf-8"))
    key = {"schema": 1, "source": Path(dev_path).name, "source_sha256": dev_sha,
           "total": len(key_items), "items": key_items}
    blind_path = Path(blind_path)
    blind_path.parent.mkdir(parents=True, exist_ok=True)
    blind_path.write_text("".join(canon(r) + "\n" for r in blind_rows), encoding="utf-8")
    key_path = Path(key_path)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps(key, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    # verificación: el archivo ciego no debe contener campos secretos ni hashes derivados de ellos
    for r in blind_rows:
        for k in SECRET_KEYS:
            assert k not in r, (r["id"], k)
        assert r["blind_sha256"] == sha256_text(canon({k: v for k, v in r.items() if k != "blind_sha256"}))
    leak = any(h in blind_path.read_text(encoding="utf-8") for h in
               (dev_sha,))
    assert not leak
    print("[splits] dev=%d filas (sha256 %s)" % (len(rows), dev_sha[:16]))
    print("[splits] blind=%d filas -> %s (sin answer/ground_truth/is_canary/item_sha256)" % (
        len(blind_rows), blind_path))
    print("[splits] answer key=%d items -> %s (privado, ignorado por git)" % (
        len(key_items), key_path))
    return {"dev": len(rows), "blind": len(blind_rows), "key": len(key_items),
            "dev_sha256": dev_sha, "blind_sha256": sha256_text(blind_path.read_text(encoding="utf-8"))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default=str(BENCH / "causal_bench_v2_500.jsonl"))
    ap.add_argument("--blind-out", default=str(BENCH / "causal_bench_v2_500_blind.jsonl"))
    ap.add_argument("--key-out", default=str(BENCH / "private" / "v2_answer_key.json"))
    a = ap.parse_args()
    export_splits(Path(a.dev), Path(a.blind_out), Path(a.key_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
