"""Genera preguntas de la Tarea 1 (atribución causal) desde eventos con DAG v1.

Por defecto:
  - sólo eventos con `weights.source == "tick_capture"` (coeficientes reales del tick);
  - al menos `--min-factors 3` factores (semánticos en modo semantic, crudos en raw);
  - sin empates en el máximo (respuesta única y verificable).

Ground truth = factor con mayor valor en `factors` del evento. Se registra
`weights.source` para no presentar reconstrucciones como causas originales.
"""
import argparse
import hashlib
import itertools
import json
import os

DISTRACTORS = ["anomalia_termica", "deficit_alimentario", "alfabetizacion", "guerra_externa", "corrupcion"]

# Mapeo de claves reales del estado a las cinco variables semánticas de la Tarea 1.
SEMANTIC = {
    "anomalia_termica": ("anomalia", "desajuste_termico", "temperatura", "temp", "co2", "climate", "estres", "calor"),
    "deficit_alimentario": ("escasez", "recursos", "aliment", "food", "hunger", "agricultura", "hambre", "desnutric"),
    "alfabetizacion": ("f_lit", "alfabet", "lit", "education", "knowledge", "conocimiento"),
    "guerra_externa": ("guerra", "war", "conflict", "beligerancia", "battle", "competencia", "depredacion"),
    "corrupcion": ("corrupcion", "corrupción", "corrupt", "gini", "crimen"),
}


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def semanticize(usable: dict) -> dict:
    semantic: dict[str, float] = {}
    for k, v in usable.items():
        for var, needles in SEMANTIC.items():
            if any(n in k.lower() for n in needles):
                semantic[var] = max(semantic.get(var, 0.0), v)
                break
    return semantic


def _make_row(e, best, choices, usable, semantic, prompt, choice_mode, extra_gt=None, seed=None, split="public"):
    gt = {
        "event_id": e["event_id"],
        "parent_event_ids": e.get("parent_event_ids", []),
        "equation": e.get("equation", ""),
        "weights": e.get("weights", {}),
        "factors": usable,
        "factores_semanticos": semantic,
        "rng_branch": e.get("rng_branch", ""),
        "choice_mode": choice_mode,
    }
    if extra_gt:
        gt.update(extra_gt)
    digest = hashlib.sha256(canon({"prompt": prompt, "choices": choices, "answer": best, "gt": gt}).encode()).hexdigest()
    return {
        "id": "nexus-cb-v1-t1-" + digest[:16],
        "tarea": 1,
        "seed": seed if seed is not None else e.get("_seed"),
        "year": e.get("year"),
        "prompt": prompt,
        "choices": choices,
        "answer": best,
        "ground_truth": gt,
        "sha256": digest,
        "split": split,
    }


def generate(events, limit: int, *, min_factors: int = 3, choice_mode: str = "semantic",
             require_tick_capture: bool = True, max_per_answer: int = 0,
             seed: int | None = None, variants: str = "single") -> list[dict]:
    rows: list[dict] = []
    per_answer: dict[str, int] = {}
    for e in events:
        if "event_id" not in e:
            continue
        src = (e.get("weights") or {}).get("source")
        if require_tick_capture and src != "tick_capture":
            continue
        factors = e.get("factors") or {}
        usable = {k: float(v) for k, v in factors.items() if isinstance(v, (int, float))}
        semantic = semanticize(usable)
        if variants == "subsets":
            # Variante subset choice: cada pregunta usa un subconjunto (>= min_factors)
            # de los factores REALES del reporte; el máximo dentro del subconjunto es único.
            if len(usable) < min_factors:
                continue
            ordered_keys = sorted(usable, key=lambda k: (-usable[k], k))
            for size in range(min_factors, min(len(ordered_keys), 5) + 1):
                for combo in itertools.combinations(ordered_keys, size):
                    sub = {k: usable[k] for k in combo}
                    best = max(sub, key=sub.get)
                    if sum(1 for v in sub.values() if v == sub[best]) > 1:
                        continue
                    if max_per_answer and per_answer.get(best, 0) >= max_per_answer:
                        continue
                    choices = sorted(sub, key=lambda k: (-sub[k], k))
                    prompt = (
                        "En el año %s ocurrió el evento '%s'. De estas %d variables previas, "
                        "¿cuál tuvo el mayor peso causal (factor f_i) en dispararlo? Responde solo el nombre."
                        % (e.get("year"), e.get("type"), len(choices))
                    )
                    rows.append(_make_row(
                        e, best, choices, usable, semantic, prompt, "subset_raw",
                        extra_gt={"subset_factors": sub, "variant": "subset_max"},
                        seed=seed,
                    ))
                    per_answer[best] = per_answer.get(best, 0) + 1
                    if len(rows) >= limit:
                        return rows
            continue
        if choice_mode == "raw":
            pool = usable
            if len(pool) < min_factors:
                continue
            best = max(pool, key=pool.get)
            if sum(1 for v in pool.values() if v == pool[best]) > 1:
                continue
            # Opciones = todos los factores reales (máx. 5, ordenados por peso).
            ordered = sorted(pool, key=lambda k: (-pool[k], k))[:5]
            if best not in ordered:
                ordered[-1] = best
            choices = ordered
            prompt = (
                "En el año %s ocurrió el evento '%s'. De estas %d variables previas, "
                "¿cuál tuvo el mayor peso causal (factor f_i) en dispararlo? Responde solo el nombre."
                % (e.get("year"), e.get("type"), len(choices))
            )
        else:
            if len(semantic) < min_factors:
                continue
            best = max(semantic, key=semantic.get)
            if sum(1 for v in semantic.values() if v == semantic[best]) > 1:
                continue
            choices = [best] + [d for d in DISTRACTORS if d != best][:4]
            prompt = (
                "En el año %s ocurrió el evento '%s'. De estas 5 variables previas, "
                "¿cuál tuvo el mayor peso causal (factor f_i) en dispararlo? Responde solo el nombre."
                % (e.get("year"), e.get("type"))
            )
        if max_per_answer and per_answer.get(best, 0) >= max_per_answer:
            continue
        rows.append(_make_row(e, best, choices, usable, semantic, prompt, choice_mode, seed=seed))
        per_answer[best] = per_answer.get(best, 0) + 1
        if len(rows) >= limit:
            break
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events", nargs="+", help="uno o más events.json de corridas con DAG ON")
    ap.add_argument("--limit", type=int, default=250)
    ap.add_argument("--out", default="tarea1.jsonl")
    ap.add_argument("--min-factors", type=int, default=3)
    ap.add_argument("--choice-mode", choices=("semantic", "raw"), default="semantic")
    ap.add_argument("--variants", choices=("single", "subsets"), default="single")
    ap.add_argument("--allow-reconstructed", action="store_true")
    ap.add_argument("--max-per-answer", type=int, default=0)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    events, seen = [], set()
    for path in a.events:
        # La semilla se infiere del cfg.toml hermano (si existe).
        seed_file = None
        cfg_sibling = os.path.join(os.path.dirname(path), "cfg.toml")
        if os.path.exists(cfg_sibling):
            import re
            m = re.search(r"^\s*seed\s*=\s*(\d+)", open(cfg_sibling, encoding="utf-8").read(), re.M)
            if m:
                seed_file = int(m.group(1))
        for e in json.load(open(path, encoding="utf-8")):
            eid = e.get("event_id")
            if eid and eid in seen:
                continue
            if eid:
                seen.add(eid)
            if seed_file is not None:
                e["_seed"] = seed_file
            events.append(e)
    rows = generate(
        events, a.limit, min_factors=a.min_factors, choice_mode=a.choice_mode,
        require_tick_capture=not a.allow_reconstructed,
        max_per_answer=a.max_per_answer, seed=a.seed, variants=a.variants,
    )
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(canon(r) + "\n")
    print("preguntas:", len(rows), "de", len(events), "eventos",
          "| modo:", a.choice_mode, "| variantes:", a.variants, "| min_factors:", a.min_factors)
    if rows:
        print("ejemplo:", canon(rows[0])[:700])
        src = {}
        ans = {}
        for r in rows:
            s = r["ground_truth"]["weights"].get("source", "?")
            src[s] = src.get(s, 0) + 1
            ans[r["answer"]] = ans.get(r["answer"], 0) + 1
        print("procedencia de ground truth:", src)
        print("distribución de respuestas:", dict(sorted(ans.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
