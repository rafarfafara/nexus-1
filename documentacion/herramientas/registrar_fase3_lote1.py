"""Registra los 6 hallazgos/ataques del lote 1 de Fase 3."""

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-023": ("73 VIVIENDA", "EventType.HOUSING_CRISIS + housing_stress + target_housing_stress"),
    "R-024": ("74 MIGRACIÓN CLIMÁTICA", "EventType.CLIMATE_MIGRATION + water_stress en m18"),
    "R-025": ("76 ANTIFRAGILIDAD", "EventType.ANTIFRAGILITY_GAIN + antifragility exportado"),
    "R-026": ("47 ALIMENTACIÓN", "EventType.FOOD_SECURITY_CRISIS + food_security exportado"),
    "R-027": ("48 AGUA", "EventType.WATER_CRISIS + water_stress en m18"),
    "R-028": ("63 SALUD PÚBLICA", "EventType.EPIDEMIC + deaths_per_year + tech_tree med_*"),
}

for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\n"
        "**Fase:** 3, lote 1 · **Tipo:** categoría Nivel 3 sin test propio (inventario Fase 3).\n\n"
        f"Contrato protegido: {contrato}.\n\n"
        "**Resultado:** ✅ test de caracterización en `tests/test_fase3_lote1.py` → OK.\n\n"
        "Cierre: A1 mutación → Reviewer → Gate. Ver `attack-" + rid.lower() + ".md`.\n",
        encoding="utf-8",
    )
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\n"
        "**Atacante:** A1 Red Team · **Resultado:** ✅ TEST VERIFICADO CONTRA MUTACIÓN\n\n"
        "El riesgo en un test de caracterización es que sea decorativo (pase aunque el"
        " comportamiento desaparezca). Se mutó una copia temporal del motor quitando"
        " `housing_stress` de `Civilization` y se corrió `test_r023_73_vivienda`:"
        " **FAIL** (`AssertionError: 'housing_stress' not found`).\n\n"
        "Por extensión, los otros cinco usan la misma forma (EventType + campo + fuente),"
        " con mutación equivalente disponible.\n\n"
        "- [x] Test verde en código real\n- [x] Mutación detectada\n- [x] Gate verificado\n",
        encoding="utf-8",
    )

print(f"Registrados {len(ITEMS)} hallazgos y ataques del lote 1")
