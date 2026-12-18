"""Compuerta de los hitos 13/14: flag OFF intacto, novedad estructural y determinismo."""
import os, sys, subprocess, shutil, hashlib, json

REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
CODE = os.path.join(REPO, "codigo")
PY = r"C:\Users\29647\AppData\Roaming\kimi-desktop\daimon-share\daimon\runtime\python\.venv\Scripts\python.exe"
sys.path.insert(0, CODE)
from core.rng import Rng
from core import open_grammar as og

# 1) novedad estructural
assert og.novelty_is_structural(), "el renombrado cambió la novedad"

# 2) determinismo de la gramática
a = og.assemble(Rng(999).fork(salt="grammar:tick:1"), budget=4)
b = og.assemble(Rng(999).fork(salt="grammar:tick:1"), budget=4)
assert [x.structure for x in a] == [x.structure for x in b]
rate, uniq, total = og.novelty_rate(a)
print("muestra:", [x.label for x in a])
print("novedad estructural: %d/%d = %.3f" % (uniq, total, rate))

# 3) muchas ensambladuras: la tasa debe caer (vocabulario finito de 7 reglas)
r = Rng(999)
many = []
for t in range(200):
    many.extend(og.assemble(r.fork(salt="grammar:tick:%d" % t), budget=3))
rate2, uniq2, total2 = og.novelty_rate(many)
print("200 ticks: %d/%d = %.3f (tasa decreciente, no open-endedness demostrado)" % (uniq2, total2, rate2))

# 4) flag OFF conserva el hash del smoke
CFG = os.path.join(CODE, "tests", "config_smoke_v3_999.toml")
TMP = r"C:\Users\29647\AppData\Local\Temp\opencode\grammar_off"
out = os.path.join(TMP, "out")
if os.path.isdir(TMP): shutil.rmtree(TMP)
os.makedirs(TMP, exist_ok=True)
original = open(CFG, encoding="utf-8").read()
cfg = original.replace('save_dir       = "C:/Users/29647/AppData/Local/Temp/opencode/smoke_v3_999"',
                       'save_dir       = "%s"' % out.replace("\\","/"))
cp = os.path.join(TMP, "cfg.toml")
with open(cp, "w", encoding="utf-8") as f: f.write(cfg)
env = dict(os.environ); env["PYTHONHASHSEED"]="0"; env["PYTHONIOENCODING"]="utf-8"; env.pop("NEXUS_OPEN_GRAMMAR", None)
subprocess.run([PY, "scripts/sim_runner.py", cp, "--budget", "120", "--stop-at", "1000"],
               cwd=CODE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
h = hashlib.sha256(open(os.path.join(out,"events.json"),"rb").read()).hexdigest()
EXPECTED = "88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197"
print("flag OFF hash:", h, "igual:", h == EXPECTED)
sys.exit(0 if h == EXPECTED and og.novelty_is_structural() else 4)
