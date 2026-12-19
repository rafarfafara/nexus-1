"""Verifica el split de Tarea 1: filtro >=3 factores, tick_capture, respuesta única y balanceo."""
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(ROOT, "benchmark", "tarea1_balanceado.jsonl")
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
print("filas:", len(rows))
assert 100 <= len(rows) <= 250, len(rows)
ids = set()
answers = collections.Counter()
seeds = collections.Counter()
modes = collections.Counter()
for r in rows:
    assert r["tarea"] == 1 and r["split"] == "public"
    assert r["id"] not in ids, r["id"]
    ids.add(r["id"])
    gt = r["ground_truth"]
    assert gt["weights"].get("source") == "tick_capture", r["id"]
    factors = gt.get("factors") or {}
    assert len(factors) >= 3, (r["id"], factors)
    assert len(gt.get("factores_semanticos") or {}) >= 3, (r["id"], gt.get("factores_semanticos"))
    choices = r["choices"]
    assert len(choices) >= 3 and len(set(choices)) == len(choices), choices
    assert r["answer"] in choices
    if gt.get("variant") == "subset_max":
        sub = gt["subset_factors"]
        assert set(choices) == set(sub), (r["id"], choices, sub)
        assert len(sub) >= 3
        vals = {k: float(v) for k, v in sub.items()}
        best = max(vals, key=vals.get)
        assert best == r["answer"], (r["id"], best, r["answer"])
        assert sum(1 for v in vals.values() if v == vals[best]) == 1
        assert r["prompt"].find("De estas %d variables" % len(choices)) != -1
    else:
        assert r["answer"] in factors or r["answer"] in (gt.get("factores_semanticos") or {})
    # id determinista
    import hashlib
    canon = json.dumps(gt, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256((json.dumps({"prompt": r["prompt"], "choices": choices, "answer": r["answer"], "gt": gt}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()
    assert digest == r["sha256"] and r["id"] == "nexus-cb-v1-t1-" + digest[:16], r["id"]
    answers[r["answer"]] += 1
    seeds[r.get("seed")] += 1
    modes[(gt.get("choice_mode"), gt.get("variant"))] += 1
print("ids únicos:", len(ids))
print("respuestas:", dict(answers.most_common()))
print("semillas:", dict(seeds))
print("modos:", dict(modes))
top = answers.most_common(1)[0][1]
print("clase mayor:", top, "fracción:", round(top / len(rows), 3))
assert top / len(rows) <= 0.30, "split no balanceado"
deficit_share = (answers.get("deficit_alimentario", 0) + answers.get("escasez", 0)) / len(rows)
assert deficit_share <= 0.30, deficit_share
print("TAREA1 SPLIT: PASS")
