"""Doble corrida smoke con hash seeds 0 y 1, salidas separadas, comparación byte a byte."""
import os, sys, subprocess, hashlib, shutil, json

CODE = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo\codigo"
PY = r"C:\Users\29647\AppData\Roaming\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"
CFG = os.path.join(CODE, "tests", "config_smoke_v3_999.toml")
TMP = r"C:\Users\29647\AppData\Local\Temp\opencode\det_smoke"
os.makedirs(TMP, exist_ok=True)

original = open(CFG, encoding="utf-8").read()
results = {}
for seed in ("0", "1"):
    outdir = os.path.join(TMP, "out_" + seed)
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    cfg = original.replace(
        'save_dir       = "C:/Users/29647/AppData/Local/Temp/opencode/smoke_v3_999"',
        'save_dir       = "%s"' % outdir.replace("\\", "/"),
    )
    cfg_path = os.path.join(TMP, "cfg_%s.toml" % seed)
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(cfg)
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([PY, "scripts/sim_runner.py", cfg_path, "--budget", "120", "--stop-at", "1000"],
                       cwd=CODE, env=env, capture_output=True, text=True)
    print("hash seed", seed, "exit", r.returncode)
    if r.returncode != 0:
        print(r.stderr[-500:])
        sys.exit(1)
    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    results[seed] = {
        "events": sha(os.path.join(outdir, "events.json")),
        "species": sha(os.path.join(outdir, "species.json")),
        "world": sha(os.path.join(outdir, "world.json")),
    }

print(json.dumps(results, indent=2))
ok = results["0"] == results["1"]
print("DETERMINISTA:", ok)
sys.exit(0 if ok else 2)
