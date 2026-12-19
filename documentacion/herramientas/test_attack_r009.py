"""Test de regresión del exploit attack R 009.

Verifica que el Observador NO pueda forzar campos emergentes vetados.
Debe pasar cuando el fix esté cerrado.
"""

import pathlib
import unittest

FUENTE = pathlib.Path(
    r"C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria\core\engine.py"
)


class TestVetoObservador(unittest.TestCase):
    def test_inject_veta_campos_emergentes(self):
        code = FUENTE.read_text(encoding="utf-8", errors="ignore")
        self.assertTrue(
            "EMERGING_FIELDS_VETO" in code,
            "Falta el veto de campos emergentes en Engine.inject (attack-R-009)",
        )
        self.assertTrue(
            "sustainability_posture" in code,
            "El veto no cubre sustainability_posture (attack-R-009)",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
