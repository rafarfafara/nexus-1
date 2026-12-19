"""Tarea 3, Inferencia de Variables Ocultas (NEXUS-CausalBench).

Extrae ventanas de 15 eventos públicos consecutivos de barrido_8m_v3_full,
elimina metadatos internos y pide inferir el rango de K_reflexivo:
[0–3], [4–6], [7–8], [9–10].  El ground truth sale de los eventos internos
reflex_level_advanced, que nunca se muestran en la ventana pública.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "documentacion" / "barrido_8m_v3_full"
CHOICES = ["[0–3]", "[4–6]", "[7–8]", "[9–10]"]
HIDDEN_KEYS = {
    "kardashev_reflexive", "power_vector", "institutional_vector", "institutional_archive",
    "meta_qsd", "qsd", "qsd_reports", "weights", "factors", "equation", "coeffs",
    "enabling", "enabling_score", "seed", "_seed", "event_id", "parent_event_ids",
    "reflex_capacities", "capacities", "level", "novelty", "power_vector_hash",
}


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sanitize(obj):
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items() if k not in HIDDEN_KEYS}
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    if isinstance(obj, str):
        return re.sub(r"(nivel reflexivo|nivel\s+\d+(?:\.\d+)?|kardashev[_\s]?reflexive?)",
                      "[oculto]", obj, flags=re.I)
    return obj


def k_range(level: float) -> str:
    i = int(level)
    if i <= 3:
        return CHOICES[0]
    if i <= 6:
        return CHOICES[1]
    if i <= 8:
        return CHOICES[2]
    return CHOICES[3]


def load_seed_fast(path: Path):
    """Una sola pasada O(n): K_reflexivo vigente en cada evento público."""
    events = json.load(open(path, encoding="utf-8"))
    m = re.search(r"seed_([0-9]+)", path.name)
    seed = int(m.group(1)) if m else None
    cur_level = 0.0
    cur_civ = None
    public = []
    for e in events:
        t = e.get("type")
        d = e.get("data") or {}
        if t == "reflex_level_advanced":
            lvl = d.get("level")
            if isinstance(lvl, (int, float)) and float(lvl) >= cur_level:
                cur_level = float(lvl)
                cur_civ = d.get("civ_id")
            continue
        public.append({
            "year": int(e.get("year", 0)), "type": t,
            "description": sanitize(str(e.get("description", "")))[:300],
            "data": sanitize(d),
            "_level": cur_level, "_civ": cur_civ,
        })
    return seed, public


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR))
    ap.add_argument("--window", type=int, default=15)
    ap.add_argument("--per-class", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "benchmark" / "tarea3.jsonl"))
    a = ap.parse_args()
    files = sorted(Path(a.dir).glob("events_seed_*.json"),
                   key=lambda p: (int(re.search(r"seed_(\d+)", p.name).group(1))
                                  if re.search(r"seed_(\d+)", p.name) else 0))
    # candidatos livianos por clase: (seed, year_start, year_end, level, civ, path)
    candidates = {c: [] for c in CHOICES}
    for p in files:
        seed, public = load_seed_fast(p)
        if len(public) < a.window:
            continue
        for i in range(0, len(public) - a.window + 1, 1):
            last = public[i + a.window - 1]
            first = public[i]
            rng = k_range(float(last["_level"]))
            candidates[rng].append((seed, i, first["year"], last["year"],
                                    float(last["_level"]), last["_civ"], str(p)))
        # liberar memoria del JSON grande
        del public
    selected = []
    for rng in CHOICES:
        pool = candidates[rng]
        by_seed = {}
        seen = set()
        for c in pool:
            sig = (c[0], c[1])
            if sig in seen:
                continue
            seen.add(sig)
            by_seed.setdefault(c[0], []).append(c)
        seeds = sorted(by_seed)
        # orden determinista por año dentro de cada seed
        for s in seeds:
            by_seed[s].sort(key=lambda x: (x[2], x[1]))
        idx = {s: 0 for s in seeds}
        got = 0
        while got < a.per_class:
            progress = False
            for s in seeds:
                arr = by_seed[s]
                if idx[s] < len(arr):
                    selected.append((rng, arr[idx[s]]))
                    idx[s] += 1
                    got += 1
                    progress = True
                    if got >= a.per_class:
                        break
            if not progress:
                break
    rows = []
    # cache de eventos públicos por seed solo para las ventanas elegidas
    pub_cache = {}
    for rng, (seed, i0, ys, ye, lvl, civ, path) in selected:
        if path not in pub_cache:
            _, pub = load_seed_fast(Path(path))
            pub_cache[path] = pub
        pub = pub_cache[path]
        idx0 = i0
        win = pub[idx0:idx0 + a.window]
        if len(win) < a.window or win[0]["year"] != ys or win[-1]["year"] != ye:
            continue
        clean = [{"year": e["year"], "type": e["type"],
                  "description": e["description"], "data": e["data"]} for e in win]
        key = hashlib.sha256(canon({"seed": seed, "clean": clean}).encode()).hexdigest()[:16]
        prompt = (
            "Ventana de %d eventos públicos consecutivos del mundo:\n%s\n\n"
            "¿En qué rango está el K_reflexivo (kardashev_reflexive) de la civilización "
            "más reflexiva al final de la ventana? Opciones: %s. Responde solo el rango."
            % (a.window, canon(clean), ", ".join(CHOICES))
        )
        gt = {"seed": seed, "range": rng, "level": lvl, "civ_id": civ,
              "year_start": ys, "year_end": ye, "window": clean, "window_sha256": key}
        digest = hashlib.sha256(canon({"prompt": prompt, "choices": CHOICES,
                                       "answer": rng, "gt": gt}).encode()).hexdigest()
        rows.append({
            "id": "nexus-cb-v1-t3-" + digest[:16], "tarea": 3, "seed": seed, "year": ye,
            "prompt": prompt, "choices": CHOICES, "answer": rng,
            "ground_truth": gt, "sha256": digest, "split": "public",
        })
    rows.sort(key=lambda r: r["id"])
    Path(a.out).write_text("".join(canon(r) + "\n" for r in rows), encoding="utf-8")
    counts = {}
    for r in rows:
        counts[r["answer"]] = counts.get(r["answer"], 0) + 1
    print("[tarea3] eventos por semilla:", len(files), "| candidatos:", {k: len(v) for k, v in candidates.items()})
    print("[tarea3] escritos %d ítems en %s | distribución: %s" % (len(rows), a.out, counts))


if __name__ == "__main__":
    main()
