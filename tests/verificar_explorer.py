"""Verifica docs/index.html autocontenido y sus datos reales embebidos."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
assert len(html.encode("utf-8")) < 260_000
m = re.search(r'<script id="nexus-data" type="application/json">(.*?)</script>', html, re.S)
assert m, "falta nexus-data"
data = json.loads(m.group(1).replace("<\\/", "</"))
samples = data["samples"]
assert len(samples) == 12
for t in (1, 2, 3, 4):
    assert sum(1 for s in samples if s["tarea"] == t) == 3
assert len(data["meta_mutations"]) >= 1
assert data["avoid"]["summary"]["nexus_signal_total"] >= 1
assert data["svg_speed"].lstrip().startswith("<svg") and data["svg_leaderboard"].lstrip().startswith("<svg")
assert html.count("<svg") >= 2
for tab in ("Leaderboard", "Interactive Causal Playground", "Meta-QSD"):
    assert tab in html
assert "Inspect Ground Truth" in html and "nexus-data" in html
# v2 + Stage 2 embebidos
v2 = data.get("v2_samples") or []
assert len(v2) == 15, len(v2)
for lvl in range(1, 6):
    assert sum(1 for r in v2 if r["nivel"] == lvl) == 3, lvl
    assert all(len(r["choices"]) == 4 and r["answer"] in r["choices"] for r in v2 if r["nivel"] == lvl)
assert any(r.get("is_canary") for r in v2), "falta canary v2"
l5 = [r for r in v2 if r["nivel"] == 5]
assert l5 and all(r.get("interactive") for r in l5)
assert all(r["ground_truth"].get("universe_id") and r["ground_truth"].get("hidden_base") for r in l5)
s2 = data.get("stage2") or {}
leaps = s2.get("leaps") or []
assert len(leaps) == 7, len(leaps)
assert all(3_220_000 <= l["year"] <= 4_840_000 for l in leaps)
assert s2.get("total", {}).get("institutional_novelty_emerged") == 7
# links y textos de portada
for needle in ("GitHub Repo", "Hugging Face Dataset (500 items)", "Preprint PDF",
               "Deterministic majority baseline shown below. Plug in your API key (run_evals.py) to benchmark frontier LLMs.",
               "Stage 2 · 7 spontaneous architectural leaps"):
    assert needle in html, needle
assert "sin créditos aprobados" not in html and "Leaderboard local" not in html
assert "Canary integrity curve" in html and "canaryCurve" in html
assert (data.get("svg_canary") or "").lstrip().startswith("<svg")
assert 'id="v4"' in html and 'id="wCrisis"' in html and 'id="wSeed"' in html
assert "nexus_core.wasm" in html and "Run bifurcation" in html
assert "Live WASM World" in html and "No fabricated fallback data is shown" in html
print("EXPLORER HTML: PASS", {"bytes": len(html.encode("utf-8")), "samples": len(samples),
                              "v2_samples": len(v2), "canaries_v2": sum(1 for r in v2 if r.get("is_canary")),
                              "stage2_leaps": len(leaps), "meta_mutations": len(data["meta_mutations"])})
