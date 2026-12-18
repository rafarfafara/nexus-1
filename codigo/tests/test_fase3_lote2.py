"""Fase 3, lote 2 — caracterización de 19, 35, 36, 56, 42 y 43."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.events import EventType
from core.state import SimState
from core.types import Agent, Civilization, Family

MOTOR = Path(__file__).resolve().parent.parent


def src(rel):
    return (MOTOR / rel).read_text(encoding="utf-8", errors="ignore")


class TestCategoriasFase3Lote2(unittest.TestCase):

    def test_r029_19_psicologia(self):
        self.assertIn("mood", Agent.__annotations__)
        self.assertIn("learning", Agent.__annotations__)
        self.assertIn("record_trauma", src("core/social.py"))
        self.assertIn("get_behavioral_modifiers", src("core/social.py"))

    def test_r030_35_sexualidad(self):
        self.assertIn("orientation_affinity", Agent.__annotations__)
        self.assertIn("determine_orientation_affinity", src("core/social.py"))

    def test_r031_36_familia(self):
        self.assertIn("family", Agent.__annotations__)
        self.assertIn("set_family_bond", src("core/social.py"))
        self.assertTrue(hasattr(Family, "__annotations__"))

    def test_r032_56_genero(self):
        self.assertIn("orientation_genetic", src("core/social.py"))
        self.assertIn("MOVEMENT_KINDS", src("core/society.py"))

    def test_r033_42_tecnologia_sociedad(self):
        self.assertTrue(hasattr(EventType, "AUTOMATION_UNREST"))
        self.assertTrue(hasattr(EventType, "PROPAGANDA_CAMPAIGN"))
        self.assertIn("media_reach", Civilization.__annotations__)
        self.assertIn("automation_rate", Civilization.__annotations__)

    def test_r034_43_inteligencia_artificial(self):
        self.assertTrue(hasattr(EventType, "AI_ROGUE"))
        self.assertTrue(hasattr(EventType, "AI_ALIGNMENT_SHIFT"))
        self.assertIn("ai_entities", SimState.__annotations__)
        self.assertIn("ai_level", Civilization.__annotations__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
