"""Fase 3, lote 6 — caracterización de 50, 51, 52, 53, 55 y 57."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.events import EventType
from core.types import Civilization

MOTOR = Path(__file__).resolve().parent.parent


def src(rel):
    return (MOTOR / rel).read_text(encoding="utf-8", errors="ignore")


class TestCategoriasFase3Lote6(unittest.TestCase):

    def test_r053_50_arquitectura(self):
        self.assertTrue(hasattr(EventType, "ARCHITECTURE_STYLE_EMERGED"))
        self.assertIn("architectural_styles", Civilization.__annotations__)
        self.assertIn("mat_concrete", src("core/tech_tree.py"))

    def test_r054_51_moda(self):
        self.assertTrue(hasattr(EventType, "FASHION_CYCLE_SHIFTED"))
        self.assertIn("fashion_cycles", Civilization.__annotations__)
        self.assertIn('"moda"', src("core/culture.py"))

    def test_r055_52_deporte(self):
        self.assertTrue(hasattr(EventType, "SPORT_PRACTICE_EMERGED"))
        self.assertIn("sport_practices", Civilization.__annotations__)
        self.assertIn('"deporte"', src("core/culture.py"))

    def test_r056_53_ocio(self):
        self.assertTrue(hasattr(EventType, "TOURISM_FLOW_FORMED"))
        self.assertIn("leisure_patterns", Civilization.__annotations__)
        self.assertIn('"ocio"', src("core/culture.py"))

    def test_r057_55_derechos(self):
        self.assertTrue(hasattr(EventType, "RIGHTS_EXPANDED"))
        self.assertTrue(hasattr(EventType, "RIGHTS_RESTRICTED"))
        self.assertIn("rights_index", Civilization.__annotations__)
        self.assertIn("_resolve_movement", src("modules/m12_society.py"))

    def test_r058_57_raza_etnicidad(self):
        self.assertTrue(hasattr(EventType, "IDENTITY_TENSION"))
        self.assertIn("identity_groups", Civilization.__annotations__)
        self.assertIn("genetic_distance", src("core/society.py"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
