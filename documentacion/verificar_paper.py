"""Verifica que las cifras del paper coincidan con los datos v2 archivados.

Uso: python verificar_paper.py
No modifica nada; imprime PASS/FAIL por chequeo.
"""
import glob
import hashlib
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "barrido_8m_v2")
PAPER = os.path.join(BASE, "PAPER_NEXUS0.md")
GOLDEN = r"C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria\tests\golden_memory.json"
EXPECTED_GOLDEN = "23f15850dc7d8e32ac521c3695a1c914a0899d251dcdabc0c954755fdf801cd9"

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" · " + detail if detail else ""))
    if not ok:
        fails.append(name)

files = sorted(p for p in glob.glob(os.path.join(DATA, "events_seed_*.json"))
               if "_16M" not in os.path.basename(p))
check("14 contrafactuales de 8M", len(files) == 14, str(len(files)))

total = 0
rows = {}
for p in files:
    seed = os.path.basename(p).replace("events_seed_", "").replace(".json", "")
    ev = json.load(open(p, encoding="utf-8"))
    born = [e["year"] for e in ev if e.get("type") == "civilization_born"]
    ref = [e.get("data", {}).get("level", 0) or 0 for e in ev
           if e.get("type") == "reflex_level_advanced"]
    rows[seed] = (len(ev), max(ref) if ref else 0,
                  min(born) / 1e6 if born else None)
    total += len(ev)

check("total 512.791 eventos", total == 512791, str(total))
check("ningun 8M alcanza XI", max(v[1] for v in rows.values()) < 11,
      str(max(v[1] for v in rows.values())))

text = open(PAPER, encoding="utf-8").read()
for seed, (n, k, first) in rows.items():
    pat = r"\|\s*%s\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d,]+)\s*\|" % seed
    m = re.search(pat, text)
    if not m:
        check("fila seed %s en paper" % seed, False, "no encontrada")
        continue
    got_n = int(m.group(1).replace(".", ""))
    got_k = float(m.group(2))
    check("fila seed %s" % seed, got_n == n and abs(got_k - k) < 1e-9,
          "%s/%s ev, %s/%s K" % (got_n, n, got_k, k))

if os.path.isfile(GOLDEN):
    raw = json.dumps(json.load(open(GOLDEN, encoding="utf-8")), indent=1,
                     sort_keys=True, ensure_ascii=False).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()
    check("golden sin cambios", h == EXPECTED_GOLDEN, h[:16])
else:
    check("golden disponible", False, GOLDEN)

p16 = os.path.join(DATA, "events_seed_999_16M.json")
if os.path.isfile(p16):
    ev16 = json.load(open(p16, encoding="utf-8"))
    check("16M seed 999: 163.685 eventos", len(ev16) == 163685, str(len(ev16)))
    sig = [e for e in ev16 if e.get("type") == "nexus_signal"]
    check("16M: 29 señales avoid", len(sig) == 29 and
          all(e.get("data", {}).get("intent") == "avoid" for e in sig), str(len(sig)))
    p8 = json.load(open(os.path.join(DATA, "events_seed_999.json"), encoding="utf-8"))
    prefix = [e for e in ev16 if e["year"] < 8_000_000]
    key = lambda e: json.dumps(e, sort_keys=True, ensure_ascii=False)
    check("prefix 8M byte-idéntico", len(p8) == len(prefix) and
          all(key(a) == key(b) for a, b in zip(p8, prefix)))
else:
    check("16M archivado", False, p16)

p16b = os.path.join(DATA, "events_seed_8080_16M.json")
if os.path.isfile(p16b):
    evb = json.load(open(p16b, encoding="utf-8"))
    check("16M seed 8080: 594.963 eventos", len(evb) == 594963, str(len(evb)))
    sigb = [e for e in evb if e.get("type") == "nexus_signal"]
    revb = [e for e in evb if e.get("type") == "reflex_revelation"]
    check("16M 8080: 3 revelaciones y 459 señales",
          len(revb) == 3 and len(sigb) == 459, "%d/%d" % (len(revb), len(sigb)))
    p8b = json.load(open(os.path.join(DATA, "events_seed_8080.json"), encoding="utf-8"))
    pref = [e for e in evb if e["year"] < 8_000_000]
    keyb = lambda e: json.dumps(e, sort_keys=True, ensure_ascii=False)
    check("prefix 8M 8080 byte-idéntico", len(p8b) == len(pref) and
          all(keyb(a) == keyb(b) for a, b in zip(p8b, pref)))
else:
    check("16M 8080 archivado", False, p16b)

p16c = os.path.join(DATA, "events_seed_2025_16M.json")
if os.path.isfile(p16c):
    evc = json.load(open(p16c, encoding="utf-8"))
    check("16M seed 2025: 454.133 eventos", len(evc) == 454133, str(len(evc)))
    check("16M 2025: sin revelaciones ni señales",
          not any(e.get("type") == "reflex_revelation" for e in evc)
          and not any(e.get("type") == "nexus_signal" for e in evc))
else:
    check("16M 2025 archivado", False, p16c)

print("\nRESULTADO:", "PASS" if not fails else "FAIL: " + ", ".join(fails))
sys.exit(1 if fails else 0)
