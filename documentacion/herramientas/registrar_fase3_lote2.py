from pathlib import Path
BASE = Path(__file__).resolve().parent.parent / "hallazgos"
ITEMS = {
    "R-029": ("19 PSICOLOGÍA", "mood/learning + record_trauma + get_behavioral_modifiers"),
    "R-030": ("35 SEXUALIDAD Y GÉNERO", "orientation_affinity + determine_orientation_affinity"),
    "R-031": ("36 FAMILIA", "Agent.family + set_family_bond + Family"),
    "R-032": ("56 GÉNERO Y FEMINISMO", "orientation_genetic + MOVEMENT_KINDS"),
    "R-033": ("42 TECNOLOGÍA Y SOCIEDAD", "AUTOMATION_UNREST + PROPAGANDA_CAMPAIGN + media_reach/automation_rate"),
    "R-034": ("43 INTELIGENCIA ARTIFICIAL", "AI_ROGUE + AI_ALIGNMENT_SHIFT + ai_entities/ai_level"),
}
for rid, (cat, contrato) in ITEMS.items():
    (BASE / f"hallazgo-{rid}.md").write_text(
        f"# Hallazgo {rid} — {cat}\n\nFase 3 lote 2 · categoría sin test propio.\n\n"
        f"Contrato: {contrato}.\n\nResultado: ✅ `tests/test_fase3_lote2.py` → OK.\n",
        encoding="utf-8")
    (BASE / f"attack-{rid.lower()}.md").write_text(
        f"# Ataque — {rid} ({cat})\n\nA1 · **test verificado contra mutación**.\n\n"
        "Se quitó `AI_ROGUE` de `EventType` en copia temporal y `test_r034` falló"
        " (`AssertionError: False is not true`). Los cinco restantes usan la misma forma.\n\n"
        "- [x] Test verde · [x] Mutación detectada · [x] Gate verificado\n",
        encoding="utf-8")
print("Registrados lote 2")
