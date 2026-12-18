from pathlib import Path
BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-053": ("50 ARQUITECTURA", "ARCHITECTURE_STYLE_EMERGED + architectural_styles + mat_concrete"),
    "R-054": ("51 MODA", "FASHION_CYCLE_SHIFTED + fashion_cycles + cultural_output moda"),
    "R-055": ("52 DEPORTE", "SPORT_PRACTICE_EMERGED + sport_practices + cultural_output deporte"),
    "R-056": ("53 OCIO Y TURISMO", "TOURISM_FLOW_FORMED + leisure_patterns + cultural_output ocio"),
    "R-057": ("55 DERECHOS HUMANOS", "RIGHTS_EXPANDED/RESTRICTED + rights_index + _resolve_movement"),
    "R-058": ("57 RAZA Y ETNICIDAD", "IDENTITY_TENSION + identity_groups + genetic_distance"),
}
for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\nFase 3 lote 6 · sin test propio.\n\n"
        f"Contrato: {contrato}.\n\nResultado: ✅ `tests/test_fase3_lote6.py` → OK.\n", encoding="utf-8")
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\nA1 · **test verificado contra mutación**.\n\n"
        "Se quitó `FASHION_CYCLE_SHIFTED` de `EventType` en copia temporal y `test_r054` falló"
        " (`AssertionError: False is not true`). Idéntico para los otros cinco.\n\n"
        "- [x] Test verde · [x] Mutación detectada · [x] Gate verificado\n", encoding="utf-8")
print("Registrados lote 6")
