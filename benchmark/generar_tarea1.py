"""Genera preguntas de la Tarea 1 (atribución causal) desde eventos con DAG v1.

Ground truth = factor con mayor valor en `factors` del evento. Se registra
`weights.source` (original|reconstructed) para no presentar reconstrucciones como causas originales.
"""
import argparse, hashlib, json, os, sys

DISTRACTORS = ["anomalia_termica", "deficit_alimentario", "alfabetizacion", "guerra_externa", "corrupcion"]

# Mapeo de claves reales del estado a las cinco variables semánticas de la Tarea 1.
SEMANTIC = {
    "anomalia_termica": ("anomalia", "desajuste_termico", "temperatura", "temp", "co2", "climate", "estres", "calor"),
    "deficit_alimentario": ("escasez", "recursos", "aliment", "food", "hunger", "agricultura", "hambre", "desnutric"),
    "alfabetizacion": ("f_lit", "alfabet", "lit", "education", "knowledge", "conocimiento"),
    "guerra_externa": ("guerra", "war", "conflict", "beligerancia", "battle"),
    "corrupcion": ("corrupcion", "corrupción", "corrupt", "gini", "crimen"),
}


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def generate(events, limit: int) -> list[dict]:
    rows = []
    for e in events:
        if "event_id" not in e:
            continue
        factors = e.get("factors") or {}
        usable = {k: float(v) for k, v in factors.items() if isinstance(v, (int, float))}
        # Colapsar claves técnicas a variables semánticas (máximo por variable).
        semantic: dict[str, float] = {}
        for k, v in usable.items():
            for var, needles in SEMANTIC.items():
                if any(n in k.lower() for n in needles):
                    semantic[var] = max(semantic.get(var, 0.0), v)
                    break
        if len(semantic) < 2:
            continue
        best = max(semantic, key=semantic.get)
        if sum(1 for v in semantic.values() if v == semantic[best]) > 1:
            continue
        choices = [best] + [d for d in DISTRACTORS if d != best][:4]
        if len(choices) < 5:
            continue
        prompt = (
            "En el año %s ocurrió el evento '%s'. De estas 5 variables previas, "
            "¿cuál tuvo el mayor peso causal (factor f_i) en dispararlo? Responde solo el nombre."
            % (e.get("year"), e.get("type"))
        )
        gt = {
            "event_id": e["event_id"],
            "parent_event_ids": e.get("parent_event_ids", []),
            "equation": e.get("equation", ""),
            "weights": e.get("weights", {}),
            "factors": usable,
            "factores_semanticos": semantic,
            "rng_branch": e.get("rng_branch", ""),
        }
        digest = hashlib.sha256(canon({"prompt": prompt, "choices": choices, "answer": best, "gt": gt}).encode()).hexdigest()
        rows.append({
            "id": "nexus-cb-v1-t1-" + digest[:16],
            "tarea": 1,
            "seed": None,
            "year": e.get("year"),
            "prompt": prompt,
            "choices": choices,
            "answer": best,
            "ground_truth": gt,
            "sha256": digest,
            "split": "public",
        })
        if len(rows) >= limit:
            break
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events", nargs="+", help="uno o más events.json de corridas con DAG ON")
    ap.add_argument("--limit", type=int, default=250)
    ap.add_argument("--out", default="tarea1.jsonl")
    a = ap.parse_args()
    events, seen = [], set()
    for path in a.events:
        for e in json.load(open(path, encoding="utf-8")):
            eid = e.get("event_id")
            if eid and eid in seen:
                continue
            if eid:
                seen.add(eid)
            events.append(e)
    rows = generate(events, a.limit)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(canon(r) + "\n")
    print("preguntas:", len(rows), "de", len(events), "eventos")
    if rows:
        print("ejemplo:", canon(rows[0])[:700])
        src = {}
        for r in rows:
            s = r["ground_truth"]["weights"].get("source", "?")
            src[s] = src.get(s, 0) + 1
        print("procedencia de ground truth:", src)


if __name__ == "__main__":
    main()
