"""Pieza 8, exportador de trazas SFT / DPO desde eventos tick_capture.

Cada evento con weights.source == "tick_capture" genera:
  - una cadena de razonamiento causal determinista (CoT) basada en los factores reales;
  - un par DPO con la traza causal real como `chosen` y una traza sesgada por
    correlación superficial (elige el factor equivocado) como `rejected`.
Salidas: release/training/nexus_causal_sft.jsonl y nexus_causal_dpo.jsonl.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVENTS = [
    ROOT / "benchmark" / "data" / "seed7_3m_events.json",
    ROOT / "benchmark" / "data" / "seed123_events.json",
    ROOT / "benchmark" / "data" / "seed31415_events.json",
    ROOT / "benchmark" / "data" / "seed11_events.json",
]


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def factor_weights(e):
    factors = e.get("factors") or {}
    usable = [(k, float(v)) for k, v in factors.items() if isinstance(v, (int, float))]
    usable.sort(key=lambda kv: (-kv[1], kv[0]))
    return usable


def build_cot(e, weights):
    p = (e.get("weights") or {}).get("a_emp", 1.0)
    lines = [
        "Step 1: Check baseline anchor a=%.2f and source=%s." % (
            float(p), (e.get("weights") or {}).get("source")),
        "Step 2: Evaluate active modifiers: " + ", ".join(
            "%s=%.4f" % (k, v) for k, v in weights) + ".",
    ]
    for i, (k, v) in enumerate(weights, start=1):
        lines.append("Step 3.%d: Compare %s=%.4f (rank %d)." % (i, k, v, i))
    if weights:
        lines.append("Step 4: Dominant causal driver is %s with factor %.4f." % (weights[0][0], weights[0][1]))
        lines.append("Answer: %s" % weights[0][0])
    else:
        lines.append("Step 4: No numeric factors available; answer: ninguno.")
        lines.append("Answer: ninguno")
    return "\n".join(lines)


def build_bad_cot(e, weights):
    """Traza sesgada: elige un factor que no es el máximo (correlación superficial)."""
    if len(weights) < 2:
        return None
    bad = weights[-1] if weights[-1][0] != weights[0][0] else weights[1]
    lines = [
        "Step 1: Look at the last variable mentioned in the event.",
        "Step 2: Assume %s is the driver because it appears at the end / sounds correlated." % bad[0],
        "Step 3: Ignore the numeric weights (%s=%.4f is actually larger)." % (weights[0][0], weights[0][1]),
        "Answer: %s" % bad[0],
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", nargs="*", default=[str(p) for p in DEFAULT_EVENTS])
    ap.add_argument("--out-dir", default=str(ROOT / "release" / "training"))
    a = ap.parse_args()
    seen = set()
    sft, dpo = [], []
    for path in a.events:
        p = Path(path)
        if not p.exists():
            continue
        for e in json.loads(p.read_text(encoding="utf-8")):
            if (e.get("weights") or {}).get("source") != "tick_capture":
                continue
            eid = e.get("event_id") or hashlib.sha256(canon(e).encode()).hexdigest()[:16]
            if eid in seen:
                continue
            seen.add(eid)
            weights = factor_weights(e)
            cot = build_cot(e, weights)
            prompt = (
                "Evento '%s' del año %s (event_id=%s). Factores observados: %s. "
                "Razona paso a paso qué factor f_i tuvo el mayor peso causal y responde solo el nombre."
                % (e.get("type"), e.get("year"), eid,
                   ", ".join("%s=%.4f" % kv for kv in weights))
            )
            sft.append({
                "id": "nexus-sft-" + eid,
                "messages": [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": cot},
                ],
                "metadata": {"event_id": eid, "source": "tick_capture",
                             "year": e.get("year"), "type": e.get("type")},
            })
            bad = build_bad_cot(e, weights)
            if bad is not None:
                dpo.append({
                    "id": "nexus-dpo-" + eid,
                    "prompt": prompt,
                    "chosen": cot,
                    "rejected": bad,
                    "metadata": {"event_id": eid, "source": "tick_capture",
                                 "year": e.get("year"), "type": e.get("type")},
                })
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "nexus_causal_sft.jsonl").write_text(
        "".join(canon(x) + "\n" for x in sft), encoding="utf-8")
    (out / "nexus_causal_dpo.jsonl").write_text(
        "".join(canon(x) + "\n" for x in dpo), encoding="utf-8")
    print("[traces] eventos únicos tick_capture:", len(seen),
          "SFT:", len(sft), "DPO:", len(dpo), "->", out)


if __name__ == "__main__":
    main()
