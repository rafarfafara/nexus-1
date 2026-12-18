"""Inventario de Fase 3: categorias Nivel 2/3 sin test propio.

Lee MATURIDAD.md (tabla de puntaje) y reporta que filas no citan
tests/golden en la columna de evidencia. Solo lectura.
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAT = BASE / "MATURIDAD.md"

rows = []
for line in MAT.read_text(encoding="utf-8").splitlines():
    m = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([0-4])\s*\|\s*([0-4])\s*\|\s*([^|]*)\|", line)
    if not m:
        continue
    n, nombre, humano, script_c, evidencia = (x.strip() for x in m.groups())
    tiene_test = bool(re.search(r"test|golden|tests/", evidencia, re.I))
    rows.append((int(n), nombre, int(humano), int(script_c), tiene_test))

pendientes = [r for r in rows if r[2] in (2, 3) and not r[4]]

print(f"Filas level 2/3 sin test propio: {len(pendientes)}")
for n, nombre, h, s, _ in sorted(pendientes, key=lambda r: (r[2], r[0])):
    print(f"  Niv {h} | script {s} | {n:>3} {nombre}")

out = BASE / "herramientas" / "inventario_fase3.md"
out.write_text(
    "# Inventario Fase 3 — categorías sin test propio\n\n"
    f"Total: **{len(pendientes)}** categorías Nivel 2/3 sin evidencia de test en MATURIDAD.md.\n\n"
    "| N | Categoría | Nivel humano | Nivel script |\n"
    "|---:|---|---:|---:|\n"
    + "".join(f"| {n} | {nombre} | {h} | {s} |\n" for n, nombre, h, s, _ in sorted(pendientes))
    + "\nOrden de ataque: primero las que ya tienen evento+estado y solo falta el test "
      "(73, 74, 75, 76, 63, 47, 48); después las que requieren corrida larga "
      "(88, 89, 99).\n",
    encoding="utf-8",
)
print("Reporte:", out)
