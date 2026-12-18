"""Mide años/s del motor Python sobre una corrida acotada (evidencia del hito 10)."""
import os, sys, time, subprocess, shutil, json

CODE = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo\codigo"
PY = r"C:\Users\29647\AppData\Roaming\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"
CFG = os.path.join(CODE, "tests", "config_smoke_v3_999.toml")
TMP = r"C:\Users\29647\AppData\Local\Temp\opencode\bench10"
os.makedirs(TMP, exist_ok=True)
OUT = os.path.join(TMP, "out")
if os.path.isdir(OUT): shutil.rmtree(OUT)

original = open(CFG, encoding="utf-8").read()
cfg = original.replace(
    'save_dir       = "C:/Users/29647/AppData/Local/Temp/opencode/smoke_v3_999"',
    'save_dir       = "%s"' % OUT.replace("\\", "/"),
)
cfg_path = os.path.join(TMP, "cfg.toml")
with open(cfg_path, "w", encoding="utf-8") as f: f.write(cfg)

STOP = 100000
env = dict(os.environ); env["PYTHONHASHSEED"]="0"; env["PYTHONIOENCODING"]="utf-8"
t0 = time.perf_counter()
r = subprocess.run([PY, "scripts/sim_runner.py", cfg_path, "--budget", "300", "--stop-at", str(STOP)],
                   cwd=CODE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
elapsed = time.perf_counter() - t0
ev = json.load(open(os.path.join(OUT, "events.json"), encoding="utf-8")) if os.path.exists(os.path.join(OUT,"events.json")) else []
res = {"stop_at": STOP, "segundos": round(elapsed,2), "anios_por_segundo": round(STOP/elapsed,1),
       "eventos": len(ev), "exit": r.returncode}
print(json.dumps(res, indent=2))
with open(os.path.join(TMP, "resultado.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2)
