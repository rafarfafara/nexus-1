"""Compuerta de los hitos 11/12: flag OFF conserva el golden; flag ON da DAG al 100%."""
import os, sys, subprocess, shutil, hashlib, json, collections

REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
CODE = os.path.join(REPO, "codigo")
PY = r"C:\Users\29647\AppData\Roaming\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"
CFG = os.path.join(CODE, "tests", "config_smoke_v3_999.toml")
TMP = r"C:\Users\29647\AppData\Local\Temp\opencode\dag_v2"
os.makedirs(TMP, exist_ok=True)
original = open(CFG, encoding="utf-8").read()
EXPECTED_OFF = "88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197"


def run(name, enable):
    out = os.path.join(TMP, "out_" + name)
    if os.path.isdir(out): shutil.rmtree(out)
    cfg = original.replace(
        'save_dir       = "C:/Users/29647/AppData/Local/Temp/opencode/smoke_v3_999"',
        'save_dir       = "%s"' % out.replace("\\", "/"),
    )
    cp = os.path.join(TMP, "cfg_" + name + ".toml")
    with open(cp, "w", encoding="utf-8") as f: f.write(cfg)
    env = dict(os.environ); env["PYTHONHASHSEED"]="0"; env["PYTHONIOENCODING"]="utf-8"
    env.pop("NEXUS_CAUSAL_DAG", None)
    if enable: env["NEXUS_CAUSAL_DAG"] = "1"
    r = subprocess.run([PY, "scripts/sim_runner.py", cp, "--budget", "120", "--stop-at", "1000"],
                       cwd=CODE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ev = os.path.join(out, "events.json")
    h = hashlib.sha256(open(ev, "rb").read()).hexdigest()
    return h, json.load(open(ev, encoding="utf-8")), r.returncode


h_off, ev_off, rc_off = run("off", False)
print("flag OFF exit", rc_off, "hash", h_off, "igual al baseline:", h_off == EXPECTED_OFF)

h_on, ev_on, rc_on = run("on", True)
print("flag ON  exit", rc_on, "eventos", len(ev_on))
fields = ["event_id","parent_event_ids","equation","weights","rng_branch","factors","emerged"]
missing = sum(1 for e in ev_on if any(f not in e for f in fields))
print("eventos sin campos DAG:", missing)
src = collections.Counter(e.get("weights",{}).get("source","?") for e in ev_on)
print("procedencia de coeficientes:", dict(src))

v = subprocess.run([PY, os.path.join(REPO,"spec","validate_dag.py"), os.path.join(TMP,"out_on","events.json"),
                    "--mode","v2"], capture_output=True, text=True, errors="replace")
print("validador v2 exit", v.returncode)
print(v.stdout[-600:])

ok = (h_off == EXPECTED_OFF and rc_on == 0 and missing == 0 and v.returncode == 0)
print("COMPUERTA 11/12:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 3)
