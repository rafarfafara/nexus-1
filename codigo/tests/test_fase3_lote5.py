"""Fase 3, lote 5 — caracterización de 39, 40, 41, 44, 45 y 49."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.events import EventType
from core.types import Civilization

MOTOR = Path(__file__).resolve().parent.parent


def src(rel):
    return (MOTOR / rel).read_text(encoding="utf-8", errors="ignore")


class TestCategoriasFase3Lote5(unittest.TestCase):

    def test_r047_39_migracion(self):
        self.assertTrue(hasattr(EventType, "CLIMATE_MIGRATION"))
        self.assertTrue(hasattr(EventType, "PLANET_COLONIZED"))
        self.assertIn("_maybe_climate_migration", src("modules/m18_planet_ecology.py"))

    def test_r048_40_crimen_justicia(self):
        self.assertTrue(hasattr(EventType, "CRIME_WAVE"))
        self.assertTrue(hasattr(EventType, "WAR_CRIME_TRIBUNAL"))
        self.assertIn("crime_rate", Civilization.__annotations__)
        self.assertIn("target_crime_rate", src("core/law.py"))

    def test_r049_41_corrupcion(self):
        self.assertTrue(hasattr(EventType, "CORRUPTION_SCANDAL"))
        self.assertTrue(hasattr(EventType, "ANTICORRUPTION_REFORM"))
        self.assertIn("corruption", Civilization.__annotations__)

    def test_r050_44_espacio(self):
        self.assertTrue(hasattr(EventType, "PLANET_COLONIZED"))
        self.assertTrue(hasattr(EventType, "KARDASHEV_ADVANCED"))
        self.assertIn("unlocked_planets", Civilization.__annotations__)
        self.assertIn("comm_interplanetary", src("core/tech_tree.py"))

    def test_r051_45_energia(self):
        self.assertTrue(hasattr(EventType, "KARDASHEV_MILESTONE"))
        self.assertIn("energy_mix", Civilization.__annotations__)
        self.assertIn("dyson", src("core/tech_tree.py").lower())

    def test_r052_49_urbanismo(self):
        self.assertTrue(hasattr(EventType, "HOUSING_CRISIS"))
        self.assertIn("housing_stress", Civilization.__annotations__)
        self.assertIn("HOUSING_CRISIS", src("modules/m15_economy2.py"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
