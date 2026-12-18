"""Indice del catalogo: categoria -> subcategorias -> lineas -> preguntas/respuestas.

Solo lectura. Salida: indice_catalogo.md + indice_catalogo.json en la carpeta de docs.
"""

import json
import re
from pathlib import Path

DOC = Path(r"C:\Users\29647\OneDrive - Plan Sarmiento\Documentos\Proyecto predeterminado\NEXUS0_DOCUMENTACION")
SRC = DOC / "NEXUS0_CATEGORIAS_Y_PREGUNTAS.md"

lineas = SRC.read_text(encoding="utf-8").splitlines()

cat_re = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$")
cat_plana_re = re.compile(r"^(\d+)\.\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ \-]+?)\s*$")
preg_re = re.compile(r"^\d+\.\s*¿")
sub_re = re.compile(r"^###\s+(.+?)\s*$")

# 1. localizar cabeceras de categoria
cats = []
for i, l in enumerate(lineas):
    m = cat_re.match(l)
    if m:
        cats.append((int(m.group(1)), m.group(2).strip(), i))
        continue
    m = cat_plana_re.match(l)
    if m:
        cats.append((int(m.group(1)), m.group(2).strip(), i))

# 2. subcategorias: ### para las modernas; para las planas, linea corta
#    en Title Case seguida de una pregunta.
subs = []
for i, l in enumerate(lineas):
    m = sub_re.match(l)
    if m:
        subs.append((i, m.group(1).strip()))

for idx, (num, nombre, start) in enumerate(cats):
    end = cats[idx + 1][2] if idx + 1 < len(cats) else len(lineas)
    # solo para categorias sin ### internos (las primeras)
    tiene_subs = any(start < s[0] < end for s in subs)
    if tiene_subs:
        continue
    for j in range(start + 1, end):
        l = lineas[j].strip()
        if not l or len(l) > 70:
            continue
        if l.startswith(("Respuesta", "(Decisión", "Decisión", ">", "-", "*")):
            continue
        if preg_re.match(l) or re.match(r"^\d+\.", l):
            continue
        # siguiente linea no vacia debe ser una pregunta
        k = j + 1
        while k < end and not lineas[k].strip():
            k += 1
        if k < end and preg_re.match(lineas[k].strip()):
            subs.append((j, l))

subs.sort()

# 3. asignar subcategorias a categorias
out = []
for idx, (num, nombre, start) in enumerate(cats):
    end = cats[idx + 1][2] if idx + 1 < len(cats) else len(lineas)
    propias = [(ln, n) for ln, n in subs if start < ln < end]
    filas = []
    for k, (ln, n) in enumerate(propias):
        fin = propias[k + 1][0] if k + 1 < len(propias) else end
        preguntas = sum(1 for x in lineas[ln:fin] if preg_re.match(x.strip()))
        respuestas = sum(1 for x in lineas[ln:fin] if x.strip() == "Respuesta:")
        filas.append({"nombre": n, "linea": ln + 1, "fin": fin,
                      "preguntas": preguntas, "respuestas": respuestas})
    out.append({"num": num, "nombre": nombre, "linea": start + 1,
                "fin": end, "subcategorias": filas})

# 4. salida
md = ["# INDICE DEL CATALOGO — 102 categorias, subcategorias y preguntas\n",
      f"*Generado por `herramientas/indice_catalogo.py` desde `{SRC.name}`. Solo lectura.*\n",
      "| N | Categoria | Lineas | Subcats | Preguntas | Respuestas |",
      "|---:|---|---:|---:|---:|---:|"]
for c in out:
    preg = sum(s["preguntas"] for s in c["subcategorias"])
    resp = sum(s["respuestas"] for s in c["subcategorias"])
    md.append(f"| {c['num']} | {c['nombre']} | {c['linea']}-{c['fin']} | "
              f"{len(c['subcategorias'])} | {preg} | {resp} |")

md.append("\n## Detalle por categoria\n")
for c in out:
    md.append(f"\n### {c['num']}. {c['nombre']}  \n_lineas {c['linea']}-{c['fin']}_\n")
    md.append("| Subcategoria | Linea | Preguntas | Respuestas |")
    md.append("|---|---:|---:|---:|")
    for s in c["subcategorias"]:
        md.append(f"| {s['nombre']} | {s['linea']}-{s['fin']} | {s['preguntas']} | {s['respuestas']} |")

(DOC / "INDICE_CATALOGO.md").write_text("\n".join(md) + "\n", encoding="utf-8")
(DOC / "INDICE_CATALOGO.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"categorias: {len(out)}")
print(f"subcategorias: {sum(len(c['subcategorias']) for c in out)}")
print(f"preguntas: {sum(s['preguntas'] for c in out for s in c['subcategorias'])}")
print(f"respuestas: {sum(s['respuestas'] for c in out for s in c['subcategorias'])}")
print(f"salida: {DOC / 'INDICE_CATALOGO.md'}")
