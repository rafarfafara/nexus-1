"""Fresh private held-out exam with NEW v3 exact-SCM worlds (issues #2/#4).

Unlike the v2.1 Live Seed exam (which varies questions/windows/decoys over fixed
real pools), this generator creates brand-new exact binary SCM worlds from a
secret seed. It writes:
  - exam JSONL: questions only (NO ground truth / answers),
  - private key JSON: exact ATE / E[Y|do(X)] answers for the organizer,
  - optional report JSON.

The exam uses the held-out world split `private_scm_heldout`, disjoint from the
public dev/eval_heldout splits, and balances all four structural templates and
all four mechanism families. All outputs default to gitignored benchmark/private/.

Usage:
  python benchmark/generar_examen_scm_privado.py
  python benchmark/generar_examen_scm_privado.py --n 60 --assert-fresh
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import causal_worlds as cw  # noqa: E402
import secret_seed as ss  # noqa: E402

PRIVATE_SPLIT = "private_scm_heldout"
PUBLIC_DEMO_SEED = 2026
ANSWER_KEYS = ("e_do0_true", "e_do1_true", "ate_true")


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def world_signature(item: dict) -> str:
    """Fingerprint of the SCM world/observations, independent of id and answers."""
    body = {
        "template": item.get("template"),
        "family": item.get("family"),
        "observed_nodes": item.get("observed_nodes"),
        "observed_dag": item.get("observed_dag"),
        "latent_nodes": item.get("latent_nodes"),
        "identifiable": item.get("identifiable"),
        "obs_joint": item.get("obs_joint"),
        "query": item.get("query"),
    }
    return sha256_text(canon(body))


def build_exam(secret_seed: int, n: int = 60, split: str = PRIVATE_SPLIT):
    if n < 1:
        raise SystemExit("n debe ser >= 1")
    items = cw.generate_items(n, seed=int(secret_seed), families=cw.ALL_FAMILIES, split=split)
    exam_rows, key_items = [], {}
    for it in items:
        exam = {k: v for k, v in it.items() if k not in ANSWER_KEYS}
        exam_rows.append(exam)
        key_items[it["id"]] = {k: it.get(k) for k in ANSWER_KEYS}
        key_items[it["id"]].update({
            "template": it.get("template"),
            "family": it.get("family"),
            "identifiable": bool(it.get("identifiable")),
        })
    exam_text = "".join(canon(r) + "\n" for r in exam_rows)
    exam_sha = sha256_text(exam_text)
    key = {
        "schema": 1,
        "scope": "fresh_private_scm_heldout_worlds_NOT_public",
        "split": split,
        "n": len(exam_rows),
        "secret_seed": int(secret_seed),
        "exam_sha256": exam_sha,
        "items": key_items,
    }
    report = {
        "split": split,
        "n": len(exam_rows),
        "secret_seed": int(secret_seed),
        "exam_sha256": exam_sha,
        "identifiable": sum(1 for r in exam_rows if r.get("identifiable")),
        "unidentifiable": sum(1 for r in exam_rows if not r.get("identifiable")),
        "templates": {t: sum(1 for r in exam_rows if r["template"] == t) for t in cw.TEMPLATES},
        "families": {f: sum(1 for r in exam_rows if r["family"] == f) for f in cw.ALL_FAMILIES},
    }
    return exam_rows, key, report


def check_fresh(exam_rows: list[dict], split: str = PRIVATE_SPLIT) -> list[str]:
    """Verify exam worlds/ids do not reuse public dev/eval_heldout worlds."""
    problems = []
    pub_ref = cw.generate_items(max(60, len(exam_rows)), seed=PUBLIC_DEMO_SEED,
                                families=cw.ALL_FAMILIES, split="eval_heldout")
    pub_ref += cw.generate_items(max(60, len(exam_rows)), seed=PUBLIC_DEMO_SEED,
                                 families=cw.DEV_FAMILIES, split="dev")
    pub_ids = {r["id"] for r in pub_ref}
    pub_worlds = {world_signature(r) for r in pub_ref}
    seen_ids, seen_worlds = set(), set()
    for r in exam_rows:
        rid = r.get("id")
        sig = world_signature(r)
        if rid in seen_ids:
            problems.append("id duplicado en examen: %s" % rid)
        seen_ids.add(rid)
        if sig in seen_worlds:
            problems.append("mundo duplicado en examen: %s" % rid)
        seen_worlds.add(sig)
        if rid in pub_ids:
            problems.append("id coincide con referencia publica: %s" % rid)
        if sig in pub_worlds:
            problems.append("mundo SCM coincide con referencia publica: %s" % rid)
        if any(k in r for k in ANSWER_KEYS):
            problems.append("el examen filtra respuesta %s en id=%s" % (
                [k for k in ANSWER_KEYS if k in r], rid))
    # Public benchmark v2/v2.1 id overlap check when the files exist.
    for pub_path in (BENCH / "causal_bench_v2_500.jsonl", BENCH / "causal_bench_v2_1_500.jsonl"):
        if not pub_path.exists():
            continue
        pub = [json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        ids = {r.get("id") for r in pub}
        overlap = seen_ids & ids
        if overlap:
            problems.append("%d ids privados coinciden con %s" % (len(overlap), pub_path.name))
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ss.add_seed_arguments(ap)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--out", default="")
    ap.add_argument("--key-out", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--assert-fresh", action="store_true",
                    help="falla si ids/mundos SCM coinciden con el split publico o se filtran respuestas")
    a = ap.parse_args()
    a.secret_seed = ss.resolve_secret_seed(a.secret_seed, a.allow_weak_seed)
    tag = ss.seed_tag(a.secret_seed)
    exam_rows, key, report = build_exam(a.secret_seed, a.n)
    out = Path(a.out) if a.out else (
        BENCH / "private" / ("nexus_gen3_privado_%s.jsonl" % tag))
    key_out = Path(a.key_out) if a.key_out else (
        BENCH / "private" / ("nexus_gen3_privado_%s_key.json" % tag))
    out.parent.mkdir(parents=True, exist_ok=True)
    key_out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(canon(r) + "\n" for r in exam_rows), encoding="utf-8", newline="\n")
    key_out.write_text(json.dumps(key, ensure_ascii=False, sort_keys=True), encoding="utf-8", newline="\n")
    try:
        os.chmod(out, 0o600)
        os.chmod(key_out, 0o600)
        os.chmod(key_out.parent, 0o700)
    except OSError:
        pass
    report = dict(report, out=str(out), key_out=str(key_out),
                  exam_sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    if a.report:
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
    print("examen SCM privado fresco:", len(exam_rows), "items | sha256:", report["exam_sha256"][:16],
          "->", out)
    print("clave privada:", len(key["items"]), "items ->", key_out)
    print("identificables=%d no_identificables=%d templates=%s families=%s" % (
        report["identifiable"], report["unidentifiable"],
        report["templates"], report["families"]))
    if a.assert_fresh:
        problems = check_fresh(exam_rows)
        if problems:
            for p in problems[:20]:
                print("ERROR:", p)
            return 3
        print("frescura verificada: mundos SCM nuevos, 0 ids/mundos compartidos con el split publico, 0 respuestas en el examen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
