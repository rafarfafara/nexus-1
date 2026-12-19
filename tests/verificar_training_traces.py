"""Verifica release/training/nexus_causal_sft.jsonl y nexus_causal_dpo.jsonl."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "release" / "training"
sft = [json.loads(l) for l in (D / "nexus_causal_sft.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
dpo = [json.loads(l) for l in (D / "nexus_causal_dpo.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(sft) >= 10 and len(dpo) >= 10, (len(sft), len(dpo))
for r in sft:
    msgs = r["messages"]
    assert len(msgs) == 2 and msgs[0]["role"] == "user" and msgs[1]["role"] == "assistant"
    txt = msgs[1]["content"]
    assert "Step 1:" in txt and "Step 2:" in txt and "Answer:" in txt
    assert r["metadata"]["source"] == "tick_capture"
for r in dpo:
    assert r["chosen"] != r["rejected"]
    assert "Answer:" in r["chosen"] and "Answer:" in r["rejected"]
    assert r["metadata"]["source"] == "tick_capture"
print("TRAINING TRACES: PASS", {"sft": len(sft), "dpo": len(dpo)})
