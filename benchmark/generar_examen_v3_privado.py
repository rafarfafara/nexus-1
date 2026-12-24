"""Fresh private NEXUS-CausalBench v3.1 exam + commit-reveal commitments.

Exams use `nexus_v31.py`: private v3.0 exams repeated the public Track 3 and leaked
through the options (see `audit_v3.py`). The seed must be unguessable, because the
exam itself is enough to test candidate seeds offline; omit --secret-seed to get 256
random bits (stored only in the key file). Exams already committed with v3.0 can still
be checked with --verify-reveal.

Generates a new 500-item v3 exam from a secret seed (new SCM worlds with held-out
mechanism families for tracks 2-3, new qsd/observer universes, new probe laws and
opaque tokens), writes:
  - exam JSONL (questions only; NO answers/ground_truth/canary flags),
  - private key JSON (answers + ground truth by id),
  - commitment.json (hash binding exam+key BEFORE the run; no seed/answers),
  - optional report JSON.

After the evaluation, reveal exam+key and verify with:
  python benchmark/generar_examen_v3_privado.py --verify-reveal \
      --exam <exam.jsonl> --key <key.json> --commitment <commitment.json>

Usage:
  python benchmark/generar_examen_v3_privado.py --assert-fresh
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
sys.path.insert(0, str(BENCH))
import nexus_v3 as v3  # noqa: E402
import nexus_v31 as v31  # noqa: E402
import secret_seed as ss  # noqa: E402

GENERATOR = "nexus-v3.1"
EXAM_KEYS = ("id", "nivel", "tarea", "track", "split", "year", "prompt", "choices", "interactive", "lang")


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def commitment_for(exam_sha: str, key_sha: str, n: int, split: str = "private_v3",
                   generator: str = GENERATOR) -> str:
    return sha_text(v3.canon({
        "generator": generator, "split": split, "n": int(n),
        "exam_sha256": exam_sha, "key_sha256": key_sha,
    }))


def build_private_exam(secret_seed: int, lang: str = "es"):
    rows = v31.build_benchmark(int(secret_seed), split="private", lang=lang)
    v31.check_ground_truth(rows)
    exam_rows, key_items = [], {}
    for r in rows:
        exam_rows.append({k: r[k] for k in EXAM_KEYS if k in r} | {"split": "private_v3"})
        key_items[r["id"]] = {
            "nivel": r["nivel"], "track": r["track"], "answer": r["answer"],
            "answer_letter": r["answer_letter"], "is_canary": bool(r["is_canary"]),
            "canary_alias": r.get("canary_alias"), "ground_truth": r["ground_truth"],
            "item_sha256": r["item_sha256"],
        }
    exam_text = "".join(v3.canon(r) + "\n" for r in exam_rows)
    key_obj = {
        "schema": 3, "generator": GENERATOR, "scope": "fresh_private_v3_exam_NOT_public",
        "split": "private_v3", "secret_seed": int(secret_seed), "n": len(exam_rows),
        "exam_sha256": sha_text(exam_text), "items": key_items,
    }
    key_text = json.dumps(key_obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    commitment = commitment_for(key_obj["exam_sha256"], sha_text(key_text), len(exam_rows))
    commit_obj = {
        "schema": 1, "generator": GENERATOR, "split": "private_v3", "n": len(exam_rows),
        "commitment": commitment, "exam_sha256": key_obj["exam_sha256"],
        "key_sha256": sha_text(key_text),
        "method": "sha256(canon({generator,split,n,exam_sha256,key_sha256})); reveal exam+key after run",
    }
    if lang != "es":
        commit_obj["lang"] = lang
    report = {
        "lang": lang, "n": len(exam_rows), "secret_seed": int(secret_seed), "split": "private_v3",
        "exam_sha256": key_obj["exam_sha256"], "key_sha256": sha_text(key_text),
        "commitment": commitment,
        "identifiable": sum(1 for r in rows if int(r["nivel"]) == 2 and r["ground_truth"].get("identifiable")),
        "abstention_items": sum(1 for r in rows if int(r["nivel"]) == 2 and not r["ground_truth"].get("identifiable")),
        "scm_families": sorted({r["ground_truth"].get("family") for r in rows if int(r["nivel"]) == 2}),
    }
    return exam_text, key_text, commit_obj, report


def verify_reveal(exam_path: Path, key_path: Path, commitment_path: Path) -> list[str]:
    problems = []
    exam_bytes = Path(exam_path).read_bytes()
    key_obj = json.loads(Path(key_path).read_text(encoding="utf-8"))
    commit_obj = json.loads(Path(commitment_path).read_text(encoding="utf-8"))
    exam_sha = hashlib.sha256(exam_bytes).hexdigest()
    key_sha = sha_text(Path(key_path).read_text(encoding="utf-8"))
    if exam_sha != key_obj.get("exam_sha256"):
        problems.append("exam_sha256 no coincide con la clave")
    if exam_sha != commit_obj.get("exam_sha256"):
        problems.append("exam_sha256 no coincide con commitment.json")
    if key_sha != commit_obj.get("key_sha256"):
        problems.append("key_sha256 no coincide con commitment.json")
    recomputed = commitment_for(exam_sha, key_sha, int(commit_obj.get("n", 0)),
                                commit_obj.get("split", "private_v3"),
                                commit_obj.get("generator", GENERATOR))
    if recomputed != commit_obj.get("commitment"):
        problems.append("commitment recalculado no coincide")
    rows = [json.loads(l) for l in exam_bytes.decode("utf-8").splitlines() if l.strip()]
    if len(rows) != int(key_obj.get("n", -1)) or len(rows) != int(commit_obj.get("n", -1)):
        problems.append("cantidad de ítems inconsistente")
    key_ids = set((key_obj.get("items") or {}).keys())
    if {r.get("id") for r in rows} != key_ids:
        problems.append("ids del examen y la clave no coinciden")
    for r in rows:
        leaked = [k for k in ("answer", "answer_letter", "ground_truth", "is_canary",
                              "canary_alias", "item_sha256", "sha256") if k in r]
        if leaked:
            problems.append("el examen filtra %s en id=%s" % (leaked, r.get("id")))
            break
    return problems


def check_fresh(exam_rows, exam_text, secret_seed):
    problems = []
    pub_path = BENCH / "causal_bench_v3_500.jsonl"
    pub_ids, pub_tokens, pub_laws = set(), set(), set()
    if pub_path.exists():
        pub = [json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        pub_ids = {r["id"] for r in pub}
        for r in pub:
            gt = r.get("ground_truth") or {}
            if r.get("nivel") == 5 and gt.get("probe_version") == "v3":
                pub_tokens.add(gt.get("universe_id"))
                pub_laws.add(v3.canon(gt.get("probe_law")))
    ids = {r["id"] for r in exam_rows}
    if ids & pub_ids:
        problems.append("%d ids privados coinciden con el benchmark público v3" % len(ids & pub_ids))
    # Inspect private probe tokens/laws from the seed directly (exam rows are masked).
    priv_full = v31.build_benchmark(int(secret_seed), split="private")
    # Compare questions, not ids: ids hash the seed, so they differ even for repeated questions.
    pub_bodies = {v31.prompt_body(r) for mod in (v3, v31) for r in mod.build_benchmark()}
    if any(r.get("lang") == "en" for r in exam_rows):
        pub_bodies |= {v31.prompt_body(r) for r in v31.build_benchmark(lang="en")}
    repeated = sum(v31.prompt_body(r) in pub_bodies for r in exam_rows)
    if repeated:
        problems.append("%d preguntas privadas ya tienen respuesta publica" % repeated)
    p5 = [r for r in priv_full if r["nivel"] == 5]
    ptokens = {r["ground_truth"]["universe_id"] for r in p5}
    plaws = {v3.canon(r["ground_truth"]["probe_law"]) for r in p5}
    if ptokens & pub_tokens:
        problems.append("tokens de Nivel 5 reutilizados del split público")
    if plaws & pub_laws:
        problems.append("leyes de Nivel 5 reutilizadas del split público")
    if len(ptokens) != 100 or len(plaws) != 100:
        problems.append("tokens/leyes privadas no únicas")
    legacy = {v3.pu.universe_token(b) for b in v3.pu.BASES}
    if any(r["ground_truth"]["universe_id"] in legacy for r in p5):
        problems.append("token privado coincide con fórmula legacy")
    for r in exam_rows:
        if r["split"] != "private_v3":
            problems.append("split inesperado en examen")
            break
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ss.add_seed_arguments(ap)
    ap.add_argument("--lang", choices=("es", "en"), default="es", help="idioma de los enunciados")
    ap.add_argument("--out", default="")
    ap.add_argument("--key-out", default="")
    ap.add_argument("--commitment-out", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--assert-fresh", action="store_true")
    ap.add_argument("--verify-reveal", action="store_true")
    ap.add_argument("--exam", default="")
    ap.add_argument("--key", default="")
    ap.add_argument("--commitment", default="")
    a = ap.parse_args()
    if a.verify_reveal:
        problems = verify_reveal(Path(a.exam), Path(a.key), Path(a.commitment))
        if problems:
            for p in problems:
                print("ERROR:", p)
            return 3
        print("COMMIT-REVEAL VERIFY: PASS (exam+key match commitment; no answers in exam)")
        return 0
    # About one seed in 160 repeats, by chance, one Level-5 law of the public v3 file. If the
    # seed was drawn here, draw another; a generator that ignores its seed fails every time.
    for _ in range(3 if a.secret_seed is None else 1):
        seed = ss.resolve_secret_seed(a.secret_seed, a.allow_weak_seed)
        exam_text, key_text, commit_obj, report = build_private_exam(seed, a.lang)
        exam_rows = [json.loads(l) for l in exam_text.splitlines() if l.strip()]
        problems = check_fresh(exam_rows, exam_text, seed) if a.assert_fresh else []
        if not problems:
            break
    for p in problems:
        print("ERROR:", p)
    if problems:
        print("No se escribio ningun archivo. Usa otra semilla.")
        return 3
    tag = ("" if a.lang == "es" else a.lang + "_") + ss.seed_tag(seed)
    out = Path(a.out) if a.out else BENCH / "private" / ("nexus_v31_privado_%s.jsonl" % tag)
    key_out = Path(a.key_out) if a.key_out else BENCH / "private" / ("nexus_v31_privado_%s_key.json" % tag)
    commit_out = Path(a.commitment_out) if a.commitment_out else BENCH / "private" / ("nexus_v31_privado_%s_commitment.json" % tag)
    for p in (out, key_out, commit_out):
        p.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(exam_text, encoding="utf-8", newline="\n")
    key_out.write_text(key_text, encoding="utf-8", newline="\n")
    commit_out.write_text(json.dumps(commit_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:
        for p in (out, key_out, commit_out):
            os.chmod(p, 0o600)
        os.chmod(key_out.parent, 0o700)
    except OSError:
        pass
    report = dict(report, out=str(out), key_out=str(key_out), commitment_out=str(commit_out))
    if a.report:
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("examen v3.1 privado fresco:", report["n"], "items | commitment:", report["commitment"][:16],
          "| exam_sha256:", report["exam_sha256"][:16])
    print("clave privada:", key_out, "| commitment:", commit_out)
    print("SCM held-out families:", report["scm_families"],
          "| track2 abstention:", report["abstention_items"], "identifiable:", report["identifiable"])
    if a.assert_fresh:
        problems = verify_reveal(out, key_out, commit_out)
        if problems:
            for p in problems:
                print("ERROR:", p)
            return 3
        print("frescura y commit-reveal verificados: mundos nuevos, tokens/leyes rotados, 0 respuestas en el examen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
