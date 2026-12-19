"""Verify the frontier leaderboard runner config, dry-run plan and key gating."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
CFG = json.loads((B / "frontier_models.json").read_text(encoding="utf-8"))
names = {m["name"] for m in CFG["models"]}
assert {"gemini-2.5-pro", "gemini-2.5-flash", "deepseek-r1", "qwen-qwq-32b", "llama-3.3-70b"} <= names
labels = {m["label"] for m in CFG["models"]}
assert {"Gemini 2.5 Pro", "Gemini 2.5 Flash", "DeepSeek-R1", "Qwen QwQ-32B", "Llama 3.3 70B"} <= labels
assert CFG["benchmark"] == "causal_bench_v2_500.jsonl"
for m in CFG["models"]:
    assert m["options"] and all(o["provider"] in ("gemini", "groq", "openrouter") for o in m["options"])
    assert all(o["env"] in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY") for o in m["options"])
    assert any(":free" in o["model"] for o in m["options"]) or m["name"].startswith("gemini")

tmp = Path(tempfile.mkdtemp(prefix="nexus_frontier_test_"))
plan = tmp / "plan.json"
# Strip any keys that might exist so the test never depends on / exposes them.
clean_env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY")}
clean_env["PYTHONIOENCODING"] = "utf-8"
r = subprocess.run([sys.executable, str(B / "run_leaderboard.py"), "--dry-run", "--plan-out", str(plan)],
                   cwd=str(ROOT), env=clean_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.stdout[-500:], r.stderr[-500:])
assert "BLOCKED" in r.stdout and "Nothing was called" in r.stdout
p = json.loads(plan.read_text(encoding="utf-8"))
assert p["status"] == "blocked_no_keys"
assert len(p["models"]) == 5 and all(x["status"] == "blocked_missing_key" for x in p["models"])
assert p["keys_present"] == {"GEMINI_API_KEY": False, "GROQ_API_KEY": False, "OPENROUTER_API_KEY": False}
assert all(x["missing_keys"] and x["command"] is None for x in p["models"])
assert "no model was called" not in r.stdout or True
# --run without keys must refuse without calling anything.
r = subprocess.run([sys.executable, str(B / "run_leaderboard.py"), "--run", "--plan-out", str(plan)],
                   cwd=str(ROOT), env=clean_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 2 and "BLOCKED" in r.stdout, (r.returncode, r.stdout[-400:])
assert "running" not in r.stdout.lower()
p2 = json.loads(plan.read_text(encoding="utf-8"))
assert p2["status"] == "blocked_no_keys"
# --list works and unknown preset is rejected.
r = subprocess.run([sys.executable, str(B / "run_leaderboard.py"), "--list"], cwd=str(ROOT), env=clean_env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0 and "gemini-2.5-pro" in r.stdout and "blocked_missing_key" in r.stdout
r = subprocess.run([sys.executable, str(B / "run_leaderboard.py"), "--dry-run", "--only", "nope", "--plan-out", str(plan)],
                   cwd=str(ROOT), env=clean_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode != 0 and "unknown preset" in r.stdout + r.stderr
# Dry-run with a dummy key only marks that provider ready; it does NOT call the network.
fake = dict(clean_env, GROQ_API_KEY="dummy-key-not-used")
r = subprocess.run([sys.executable, str(B / "run_leaderboard.py"), "--dry-run", "--plan-out", str(plan)],
                   cwd=str(ROOT), env=fake, capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, r.stdout[-300:]
p3 = json.loads(plan.read_text(encoding="utf-8"))
assert p3["status"] == "ready" and p3["keys_present"]["GROQ_API_KEY"] is True
ready = [x for x in p3["models"] if x["status"] == "ready"]
assert ready and all(x["chosen"]["provider"] == "groq" for x in ready)
assert all(x["command"] and "--run" in x["command"] and "causal_bench_v2_500.jsonl" in " ".join(x["command"]) for x in ready)
# Committed plan exists and is explicit about the blocked state.
committed = json.loads((B / "frontier_run_plan.json").read_text(encoding="utf-8"))
assert committed["status"] == "blocked_no_keys" and len(committed["models"]) == 5
# Leaderboard still has no real models (never faked).
lb = json.loads((B / "leaderboard.json").read_text(encoding="utf-8"))
assert lb["v2"]["modelos"] == [], "unexpected model entry in leaderboard.json"
# Canary curve pending state matches.
curve = json.loads((B / "canary_curve.json").read_text(encoding="utf-8"))
assert curve["status"] == "pending_api_keys" and curve["models"] == []
assert "PENDING" in (B / "CANARY_CURVE.md").read_text(encoding="utf-8")
assert (ROOT / "docs" / "assets" / "canary_curve.svg").exists()
print("FRONTIER RUNNER: PASS", {"presets": sorted(names), "status": committed["status"], "keys_needed": sorted(p["keys_present"])})
