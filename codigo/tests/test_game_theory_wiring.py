"""T0.1: game_theory cableado (tests de mutacion)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.game_theory import payoffs, perceived_payoffs, softmax_weights
from core.diplomacy import CivMemory, KnownCivInfo
from modules.m8_diplomacy import evaluate_war_option


class FakeTerritory:
    def contested_tiles_between(self, a, b):
        return []


class FakeRng:
    def uniform(self, a, b):
        return 1.0


class FakeCiv:
    def __init__(self, cid, military):
        self.id = cid
        self.military_strength = military
        self.government = "estado"
        self.peace_culture = 0.0
        self.trade_agreement_ids = []
        self.collective_memory = []
        self.beliefs_held = {}
        self.belief_id = None
        self.stability = 0.5
        self.gini = 0.3


class FakeRel:
    war_count = 2
    trust = 0.5
    status = "neutral"


class FakeState:
    def __init__(self, reliability):
        self.year = 1000
        self.territory = FakeTerritory()
        self.beliefs = {}
        self.memory_archives = {}
        self.rng = FakeRng()
        mem = CivMemory(civ_id=1)
        mem.known_civs[2] = KnownCivInfo(
            discovered_year=0, known_military_strength=1.0, reliability=reliability)
        self.civ_memories = {1: mem}


class TestGameTheoryWiring(unittest.TestCase):
    def test_percepcion_cambia_la_decision(self):
        """Mutacion: bajar reliability debe cambiar los pesos."""
        real = payoffs(war_value=0.6, trade_benefit=0.3, alliance_value=0.0)
        hist = {"war": 0.2, "trade": 0.05, "alliance": 0.0, "defect": 0.1}
        alta = softmax_weights(perceived_payoffs(real, 0.95, hist), 2.0)
        baja = softmax_weights(perceived_payoffs(real, 0.2, hist), 2.0)
        self.assertNotEqual(round(alta["war"], 4), round(baja["war"], 4))
        self.assertGreater(alta["war"], baja["war"])
        self.assertAlmostEqual(sum(alta.values()), 1.0, places=5)

    def test_evaluar_war_option_usa_la_confianza_real(self):
        """Mutacion: misma correlacion, distinta reliability -> distinto valor."""
        attacker, defender = FakeCiv(1, 2.0), FakeCiv(2, 1.0)
        alta = evaluate_war_option(FakeState(0.95), attacker, defender, FakeRel())
        baja = evaluate_war_option(FakeState(0.2), attacker, defender, FakeRel())
        self.assertNotEqual(round(alta, 6), round(baja, 6))
        self.assertGreater(alta, baja)


if __name__ == "__main__":
    unittest.main()
