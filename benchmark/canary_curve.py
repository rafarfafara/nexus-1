"""Canary integrity curve for NEXUS-CausalBench v2.

Reads verified leaderboard entries and, when trace files are available, computes
per-level accuracy on renamed-label canary items vs non-canary items. The curve
is an integrity diagnostic (does accuracy drop when labels are permuted?), not a
scientific correction of capability.

If no model has been evaluated yet, it writes an explicit PENDING state and a
placeholder SVG. It never fabricates a model curve.

Usage:
  python benchmark/canary_curve.py --write
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
LEADERBOARD = BENCH / "leaderboard.json"
TRACES_DIR = BENCH / "traces"
SUBMISSIONS = ROOT / "leaderboard" / "submissions"
JSON_OUT = BENCH / "canary_curve.json"
MD_OUT = BENCH / "CANARY_CURVE.md"
sys.path.insert(0, str(BENCH))
from run_evals import canary_drop  # noqa: E402
SVG_OUT = ROOT / "docs" / "assets" / "canary_curve.svg"


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _load_traces_for(root: str) -> list[dict]:
    """Traces of a leaderboard row, found by content: the same model has several pilots."""
    if not root:
        return []
    for p in sorted(TRACES_DIR.rglob("*.jsonl")) + sorted(SUBMISSIONS.rglob("*.jsonl")):
        try:
            rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        except ValueError:
            continue
        if rows and all(isinstance(r, dict) for r in rows) and sha256_rows(rows) == root:
            return rows
    return []


def sha256_rows(rows: list[dict]) -> str:
    return _sha256_text("".join(sorted(str(r.get("trace_sha256", "")) for r in rows)))


def _acc(rows):
    n = len(rows)
    c = sum(1 for r in rows if r.get("correct"))
    return {"n": n, "correct": c, "accuracy": round(c / n, 4) if n else None}


def compute_curve(lb_path: Path = LEADERBOARD, section: str | None = None) -> dict:
    lb = json.loads(Path(lb_path).read_text(encoding="utf-8"))
    if section in (None, "auto", ""):
        # Prefer the newest section that has models; otherwise keep the v2.0 pilot.
        if (lb.get("v3_1") or {}).get("modelos"):
            section = "v3_1"
        elif (lb.get("v3_1_en") or {}).get("modelos"):
            section = "v3_1_en"
        elif (lb.get("v3") or {}).get("modelos"):
            section = "v3"
        elif (lb.get("v2_2") or {}).get("modelos"):
            section = "v2_2"
        elif (lb.get("v2_1") or {}).get("modelos"):
            section = "v2_1"
        else:
            section = "v2"
    v2 = lb.get(section) or {}
    entries = v2.get("modelos") or []
    models = []
    for m in entries:
        provider, model = str(m.get("provider", "")), str(m.get("model", ""))
        raw = float(m.get("score_bruto", 0.0))
        can = m.get("canary") or {}
        can_acc = can.get("accuracy", m.get("canary_accuracy", m.get("score_ajustado_canaries")))
        total = m.get("total") or {"n": 500}
        n = int(total.get("n") or 500)
        n_can = int(can.get("n") or 75)
        can_correct = int(can.get("correct") or round(float(can_acc or 0.0) * n_can))
        total_correct = int(round(raw * n))
        non_n = max(1, n - n_can)
        non_correct = max(0, total_correct - can_correct)
        non_acc = round(non_correct / non_n, 4)
        can_acc_f = round(float(can_acc or 0.0), 4)
        drop = canary_drop({"n": n_can, "correct": can_correct}, {"n": n - n_can, "correct": non_correct})
        rec = {
            "provider": provider, "model": model, "raw_score": round(raw, 4),
            "n": n, "canary_n": n_can, "canary_correct": can_correct, "non_canary_n": non_n,
            "non_canary_correct": non_correct,
            "canary_accuracy": can_acc_f, "non_canary_accuracy": non_acc,
            "canary_drop": round(can_acc_f - non_acc, 4),
            "canary_drop_ci95": (drop or {}).get("ci95"),
            "distinguishable": (drop or {}).get("distinguishable"),
            "traces_sha256_root": m.get("traces_sha256_root", ""),
            "per_level": None,
        }
        traces = _load_traces_for(m.get("traces_sha256_root", ""))
        if traces:
            per = {}
            for lvl in range(1, 6):
                rs = [t for t in traces if int(t.get("nivel", 0)) == lvl]
                c = [t for t in rs if t.get("is_canary")]
                nc = [t for t in rs if not t.get("is_canary")]
                a_c, a_nc = _acc(c), _acc(nc)
                per[str(lvl)] = {"canary": a_c["accuracy"], "non_canary": a_nc["accuracy"],
                                 "drop": round((a_c["accuracy"] or 0.0) - (a_nc["accuracy"] or 0.0), 4),
                                 "distinguishable": bool((canary_drop(a_c, a_nc) or {}).get("distinguishable")),
                                 "n_canary": a_c["n"], "n_non_canary": a_nc["n"]}
            rec["per_level"] = per
            rec["traces_loaded"] = True
        else:
            rec["traces_loaded"] = False
        models.append(rec)
    models.sort(key=lambda x: (-x["n"], -x["raw_score"], x["provider"], x["model"]))
    return {"section": section, "benchmark": v2.get("benchmark"), "bench_sha256": v2.get("bench_sha256"),
            "note": ("Canary = integrity check on renamed-label items; drop = canary accuracy minus "
                     "non-canary accuracy on the evaluated public dev set (N=170/50 pilot subsets or N=500 full). Brackets: 95% interval; a drop whose interval contains 0 (ns) is compatible with sampling noise. Not a scientific capability correction."),
            "status": "ok" if models else "pending_api_keys", "n_models": len(models), "models": models}


def render_svg(curve: dict) -> str:
    W, H = 920, 340
    models = curve.get("models") or []
    if not models:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="Canary curve pending">'
            '<rect width="100%%" height="100%%" fill="#0b1020"/>'
            '<text x="24" y="42" fill="#e6edf7" font-family="monospace" font-size="16">Canary integrity curve - pending real model evaluations</text>'
            '<text x="24" y="74" fill="#93a4c3" font-family="monospace" font-size="12">No LLM was called: the repository has no API keys. The plot will show canary vs non-canary accuracy</text>'
            '<text x="24" y="96" fill="#93a4c3" font-family="monospace" font-size="12">for Gemini 2.5 Pro/Flash, DeepSeek-R1, Qwen QwQ-32B and Llama 3.3 70B once keys are provided.</text>'
            '<text x="24" y="130" fill="#f6ad55" font-family="monospace" font-size="12">Run: python benchmark/run_leaderboard.py --run --provider gemini --model gemini-2.5-flash</text>'
            '<text x="24" y="152" fill="#f6ad55" font-family="monospace" font-size="12">Then: python benchmark/canary_curve.py --write</text>'
            '<line x1="24" y1="190" x2="896" y2="190" stroke="#24304a"/>'
            '<line x1="24" y1="280" x2="896" y2="280" stroke="#24304a"/>'
            '<text x="24" y="320" fill="#93a4c3" font-family="monospace" font-size="11">No fabricated data. 500 public dev items, 75 canaries, 15 per level; chance = 25%%.</text>'
            '</svg>' % (W, H)
        )
    ml, mr, mt, mb = 54, 18, 30, 90
    x0, y0, w, h = ml, mt, W - ml - mr, H - mt - mb
    n = len(models)
    gw = w / max(1, n)
    bw = min(46.0, gw * 0.28)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="Canary integrity curve">' % (W, H),
             '<rect width="100%" height="100%" fill="#0b1020"/>',
             '<text x="24" y="20" fill="#e6edf7" font-family="monospace" font-size="13">Canary integrity curve: canary vs non-canary accuracy (public dev; ns = drop compatible with noise)</text>']
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        y = y0 + h * (1 - v)
        parts.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#24304a"/>' % (x0, x0 + w, y, y))
        parts.append('<text x="%d" y="%.1f" fill="#93a4c3" font-family="monospace" font-size="10" text-anchor="end">%.0f%%</text>' % (x0 - 6, y + 4, v * 100))
    for i, m in enumerate(models):
        cx = x0 + gw * (i + 0.5)
        for j, (val, col) in enumerate(((m["canary_accuracy"], "#f6ad55"), (m["non_canary_accuracy"], "#4fd1c5"))):
            bh = h * max(0.0, min(1.0, float(val)))
            bx = cx - bw - 2 + j * (bw + 4)
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="%s"/>' % (bx, y0 + h - bh, bw, bh, col))
            parts.append('<text x="%.1f" y="%.1f" fill="#e6edf7" font-family="monospace" font-size="9" text-anchor="middle">%.2f</text>' % (bx + bw / 2, y0 + h - bh - 4, float(val)))
        label = (m["model"][:18] + ("..." if len(m["model"]) > 18 else ""))
        parts.append('<text x="%.1f" y="%.1f" fill="#e6edf7" font-family="monospace" font-size="10" text-anchor="middle">%s</text>' % (cx, y0 + h + 16, label))
        parts.append('<text x="%.1f" y="%.1f" fill="#93a4c3" font-family="monospace" font-size="9" text-anchor="middle">N=%d, drop %+.2f%s</text>' % (
            cx, y0 + h + 32, m["n"], m["canary_drop"], "" if m["distinguishable"] else " (ns)"))
    parts.append('<rect x="24" y="%d" width="10" height="10" fill="#f6ad55"/><text x="40" y="%d" fill="#93a4c3" font-family="monospace" font-size="10">canary (renamed labels)</text>' % (H - 22, H - 13))
    parts.append('<rect x="250" y="%d" width="10" height="10" fill="#4fd1c5"/><text x="266" y="%d" fill="#93a4c3" font-family="monospace" font-size="10">non-canary</text>' % (H - 22, H - 13))
    parts.append('</svg>')
    return "".join(parts)


def render_md(curve: dict) -> str:
    lines = ["# NEXUS-CausalBench — Canary integrity curve", "",
             "Generated by `benchmark/canary_curve.py`. " + curve["note"], ""]
    if not curve["models"]:
        lines += ["**Status: PENDING real model evaluations.** No LLM was called (no API keys were available).",
                  "", "Planned first curve (open/free models): Gemini 2.5 Pro, Gemini 2.5 Flash, DeepSeek-R1, Qwen QwQ-32B, Llama 3.3 70B.",
                  "", "Run `python benchmark/run_leaderboard.py --run --provider <provider> --model <model>` and then `python benchmark/canary_curve.py --write`.", ""]
        return "\n".join(lines)
    lines += ["| Model | Provider | N | Raw score | Canary accuracy | Non-canary accuracy | Canary drop | Traces |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for m in curve["models"]:
        ci = m["canary_drop_ci95"]
        drop = "%+.3f" % m["canary_drop"] + (" [%+.2f, %+.2f]%s" % (*ci, "" if m["distinguishable"] else " ns") if ci else "")
        lines.append("| %s | %s | %d | %.3f | %.3f (n=%d) | %.3f | %s | %s |" % (
            m["model"], m["provider"], m["n"], m["raw_score"], m["canary_accuracy"], m["canary_n"],
            m["non_canary_accuracy"], drop, "yes" if m["traces_loaded"] else "no"))
    with_levels = [m for m in curve["models"] if m.get("per_level")]
    if with_levels:
        lines += ["", "## Per-level canary vs non-canary accuracy", "",
                  "The pilots have only 1 to 7 canaries per cell. `*` marks drops whose 95% interval excludes 0, "
                  "without correcting for the number of comparisons.", "",
                  "| Model | Level | Canary | Non-canary | Drop |", "|---|---:|---:|---:|---:|"]
        for m in with_levels:
            for lvl in range(1, 6):
                p = m["per_level"][str(lvl)]
                lines.append("| %s | %d | %s | %s | %+.3f%s |" % (
                    m["model"], lvl, "%.3f" % p["canary"] if p["canary"] is not None else "-",
                    "%.3f" % p["non_canary"] if p["non_canary"] is not None else "-", p["drop"],
                    " *" if p["distinguishable"] else ""))
    lines += ["", "Canary accuracy is an integrity check (renamed labels), not a scientific capability correction.", ""]
    return "\n".join(lines)


def write_outputs(lb_path: Path = LEADERBOARD, md_path: Path | None = None,
                  json_out: Path = JSON_OUT, md_out: Path = MD_OUT, svg_out: Path = SVG_OUT,
                  section: str | None = None) -> dict:
    curve = compute_curve(Path(lb_path), section=section)
    Path(json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(json_out).write_text(json.dumps(curve, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path(md_out).write_text(render_md(curve) + "\n", encoding="utf-8")
    if svg_out is not None:
        Path(svg_out).parent.mkdir(parents=True, exist_ok=True)
        Path(svg_out).write_text(render_svg(curve), encoding="utf-8")
    return curve


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--leaderboard", default=str(LEADERBOARD))
    ap.add_argument("--section", default="auto", choices=["auto", "v2", "v2_1", "v2_2", "v3", "v3_1", "v3_1_en"],
                    help="leaderboard.json section (auto: v3_1, then v3, then v2_2, then v2_1 if they have models, else v2 legacy pilot)")
    ap.add_argument("--json-out", default=str(JSON_OUT))
    ap.add_argument("--md-out", default=str(MD_OUT))
    ap.add_argument("--svg-out", default=str(SVG_OUT))
    a = ap.parse_args()
    curve = compute_curve(Path(a.leaderboard), section=a.section)
    print("CANARY CURVE:", curve["status"], "| section:", curve.get("section"), "| models:", curve["n_models"])
    for m in curve["models"]:
        print("  %-28s raw=%.3f canary=%.3f non_canary=%.3f drop=%+.3f traces=%s" % (
            m["model"], m["raw_score"], m["canary_accuracy"], m["non_canary_accuracy"], m["canary_drop"], m["traces_loaded"]))
    if a.write:
        curve = write_outputs(Path(a.leaderboard), None, Path(a.json_out), Path(a.md_out), Path(a.svg_out),
                              section=a.section)
        print("[canary] wrote", a.json_out, "|", a.md_out, "|", a.svg_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
