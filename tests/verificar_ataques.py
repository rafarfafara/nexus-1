"""Verify external-audit fixes: v2.1 option symmetry, N3 abstention witnesses, answer-masked overlap."""
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
sys.path.insert(0, str(ROOT / "codigo"))
import build_full_bench as bfb  # noqa: E402
import audit_shortcuts as audit  # noqa: E402
import export_splits as es  # noqa: E402

rows = audit.load("causal_bench_v2_1_500.jsonl")
assert len(rows) == 500 and len({r["id"] for r in rows}) == 500
assert len({r["item_sha256"] for r in rows}) == 500
for r in rows:
    err = bfb.validate_item_v2(r)
    assert err is None, (r["id"], err)
    base = {k: v for k, v in r.items() if k != "item_sha256"}
    assert hashlib.sha256(audit.canon(base).encode("utf-8")).hexdigest() == r["item_sha256"], r["id"]
by = {lvl: [r for r in rows if int(r["nivel"]) == lvl] for lvl in range(1, 6)}
for lvl, rs in by.items():
    assert len(rs) == 100, (lvl, len(rs))
    letters = collections.Counter(r["answer_letter"] for r in rs)
    assert all(letters.get(L, 0) == 25 for L in "ABCD"), (lvl, letters)
    causes = collections.Counter(r["ground_truth"]["cause"] for r in rs)
    assert len(causes) == 4 and all(v == 25 for v in causes.values()), (lvl, causes)
    assert sum(1 for r in rs if r["is_canary"]) == 15, lvl
    for r in rs:
        assert len(r["choices"]) == 4 and len(set(r["choices"])) == 4
        assert r["answer"] in r["choices"]
        assert r["choices"]["ABCD".index(r["answer_letter"])] == r["answer"]

rep = audit.build_report()
# v2.0 legacy reproduces the external audit's 100/100 option-only shortcut.
assert rep["v2_0_legacy"]["l4_option_only"]["old_repeated_year_most_strategy"]["accuracy"] == 1.0
# v2.1 corrected Level 4: every option-only heuristic is at/near chance (no cue).
l4 = rep["v2_1_corrected"]["l4_option_only"]
assert max(v["accuracy"] for v in l4.values()) <= 0.30, l4
assert l4["old_repeated_year_most_strategy"]["accuracy"] <= 0.30
assert l4["no_event_option"]["accuracy"] <= 0.30
# Structural guarantees for Level 4 v2.1.
for r in by[4]:
    gt = r["ground_truth"]
    assert gt.get("option_design") == "v2.1_balanced_no_option_cue"
    nod = [c for c in r["choices"] if audit.parse_option(c) is None]
    assert len(nod) == 1 and (nod[0].endswith("none") or "estrategia_" in nod[0] or "ausencia_" in nod[0])
    dated = [audit.parse_option(c) for c in r["choices"] if audit.parse_option(c)]
    assert len(dated) == 3 and len({p[0] for p in dated}) == 3, (r["id"], r["choices"])
    if gt["cause"] == "negative":
        assert r["answer"] == nod[0]
    else:
        assert r["answer"] != nod[0]

# v2.1 Level 3: explicit non-identifiability option + verified witness pairs.
amb = rep["v2_1_corrected"]["l3_ambiguity"]
assert amb["n"] == 100 and amb["invalid"] == 0
assert amb["ambiguous_not_identifiable"] == 16 and amb["ambiguity_rate"] == 0.16
assert amb["no_info_answers"] == 16
for r in by[3]:
    assert set(r["choices"]) == {"escenario_1", "escenario_2", "escenario_3", "no_alcanza_la_informacion"}
    assert "no_alcanza_la_informacion" not in r["prompt"].split("\n\nOpciones:")[0], "answer token must not leak into narrative"
    gt = r["ground_truth"]
    if gt["identifiable"]:
        assert r["answer"] == gt["winner"] and gt.get("ambiguity_witness") is None
    else:
        assert r["answer"] == "no_alcanza_la_informacion" and gt.get("ambiguity_witness")
# Answer-masked copies: same questions as public dev, NOT held-out.
for stem in ("causal_bench_v2_500", "causal_bench_v2_1_500"):
    dev = audit.load(stem + ".jsonl")
    masked = audit.load(stem + "_answer_masked.jsonl")
    o = audit.masked_overlap_report(dev, masked)
    assert o["same_ids"] and o["same_prompts"] and o["same_choices"] and not o["is_held_out"]
    assert all("answer" not in r and "ground_truth" not in r for r in masked)
# Fresh private exam from the fixed generator is disjoint from public v2.0.
import subprocess, tempfile
tmp = Path(tempfile.mkdtemp(prefix="nexus_attack_private_"))
out, repj = tmp / "priv.jsonl", tmp / "priv.json"
r = subprocess.run([sys.executable, str(B / "generar_split_privado.py"), "--allow-weak-seed", "--secret-seed", "20261220",
                    "--out", str(out), "--report", str(repj), "--assert-fresh"], cwd=str(ROOT),
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "frescura verificada" in r.stdout, (r.returncode, r.stdout[-500:], r.stderr[-500:])
priv = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(priv) == 500 and not ({x["id"] for x in priv} & {x["id"] for x in audit.load("causal_bench_v2_500.jsonl")})
# Private exam inherits the fixed Level 4 and Level 3 designs.
assert all(r["ground_truth"].get("option_design") == "v2.1_balanced_no_option_cue" for r in priv if int(r["nivel"]) == 4)
assert all("no_alcanza_la_informacion" in r["choices"] for r in priv if int(r["nivel"]) == 3)
print("EXTERNAL AUDIT FIXES v2.1: PASS", {
    "v20_old_shortcut": 1.0,
    "v21_max_option_only": max(v["accuracy"] for v in l4.values()),
    "v21_l3_ambiguous_abstention": amb["ambiguous_not_identifiable"],
    "v21_l3_ambiguity_rate": amb["ambiguity_rate"],
    "answer_masked_overlap": "same questions as dev; NOT held-out",
    "fresh_private_exam_items": len(priv)})
