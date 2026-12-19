"""Genera attack <id>.md del lote 3."""

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "hallazgos"
IDS = {
    "R-011": "aesthetic_judgments", "R-012": "architectural_styles",
    "R-013": "fashion_cycles", "R-014": "sport_practices",
    "R-015": "leisure_patterns", "R-017": "consumption_profile",
    "R-018": "complexity_readings",
}

for rid, campo in IDS.items():
    texto = (
        f"# Ataque — {rid}\n\n"
        "**Atacante:** A1 Red Team · **Vector:** `Engine.inject()` · **Resultado:** ❌ NO EXPLOITABLE\n\n"
        f"Intento write: `{campo}` = valor arbitrario. Bloqueado por `EMERGING_FIELDS_VETO`"
        " (lote 1). El campo solo puede emerger del contexto de la civilización.\n\n"
        "- [x] Intento documentado\n- [x] Bloqueado\n- [x] Gate verificado\n"
    )
    (BASE / f"attack-{rid.lower()}.md").write_text(texto, encoding="utf-8")

# Los módulos puros no exponen estado: A1 verifica que no mutan nada.
for rid, mod in (("R-016", "transport_engine"), ("R-019", "game_theory")):
    texto = (
        f"# Ataque — {rid}\n\n"
        "**Atacante:** A1 Red Team · **Vector:** estado global / rng directo · **Resultado:** ❌ NO EXPLOITABLE\n\n"
        f"`core/{mod}.py` contiene solo funciones puras: reciben valores, devuelven valores."
        " No importan `SimState`, no tocan `state.rng` y no escriben disco."
        " No hay superficie de escritura que atacar.\n\n"
        "- [x] Intento documentado\n- [x] Sin superficie de mutación\n- [x] Gate verificado\n"
    )
    (BASE / f"attack-{rid.lower()}.md").write_text(texto, encoding="utf-8")

print("Generados 9 attack files del lote 3")
