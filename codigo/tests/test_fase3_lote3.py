"""Fase 3, lote 3 — caracterización de 16, 17, 18, 20, 22 y 23."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.events import EventType
from core.types import Civilization

MOTOR = Path(__file__).resolve().parent.parent


def src(rel):
    return (MOTOR / rel).read_text(encoding="utf-8", errors="ignore")


class TestCategoriasFase3Lote3(unittest.TestCase):

    def test_r035_16_politica(self):
        self.assertTrue(hasattr(EventType, "REVOLUTION"))
        self.assertTrue(hasattr(EventType, "CIVIL_WAR"))
        self.assertIn("government", Civilization.__annotations__)
        self.assertIn("_maybe_civil_war", src("modules/m9_politics.py"))

    def test_r036_17_derecho(self):
        self.assertTrue(hasattr(EventType, "LEGAL_SYSTEM_ESTABLISHED"))
        self.assertTrue(hasattr(EventType, "CORRUPTION_SCANDAL"))
        self.assertIn("legal_system", Civilization.__annotations__)
        self.assertIn("legal_system_weights", src("core/law.py"))

    def test_r037_18_sociologia(self):
        self.assertTrue(hasattr(EventType, "SOCIAL_MOVEMENT_EMERGED"))
        self.assertTrue(hasattr(EventType, "IDENTITY_TENSION"))
        self.assertIn("social_movements", Civilization.__annotations__)
        self.assertIn("identity_groups", Civilization.__annotations__)
        self.assertIn("_maybe_spawn_movement", src("modules/m12_society.py"))

    def test_r038_20_cultura(self):
        self.assertTrue(hasattr(EventType, "LANGUAGE_DIVERGED"))
        self.assertTrue(hasattr(EventType, "ART_MOVEMENT_EMERGED"))
        self.assertIn("languages_spoken", Civilization.__annotations__)
        self.assertIn("cultural_output", Civilization.__annotations__)

    def test_r039_22_educacion(self):
        self.assertTrue(hasattr(EventType, "LITERACY_MILESTONE"))
        self.assertTrue(hasattr(EventType, "INSTITUTION_FOUNDED"))
        self.assertIn("literacy", Civilization.__annotations__)
        self.assertIn("institutions", Civilization.__annotations__)

    def test_r040_23_ciencia(self):
        self.assertTrue(hasattr(EventType, "TECH_DISCOVERED"))
        self.assertIn("researching_tech_key", Civilization.__annotations__)
        self.assertIn("known_tech_keys", Civilization.__annotations__)
        self.assertIn("TECH_DEFS", src("core/tech_tree.py"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
