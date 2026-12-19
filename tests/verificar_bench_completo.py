"""Verifica Tareas 1-4 + unificación causal_bench_v1.jsonl (filtro, esquema, balance)."""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load(name):
    p = B / name
    assert p.exists(), "falta %s" % name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


t1 = load("tarea1_balanceado.jsonl")
t2 = load("tarea2.jsonl")
t3 = load("tarea3.jsonl")
t4 = load("tarea4.jsonl")
allrows = load("causal_bench_v1.jsonl")
print("conteos:", {"t1": len(t1), "t2": len(t2), "t3": len(t3), "t4": len(t4), "full": len(allrows)})
assert len(allrows) == len(t1) + len(t2) + len(t3) + len(t4)
assert len({r["id"] for r in allrows}) == len(allrows)
assert len({r["item_sha256"] for r in allrows}) == len(allrows)

# Tarea 1: >=3 factores y tick_capture
for r in t1:
    gt = r["ground_truth"]
    assert len(gt["factors"]) >= 3 and len(gt["factores_semanticos"]) >= 3
    assert gt["weights"]["source"] == "tick_capture"
    assert r["answer"] in r["choices"]
print("T1 filtro >=3 factores: PASS", len(t1))

# Tarea 2: contrafactual Pearl
assert len(t2) >= 1
for r in t2:
    gt = r["ground_truth"]
    assert len(r["choices"]) == 4 and r["answer"] in r["choices"]
    assert gt["intervention"]["target"] and "delta" in gt["intervention"]
    assert "branch_a" in gt and "branch_b" in gt
    assert "history_preview" in gt and len(gt["history_preview"]) > 0
    assert r["year"] == gt["t_crit"]
    # intervención debe figurar en branch_b (observer_intervention)
    assert "observer_intervention" in gt["branch_b"]["event_types"]
print("T2 contrafactual: PASS", len(t2), "respuestas:", dict(collections.Counter(r["answer"] for r in t2)))

# Tarea 3: ventanas de 15 eventos públicos sin metadatos ocultos
HIDDEN = {"kardashev_reflexive", "power_vector", "institutional_vector", "level", "coeffs",
          "weights", "factors", "qsd", "qsd_reports", "capacities", "novelty"}
CHOICES3 = ["[0–3]", "[4–6]", "[7–8]", "[9–10]"]
assert len(t3) >= 4
for r in t3:
    gt = r["ground_truth"]
    assert r["choices"] == CHOICES3 and r["answer"] in CHOICES3
    assert gt["range"] == r["answer"]
    assert len(gt["window"]) == 15
    for ev in gt["window"]:
        assert ev["type"] != "reflex_level_advanced"
        for k in (ev.get("data") or {}):
            assert k not in HIDDEN, k
        for h in HIDDEN:
            assert h not in str(ev.get("description", ""))
    # coherencia rango con nivel
    i = gt["level"]
    exp = CHOICES3[0] if int(i) <= 3 else CHOICES3[1] if int(i) <= 6 else CHOICES3[2] if int(i) <= 8 else CHOICES3[3]
    assert exp == r["answer"]
print("T3 variables ocultas: PASS", len(t3), "distribución:", dict(collections.Counter(r["answer"] for r in t3)))

# Tarea 4: ventana antes de revelación/señal, positivos y negativos
assert len(t4) >= 4
seen_det = set()
for r in t4:
    gt = r["ground_truth"]
    assert len(r["choices"]) == 4 and r["answer"] in r["choices"]
    assert isinstance(gt["detected"], bool)
    assert gt["response"] in ("avoid", "attract", "none")
    if gt["detected"]:
        assert r["answer"] == "sí; " + gt["response"]
    else:
        assert r["answer"] == "no; none" and gt["response"] == "none"
    seen_det.add(gt["detected"])
    for ev in gt["window"]:
        assert ev["type"] not in ("reflex_revelation", "nexus_signal", "reflex_level_advanced")
        assert ev["year"] < gt["cut_year"]
assert seen_det == {True, False}, seen_det
print("T4 AI Safety: PASS", len(t4), "respuestas:", dict(collections.Counter(r["answer"] for r in t4)))

# Unificación: item_sha256 y balance global <=25%
for r in allrows:
    base = {k: v for k, v in r.items() if k != "item_sha256"}
    assert hashlib.sha256(canon(base).encode()).hexdigest() == r["item_sha256"]
    assert r["answer"] in r["choices"]
cnt = collections.Counter(r["answer"] for r in allrows)
top, n = cnt.most_common(1)[0]
share = n / len(allrows)
assert share <= 0.25, (top, n, len(allrows), share)
print("FULL BENCH: PASS | total=%d | máxima clase=%s %d/%d (%.1f%%)" % (
    len(allrows), top, n, len(allrows), share * 100))
