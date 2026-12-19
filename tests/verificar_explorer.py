"""Verifica docs/index.html autocontenido y sus datos reales embebidos."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
assert len(html.encode("utf-8")) < 200_000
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
print("EXPLORER HTML: PASS", {"bytes": len(html.encode("utf-8")), "samples": len(samples),
                              "meta_mutations": len(data["meta_mutations"])})
