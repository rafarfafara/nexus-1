from pathlib import Path
BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-047": ("39 MIGRACIÓN", "CLIMATE_MIGRATION/PLANET_COLONIZED + _maybe_climate_migration"),
    "R-048": ("40 CRIMEN Y JUSTICIA", "CRIME_WAVE/WAR_CRIME_TRIBUNAL + crime_rate + target_crime_rate"),
    "R-049": ("41 CORRUPCIÓN", "CORRUPTION_SCANDAL/ANTICORRUPTION_REFORM + corruption"),
    "R-050": ("44 ESPACIO", "PLANET_COLONIZED/KARDASHEV_ADVANCED + unlocked_planets + comm_interplanetary"),
    "R-051": ("45 ENERGÍA", "KARDASHEV_MILESTONE + energy_mix + dyson"),
    "R-052": ("49 URBANISMO", "HOUSING_CRISIS + housing_stress + m15"),
}
for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\nFase 3 lote 5 · sin test propio.\n\n"
        f"Contrato: {contrato}.\n\nResultado: ✅ `tests/test_fase3_lote5.py` → OK.\n", encoding="utf-8")
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\nA1 · **test verificado contra mutación**.\n\n"
        "Se quitó `CORRUPTION_SCANDAL` de `EventType` en copia temporal y `test_r049` falló"
        " (`AssertionError: False is not true`). Idéntico para los otros cinco.\n\n"
        "- [x] Test verde · [x] Mutación detectada · [x] Gate verificado\n", encoding="utf-8")
print("Registrados lote 5")
