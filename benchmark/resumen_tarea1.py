"""Resumen de eventos capturados y preguntas Tarea 1 posibles por archivo."""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_tarea1 as g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events", nargs="+")
    ap.add_argument("--limit", type=int, default=250)
    ap.add_argument("--min-factors", type=int, default=3)
    a = ap.parse_args()
    events = []
    for path in a.events:
        ev = json.load(open(path, encoding="utf-8"))
        q = [e for e in ev if (e.get("weights") or {}).get("source") == "tick_capture"]
        tups = collections.Counter(
            tuple(sorted((k, round(float(v), 4)) for k, v in (e.get("factors") or {}).items()))
            for e in q
        )
        print(os.path.basename(os.path.dirname(path)) or path, "eventos:", len(ev),
              "tick_capture:", len(q), "tuplas_factor_distintas:", len(tups),
              "raw>=3:", sum(1 for e in q if len(e.get("factors") or {}) >= 3))
        for t, c in tups.most_common(6):
            print("   ", c, t)
        events.extend(ev)
    for mode in ("semantic", "raw"):
        rows = g.generate(events, a.limit, min_factors=a.min_factors, choice_mode=mode)
        print(mode, "preguntas:", len(rows), "respuestas:", dict(collections.Counter(r["answer"] for r in rows)))


if __name__ == "__main__":
    main()
