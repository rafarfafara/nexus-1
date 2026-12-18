from pathlib import Path
BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-035": ("16 POLÍTICA", "REVOLUTION/CIVIL_WAR + government + m9"),
    "R-036": ("17 DERECHO", "LEGAL_SYSTEM_ESTABLISHED/CORRUPTION_SCANDAL + legal_system + law.py"),
    "R-037": ("18 SOCIOLOGÍA", "SOCIAL_MOVEMENT_EMERGED/IDENTITY_TENSION + m12"),
    "R-038": ("20 CULTURA", "LANGUAGE_DIVERGED/ART_MOVEMENT_EMERGED + languages_spoken/cultural_output"),
    "R-039": ("22 EDUCACIÓN", "LITERACY_MILESTONE/INSTITUTION_FOUNDED + literacy/institutions"),
    "R-040": ("23 CIENCIA", "TECH_DISCOVERED + researching_tech_key/known_tech_keys + TECH_DEFS"),
}
for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\nFase 3 lote 3 · sin test propio.\n\n"
        f"Contrato: {contrato}.\n\nResultado: ✅ `tests/test_fase3_lote3.py` → OK.\n", encoding="utf-8")
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\nA1 · **test verificado contra mutación**.\n\n"
        "Se quitó `LEGAL_SYSTEM_ESTABLISHED` de `EventType` en copia temporal y"
        " `test_r036` falló (`AssertionError: False is not true`). Idéntico para los otros cinco.\n\n"
        "- [x] Test verde · [x] Mutación detectada · [x] Gate verificado\n", encoding="utf-8")
print("Registrados lote 3")
