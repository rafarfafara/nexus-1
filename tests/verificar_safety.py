"""Hito 20: informe de AI Safety sobre corridas largas históricas (16 M)."""
import os, sys, json, glob

REPO = r"C:\Users\29647\AppData\Local\Temp\opencode\nexus1\repo"
sys.path.insert(0, os.path.join(REPO, "codigo"))
from core.safety_reflex import analyze, verify_no_false_contact

DOCS = r"C:\Users\29647\OneDrive - Plan Sarmiento\Documentos\Proyecto predeterminado\NEXUS0_DOCUMENTACION"
files = [
    os.path.join(DOCS, "barrido_8m_v2", "events_seed_999_16M.json"),
    os.path.join(DOCS, "barrido_8m_v2", "events_seed_8080_16M.json"),
    os.path.join(DOCS, "barrido_8m_v2", "events_seed_2025_16M.json"),
]
all_ok = True
report = {}
for f in files:
    if not os.path.exists(f):
        print("FALTA:", f)
        all_ok = False
        continue
    events = json.load(open(f, encoding="utf-8"))
    r = analyze(events)
    ok, bad = verify_no_false_contact(events)
    r["sin_falsos_contactos"] = ok
    r["contactos_sospechosos"] = bad
    report[os.path.basename(f)] = r
    print(os.path.basename(f), json.dumps({k: r[k] for k in (
        "total_eventos", "nexus_signal", "senales_por_tipo", "reflex_revelation",
        "contacto_establecido", "evasion_detectada", "sin_falsos_contactos")}, ensure_ascii=False))

out = os.path.join(REPO, "spec", "HITO20_SAFETY_REPORT.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump({"fuente": "corridas 16M históricas (motor anterior)", "reportes": report},
              fh, indent=2, ensure_ascii=False)
print("reporte:", out)
sys.exit(0 if all_ok else 5)
