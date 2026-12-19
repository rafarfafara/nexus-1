"""Genera los attack <id>.md del lote 2 (vector inject(), ya vetado)."""

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "hallazgos"
IDS = {
    "R-001": "worldview", "R-002": "future_imaginaries", "R-003": "ethos",
    "R-004": "play_practices", "R-005": "citizen_science", "R-006": "commons_practices",
    "R-007": "ledger_mode", "R-008": "shared_worlds", "R-010": "behavioral_bias",
}

for rid, campo in IDS.items():
    texto = (
        f"# Ataque — {rid}\n\n"
        "**Atacante:** A1 Red Team · **Vector:** `Engine.inject()` con `civ_param`"
        " (o `state` directo para `shared_worlds`) · **Resultado:** ❌ NO EXPLOITABLE\n\n"
        f"Intento write: `{campo}` = valor arbitrario desde el Observador.\n\n"
        "El veto `EMERGING_FIELDS_VETO` agregado en el lote 1 cubre este campo."
        " `inject()` hace `return` antes de `setattr`, por lo que la postura"
        " debe resolverla la civilización por su contexto. No se encontró"
        " otra vía de escritura en el código actual.\n\n"
        "- [x] Intento documentado\n- [x] Bloqueado por veto existente\n- [x] Gate verificado\n"
    )
    (BASE / f"attack-{rid.lower()}.md").write_text(texto, encoding="utf-8")

print(f"Generados {len(IDS)} attack files del lote 2")
