"""Verify the frontier leaderboard runner config, dry-run plan, key gating and real results."""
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
assert {"gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "qwen3.8-27b", "gpt-oss-120b", "gpt-oss-20b"} <= names, names
labels = {m["label"] for m in CFG["models"]}
for lab in ("Gemini 3.5 Flash Lite", "Gemini 3.1 Flash Lite", "Qwen3.8 27B", "GPT-OSS 120B", "GPT-OSS 20B"):
    assert any(lab in x for x in labels), lab
assert CFG["benchmark"] == "causal_bench_v3_1_500.jsonl"
assert CFG["v3_benchmark"] == "causal_bench_v3_500.jsonl"
assert CFG["v2_2_benchmark"] == "causal_bench_v2_2_500.jsonl"
assert CFG["legacy_pilot_benchmark"] == "causal_bench_v2_500.jsonl"
assert CFG["v2_1_benchmark"] == "causal_bench_v2_1_500.jsonl"
assert CFG["bench_sha256"] == "17fd77455e6246cfce25727be164917d997ade4f393dcecdb4ed0431798e2769"
assert CFG["v3_bench_sha256"] == "52128cbd65989c7112d7a801375d237438230fd9577ebe66984703eed891ff1f"
orig = {m["name"] for m in CFG.get("requested_original_models", [])}
assert {"gemini-2.5-pro", "gemini-2.5-flash", "deepseek-r1", "qwen-qwq-32b", "llama-3.3-70b"} <= orig
for m in CFG["models"]:
    assert m["options"] and all(o["provider"] in ("gemini", "groq", "openrouter") for o in m["options"])
    assert all(o["env"] in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY") for o in m["options"])
    assert int(m.get("per_level") or 0) > 0, m["name"]
assert next(m for m in CFG["models"] if m["name"] == "gemini-3.5-flash-lite")["per_level"] == 34
assert next(m for m in CFG["models"] if m["name"] == "gemini-3.1-flash-lite")["per_level"] == 34
assert next(m for m in CFG["models"] if m["name"] == "qwen3.8-27b")["per_level"] == 10
assert next(m for m in CFG["models"] if m["name"] == "gpt-oss-120b")["per_level"] == 10
assert next(m for m in CFG["models"] if m["name"] == "gpt-oss-20b")["per_level"] == 10

tmp = Path(tempfile.mkdtemp(prefix="nexus_frontier_test_"))
plan = tmp / "plan.json"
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
assert r.returncode == 0 and "gemini-3.5-flash-lite" in r.stdout and "blocked_missing_key" in r.stdout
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
assert len(ready) == 3 and all(x["chosen"]["provider"] == "groq" for x in ready)
assert all(x["command"] and "--run" in x["command"] and "--resume" in x["command"]
           and "--per-level" in x["command"] and "causal_bench_v3_1_500.jsonl" in " ".join(x["command"]) for x in ready)
# Committed plan records the real run and its honest limits.
committed = json.loads((B / "frontier_run_plan.json").read_text(encoding="utf-8"))
assert committed["status"] == "ran_pilot_subsets"
assert len(committed["models_run"]) == 4
assert any(x["name"] == "gpt-oss-20b" and x["completed_items"] == 46 for x in committed["models_failed_or_excluded"])
assert len(committed["original_requested_models_status"]) == 5
# Real leaderboard contains four models with pilot N and trace roots (never faked; no mock).
lb = json.loads((B / "leaderboard.json").read_text(encoding="utf-8"))
mods = lb["v2"]["modelos"]
assert len(mods) == 4
by_model = {m["model"]: m for m in mods}
assert by_model["gemini-3.1-flash-lite"]["total"]["n"] == 170
assert by_model["gemini-3.5-flash-lite"]["total"]["n"] == 170
assert by_model["qwen/qwen3.8-27b"]["total"]["n"] == 50
assert by_model["openai/gpt-oss-120b"]["total"]["n"] == 50
for m in mods:
    assert m["n_trazas"] == m["total"]["n"] and len(m["traces_sha256_root"]) == 64
    assert 0.0 <= m["score_bruto"] <= 1.0
assert not any(m.get("provider") == "mock" for m in mods)
# v2.2 and v2.1 are first-class sections with no fabricated models.
assert "v2_1" in lb and "v2_2" in lb and "v3" in lb, "leaderboard.json must contain v2_1, v2_2 and v3 sections"
assert lb["v2_1"]["benchmark"] == "causal_bench_v2_1_500.jsonl"
assert lb["v2_1"]["bench_sha256"] == CFG["v2_1_bench_sha256"]
assert lb["v2_1"]["modelos"] == []
assert lb["v2_2"]["benchmark"] == "causal_bench_v2_2_500.jsonl"
assert lb["v2_2"]["bench_sha256"] == CFG["v2_2_bench_sha256"]
assert lb["v3"]["benchmark"] == "causal_bench_v3_500.jsonl"
assert lb["v3"]["bench_sha256"] == CFG["v3_bench_sha256"]
for sec, prefix in (("v3_1", ""), ("v3_1_en", "v3_1_en_")):
    assert lb[sec]["benchmark"] == CFG[prefix + "benchmark"] and lb[sec]["bench_sha256"] == CFG[prefix + "bench_sha256"]
    assert lb[sec]["modelos"] == [], "the runs on v3.1 so far are local tests: benchmark/local_models_report.json"
    assert (B / ("LEADERBOARD_%s.md" % sec.upper())).exists()
assert lb["v3"]["modelos"] == [], "v3 leaderboard must stay empty until real model runs exist"
assert (B / "LEADERBOARD_V2_1.md").exists() and (B / "LEADERBOARD_V2_2.md").exists() and (B / "LEADERBOARD_V3.md").exists()
# Real v2.2 pilot (2026-12-21): 4 models, same pilot sizes; gpt-oss-20b failed HTTP 400.
mods22 = lb["v2_2"]["modelos"]
assert len(mods22) == 4
by22 = {m["model"]: m for m in mods22}
assert by22["gemini-3.1-flash-lite"]["total"]["n"] == 170
assert by22["gemini-3.5-flash-lite"]["total"]["n"] == 170
assert by22["qwen/qwen3.8-27b"]["total"]["n"] == 50
assert by22["openai/gpt-oss-120b"]["total"]["n"] == 50
for m in mods22:
    assert m["n_trazas"] == m["total"]["n"] and len(m["traces_sha256_root"]) == 64
assert abs(by22["gemini-3.1-flash-lite"]["raw_score"] - 0.6118) < 1e-9
assert abs(by22["qwen/qwen3.8-27b"]["canary_accuracy"] - 0.5714) < 1e-9
plan22 = json.loads((B / "frontier_run_plan_v22.json").read_text(encoding="utf-8"))
assert plan22["status"] == "ran"
res22 = {r["name"]: r["status"] for r in plan22["results"]}
assert res22 == {"gemini-3.5-flash-lite": "ok", "gemini-3.1-flash-lite": "ok", "qwen3.8-27b": "ok",
                 "gpt-oss-120b": "ok", "gpt-oss-20b": "failed"}
assert (B / "traces" / "public_pilot_2026-12-21").exists()
# Canary curve reflects the v2.2 pilot (3 negative drops + 1 small-N positive).
curve = json.loads((B / "canary_curve.json").read_text(encoding="utf-8"))
assert curve["status"] == "ok" and curve["n_models"] == 4 and curve["section"] == "v2_2"
assert all(m["traces_loaded"] and m["per_level"] for m in curve["models"])
assert sum(1 for m in curve["models"] if m["canary_drop"] < 0) == 3
assert any(m["model"] == "qwen/qwen3.8-27b" and m["canary_drop"] > 0 for m in curve["models"])
md = (B / "CANARY_CURVE.md").read_text(encoding="utf-8")
assert "PENDING" not in md and "Canary drop" in md and "Per-level" in md
svg = (ROOT / "docs" / "assets" / "canary_curve.svg").read_text(encoding="utf-8")
assert svg.lstrip().startswith("<svg") and "drop" in svg
print("FRONTIER RUNNER: PASS", {"presets": sorted(names), "run": committed["status"],
                                 "models": [m["model"] for m in mods], "n": [m["total"]["n"] for m in mods]})
