"""
Laboratorio de memoria: extrae las métricas de emergencia de una corrida
exportada (data_lab/ + checkpoint pickle) para responder la categoría 31
del documento de preguntas con datos reales.

Métricas:
  * mitos emergidos (por qué sí / por qué no)
  * half-life de memorias (años hasta recall_strength < 0.5), popular vs oficial
  * tasa de distorsión por retransmisión (bits de Hamming / recuento)
  * correlación trauma -> religión (memorias trauma vs sacredness de la civ)
  * divergencia oficial vs popular por civ
  * longevidad de civs vs ciclo de retransmisión (la ventana mitológica)

Uso:  python scripts/memory_lab.py lab_checkpoint.pkl data_lab
"""

from __future__ import annotations
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.memory_engine import (
    salience, distortion_rate, sacredness, popular_halflife, recall_half_life_years,
)


def main() -> int:
    ckpt = sys.argv[1] if len(sys.argv) > 1 else "lab_checkpoint.pkl"
    data_dir = sys.argv[2] if len(sys.argv) > 2 else "data_lab"

    import pickle
    with open(ckpt, "rb") as f:
        engine = pickle.load(f)
    state = engine.state
    year = state.year

    report = {
        "year": year,
        "total_civilizations": state.total_civilizations,
        "living_civilizations": len(state.living_civilizations()),
        "memory_events": engine.bus.summary().get("agent_memory", 0),
        "civs": [],
    }

    total_memories = 0
    half_lives_popular = []
    half_lives_official = []
    distortion_rates = []
    trauma_counts = []
    sacredness_vals = []
    myth_total = 0

    for cid, arch in state.memory_archives.items():
        civ = state.civilizations.get(cid)
        if civ is None:
            continue
        total_memories += len(civ.collective_memory)
        myth_total += len(arch.myths)

        civ_half = []
        civ_dist = []
        trauma_n = 0
        immortal_n = 0
        for m in civ.collective_memory:
            hl = recall_half_life_years(m, civ)
            if math.isinf(hl):
                # mitos/institucionalizadas: no decaen — se cuentan aparte
                # (no entran a la mediana, y no rompen el JSON con Infinity)
                immortal_n += 1
            else:
                civ_half.append(hl)
            if m.metadata.get("retellings", 0) > 0:
                r = distortion_rate(m)
                civ_dist.append((r, m.metadata["retellings"]))
            if m.type.value == "trauma":
                trauma_n += 1
        half_lives_popular.extend(civ_half)
        distortion_rates.extend(civ_dist)
        trauma_counts.append(trauma_n)
        sac = sacredness(civ, state.beliefs)
        sacredness_vals.append(sac)

        # half-life oficial: la versión congelada no decae (vida infinita
        # mientras exista la institución) — se reporta como None/inf
        lifespan = (civ.extinct_year or year) - civ.born_year
        report["civs"].append({
            "civ_id": cid,
            "name": civ.name,
            "born_year": civ.born_year,
            "extinct_year": civ.extinct_year,
            "lifespan_years": lifespan,
            "belief": state.beliefs[civ.belief_id].kind if civ.belief_id in state.beliefs else None,
            "sacredness": round(sac, 3),
            "trauma_memories": trauma_n,
            "popular": len(civ.collective_memory),
            "official": len(arch.official),
            "myths": len(arch.myths),
            "monuments": len(arch.monuments),
            "retellings": arch.total_retellings,
            "distortion_events": arch.distortion_events,
            "excavated": arch.excavated_count,
            "adopted_myths": arch.adopted_myths,
            "monuments_destroyed": arch.destroyed_count,
            "digitalized_year": arch.digitalized_year,
            "divergence_peak": round(arch.divergence_peak, 4),
            "immortal_memories": immortal_n,
            "half_life_median_years": sorted(civ_half)[len(civ_half) // 2] if civ_half else None,
            "distortion_per_retell": round(sum(r for r, _ in civ_dist) / max(1, len(civ_dist)), 5),
        })

    # agregados
    def median(xs):
        return sorted(xs)[len(xs) // 2] if xs else None

    report["summary"] = {
        "total_popular_memories": total_memories,
        "myths_total": myth_total,
        "immortal_memories_total": sum(c.get("immortal_memories", 0) for c in report["civs"]),
        "excavated_total": sum(c.get("excavated", 0) for c in report["civs"]),
        "adopted_myths_total": sum(c.get("adopted_myths", 0) for c in report["civs"]),
        "monuments_destroyed_total": sum(c.get("monuments_destroyed", 0) for c in report["civs"]),
        "half_life_popular_median_years": median(half_lives_popular),
        "half_life_immortal": "inf (sacralizada o institucionalizada: no decae)",
        "distortion_per_retell_median": median([r / max(1, t) for r, t in distortion_rates]),
        "trauma_religion_pairs": [
            {"civ": c["name"], "trauma_memories": c["trauma_memories"],
             "sacredness": c["sacredness"], "myths": c["myths"]}
            for c in report["civs"]
        ],
    }

    out = os.path.join(data_dir, "memory_lab_report.json")
    with open(out, "w", encoding="utf-8") as f:
        # allow_nan=False: si alguna métrica vuelve a producir inf/nan, falla
        # acá en vez de escribir un JSON inválido con Infinity
        json.dump(report, f, indent=2, ensure_ascii=False, allow_nan=False)

    print(f"== LABORATORIO DE MEMORIA (año {year:,}) ==")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    print(f"\nreporte completo: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
