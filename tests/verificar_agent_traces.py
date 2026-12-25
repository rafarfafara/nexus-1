"""The published games of the local models play back the same, and the report is their summary."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import agent_envs as ae  # noqa: E402

TRACES = ROOT / "benchmark" / "traces" / "agents_2026-12-25"
report = json.loads((ROOT / "benchmark" / "agent_models_report.json").read_text(encoding="utf-8"))
games = 0
for wording in ("wording1", "wording2"):
    for path in sorted((TRACES / wording).glob("*.jsonl")):
        for i, row in enumerate(map(json.loads, path.read_text(encoding="utf-8").splitlines())):
            assert ae.replay(row, i) == (row["result"], row["log"]), (path.name, i)
            games += 1
    assert ae.summary(TRACES / wording) == report[wording], wording
assert games > 300
print("AGENT TRACES: PASS", games, "games play back the same")
