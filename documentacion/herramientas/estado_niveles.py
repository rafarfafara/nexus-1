import re
from collections import Counter
from pathlib import Path
p = Path(__file__).resolve().parent.parent / "MATURIDAD.md"
c = Counter()
bajos = []
for line in p.read_text(encoding="utf-8").splitlines():
    m = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([0-4])\s*\|", line)
    if m and line.count("|") >= 7 and not m.group(2).strip().startswith("**"):
        n, name, lvl = int(m.group(1)), m.group(2).strip(), int(m.group(3))
        c[lvl] += 1
        if lvl < 3:
            bajos.append((n, name, lvl))
print("Distribución:", dict(sorted(c.items())))
print("Por debajo de Nivel 3:", len(bajos))
for n, name, lvl in bajos:
    print(f"  Nivel {lvl}: {n} {name}")
