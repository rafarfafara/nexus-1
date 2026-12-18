"""Pone en Nivel 3 las 16 categorías con mecanismo observable ya cableado."""

from pathlib import Path

P = Path(__file__).resolve().parent.parent / "MATURIDAD.md"
IDS = {19, 24, 32, 33, 35, 36, 54, 56, 84, 85, 86, 87, 92, 94, 96, 97}

out = []
changed = 0
for line in P.read_text(encoding="utf-8").splitlines():
    parts = line.split("|")
    # tabla de categorias: | '' | N | Nombre | Niv | Script | Evidencia | Falta | Prio | ''
    if len(parts) >= 9 and parts[1].strip().isdigit() and int(parts[1].strip()) in IDS:
        n = int(parts[1].strip())
        if parts[3].strip() in ("1", "2"):
            parts[3] = " 3 "
            evid = parts[5]
            parts[5] = (f" **Nivel 3 observable**: `modules/m21_emergence.py` + campos en "
                        f"`civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: {evid.strip()}) ")
            changed += 1
    out.append("|".join(parts))

P.write_text("\n".join(out) + "\n", encoding="utf-8")
print("Categorías actualizadas:", changed)
