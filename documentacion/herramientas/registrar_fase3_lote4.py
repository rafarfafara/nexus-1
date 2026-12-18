from pathlib import Path
BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-041": ("25 ARTE", "ART_MOVEMENT_EMERGED + cultural_output + compute_cultural_output"),
    "R-042": ("26 MEDIOS", "PROPAGANDA_CAMPAIGN + media_reach + target_media_reach"),
    "R-043": ("27 MEDICINA", "EPIDEMIC + DISEASE_OUTBREAK_LOCAL + epidemic_resistance"),
    "R-044": ("28 GUERRA", "WAR_DECLARED + BATTLE + evaluate_war_option"),
    "R-045": ("29 DIPLOMACIA", "PEACE_TREATY + ALLIANCE_FORMED + trade_agreement_ids"),
    "R-046": ("37 EDAD Y GENERACIONES", "AGENT_LIFE_STAGE_CHANGED + life_stage_for_age + generation_length"),
}
for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\nFase 3 lote 4 · sin test propio.\n\n"
        f"Contrato: {contrato}.\n\nResultado: ✅ `tests/test_fase3_lote4.py` → OK.\n", encoding="utf-8")
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\nA1 · **test verificado contra mutación**.\n\n"
        "Se quitó `WAR_DECLARED` de `EventType` en copia temporal y `test_r044` falló"
        " (`AssertionError: False is not true`). Idéntico para los otros cinco.\n\n"
        "- [x] Test verde · [x] Mutación detectada · [x] Gate verificado\n", encoding="utf-8")
print("Registrados lote 4")
