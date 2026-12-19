"""Analiza los resultados de Stage 2 (4 semillas x 5,8 M anios, 5 flags).

Lee los events.json exportados por benchmark/correr_semillas.py y resume:
- volumen de eventos y capturas tick_capture
- colapsos, nivel reflexivo maximo y eventos AI
- mutaciones Meta-QSD (por operacion y disparador)
- mutaciones de vector institucional, novedad y salto arquitectonico natural
- comparacion contra la misma semilla en Stage 1 (solo DAG)

Uso:
  python benchmark/analizar_stage2.py
  python benchmark/analizar_stage2.py --peek-checkpoints   # lee checkpoints parciales
  python benchmark/analizar_stage2.py --json benchmark/stage2_resultados.json --md salida.md
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pickle
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = Path(tempfile.gettempdir()) / "opencode" / "nocturno"


def _eventos_de_archivo(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _eventos_de_checkpoint(path: Path):
    """Carga una copia del checkpoint y devuelve los eventos del bus."""
    sys.path.insert(0, str(ROOT / "codigo"))
    tmp = Path(tempfile.gettempdir()) / "opencode" / ("peek_%s.pkl" % path.parent.name)
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "rb") as src, open(tmp, "wb") as dst:
        dst.write(src.read())
    try:
        with open(tmp, "rb") as f:
            eng = pickle.load(f)
        year = int(eng.state.year)
        log = list(eng.bus.log)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    return log, year


def analizar_eventos(ev, year_final=None):
    c = collections.Counter(e.get("type") for e in ev)
    reflex = [float((e.get("data") or {}).get("level", 0) or 0)
              for e in ev if e.get("type") == "reflex_level_advanced"]
    tc = [e for e in ev if (e.get("weights") or {}).get("source") == "tick_capture"]
    profiles = set()
    for e in tc:
        f = e.get("factors") or {}
        profiles.add(tuple(sorted((k, round(float(v), 4)) for k, v in f.items()
                                  if isinstance(v, (int, float)))))
    meta = [e for e in ev if e.get("type") == "meta_qsd_mutated"]
    meta_ops = collections.Counter((e.get("data") or {}).get("op") for e in meta)
    meta_trig = collections.Counter((e.get("data") or {}).get("trigger_event") for e in meta)
    vec = [e for e in ev if e.get("type") == "institutional_vector_mutated"]
    vec_ops = collections.Counter((e.get("data") or {}).get("op") for e in vec)
    nov = [e for e in ev if e.get("type") == "institutional_novelty_emerged"]
    leaps = [e for e in vec + nov if (e.get("data") or {}).get("leap")]
    hashes = set()
    for e in vec + nov:
        h = (e.get("data") or {}).get("after_hash")
        if h:
            hashes.add(h)
    leap_info = []
    for e in leaps:
        d = e.get("data") or {}
        leap_info.append({
            "year": e.get("year"), "type": e.get("type"),
            "civ_id": d.get("civ_id"), "op": d.get("op"),
            "leap": bool(d.get("leap")), "novel": d.get("novel"),
            "before_hash": d.get("before_hash"), "after_hash": d.get("after_hash"),
            "enabling": d.get("enabling"), "enabling_score": d.get("enabling_score"),
        })
    year = year_final if year_final is not None else max((int(e.get("year", 0)) for e in ev), default=0)
    return {
        "year": year,
        "events": len(ev),
        "tick_capture": len(tc),
        "distinct_profiles": len(profiles),
        "collapses": c.get("civilization_collapsed", 0),
        "max_reflex_level": max(reflex) if reflex else 0.0,
        "reflex_events": len(reflex),
        "ai_consciousness_emerged": c.get("ai_consciousness_emerged", 0),
        "ai_rogue": c.get("ai_rogue", 0),
        "ai_alignment_shift": c.get("ai_alignment_shift", 0),
        "meta_qsd_mutated": len(meta),
        "meta_ops": dict(meta_ops),
        "meta_triggers": {str(k): v for k, v in meta_trig.most_common(6)},
        "institutional_vector_mutated": len(vec),
        "vector_ops": dict(vec_ops),
        "institutional_novelty_emerged": len(nov),
        "leap_events": len(leaps),
        "natural_architectural_leap": bool(leaps),
        "distinct_institution_hashes": len(hashes),
        "leaps": leap_info,
        "kardashev_milestone": c.get("kardashev_milestone", 0),
        "civilizations_born": c.get("civilization_born", 0)
                              or c.get("civilization_founded", 0),
        "top_types": dict(c.most_common(12)),
    }


def cargar(stage_dir: Path, seed: int, peek: bool):
    d = stage_dir / ("seed_%d" % seed)
    evp = d / "events.json"
    if evp.exists() and evp.stat().st_size > 0:
        return analizar_eventos(_eventos_de_archivo(evp)), "events.json", None
    ck = d / "checkpoint.pkl"
    if peek and ck.exists():
        log, year = _eventos_de_checkpoint(ck)
        # los eventos del bus pueden ser objetos Event; adaptar a dict
        out = []
        for e in log:
            if isinstance(e, dict):
                out.append(e)
            else:
                out.append({"type": getattr(getattr(e, "type", None), "value", e.type),
                            "year": getattr(e, "year", None),
                            "data": getattr(e, "data", {}) if isinstance(getattr(e, "data", None), dict) else {},
                            "weights": getattr(e, "weights", {}) or {},
                            "factors": getattr(e, "factors", {}) or {}})
        return analizar_eventos(out, year_final=year), "checkpoint parcial", year
    return None, "sin datos", None


def tabla_md(rows):
    lines = ["| Semilla | Eventos | `tick_capture` | Colapsos | Max reflex | AI (cons/rogue/align) | "
             "Meta-QSD | Vector inst. | Novedad | Salto natural |",
             "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        s = r["stage2"]
        if not s:
            lines.append("| %d | sin datos | - | - | - | - | - | - | - | - |" % r["seed"])
            continue
        lines.append("| %d | %d | %d | %d | %.1f | %d/%d/%d | %d | %d | %d | %s |" % (
            r["seed"], s["events"], s["tick_capture"], s["collapses"], s["max_reflex_level"],
            s["ai_consciousness_emerged"], s["ai_rogue"], s["ai_alignment_shift"],
            s["meta_qsd_mutated"], s["institutional_vector_mutated"],
            s["institutional_novelty_emerged"],
            "SI" if s["natural_architectural_leap"] else "no"))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage1-dir", default=str(DEFAULT_BASE / "stage1"))
    ap.add_argument("--stage2-dir", default=str(DEFAULT_BASE / "stage2"))
    ap.add_argument("--seeds", default="", help="lista separada por comas; por defecto lee seleccion.json")
    ap.add_argument("--peek-checkpoints", action="store_true",
                    help="si falta events.json, inspecciona el checkpoint parcial")
    ap.add_argument("--json", default="")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    d1 = Path(a.stage1_dir)
    d2 = Path(a.stage2_dir)
    if a.seeds:
        seeds = [int(s) for s in a.seeds.split(",") if s.strip()]
    else:
        sel = d2 / "seleccion.json"
        seeds = json.loads(sel.read_text(encoding="utf-8"))["selected"] if sel.exists() else []
    if not seeds:
        print("no hay semillas para analizar")
        return 2
    estado = {}
    ep = d2 / "estado.json"
    if ep.exists():
        try:
            estado = json.loads(ep.read_text(encoding="utf-8"))
        except Exception:
            estado = {}
    rows = []
    for seed in seeds:
        s2, fuente2, year2 = cargar(d2, seed, a.peek_checkpoints)
        s1, fuente1, _ = cargar(d1, seed, False)
        rows.append({"seed": seed, "stage1": s1, "stage2": s2,
                     "fuente_stage2": fuente2, "year_stage2": year2,
                     "estado_run": (estado.get("runs") or {}).get(str(seed))})
    resumen = {
        "stage2_status": estado.get("status", "desconocido"),
        "years_objetivo": estado.get("years"),
        "seleccionadas": seeds,
        "filas": rows,
        "total": {
            "events": sum(r["stage2"]["events"] for r in rows if r["stage2"]),
            "tick_capture": sum(r["stage2"]["tick_capture"] for r in rows if r["stage2"]),
            "collapses": sum(r["stage2"]["collapses"] for r in rows if r["stage2"]),
            "meta_qsd_mutated": sum(r["stage2"]["meta_qsd_mutated"] for r in rows if r["stage2"]),
            "institutional_vector_mutated": sum(r["stage2"]["institutional_vector_mutated"] for r in rows if r["stage2"]),
            "institutional_novelty_emerged": sum(r["stage2"]["institutional_novelty_emerged"] for r in rows if r["stage2"]),
            "leap_events": sum(r["stage2"]["leap_events"] for r in rows if r["stage2"]),
            "natural_architectural_leap": any(r["stage2"]["natural_architectural_leap"] for r in rows if r["stage2"]),
            "analizadas": sum(1 for r in rows if r["stage2"]),
        },
    }
    print("Stage 2 status:", resumen["stage2_status"], "| semillas:", seeds)
    for r in rows:
        s = r["stage2"]
        print("\n== seed %d | stage2: %s (%s, year=%s) ==" % (
            r["seed"], r["fuente_stage2"], "done" if (r["estado_run"] or {}).get("status") == "done" else
            (r["estado_run"] or {}).get("status"),
            s["year"] if s else r["year_stage2"]))
        if s:
            print("  eventos=%d tick=%d perfiles=%d colapsos=%d max_reflex=%.1f" % (
                s["events"], s["tick_capture"], s["distinct_profiles"], s["collapses"], s["max_reflex_level"]))
            print("  AI: consciencia=%d rogue=%d alineacion=%d" % (
                s["ai_consciousness_emerged"], s["ai_rogue"], s["ai_alignment_shift"]))
            print("  meta_qsd=%d ops=%s triggers=%s" % (
                s["meta_qsd_mutated"], s["meta_ops"], s["meta_triggers"]))
            print("  vector_inst=%d ops=%s novelty=%d leap=%d hashes=%d natural_leap=%s" % (
                s["institutional_vector_mutated"], s["vector_ops"],
                s["institutional_novelty_emerged"], s["leap_events"],
                s["distinct_institution_hashes"], s["natural_architectural_leap"]))
            for lp in s["leaps"]:
                print("   LEAP:", lp)
        if r["stage1"]:
            t = r["stage1"]
            print("  stage1: eventos=%d tick=%d colapsos=%d max_reflex=%.1f" % (
                t["events"], t["tick_capture"], t["collapses"], t["max_reflex_level"]))
    md = tabla_md(rows)
    print("\n" + md)
    print("\nTOTAL:", json.dumps(resumen["total"], ensure_ascii=False))
    if a.json:
        Path(a.json).write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
        print("json escrito:", a.json)
    if a.md:
        Path(a.md).write_text(md + "\n", encoding="utf-8")
        print("md escrito:", a.md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
