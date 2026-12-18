"""Piloto Modo Mundo Real con datos REALES (Our World in Data, CC BY 4.0).

Fuentes:
  - OWID Grapher (inflación y CO₂ per cápita, World Bank/WDI vía OWID).
  - Espejo GitHub `owid/co2-data` (CSV original completo, filtrado a Argentina).
  - Espejo GitHub `owid/owid-datasets` (prevalencia de desnutrición, filtrado a Argentina).

No inventa valores: cada Observation lleva fecha, fuente, licencia y hash del archivo.
Los CSV filtrados conservan todas las columnas y sólo recortan filas por país.
"""
import csv, hashlib, json, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from schema import Observation, WorldState

DATA = os.path.join(ROOT, "data")


def sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# Cada fuente: archivo local, columna de país, columna de año, variables y ventana.
FUENTES = [
    {
        "archivo": "owid_inflation.csv",
        "col_pais": "Code", "codigo_pais": "ARG", "col_anio": "Year",
        "url": "https://ourworldindata.org/grapher/inflation-of-consumer-prices.csv",
        "licencia": "CC BY 4.0",
        "columnas": {"inflacion_anual_pct": ("Inflation, consumer prices (annual %)", "% anual")},
        "anios": range(2018, 2025),
    },
    {
        "archivo": "owid_co2.csv",
        "col_pais": "Code", "codigo_pais": "ARG", "col_anio": "Year",
        "url": "https://ourworldindata.org/grapher/co-emissions-per-capita.csv",
        "licencia": "CC BY 4.0",
        "columnas": {"co2_per_capita": ("CO₂ emissions per capita", "toneladas por persona")},
        "anios": range(2018, 2025),
    },
    {
        "archivo": "owid_co2_data_argentina.csv",
        "col_pais": "iso_code", "codigo_pais": "ARG", "col_anio": "year",
        "url": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
        "licencia": "CC BY 4.0",
        "sha256_fuente_original": "300fb68fe6b0d514ed7f5cf773df77d7e24a495438d84b76e2f39eba1584a0f7",
        "columnas": {
            "gdp_usd": ("gdp", "USD corrientes"),
            "poblacion": ("population", "personas"),
            "co2_mt": ("co2", "millones de toneladas"),
            "metano_mt": ("methane", "millones de toneladas CO₂eq"),
            "oxido_nitroso_mt": ("nitrous_oxide", "millones de toneladas CO₂eq"),
            "energia_per_capita_kwh": ("energy_per_capita", "kWh por persona"),
            "trade_co2_share_pct": ("trade_co2_share", "% del CO₂"),
            "temperatura_cambio_por_co2": ("temperature_change_from_co2", "°C"),
        },
        "anios": range(2018, 2025),
    },
    {
        "archivo": "owid_undernourishment_argentina.csv",
        "col_pais": "Entity", "codigo_pais": "Argentina", "col_anio": "Year",
        "url": ("https://raw.githubusercontent.com/owid/owid-datasets/master/datasets/"
                "Prevalence%20of%20undernourishment%20-%20World%20Bank%20(2017)%20%26%20UN%20SOFI%20(2018)/"
                "Prevalence%20of%20undernourishment%20-%20World%20Bank%20(2017)%20%26%20UN%20SOFI%20(2018).csv"),
        "licencia": "CC BY 4.0",
        "sha256_fuente_original": "65f230421d2d0d8314309c8f5fa6a7c31fd056b94bd824aff94b22dbe7aa3fef",
        "columnas": {
            "prevalencia_desnutricion_pct": (
                "Prevalence of undernourishment (World Bank 2017 & UN FAO SOFI (2018))", "% población"),
        },
        "anios": range(2012, 2016),
    },
]

ws = WorldState(paso="anio")
procedencia = {
    "pais": "ARG",
    "licencia": "CC BY 4.0",
    "nota": "Piloto real; las variables cubren ventanas distintas según disponibilidad de la fuente.",
    "fuentes": [],
}

for f in FUENTES:
    p = os.path.join(DATA, f["archivo"])
    count = 0
    with open(p, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get(f["col_pais"]) != f["codigo_pais"]:
                continue
            try:
                year = int(row[f["col_anio"]])
            except (ValueError, TypeError, KeyError):
                continue
            if year not in f["anios"]:
                continue
            for var, (col, unidad) in f["columnas"].items():
                raw = row.get(col)
                if raw in (None, ""):
                    continue
                try:
                    value = float(raw)
                except (ValueError, TypeError):
                    continue
                ws.agregar(Observation(
                    variable=var, valor=value, unidad=unidad,
                    fecha=date(year, 12, 31), fuente=f["url"],
                    licencia=f["licencia"], confianza=1.0,
                ))
                count += 1
    reg = {"url": f["url"], "archivo": f["archivo"], "sha256": sha256_file(p),
           "observaciones": count}
    if "sha256_fuente_original" in f:
        reg["sha256_fuente_original"] = f["sha256_fuente_original"]
    procedencia["fuentes"].append(reg)

print(json.dumps(ws.resumen(), indent=2, ensure_ascii=False))
for o in ws.observaciones:
    print(f"{o.variable} {o.fecha.year} {o.valor}")
out = os.path.join(DATA, "procedencia.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(procedencia, fh, indent=2, ensure_ascii=False)
print("procedencia:", out)
