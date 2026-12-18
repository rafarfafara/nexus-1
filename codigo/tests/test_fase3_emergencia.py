"""Fase 3 comportamiento, lote 3 — módulo 21 de emergencia."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.events import EventBus, EventType
from core.rng import Rng
from core.types import Civilization
from modules.m21_emergence import EmergenceModule


def make_state(civ):
    return SimpleNamespace(
        year=20_000, rng=Rng(42), beliefs={}, relationships={},
        ledger_archives={}, shared_worlds={}, sustainability_archives={},
        living_civilizations=lambda: [civ],
    )


def make_civ():
    c = Civilization(id=1, name="t", species_id=1, born_year=0, lat=0.0, lon=0.0)
    c.literacy = {"elite": 0.9, "media": 0.8, "masa": 0.7}
    c.institutions = {"universidad", "academia"}
    c.beliefs_held = {1: 0.5, 2: 0.5}
    c.justice_effectiveness = 0.9
    c.rights_index = 0.9
    c.stability = 0.9
    c.gini = 0.2
    c.employment_rate = 0.3
    c.food_security = 0.9
    c.cultural_output = {"ocio": 0.8}
    c.media_reach = 0.9
    c.allies = {2}
    c.ai_level = 0.9
    c.tech_level = 1.2
    c.known_tech_keys = {"comm_internet"}
    c.corruption = 0.1
    c.housing_stress = 0.8
    c.identity_groups = []
    c.trade_agreement_ids = {1}
    c.culture_value = 0.9
    c.languages_spoken = {1: 1.0}
    return c


class TestEmergencia(unittest.TestCase):

    def test_c10_emergencia_emite_eventos_con_coeficientes_derivados(self):
        bus = EventBus(verbose=False)
        cfg = SimpleNamespace(tuned={k: 1.0 for k in (
            "philosophy_articulation_anchor", "foresight_articulation_anchor",
            "ethos_codification_anchor", "art_movement_chance",
            "institution_founding_chance", "tech_leakage_chance",
            "currency_collapse_chance", "propaganda_campaign_chance",
            "circular_economy_adoption_chance", "behavioral_asym_anchor")})
        mod = EmergenceModule(cfg, bus)
        state = make_state(make_civ())
        mod.setup(state)
        mod.tick(state, 20_000)

        tipos = {e.type for e in bus.log}
        self.assertIn(EventType.WORLDVIEW_ARTICULATED, tipos)
        self.assertIn(EventType.ETHOS_CODIFIED, tipos)
        self.assertIn(EventType.BEHAVIORAL_BIAS_ACTED, tipos)
        for e in bus.log:
            self.assertIn("coeffs", e.data)
            self.assertIn("p", e.data["coeffs"])
            self.assertGreaterEqual(e.data["coeffs"]["p"], 0.0)
            self.assertLessEqual(e.data["coeffs"]["p"], 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
