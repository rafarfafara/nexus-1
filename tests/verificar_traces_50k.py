"""Verify the 50,000-trace causal SFT/DPO dataset generator, manifest and files.

When the full local dataset exists (release/training/nexus_causal_50k, gitignored)
it validates all 100,000 JSONL rows and hashes. In clean CI checkouts it builds a
small deterministic sample in a temporary directory and validates the same rules.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
spec = importlib.util.spec_from_file_location("build50k", str(B / "build_causal_traces_50k.py"))
b50 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b50)
import causal_worlds as cw

MANIFEST = ROOT / "release" / "training" / "CAUSAL_50K_MANIFEST.json"
PREVIEW = ROOT / "release" / "training" / "CAUSAL_50K_PREVIEW.jsonl"
CARD = ROOT / "release" / "training" / "CAUSAL_50K_HF_CARD.md"
UPLOAD = ROOT / "scripts" / "upload_hf_causal_50k.py"
assert MANIFEST.exists() and PREVIEW.exists() and CARD.exists() and UPLOAD.exists()
m = json.loads(MANIFEST.read_text(encoding="utf-8"))
assert m["total"] == 50000 and m["requested_total"] == 50000
assert m["sources"] == {"causal_dag_event": 35025, "scm_v3_exact": 14975}, m["sources"]
real_cap = b50.real_variant_capacity()
assert real_cap == 35025, real_cap
assert b50.plan_counts(50000) == (35025, 14975)
assert sum(m["variants_causal_dag_event"].values()) == 35025
assert sum(m["templates_scm"].values()) == 14975
assert set(m["templates_scm"]) == {"confounder", "frontdoor", "mediator", "latent_confounder"}
assert set(m["families_scm"]) == {"linear", "threshold", "inhibitory", "interaction"}
assert m["scm_train_seed"] == 880123 and m["scm_split"] == "train"

# Preview (tracked): one per source/variant/template/family bucket, valid pairs.
prev = [json.loads(l) for l in PREVIEW.read_text(encoding="utf-8").splitlines() if l.strip()]
assert 12 <= len(prev) <= 24, len(prev)
for t in prev:
    b50.validate_trace(t)
assert len({t["id"] for t in prev}) == len(prev)
assert {"causal_dag_event", "scm_v3_exact"} <= {t["source"] for t in prev}
# The preview must expose both abstention and exact numeric SCM answers.
scm_prev = [t for t in prev if t["source"] == "scm_v3_exact"]
assert any(t["metadata"]["answer"] == "not point-identifiable" for t in scm_prev)
assert any(t["metadata"]["identifiable"] for t in scm_prev)

# Card declares the two configs and the true totals.
card = CARD.read_text(encoding="utf-8")
assert "config_name: sft" in card and "config_name: dpo" in card
assert "50,000" in card and "35,025" in card and "14,975" in card
assert "path: sft.jsonl" in card and "path: dpo.jsonl" in card

SRC = ROOT / "release" / "training" / "nexus_causal_50k"
full = (SRC / "sft.jsonl").exists() and (SRC / "dpo.jsonl").exists()
if full:
    for key in ("sft", "dpo"):
        info = m["files"][key]
        p = SRC / info["file"]
        assert p.stat().st_size == info["bytes"], key
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == info["sha256"], (key, h[:16], info["sha256"][:16])
    sft = [json.loads(l) for l in (SRC / "sft.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    dpo = [json.loads(l) for l in (SRC / "dpo.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(sft) == 50000 and len(dpo) == 50000
    assert len({r["id"] for r in sft}) == 50000
    srcs = Counter()
    checked_scm = 0
    for i, (s, d) in enumerate(zip(sft, dpo)):
        assert s["id"] == d["id"]
        assert len(s["messages"]) == 2 and s["messages"][0]["role"] == "user" and s["messages"][1]["role"] == "assistant"
        assert s["messages"][1]["content"] == d["chosen"]
        md = d["metadata"]
        b50.validate_trace({"id": d["id"], "source": md["source"], "prompt": d["prompt"],
                            "chosen": d["chosen"], "rejected": d["rejected"], "metadata": md})
        srcs[md["source"]] += 1
        if md["source"] == "scm_v3_exact" and i % 200 == 0:
            scm = cw.build_scm(md["template"], md["family"], int(md["world_seed"]))
            te = cw.true_effects(scm)
            if md["identifiable"]:
                assert abs(float(md["answer"]) - te["ate"]) <= 1e-5, (d["id"], md["answer"], te["ate"])
            else:
                assert md["answer"] == "not point-identifiable"
            checked_scm += 1
    assert srcs == {"causal_dag_event": 35025, "scm_v3_exact": 14975}, srcs
    mode = "FULL"
else:
    tmp = Path(tempfile.mkdtemp(prefix="nexus_traces50k_"))
    r = subprocess.run([sys.executable, str(B / "build_causal_traces_50k.py"), "--total", "400",
                        "--out-dir", str(tmp), "--no-tracked"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, (r.returncode, r.stdout[-400:], r.stderr[-400:])
    man = json.loads((tmp / "manifest.json").read_text(encoding="utf-8"))
    assert man["total"] == 400 and man["sources"]["causal_dag_event"] + man["sources"]["scm_v3_exact"] == 400
    for key in ("sft", "dpo"):
        p = tmp / man["files"][key]["file"]
        assert sum(1 for _ in p.open(encoding="utf-8")) == 400
        assert hashlib.sha256(p.read_bytes()).hexdigest() == man["files"][key]["sha256"]
    checked_scm = 0
    mode = "SAMPLE"
print("CAUSAL TRACES 50K: PASS", {"mode": mode, "preview": len(prev), "scm_recomputed": checked_scm,
                                 "sft_bytes": m["files"]["sft"]["bytes"], "dpo_bytes": m["files"]["dpo"]["bytes"]})
