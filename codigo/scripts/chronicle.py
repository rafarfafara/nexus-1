#!/usr/bin/env python3
"""
NEXUS-0: capa narrativa (Fase 9 del plan post "Modo Genesis").

Post-procesamiento puro -- no toca el motor, no corre durante la
simulacion. Lee los JSON ya exportados por Engine.export() (eras.json,
civilizations.json, figures.json, events.json, society.json) y arma una
cronica en prosa agrupada por era: cada tramo de eras.json con el mismo
nombre de era se funde en un capitulo, con las civilizaciones y figuras
protagonistas de ese tramo.

Uso:
    python scripts/chronicle.py [data_dir] [salida.md]

    data_dir por defecto: ./data (mismo default que Config.save_dir)
    salida por defecto: <data_dir>/chronicle.md
"""

from __future__ import annotations
import json
import os
import sys

NOTABLE_EVENT_TYPES = {
    "civilization_born", "civilization_collapsed", "kardashev_milestone",
    "war_declared", "peace_treaty", "ai_rogue", "ai_consciousness_emerged",
    "simulation_hypothesis_discovered", "schism_religious",
    "rights_expanded", "social_movement_resolved", "figure_emerged",
    "planet_colonized", "legal_system_established", "corruption_scandal",
}

ERA_LABELS = {
    "estancamiento": "un largo estancamiento",
    "transicion": "una era de transicion",
    "colapsos_en_cascada": "una era de colapsos en cascada",
    "edad_de_oro": "una edad de oro",
}


def _load(data_dir: str, name: str):
    path = os.path.join(data_dir, name)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _era_spans(era_log: list) -> list:
    """Funde entradas consecutivas de la misma era en un solo tramo
    (start_year, end_year, era, ultima_muestra)."""
    if not era_log:
        return []
    spans = []
    current = {"era": era_log[0]["era"], "start": era_log[0]["year"], "end": era_log[0]["year"], "last": era_log[0]}
    for entry in era_log[1:]:
        if entry["era"] == current["era"]:
            current["end"] = entry["year"]
            current["last"] = entry
        else:
            spans.append(current)
            current = {"era": entry["era"], "start": entry["year"], "end": entry["year"], "last": entry}
    spans.append(current)
    return spans


def _fmt_year(year: int) -> str:
    return f"{year:,}"


def _civ_label(civ: dict) -> str:
    belief = civ.get("belief") or "sin creencia definida"
    return f"{civ['name']} ({civ.get('government', 'sin gobierno')}, culto {belief})"


def build_chronicle(data_dir: str) -> str:
    era_log = _load(data_dir, "eras.json") or []
    civs = _load(data_dir, "civilizations.json") or []
    figures = _load(data_dir, "figures.json") or []
    events = _load(data_dir, "events.json") or []
    society = _load(data_dir, "society.json") or {}

    civs_by_id = {c["id"]: c for c in civs}
    lines = ["# Cronica de NEXUS-0", ""]

    if not era_log:
        lines.append("(sin eras registradas -- la simulacion no llego a clasificar ninguna era)")
        return "\n".join(lines)

    spans = _era_spans(era_log)
    for span in spans:
        start, end = span["start"], span["end"]
        era_name = span["era"]
        last = span["last"]
        label = ERA_LABELS.get(era_name, era_name)

        lines.append(f"## Años {_fmt_year(start)} - {_fmt_year(end)}: {label}")
        lines.append("")
        lines.append(
            f"Estabilidad promedio {last['avg_stability']:.2f}, derechos promedio "
            f"{last['avg_rights']:.2f}. En este tramo nacieron {last['civs_born']} "
            f"civilizacion(es) y colapsaron {last['collapses']}."
        )

        span_civs = [c for c in civs if start <= c["born_year"] <= end]
        span_collapsed = [c for c in civs if c.get("extinct_year") and start <= c["extinct_year"] <= end]
        span_figures = sorted(
            (f for f in figures if start <= f["born_year"] <= end),
            key=lambda f: f["impact"], reverse=True,
        )

        if span_civs:
            lines.append("")
            lines.append("**Civilizaciones que nacen en este tramo:**")
            for c in span_civs:
                lines.append(f"- {_civ_label(c)}, año {_fmt_year(c['born_year'])}.")

        if span_collapsed:
            lines.append("")
            lines.append("**Civilizaciones que colapsan en este tramo:**")
            for c in span_collapsed:
                reason = c.get("collapse_reason") or "razon desconocida"
                lines.append(f"- {c['name']} ({reason}), año {_fmt_year(c['extinct_year'])}.")

        if span_figures:
            lines.append("")
            lines.append("**Figuras protagonistas:**")
            for f in span_figures[:5]:
                civ = civs_by_id.get(f["civ_id"])
                civ_name = civ["name"] if civ else f"civ-{f['civ_id']}"
                lines.append(
                    f"- {f['name']} ({f['archetype']}) de {civ_name}, "
                    f"año {_fmt_year(f['born_year'])}, impacto {f['impact']}."
                )

        span_events = [
            e for e in events
            if start <= e["year"] <= end and e["type"] in NOTABLE_EVENT_TYPES
            and e["type"] not in ("civilization_born", "civilization_collapsed", "figure_emerged")
        ]
        if span_events:
            lines.append("")
            lines.append("**Otros hitos del tramo:**")
            for e in span_events[:15]:
                lines.append(f"- ({_fmt_year(e['year'])}) {e['description']}")

        lines.append("")

    movements = society.get("social_movements", [])
    reformas = [m for m in movements if m.get("outcome") == "reforma"]
    if reformas:
        lines.append("## Movimientos sociales que lograron reforma")
        lines.append("")
        for m in reformas:
            civ = civs_by_id.get(m["civ_id"])
            civ_name = civ["name"] if civ else f"civ-{m['civ_id']}"
            origin = m.get("origin_class") or "clase sin identificar"
            lines.append(
                f"- {civ_name}: movimiento '{m['kind']}' de la clase {origin} "
                f"logra reforma en el año {_fmt_year(m['born_year'])}."
            )
        lines.append("")

    return "\n".join(lines)


def main(argv: list) -> int:
    data_dir = argv[1] if len(argv) > 1 else "./data"
    out_path = argv[2] if len(argv) > 2 else os.path.join(data_dir, "chronicle.md")

    if not os.path.isdir(data_dir):
        print(f"error: no existe el directorio {data_dir} (corre main.py primero)")
        return 1

    chronicle = build_chronicle(data_dir)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(chronicle)
    print(f"cronica escrita en {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
