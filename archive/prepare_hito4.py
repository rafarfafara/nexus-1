import os, io, csv, hashlib, json, datetime

WS = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
DATA = os.path.join(WS, "documentacion", "barrido_8m_v3_full")
MORF = os.path.join(WS, "documentacion", "morfologia_real")
OUT = os.path.join(WS, "archive")
os.makedirs(OUT, exist_ok=True)

# Chequeo de balance del preprint
tex = io.open(os.path.join(WS, "preprint", "nexus1.tex"), encoding="utf-8").read()
for env in ("document", "abstract", "enumerate"):
    a, b = tex.count("\\begin{" + env + "}"), tex.count("\\end{" + env + "}")
    print("LaTeX", env, a, b, "OK" if a == b else "DESBALANCEADO")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

rows = []
base_hash = None
for folder, prefix in ((DATA, "barrido_8m_v3_full"), (MORF, "morfologia_real")):
    for fn in sorted(os.listdir(folder)):
        p = os.path.join(folder, fn)
        if not os.path.isfile(p):
            continue
        d = sha(p)
        rows.append((prefix + "/" + fn, os.path.getsize(p), d))

with io.open(os.path.join(OUT, "MANIFEST_SHA256.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ruta", "bytes", "sha256"])
    w.writerows(rows)
print("Manifest:", len(rows), "archivos")

meta = {
    "title": "NEXUS-0: deterministic counterfactual worlds with auditable causal provenance",
    "description": (
        "14 counterfactuals of 8,000,000 years (434,717 events) from a deterministic 22-module "
        "engine, with per-file SHA-256, species phenotypes and byte-identical golden runs."
    ),
    "license": "Apache-2.0",
    "upload_type": "dataset",
    "creators": [{"name": "NEXUS-0 contributors"}],
    "keywords": ["counterfactual", "causal inference", "deterministic simulation", "agent evaluation"],
    "related_identifiers": [
        {"identifier": "arXiv:PENDING", "relation": "isSupplementTo", "scheme": "arxiv"}
    ],
    "notes": "Local preparation only. No upload performed; requires explicit user approval.",
    "generated": datetime.datetime.now().isoformat(timespec="seconds"),
}
with io.open(os.path.join(OUT, "ZENODO_METADATA.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2, ensure_ascii=False)

readme = """# Hito 4 — archivo de datos con DOI (PREPARADO, NO PUBLICADO)

**Estado:** preparado localmente. **No se subió nada a servicios externos.**
La publicación requiere aprobación explícita del usuario en el mismo turno.

## Artefactos
- `MANIFEST_SHA256.csv`: %d archivos de `barrido_8m_v3_full/` y `morfologia_real/` con hash.
- `ZENODO_METADATA.json`: metadatos, licencia Apache 2.0, DOI pendiente.
- `PUBLISH.sh`: comando de subida con token de entorno (NO ejecutado).

## Paso manual pendiente
1. Crear depósito en Zenodo (borrador).
2. Comprimir `documentacion/barrido_8m_v3_full/` y `morfologia_real/`.
3. Ejecutar `PUBLISH.sh` con `ZENODO_TOKEN` tras aprobación.
4. Copiar el DOI resultante al preprint (`related_identifiers`).
""" % len(rows)
with io.open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
    f.write(readme)

sh = """#!/bin/sh
# NO EJECUTAR sin aprobación explícita. Token por entorno, nunca en el repo.
set -eu
: "${ZENODO_TOKEN:?falta ZENODO_TOKEN}"
echo "Subida pendiente de aprobación. Revisar MANIFEST_SHA256.csv antes de continuar."
"""
with io.open(os.path.join(OUT, "PUBLISH.sh"), "w", encoding="utf-8") as f:
    f.write(sh)

print("Hito 4 preparado")
