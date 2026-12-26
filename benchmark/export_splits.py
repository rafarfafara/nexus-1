"""Export a public dev file and an ANSWER-MASKED copy plus a private answer key.

IMPORTANT (external audit 2026-12-20): the answer-masked file contains the SAME
500 questions as the public dev file (same ids, prompts and choices). It only
removes the answer/ground-truth fields, so it is NOT a held-out test: any answer
can be recovered from the public dev file. True held-out evaluation requires
fresh questions generated with a private seed (`generar_split_privado.py`) or
new exact SCM worlds (v3). The old `blind`/`blind_test` naming is deprecated for
the v2.0 masked copy; v2.1 additionally provides its own answer-masked copy.

Outputs (defaults):
  - benchmark/causal_bench_v2_500.jsonl                  (v2.0 public dev, frozen)
  - benchmark/causal_bench_v2_500_answer_masked.jsonl    (v2.0 answer-masked dev copy)
  - benchmark/private/v2_answer_key.json                 (gitignored)
  - benchmark/causal_bench_v2_1_500.jsonl                (v2.1 corrected public dev)
  - benchmark/causal_bench_v2_1_500_answer_masked.jsonl  (v2.1 answer-masked dev copy)
  - benchmark/private/v21_answer_key.json                (gitignored)
  - benchmark/causal_bench_v2_2_500.jsonl                (v2.2: v2.1 N1-N4 + hardened L5, if present)
  - benchmark/causal_bench_v2_2_500_answer_masked.jsonl  (v2.2 answer-masked dev copy, if present)
  - benchmark/private/v22_answer_key.json                (gitignored)
  - benchmark/causal_bench_v3_500.jsonl                  (v3 five-track benchmark, if present)
  - benchmark/causal_bench_v3_500_answer_masked.jsonl    (v3 answer-masked copy, if present)
  - benchmark/causal_bench_v3_1[_en]_500*.jsonl          (v3.1 default benchmark, Spanish and English)
  - benchmark/private/v3_answer_key.json                 (gitignored)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"

MASKED_KEYS = ("id", "nivel", "tarea", "seed", "year", "prompt", "choices", "interactive", "lang")
SECRET_KEYS = ("answer", "answer_letter", "ground_truth", "is_canary", "canary_alias",
               "item_sha256", "sha256")


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def make_masked_row(row: dict) -> dict:
    r = {k: row[k] for k in MASKED_KEYS if k in row}
    r["split"] = "public_answer_masked"
    r["masked_sha256"] = sha256_text(canon(r))
    return r


def export_splits(dev_path: Path, masked_path: Path, key_path: Path):
    rows = [json.loads(l) for l in Path(dev_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rows:
        raise SystemExit("dev split vacio: %s" % dev_path)
    masked_rows, key_items = [], {}
    for row in rows:
        rid = row["id"]
        if rid in key_items:
            raise SystemExit("id duplicado: %s" % rid)
        b = make_masked_row(row)
        masked_rows.append(b)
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
    masked_rows.sort(key=lambda r: (int(r["nivel"]), r["id"]))
    dev_sha = sha256_text(Path(dev_path).read_text(encoding="utf-8"))
    key = {"schema": 2, "source": Path(dev_path).name, "source_sha256": dev_sha,
           "scope": "answer_masked_copy_of_public_dev_NOT_held_out",
           "total": len(key_items), "items": key_items}
    masked_path = Path(masked_path)
    masked_path.parent.mkdir(parents=True, exist_ok=True)
    masked_path.write_text("".join(canon(r) + "\n" for r in masked_rows), encoding="utf-8")
    key_path = Path(key_path)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps(key, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    # Best-effort owner-only key file / private directory (POSIX; no-op on Windows).
    try:
        os.chmod(key_path, 0o600)
        os.chmod(key_path.parent, 0o700)
    except OSError:
        pass
    # The masked file must not contain secret fields or leaked hashes.
    dev_ids = {r["id"] for r in rows}
    masked_ids = {r["id"] for r in masked_rows}
    assert dev_ids == masked_ids, "answer-masked file must mirror dev ids"
    for r in masked_rows:
        for k in SECRET_KEYS:
            assert k not in r, (r["id"], k)
        assert r["masked_sha256"] == sha256_text(canon({k: v for k, v in r.items() if k != "masked_sha256"}))
    assert dev_sha not in masked_path.read_text(encoding="utf-8")
    print("[splits] dev=%d filas (sha256 %s)" % (len(rows), dev_sha[:16]))
    print("[splits] answer-masked=%d filas -> %s (MISMO dev enmascarado; NO held-out)" % (
        len(masked_rows), masked_path))
    print("[splits] answer key=%d items -> %s (privado, ignorado por git)" % (
        len(key_items), key_path))
    return {"dev": len(rows), "masked": len(masked_rows), "key": len(key_items),
            "dev_sha256": dev_sha, "masked_sha256": sha256_text(masked_path.read_text(encoding="utf-8"))}


def export_defaults():
    out = {}
    out["v2"] = export_splits(BENCH / "causal_bench_v2_500.jsonl",
                              BENCH / "causal_bench_v2_500_answer_masked.jsonl",
                              BENCH / "private" / "v2_answer_key.json")
    v21 = BENCH / "causal_bench_v2_1_500.jsonl"
    if v21.exists():
        out["v21"] = export_splits(v21,
                                   BENCH / "causal_bench_v2_1_500_answer_masked.jsonl",
                                   BENCH / "private" / "v21_answer_key.json")
    v22 = BENCH / "causal_bench_v2_2_500.jsonl"
    if v22.exists():
        out["v22"] = export_splits(v22,
                                   BENCH / "causal_bench_v2_2_500_answer_masked.jsonl",
                                   BENCH / "private" / "v22_answer_key.json")
    v3p = BENCH / "causal_bench_v3_500.jsonl"
    if v3p.exists():
        out["v3"] = export_splits(v3p,
                                  BENCH / "causal_bench_v3_500_answer_masked.jsonl",
                                  BENCH / "private" / "v3_answer_key.json")
    for tag in ("v3_1", "v3_1_en"):
        dev = BENCH / ("causal_bench_%s_500.jsonl" % tag)
        if dev.exists():
            out[tag] = export_splits(dev, BENCH / ("causal_bench_%s_500_answer_masked.jsonl" % tag),
                                     BENCH / "private" / ("%s_answer_key.json" % tag))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default="")
    ap.add_argument("--masked-out", default="")
    ap.add_argument("--key-out", default="")
    ap.add_argument("--all", action="store_true", help="export v2.0 and (if present) v2.1 defaults")
    a = ap.parse_args()
    if a.all or not (a.dev or a.masked_out or a.key_out):
        export_defaults()
        return 0
    dev = Path(a.dev) if a.dev else BENCH / "causal_bench_v2_500.jsonl"
    masked = Path(a.masked_out) if a.masked_out else BENCH / "causal_bench_v2_500_answer_masked.jsonl"
    key = Path(a.key_out) if a.key_out else BENCH / "private" / "v2_answer_key.json"
    export_splits(dev, masked, key)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
