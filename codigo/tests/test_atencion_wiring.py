"""Cat. 95 · ATENCIÓN: economía de la atención con efecto en propaganda."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.attention import (
    attention_targets, update_attention_economy, attention_susceptibility_multiplier,
)
from core.diplomacy import Relationship, STATUS_ENEMY
from modules.m16_technosociety import TechnosocietyModule


class Rng:
    def chance(self, p):
        return True


class FakeCiv:
    def __init__(self, economy):
        self.id = 1
        self.name = "Civ"
        self.collapsed = False
        self.media_reach = 0.9
        self.attention_economy = economy
        self.behavioral_bias = {}
        self.stability = 0.8
        self.rights_index = 0.8


class TestAtencionWiring(unittest.TestCase):
    def test_dimensiones_con_inercia(self):
        t = attention_targets(0.8, {"elite": 0.9, "media": 0.5, "masa": 0.1}, 0.5, 100)
        self.assertEqual(set(t), {"captura", "saturacion", "resistencia", "year"})
        primera = update_attention_economy({"captura": 0.0}, t)
        segunda = update_attention_economy(primera, t)
        self.assertGreater(segunda["captura"], primera["captura"])

    def test_resistencia_amortigua_la_susceptibilidad(self):
        resistente = attention_susceptibility_multiplier(
            {"resistencia": 1.0, "captura": 0.0})
        expuesta = attention_susceptibility_multiplier(
            {"resistencia": 0.0, "captura": 1.0})
        self.assertLess(resistente, expuesta)

    def test_mutar_economia_cambia_la_perdida_de_estabilidad(self):
        atacante = FakeCiv({})
        perdidas = []
        for economia in ({"resistencia": 1.0, "captura": 0.0},
                         {"resistencia": 0.0, "captura": 1.0}):
            defensor = FakeCiv(economia)
            defensor.id = 2
            atacante.id = 1
            rel = Relationship(civ_a=1, civ_b=2)
            rel.status = STATUS_ENEMY
            mod = TechnosocietyModule.__new__(TechnosocietyModule)
            mod.propaganda_campaign_chance = 1.0
            mod.bus = types.SimpleNamespace(emit=lambda event: None)
            mod._maybe_propaganda_campaign(types.SimpleNamespace(
                year=100, rng=Rng(),
                relationships={1: rel},
                civilizations={1: atacante, 2: defensor}))
            perdidas.append(0.8 - defensor.stability)
        self.assertLess(perdidas[0], perdidas[1])


if __name__ == "__main__":
    unittest.main()
