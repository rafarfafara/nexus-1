"""Protocolo Live Seed: genera un examen privado fresco con una semilla secreta.

Uso:
  python benchmark/generar_split_privado.py                    # semilla aleatoria de 256 bits
  python benchmark/generar_split_privado.py --out <ruta.jsonl>

Examen HELD-OUT real: el examen privado usa el mismo esquema que el split publico
(500 items, 5 niveles) pero cambia, de forma determinista con la semilla secreta,
las preguntas/opciones/respuestas (NO es una copia enmascarada del dev):
  - seleccion de eventos/ventanas candidatas,
  - ventanas de ruido y escenarios del Nivel 3,
  - anios y opciones señuelo del Nivel 4,
  - Nivel 5 v2.2 por defecto (ley única, token opaco, sondas [0.15,0.85]); --legacy-l5 reproduce el viejo,
  - orden de opciones (balanceo A/B/C/D) y seleccion de canaries.
No se versiona: por defecto se escribe en benchmark/private/ (ignorado por git).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import generadores_niveles as gn  # noqa: E402
import secret_seed as ss  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ss.add_seed_arguments(ap)
    ap.add_argument("--out", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--no-blind", action="store_true")
    ap.add_argument("--legacy-l5", action="store_true",
                    help="usa el Nivel 5 viejo (token derivable de la base, sonda 0.0) en vez del v2.2")
    ap.add_argument("--assert-fresh", action="store_true",
                    help="falla si algun id/hash coincide con el split publico")
    a = ap.parse_args()
    a.secret_seed = ss.resolve_secret_seed(a.secret_seed, a.allow_weak_seed)
    out = Path(a.out) if a.out else (BENCH / "private" /
                                     ("nexus_causalbench_privado_%s.jsonl" % ss.seed_tag(a.secret_seed)))
    out.parent.mkdir(parents=True, exist_ok=True)
    use_v22 = not a.legacy_l5
    rows, reports = gn.build_benchmark(a.secret_seed, split="private", use_blind=not a.no_blind,
                                       l5_v22=use_v22)
    out.write_text("".join(gn.canon(r) + "\n" for r in rows), encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    rep = {"secret_seed": a.secret_seed, "split": "private", "total": len(rows),
           "l5_version": "v2.2" if use_v22 else "legacy",
           "sha256_file": digest, "levels": reports, "out": str(out)}
    if a.report:
        Path(a.report).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print("split privado fresco:", len(rows), "items | sha256:", digest[:16], "->", out)
    for lvl in sorted(reports):
        r = reports[lvl]
        print("  nivel %s: causas=%s letras=%s canaries=%d" % (
            lvl, r["por_causa"], r["por_letra"], r["canaries"]))
    if a.assert_fresh:
        public_files = [BENCH / "causal_bench_v2_500.jsonl", BENCH / "causal_bench_v2_1_500.jsonl",
                        BENCH / "causal_bench_v2_2_500.jsonl"]
        for pub_path in public_files:
            if not pub_path.exists():
                continue
            pub = [json.loads(l) for l in pub_path.read_text(encoding="utf-8").splitlines() if l.strip()]
            pub_ids = {r["id"] for r in pub}
            pub_sha = {(r.get("nivel"), r.get("sha256")) for r in pub}
            overlap = [r["id"] for r in rows if r["id"] in pub_ids or (r.get("nivel"), r.get("sha256")) in pub_sha]
            if overlap:
                print("ERROR: %d items privados coinciden con %s" % (len(overlap), pub_path.name))
                return 3
        print("frescura verificada: 0 ids/hashes compartidos con los splits publicos v2.0/v2.1/v2.2 (preguntas nuevas; HELD-OUT real)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
