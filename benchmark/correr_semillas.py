"""Orquestador de corridas largas en tramos con checkpoint reanudable.

Uso:
  python benchmark/correr_semillas.py --stage stage1 --seeds 184729,7391842 \
      --years 3000000 --base-dir %TEMP%/opencode/nocturno/stage1 \
      --chunk-seconds 600 --env NEXUS_CAUSAL_DAG=1

Cada semilla corre con `scripts/sim_runner.py --checkpoint ... --budget chunk`.
Si el proceso se corta, el checkpoint queda en disco y la próxima invocación
(o el mismo loop) reanuda desde el último tramo guardado. Al alcanzar `years`,
sim_runner exporta events.json y elimina el checkpoint (ya no hace falta).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "codigo"
TEMPLATE = CODE / "tests" / "config_sweep_v3_7.toml"
NEXUS_KEYS = (
    "NEXUS_CAUSAL_DAG", "NEXUS_POWER_VECTOR", "NEXUS_META_QSD",
    "NEXUS_POWER_RUST", "NEXUS_META_QSD_RUST",
)


def write_cfg(template: Path, seed: int, save_dir: Path, dst: Path) -> None:
    t = template.read_text(encoding="utf-8-sig")
    t = re.sub(r"(?m)^\s*seed\s*=\s*\d+", "seed = %d" % seed, t, count=1)
    t = re.sub(r'save_dir\s*=\s*"[^"]+"',
               'save_dir = "%s"' % str(save_dir).replace("\\", "/"), t)
    dst.write_text(t, encoding="utf-8", newline="\n")


def parse_last_year(log_path: Path) -> int | None:
    try:
        txt = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    yrs = re.findall(r"año\s+([0-9][0-9,]*)", txt)
    if not yrs:
        return None
    try:
        return int(yrs[-1].replace(",", ""))
    except ValueError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--seeds", required=True, help="lista separada por comas")
    ap.add_argument("--years", type=int, required=True)
    ap.add_argument("--base-dir", required=True)
    ap.add_argument("--chunk-seconds", type=int, default=600)
    ap.add_argument("--env", action="append", default=[], help="CLAVE=VALOR; repetible")
    ap.add_argument("--template", default=str(TEMPLATE))
    a = ap.parse_args()

    seeds = [int(s.strip()) for s in a.seeds.split(",") if s.strip()]
    base = Path(a.base_dir)
    base.mkdir(parents=True, exist_ok=True)
    state_path = base / "estado.json"
    state = {
        "stage": a.stage, "years": a.years, "chunk_seconds": a.chunk_seconds,
        "seeds": seeds, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
        "runs": {}, "status": "running",
    }
    if state_path.exists():
        try:
            old = json.loads(state_path.read_text(encoding="utf-8"))
            state["runs"] = old.get("runs", {})
        except Exception:
            pass

    env = dict(os.environ)
    for k in NEXUS_KEYS:
        env.pop(k, None)
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONIOENCODING"] = "utf-8"
    for item in a.env:
        if "=" in item:
            k, v = item.split("=", 1)
            env[k.strip()] = v.strip()
    print("[orquestador] stage=%s seeds=%s years=%s env=%s" % (
        a.stage, seeds, a.years,
        {k: env.get(k) for k in NEXUS_KEYS if k in env}), flush=True)

    errors = 0
    for idx, seed in enumerate(seeds, start=1):
        run_dir = base / ("seed_%d" % seed)
        run_dir.mkdir(parents=True, exist_ok=True)
        cfg_path = run_dir / "cfg.toml"
        if not cfg_path.exists():
            write_cfg(Path(a.template), seed, run_dir, cfg_path)
        events = run_dir / "events.json"
        ckpt = run_dir / "checkpoint.pkl"
        log_path = run_dir / "run.log"
        rec = state["runs"].setdefault(str(seed), {
            "seed": seed, "status": "pending", "chunks": 0,
            "started": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        if events.exists() and events.stat().st_size > 0:
            rec.update(status="done", events_bytes=events.stat().st_size,
                       progress_year=a.years)
            print("[%d/%d] seed=%d ya exportada (events.json %d B)" % (
                idx, len(seeds), seed, events.stat().st_size), flush=True)
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            continue

        rec["status"] = "running"
        rec["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        fails = 0
        while not events.exists():
            rec["chunks"] = int(rec.get("chunks", 0)) + 1
            t0 = time.time()
            with open(log_path, "a", encoding="utf-8", errors="replace") as lf:
                p = subprocess.run(
                    [sys.executable, "scripts/sim_runner.py", str(cfg_path),
                     "--checkpoint", str(ckpt), "--budget", str(a.chunk_seconds),
                     "--stop-at", str(a.years)],
                    cwd=str(CODE), env=env, stdout=lf, stderr=subprocess.STDOUT,
                )
            dt = time.time() - t0
            rec["last_exit"] = p.returncode
            rec["last_chunk_s"] = round(dt, 1)
            rec["progress_year"] = parse_last_year(log_path)
            rec["checkpoint_bytes"] = ckpt.stat().st_size if ckpt.exists() else 0
            rec["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
            if events.exists() and events.stat().st_size > 0:
                rec["status"] = "done"
                rec["events_bytes"] = events.stat().st_size
                rec["progress_year"] = a.years
                print("[%d/%d] seed=%d DONE events=%d B chunks=%d" % (
                    idx, len(seeds), seed, events.stat().st_size, rec["chunks"]),
                    flush=True)
            elif p.returncode != 0:
                fails += 1
                rec["fails"] = fails
                print("[%d/%d] seed=%d chunk rc=%s fails=%d year=%s" % (
                    idx, len(seeds), seed, p.returncode, fails, rec["progress_year"]),
                    flush=True)
                if fails >= 5:
                    rec["status"] = "error"
                    errors += 1
                    break
                time.sleep(5)
            else:
                fails = 0
                print("[%d/%d] seed=%d checkpoint año=%s ckpt=%d B chunk=%ds" % (
                    idx, len(seeds), seed, rec["progress_year"],
                    rec["checkpoint_bytes"], int(dt)), flush=True)
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    state["status"] = "done" if errors == 0 else "done_with_errors"
    state["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("[orquestador] terminado status=%s errors=%d" % (state["status"], errors),
          flush=True)
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
