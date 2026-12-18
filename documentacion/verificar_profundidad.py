"""Verifica la distribucion D de PROFUNDIDAD.md contra las filas por subcategoria.

Uso:
    python verificar_profundidad.py [ruta/a/PROFUNDIDAD.md]

Por defecto lee PROFUNDIDAD.md en el mismo directorio que este script.
Sale con codigo 1 si hay inconsistencias.
"""
import collections
import io
import os
import re
import sys

HEAD = re.compile(
    r"^### (\d+)\. ([^—\n]+?) — .*?"
    r"D0 (\d+) · D1 (\d+) · D2 (\d+) · D3 (\d+) · D4 (\d+) — D3\+ (\d+)/(\d+)",
    re.M,
)
ROW = re.compile(r"^\|[^|\n]+\|\s*(D[0-4])\s*\|", re.M)
LEVELS = ("D0", "D1", "D2", "D3", "D4")


def verificar(ruta):
    texto = io.open(ruta, encoding="utf-8").read()
    heads = list(HEAD.finditer(texto))
    agg = texto.find("## Agregación global")
    total = collections.Counter()
    inconsistencies = []
    zero = []

    for i, h in enumerate(heads):
        start = h.end()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(texto)
        if agg != -1:
            end = min(end, agg)
        counts = collections.Counter(ROW.findall(texto[start:end]))
        declared = [int(h.group(j)) for j in range(3, 8)]
        for j, level in enumerate(LEVELS):
            if counts[level] != declared[j]:
                inconsistencies.append(
                    (h.group(1), h.group(2).strip(), level, declared[j], counts[level])
                )
            total[level] += counts[level]
        if int(h.group(8)) == 0:
            zero.append((int(h.group(1)), h.group(2).strip()))

    print("encabezados:", len(heads))
    print("conteo filas:", dict(total), "total:", sum(total.values()))
    print("declarado suma:", sum(int(h.group(j)) for h in heads for j in range(3, 8)))
    print("D3+ filas:", total["D3"] + total["D4"])
    print("categorias D3+=0:", len(zero), sorted(zero))
    print("inconsistencias:", len(inconsistencies))
    for item in inconsistencies:
        print("  ", item)
    return 0 if not inconsistencies and len(heads) == 102 and sum(total.values()) == 726 else 1


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "PROFUNDIDAD.md"
    )
    sys.exit(verificar(ruta))
