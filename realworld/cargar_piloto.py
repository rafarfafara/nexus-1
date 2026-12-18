"""Piloto Modo Mundo Real con datos REALES de Our World in Data (CC BY 4.0).

No inventa valores: cada Observation lleva fecha, fuente, licencia y hash del archivo.
"""
import csv, hashlib, json, os, sys
from datetime import date

ROOT = os.path.dirname(__file__)
sys.path.insert(0, ROOT)
from schema import Observation, WorldState

DATA = os.path.join(ROOT, "data")
FILES = {
    "inflacion_anual_pct": ("owid_inflation.csv", "Inflation, consumer prices (annual %)",
                            "https://ourworldindata.org/grapher/inflation-of-consumer-prices.csv"),
    "co2_per_capita": ("owid_co2.csv", "CO₂ emissions per capita",
                       "https://ourworldindata.org/grapher/co-emissions-per-capita.csv"),
}
PAIS = "ARG"
ANIOS = range(2018, 2025)
ws = WorldState(paso="anio")

procedencia = {"pais": PAIS, "anios": list(ANIOS), "licencia": "CC BY 4.0", "fuentes": []}
for var, (fn, col, url) in FILES.items():
    p = os.path.join(DATA, fn)
    with open(p, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    count = 0
    with open(p, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("Code") != PAIS:
                continue
            try:
                year = int(row["Year"])
                value = float(row[col])
            except (ValueError, TypeError, KeyError):
                continue
            if year not in ANIOS:
                continue
            ws.agregar(Observation(
                variable=var, valor=value,
                unidad="% anual" if var == "inflacion_anual_pct" else "toneladas por persona",
                fecha=date(year, 12, 31), fuente=url, licencia="CC BY 4.0", confianza=1.0,
            ))
            count += 1
    procedencia["fuentes"].append({"variable": var, "url": url, "archivo": fn,
                                   "sha256": sha, "observaciones": count})

print(json.dumps(ws.resumen(), indent=2, ensure_ascii=False))
for o in ws.observaciones:
    print(o.variable, o.fecha.year, o.valor)
out = os.path.join(DATA, "procedencia.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(procedencia, f, indent=2, ensure_ascii=False)
print("procedencia:", out)
