"""Fase 3, lote 4 — caracterización de 25, 26, 27, 28, 29 y 37."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.events import EventType
from core.types import Civilization

MOTOR = Path(__file__).resolve().parent.parent


def src(rel):
    return (MOTOR / rel).read_text(encoding="utf-8", errors="ignore")


class TestCategoriasFase3Lote4(unittest.TestCase):

    def test_r041_25_arte(self):
        self.assertTrue(hasattr(EventType, "ART_MOVEMENT_EMERGED"))
        self.assertIn("cultural_output", Civilization.__annotations__)
        self.assertIn("compute_cultural_output", src("core/culture.py"))

    def test_r042_26_medios(self):
        self.assertTrue(hasattr(EventType, "PROPAGANDA_CAMPAIGN"))
        self.assertIn("media_reach", Civilization.__annotations__)
        self.assertIn("target_media_reach", src("core/media.py"))

    def test_r043_27_medicina(self):
        self.assertTrue(hasattr(EventType, "EPIDEMIC"))
        self.assertTrue(hasattr(EventType, "DISEASE_OUTBREAK_LOCAL"))
        self.assertIn("epidemic_resistance", src("modules/m5_civilization.py"))

    def test_r044_28_guerra(self):
        self.assertTrue(hasattr(EventType, "WAR_DECLARED"))
        self.assertTrue(hasattr(EventType, "BATTLE"))
        self.assertIn("evaluate_war_option", src("modules/m8_diplomacy.py"))

    def test_r045_29_diplomacia(self):
        self.assertTrue(hasattr(EventType, "PEACE_TREATY"))
        self.assertTrue(hasattr(EventType, "ALLIANCE_FORMED"))
        self.assertIn("trade_agreement_ids", Civilization.__annotations__)

    def test_r046_37_edad_generaciones(self):
        self.assertTrue(hasattr(EventType, "AGENT_LIFE_STAGE_CHANGED"))
        self.assertIn("life_stage_for_age", src("core/social.py"))
        self.assertIn("generation_length", src("core/memory_engine.py"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
