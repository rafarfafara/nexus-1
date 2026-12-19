"""Espera a que termine stage1, elige las 4 semillas con más potencial A/B/C
y lanza stage2 en segundo plano (5,8 M años, todos los flags + Rust, por tramos).

Uso:
  python benchmark/orquestar_stage2.py --stage1-dir ... --stage2-dir ...
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE2_YEARS = 5_800_000
N_FINAL = 4
FLAGS = {
    "NEXUS_CAUSAL_DAG": "1",
    "NEXUS_POWER_VECTOR": "1",
    "NEXUS_META_QSD": "1",
    "NEXUS_POWER_RUST": "1",
    "NEXUS_META_QSD_RUST": "1",
}


def score_seed(path: Path) -> dict:
    ev = json.loads(path.read_text(encoding="utf-8"))
    reflex = [e for e in ev if e.get("type") == "reflex_level_advanced"]
    max_level = max((float((e.get("data") or {}).get("level", 0) or 0) for e in reflex), default=0.0)
    ai = sum(1 for e in ev if e.get("type") in ("ai_consciousness_emerged", "ai_rogue"))
    coll = sum(1 for e in ev if e.get("type") == "civilization_collapsed")
    tc = [e for e in ev if (e.get("weights") or {}).get("source") == "tick_capture"]
    profiles = set()
    for e in tc:
        f = e.get("factors") or {}
        profiles.add(tuple(sorted((k, round(float(v), 4)) for k, v in f.items()
                                  if isinstance(v, (int, float)))))
    score = max_level + 0.5 * min(ai, 5) + 0.25 * min(coll, 4) + 0.1 * len(profiles)
    return {"events": len(ev), "max_reflex_level": max_level, "ai_events": ai,
            "collapses": coll, "tick_capture": len(tc),
            "distinct_profiles": len(profiles), "score": round(score, 4)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage1-dir", required=True)
    ap.add_argument("--stage2-dir", required=True)
    ap.add_argument("--sleep", type=int, default=20)
    a = ap.parse_args()
    d1 = Path(a.stage1_dir)
    d2 = Path(a.stage2_dir)
    d2.mkdir(parents=True, exist_ok=True)
    estado1 = d1 / "estado.json"
    while True:
        if estado1.exists():
            try:
                st = json.loads(estado1.read_text(encoding="utf-8"))
                if st.get("status") in ("done", "done_with_errors"):
                    break
            except Exception:
                pass
        time.sleep(a.sleep)

    # Analizar las 10 semillas y elegir las 4 con mayor puntaje (orden determinista).
    ranking = []
    seeds = st.get("seeds", [])
    for seed in seeds:
        evp = d1 / ("seed_%d" % seed) / "events.json"
        if not evp.exists() or evp.stat().st_size == 0:
            continue
        try:
            info = score_seed(evp)
        except Exception as e:
            info = {"error": str(e)}
        info["seed"] = seed
        ranking.append(info)
    ranking.sort(key=lambda r: (-r.get("score", -1), r["seed"]))
    selected = [r["seed"] for r in ranking[:N_FINAL]]
    seleccion = {"stage1_status": st.get("status"), "ranking": ranking,
                 "selected": selected, "years": STAGE2_YEARS, "flags": FLAGS}
    (d2 / "seleccion.json").write_text(json.dumps(seleccion, indent=2), encoding="utf-8")
    print("[stage2] seleccionadas:", selected, flush=True)
    if not selected:
        print("[stage2] sin semillas válidas; abortando", flush=True)
        return 1

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [sys.executable, str(ROOT / "benchmark" / "correr_semillas.py"),
           "--stage", "stage2", "--seeds", ",".join(str(s) for s in selected),
           "--years", str(STAGE2_YEARS), "--base-dir", str(d2),
           "--chunk-seconds", "600"]
    for k, v in FLAGS.items():
        cmd.extend(["--env", "%s=%s" % (k, v)])
    with open(d2 / "orquestador.out", "a", encoding="utf-8") as lf:
        p = subprocess.run(cmd, cwd=str(ROOT), env=env, stdout=lf,
                           stderr=subprocess.STDOUT)
    (d2 / "estado_watcher.json").write_text(json.dumps({
        "finished": time.strftime("%Y-%m-%d %H:%M:%S"),
        "rc": p.returncode, "selected": selected,
    }, indent=2), encoding="utf-8")
    print("[stage2] terminado rc=%s" % p.returncode, flush=True)
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
