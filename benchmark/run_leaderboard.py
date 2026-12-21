"""NEXUS-CausalBench leaderboard runner (open/free models).

Presets (benchmark/frontier_models.json) now target corrected v2.2 public dev
(`causal_bench_v2_2_500.jsonl`; written to leaderboard.json section `v2_2`).
The 2026-12-19 v2.0 pilot remains frozen in section `v2` and v2.1 (superseded
Level-5 token leak) in `v2_1`. The runner is explicit about keys: without a
provider key it only emits a plan and never fabricates a model score.

Usage:
  python benchmark/run_leaderboard.py --list
  python benchmark/run_leaderboard.py --dry-run
  GEMINI_API_KEY=... python benchmark/run_leaderboard.py --run
  python benchmark/run_leaderboard.py --run --only gemini-2.5-flash
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
CONFIG = BENCH / "frontier_models.json"
DEFAULT_PLAN = BENCH / "frontier_run_plan.json"
ENV_KEYS = ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY")


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def key_status(env=None) -> dict:
    env = os.environ if env is None else env
    return {k: bool(env.get(k)) for k in ENV_KEYS}


def build_plan(cfg: dict | None = None, env=None) -> dict:
    cfg = cfg or load_config()
    env = os.environ if env is None else env
    ks = key_status(env)
    rows = []
    for m in cfg["models"]:
        opts = []
        chosen = None
        for o in m["options"]:
            has = bool(env.get(o["env"]))
            opts.append({**o, "key_present": has})
            if has and chosen is None:
                chosen = o
        if chosen is None:
            status = "blocked_missing_key"
            missing = sorted({o["env"] for o in m["options"] if not env.get(o["env"])})
        else:
            status = "ready"
            missing = []
        cmd = None
        if chosen:
            traces = "benchmark/traces/eval_traces_%s_%s.jsonl" % (
                chosen["provider"], chosen["model"].replace("/", "_").replace(":", "_"))
            pl = int(m.get("per_level") or 0)
            cmd = [sys.executable, "benchmark/run_evals.py", "--run", "--provider", chosen["provider"],
                   "--model", chosen["model"], "--bench", "benchmark/" + cfg["benchmark"],
                   "--traces-out", traces]
            if pl > 0:
                cmd += ["--per-level", str(pl)]
            cmd += ["--resume"]
        rows.append({"name": m["name"], "label": m["label"], "status": status,
                     "missing_keys": missing, "chosen": chosen, "options": opts, "command": cmd,
                     "per_level": int(m.get("per_level") or 0)})
    return {"schema_version": 1, "benchmark": cfg["benchmark"], "bench_sha256": cfg["bench_sha256"],
            "keys_present": ks, "status": "ready" if any(r["status"] == "ready" for r in rows) else "blocked_no_keys",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "models": rows,
            "note": ("No API call is made by --list/--dry-run. --run executes benchmark/run_evals.py "
                     "only for presets whose provider key is present; failures are recorded, never hidden.")}


def cmd_list(plan: dict) -> None:
    print("%-18s %-28s %-8s %s" % ("preset", "label", "status", "missing keys"))
    for r in plan["models"]:
        print("%-18s %-28s %-8s %s" % (r["name"], r["label"], r["status"], ",".join(r["missing_keys"]) or "-"))
    print("keys present:", {k: ("yes" if v else "no") for k, v in plan["keys_present"].items()})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--run", action="store_true", help="requires API keys; makes external model calls")
    ap.add_argument("--only", default="", help="comma-separated preset names")
    ap.add_argument("--plan-out", default=str(DEFAULT_PLAN))
    a = ap.parse_args()
    cfg = load_config()
    plan = build_plan(cfg)
    if a.only:
        want = {x.strip() for x in a.only.split(",") if x.strip()}
        unknown = want - {r["name"] for r in plan["models"]}
        if unknown:
            raise SystemExit("unknown preset(s): %s" % ", ".join(sorted(unknown)))
        plan["models"] = [r for r in plan["models"] if r["name"] in want]
    if a.list or not (a.dry_run or a.run):
        cmd_list(plan)
        return 0
    if a.dry_run:
        Path(a.plan_out).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cmd_list(plan)
        print("[leaderboard] dry-run plan ->", a.plan_out)
        if plan["status"] != "ready":
            print("[leaderboard] BLOCKED: no API keys present (%s). Nothing was called." % ", ".join(ENV_KEYS))
        return 0
    # --run
    results = []
    ran_any = False
    for r in plan["models"]:
        if r["status"] != "ready":
            results.append({"name": r["name"], "status": "blocked_missing_key", "missing_keys": r["missing_keys"]})
            continue
        chosen = r["chosen"]
        last_err = None
        success = None
        # Try each option whose key is present, in declared order.
        for o in r["options"]:
            if not os.environ.get(o["env"]):
                continue
            traces = "benchmark/traces/eval_traces_%s_%s.jsonl" % (
                o["provider"], o["model"].replace("/", "_").replace(":", "_"))
            cmd = [sys.executable, str(BENCH / "run_evals.py"), "--run", "--provider", o["provider"],
                   "--model", o["model"], "--bench", str(BENCH / cfg["benchmark"]), "--traces-out", str(ROOT / traces)]
            if int(r.get("per_level") or 0) > 0:
                cmd += ["--per-level", str(int(r["per_level"]))]
            cmd += ["--resume"]
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            print("[leaderboard] running", r["name"], "via", o["provider"], o["model"], flush=True)
            proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            if proc.returncode == 0:
                success = {"name": r["name"], "status": "ok", "provider": o["provider"], "model": o["model"],
                           "traces": traces, "stdout_tail": proc.stdout.strip().splitlines()[-1:]}
                ran_any = True
                break
            last_err = {"provider": o["provider"], "model": o["model"], "returncode": proc.returncode,
                        "stderr_tail": proc.stderr.strip()[-500:]}
            print("[leaderboard] option failed:", o["model"], "rc=", proc.returncode, last_err["stderr_tail"][-200:])
        results.append(success or {"name": r["name"], "status": "failed", "errors": last_err})
    if ran_any:
        subprocess.run([sys.executable, str(BENCH / "canary_curve.py"), "--write"], cwd=str(ROOT))
    any_key = any(plan["keys_present"].values())
    out = {"schema_version": 1, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "status": "ran" if ran_any else ("failed" if any_key else "blocked_no_keys"), "results": results}
    plan_out = Path(a.plan_out)
    plan_out.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[leaderboard] run summary ->", plan_out)
    if not ran_any:
        print("[leaderboard] BLOCKED: no model completed (%s)." % ("keys present but all attempts failed" if any_key else "missing keys"))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
