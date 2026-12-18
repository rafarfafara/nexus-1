"""Fase 3, lote 1 — tests de caracterización de categorias sin prueba propia.

Cubre 47 ALIMENTACION, 48 AGUA, 63 SALUD PUBLICA, 73 VIVIENDA,
74 MIGRACION CLIMATICA y 76 ANTIFRAGILIDAD. Todas tienen evento y estado
en el motor; falta protegerlos contra regresiones.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.engine import Engine
from core.events import EventType
from core.types import Civilization


class TestCategoriasSinTestPropio(unittest.TestCase):

    def test_r023_73_vivienda(self):
        self.assertTrue(hasattr(EventType, "HOUSING_CRISIS"))
        self.assertIn("housing_stress", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "core/economy.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn("target_housing_stress", src)

    def test_r024_74_migracion_climatica(self):
        self.assertTrue(hasattr(EventType, "CLIMATE_MIGRATION"))
        self.assertIn("water_stress", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "modules/m18_planet_ecology.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn("CLIMATE_MIGRATION", src)

    def test_r025_76_antifragilidad(self):
        self.assertTrue(hasattr(EventType, "ANTIFRAGILITY_GAIN"))
        self.assertIn("antifragility", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "core/engine.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn('"antifragility"', src)

    def test_r026_47_alimentacion(self):
        self.assertTrue(hasattr(EventType, "FOOD_SECURITY_CRISIS"))
        self.assertIn("food_security", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "core/engine.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn('"food_security"', src)

    def test_r027_48_agua(self):
        self.assertTrue(hasattr(EventType, "WATER_CRISIS"))
        self.assertIn("water_stress", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "modules/m18_planet_ecology.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn("WATER_CRISIS", src)

    def test_r028_63_salud_publica(self):
        self.assertTrue(hasattr(EventType, "EPIDEMIC"))
        self.assertIn("deaths_per_year", Civilization.__annotations__)
        src = (Path(__file__).resolve().parent.parent / "core/tech_tree.py").read_text(
            encoding="utf-8", errors="ignore")
        self.assertIn("med_", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
