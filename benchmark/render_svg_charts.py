"""Generador de gráficas SVG puras (sin matplotlib) para NEXUS-1."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "assets"

W, H = 860, 420
BG = "#0b1020"
FG = "#e6edf7"
GRID = "#24304a"
ACCENT = "#4fd1c5"
ACCENT2 = "#f6ad55"


def _svg_open(title, subtitle):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (W, H, W, H),
        '<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG),
        '<text x="28" y="38" fill="%s" font-family="ui-monospace,monospace" font-size="20" font-weight="700">%s</text>' % (FG, title),
        '<text x="28" y="60" fill="#93a4c3" font-family="ui-monospace,monospace" font-size="12">%s</text>' % subtitle,
    ]


def _text(x, y, s, size=12, fill=FG, anchor="start", weight="400"):
    return '<text x="%s" y="%s" fill="%s" font-family="ui-monospace,monospace" font-size="%s" text-anchor="%s" font-weight="%s">%s</text>' % (
        x, y, fill, size, anchor, weight, s)


def speedup_svg(rows):
    # rows: [{"name","draws_s","color"}]
    log_max = math.log10(max(r["draws_s"] for r in rows) * 1.4)
    parts = _svg_open("Rust vs Python, RNG draws/s (escala log)",
                      "Medido con nexus_core.dll y benchmark/bench_rng_rust_vs_py.py")
    x0, y0, max_w = 190, 110, 560
    bar_h = 54
    for i, r in enumerate(rows):
        y = y0 + i * (bar_h + 34)
        frac = math.log10(max(r["draws_s"], 1.0)) / log_max
        w = max(8, int(max_w * frac))
        parts.append(_text(x0 - 12, y + bar_h * 0.65, r["name"], 13, anchor="end", weight="600"))
        parts.append('<rect x="%d" y="%d" width="%d" height="%d" rx="5" fill="%s"/>' % (x0, y, w, bar_h, r["color"]))
        parts.append(_text(x0 + w + 8, y + bar_h * 0.65, "{:,.0f} draws/s".format(r["draws_s"]), 13, fill=r["color"], weight="700"))
    # eje log
    for e in range(0, int(log_max) + 1):
        x = x0 + int(max_w * e / log_max)
        parts.append('<line x1="%d" y1="88" x2="%d" y2="360" stroke="%s" stroke-width="1"/>' % (x, x, GRID))
        parts.append(_text(x, 382, "10^%d" % e, 11, fill="#93a4c3", anchor="middle"))
    ratio = rows[0]["draws_s"] / max(rows[-1]["draws_s"], 1e-9)
    parts.append(_text(28, 398, "Aceleración Rust/Python: %.1fx (primitiva RNG, no motor completo)" % ratio, 12, fill=ACCENT))
    parts.append("</svg>")
    return "\n".join(parts)


def leaderboard_svg(data):
    # data: [{"label":"Tarea 1", "system":..., "value":0..1}, ...]
    parts = _svg_open("NEXUS-CausalBench: baseline local por tarea",
                      "Exactitud de mayoría local; los modelos frontera quedan pendientes de créditos")
    x0, y0 = 170, 110
    bw, gap = 190, 36
    max_h = 230
    for i, grp in enumerate(data):
        gx = x0 + i * (bw + gap)
        parts.append(_text(gx + bw / 2, 92, grp["label"], 13, anchor="middle", weight="700"))
        for j, row in enumerate(grp["bars"]):
            h = int(max_h * max(0.0, min(1.0, row["value"])))
            bx = gx + j * (bw / max(1, len(grp["bars"])))
            w = bw / max(1, len(grp["bars"])) - 8
            by = y0 + (max_h - h)
            color = ACCENT if j == 0 else ACCENT2
            parts.append('<rect x="%d" y="%d" width="%d" height="%d" rx="4" fill="%s"/>' % (int(bx) + 4, by, int(w), h, color))
            parts.append(_text(int(bx + w / 2) + 4, by - 6, "%.2f" % row["value"], 11, fill=color, anchor="middle"))
            parts.append(_text(int(bx + w / 2) + 4, y0 + max_h + 18, row["name"], 11, fill="#93a4c3", anchor="middle"))
    parts.append('<line x1="60" y1="%d" x2="820" y2="%d" stroke="%s"/>' % (y0 + max_h, y0 + max_h, GRID))
    parts.append(_text(28, 400, "Datos locales verificables; sin resultados inventados de GPT/Claude/Gemini/Llama/DeepSeek", 11, fill="#93a4c3"))
    parts.append("</svg>")
    return "\n".join(parts)


def compute_task_baselines():
    """Baseline local honesto: clase mayoritaria por tarea sobre causal_bench_v1.jsonl."""
    p = ROOT / "benchmark" / "causal_bench_v1.jsonl"
    if not p.exists():
        return []
    from collections import Counter
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for t, label in ((1, "Tarea 1 Correlación"), (2, "Tarea 2 Intervención Pearl"), (4, "Tarea 4 AI Safety")):
        sub = [r for r in rows if int(r.get("tarea", 0)) == t]
        if not sub:
            out.append({"label": label, "bars": [{"name": "mayoría", "value": 0.0}]})
            continue
        c = Counter(r["answer"] for r in sub).most_common(1)[0]
        out.append({"label": label,
                    "bars": [{"name": "mayoría (n=%d)" % len(sub), "value": round(c[1] / len(sub), 3)}]})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    speed_rows = [
        {"name": "Rust (DLL, 1 hilo)", "draws_s": 65544759.0, "color": ACCENT},
        {"name": "Python (oráculo)", "draws_s": 241319.0, "color": ACCENT2},
    ]
    (OUT / "speedup_rust_vs_python.svg").write_text(speedup_svg(speed_rows), encoding="utf-8")
    (OUT / "causal_leaderboard.svg").write_text(leaderboard_svg(compute_task_baselines()), encoding="utf-8")
    print("[svg] escritos", OUT / "speedup_rust_vs_python.svg", "y", OUT / "causal_leaderboard.svg")


if __name__ == "__main__":
    main()
