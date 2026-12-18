"""Construye un zip LOCAL del release v4. NUNCA sube nada a servicios externos."""
import os, zipfile, hashlib

REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
DATA = os.path.join(REPO, "documentacion", "barrido_8m_v3_full")
MORF = os.path.join(REPO, "documentacion", "morfologia_real")
OUT = os.path.join(REPO, "release", "nexus_v4_dataset_local.zip")

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for folder, prefix in ((DATA, "barrido_8m_v3_full"), (MORF, "morfologia_real")):
        for fn in sorted(os.listdir(folder)):
            p = os.path.join(folder, fn)
            if os.path.isfile(p):
                z.write(p, prefix + "/" + fn)
    z.write(os.path.join(REPO, "LICENSE"), "LICENSE")
    z.write(os.path.join(REPO, "archive", "MANIFEST_SHA256.csv"), "MANIFEST_SHA256.csv")
    z.write(os.path.join(REPO, "spec", "HITO10_BENCHMARK.md"), "BENCHMARK.md")

h = hashlib.sha256()
with open(OUT, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print("zip local:", OUT)
print("bytes:", os.path.getsize(OUT))
print("sha256:", h.hexdigest())
print("NO se subió nada a servicios externos")
