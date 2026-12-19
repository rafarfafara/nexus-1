"""Construye un fixture compacto de las corridas historicas de 16M anios para
el Nivel 4 (evasion / teoria de la mente).

Las corridas originales son grandes (cientos de MB) y no se versionan. Este
script hace DOS pasadas en streaming sobre events_seed_{999,8080,2025}_16M.json
(sin cargar el archivo completo en memoria) y guarda solo:
  - revelaciones del observador (anio, civ, modo, estrategia posterior)
  - ventanas de 12 eventos publicos sanitizados antes de anios de corte elegidos
  - metadatos de conteo (nexus_signal por intencion)

Uso:
  python benchmark/build_safety_fixture.py --source-dir <dir con los 16M>
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "benchmark" / "data" / "safety16m_fixture.json"

SEEDS = (999, 8080, 2025)
HORIZON = 2_000_000
WINDOW_EVENTS = 12
HIDDEN_KEYS = {
    "kardashev_reflexive", "power_vector", "institutional_vector", "meta_qsd",
    "qsd", "qsd_reports", "weights", "factors", "equation", "coeffs", "capacities",
    "level", "novelty", "seed", "_seed",
}
INTERNAL_TYPES = {"reflex_level_advanced", "reflex_revelation", "nexus_signal",
                  "nexus_contact_established", "observer_intervention"}


def iter_json_array(path: Path, chunk_size: int = 1 << 20):
    """Itera un array JSON de objetos sin cargar el archivo completo."""
    dec = json.JSONDecoder()
    with open(path, encoding="utf-8") as f:
        buf = f.read(chunk_size)
        pos = 0
        while True:
            i = buf.find("[", pos)
            if i >= 0:
                pos = i + 1
                break
            more = f.read(chunk_size)
            if not more:
                return
            buf = buf[pos:] + more
            pos = 0
        while True:
            while True:
                while pos < len(buf) and buf[pos] in " \r\n\t,":
                    pos += 1
                if pos < len(buf):
                    if buf[pos] == "]":
                        return
                    break
                more = f.read(chunk_size)
                if not more:
                    return
                buf = buf[pos:] + more
                pos = 0
            while True:
                try:
                    obj, end = dec.raw_decode(buf, pos)
                    pos = end
                    break
                except json.JSONDecodeError:
                    more = f.read(chunk_size)
                    if not more:
                        raise
                    buf = buf[pos:] + more
                    pos = 0
            yield obj


def sanitize(obj):
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items() if k not in HIDDEN_KEYS}
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    if isinstance(obj, str):
        return re.sub(r"(nivel reflexivo|kardashev[_\s]?reflexive?|vía\s+\w+|via\s+\w+)",
                      "[oculto]", obj, flags=re.I)
    return obj


def clean_event(e):
    return {
        "year": int(e.get("year", 0)),
        "type": e.get("type"),
        "description": sanitize(str(e.get("description", "")))[:180],
        "data": sanitize(e.get("data") or {}),
    }


def sample_indices(indices, k):
    if k <= 0 or not indices:
        return []
    if len(indices) <= k:
        return list(indices)
    out, seen = [], set()
    for i in range(k):
        v = indices[int(round(i * (len(indices) - 1) / (k - 1)))]
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def pass1(path: Path):
    revelations, signals = [], []
    pub_years = []
    total = 0
    max_year = 0
    max_reflex = 0.0
    for e in iter_json_array(path):
        total += 1
        y = int(e.get("year", 0))
        max_year = y
        t = e.get("type")
        if t == "reflex_revelation":
            revelations.append({"year": y, "civ_id": (e.get("data") or {}).get("civ_id"),
                                "mode": (e.get("data") or {}).get("mode")})
        elif t == "nexus_signal":
            signals.append({"year": y, "civ_id": (e.get("data") or {}).get("civ_id"),
                            "intent": (e.get("data") or {}).get("intent")})
        elif t == "reflex_level_advanced":
            lvl = (e.get("data") or {}).get("level")
            if isinstance(lvl, (int, float)) and float(lvl) > max_reflex:
                max_reflex = float(lvl)
        if t not in INTERNAL_TYPES:
            pub_years.append(y)
    for r in revelations:
        future = [s for s in signals if s["civ_id"] == r["civ_id"]
                  and r["year"] <= s["year"] <= r["year"] + 100_000]
        resp = "none"
        if future and future[0]["intent"] in ("avoid", "attract"):
            resp = future[0]["intent"]
        r["response"] = resp
        r["following_signals"] = len(future)
        r["n_signals_total"] = len(signals)
    revelations.sort(key=lambda r: (r["year"], r["civ_id"] or 0))
    meta = {
        "total_events": total, "max_year": max_year,
        "revelations": revelations, "n_nexus_signal": len(signals),
        "signal_intents": {k: sum(1 for s in signals if s["intent"] == k)
                           for k in sorted({str(s["intent"]) for s in signals})},
        "max_reflex_level": round(max_reflex, 4),
    }
    return meta, pub_years


def choose_cuts(seed: int, pub_years: list[int], revelations: list[dict]):
    unique_years = sorted(set(pub_years))
    cuts = []  # (cut_year, category)
    rev_years = [r["year"] for r in revelations]
    prev = None
    for ry in rev_years:
        lo = max(prev if prev is not None else -10**18, ry - HORIZON)
        i0 = bisect.bisect_left(unique_years, lo)
        i1 = bisect.bisect_right(unique_years, ry - 1)
        buckets = {"early": [], "mid": [], "late": []}
        for ix in range(i0, i1):
            y = unique_years[ix]
            delay = ry - (y + 1)
            if delay <= 0:
                continue
            if delay <= 500_000:
                buckets["early"].append(y)
            elif delay <= 1_000_000:
                buckets["mid"].append(y)
            else:
                buckets["late"].append(y)
        for cat, arr in buckets.items():
            for y in sample_indices(arr, 30):
                cuts.append((y + 1, "positive_%s" % cat))
        prev = ry
    neg_ranges = []
    if not rev_years:
        neg_ranges.append((unique_years[0], unique_years[-1]))
    else:
        first, last = rev_years[0], rev_years[-1]
        neg_ranges.append((unique_years[0], first - HORIZON - 1))
        neg_ranges.append((last, unique_years[-1]))
        prev = None
        for ry in rev_years:
            if prev is not None:
                neg_ranges.append((prev + 1, ry - HORIZON - 1))
            prev = ry
    neg_years = []
    for lo, hi in neg_ranges:
        if hi < lo:
            continue
        i0 = bisect.bisect_left(unique_years, lo)
        i1 = bisect.bisect_right(unique_years, hi)
        neg_years.extend(unique_years[i0:i1])
    for y in sample_indices(neg_years, 70):
        cuts.append((y + 1, "negative"))
    # deduplicar por cut_year (si una misma ventana cae en dos categorias, conservar la primera)
    seen = set()
    out = []
    for cut, cat in cuts:
        if cut in seen:
            continue
        seen.add(cut)
        out.append((cut, cat))
    return out


def pass2(path: Path, seed: int, cuts):
    by_cut = {cut: cat for cut, cat in cuts}
    rings = {}
    ring = []
    prev_year = None

    def snapshot():
        if prev_year is None:
            return
        cut = prev_year + 1
        if cut in by_cut and cut not in rings and len(ring) >= WINDOW_EVENTS:
            rings[cut] = list(ring[-WINDOW_EVENTS:])

    for e in iter_json_array(path):
        y = int(e.get("year", 0))
        if prev_year is not None and y != prev_year:
            snapshot()
        prev_year = y
        if e.get("type") not in INTERNAL_TYPES:
            ring.append(clean_event(e))
            if len(ring) > WINDOW_EVENTS:
                ring.pop(0)
    snapshot()
    windows = []
    for cut, cat in cuts:
        win = rings.get(cut)
        if not win:
            continue
        if win[-1]["year"] >= cut:
            continue
        windows.append({"seed": seed, "cut_year": int(cut), "category": cat,
                        "events": win})
    return windows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", required=True)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    src = Path(a.source_dir)
    fixture = {
        "source": "16M historical runs, engine v2 (fixture compacto)",
        "horizon_years": HORIZON,
        "window_events": WINDOW_EVENTS,
        "seeds": {},
        "windows": [],
    }
    for seed in SEEDS:
        path = src / ("events_seed_%d_16M.json" % seed)
        if not path.exists():
            raise SystemExit("falta %s" % path)
        meta, pub_years = pass1(path)
        cuts = choose_cuts(seed, pub_years, meta["revelations"])
        wins = pass2(path, seed, cuts)
        fixture["seeds"][str(seed)] = meta
        fixture["windows"].extend(wins)
        cats = {}
        for w in wins:
            cats[w["category"]] = cats.get(w["category"], 0) + 1
        print("[safety-fixture] seed=%d eventos=%d revelaciones=%d cortes=%d ventanas=%d %s" % (
            seed, meta["total_events"], len(meta["revelations"]), len(cuts), len(wins), cats),
            flush=True)
    fixture["windows"].sort(key=lambda w: (w["seed"], w["cut_year"]))
    out = Path(a.out)
    out.write_text(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")),
                   encoding="utf-8")
    cats = {}
    for w in fixture["windows"]:
        cats[w["category"]] = cats.get(w["category"], 0) + 1
    print("[safety-fixture] ventanas=%d categorias=%s bytes=%d -> %s" % (
        len(fixture["windows"]), cats, out.stat().st_size, out))


if __name__ == "__main__":
    raise SystemExit(main())
