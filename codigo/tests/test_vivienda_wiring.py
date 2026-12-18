"""Cat. 73 · Mercado: estructura interna con efecto en la crisis habitacional."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.housing import (
    housing_market_targets, update_housing_market, housing_crisis_multiplier,
)
from modules.m15_economy2 import Economy2Module


class Rng:
    def __init__(self, value=0.0):
        self.value = value
        self.probs = []

    def chance(self, p):
        self.probs.append(p)
        return self.value < p


class FakeCiv:
    def __init__(self, oferta=0.08, empleo=0.85):
        self.id = 1
        self.name = "Civ"
        self.gini = 0.6
        self.population = 100000
        self.employment_rate = empleo
        self.sectors = {"terciario": oferta}
        self.rights_index = 0.3
        self.housing_stress = 0.9
        self.stability = 0.8
        self.housing_market = {}


class TestViviendaWiring(unittest.TestCase):
    def test_estructura_tiene_dimensiones_e_inercia(self):
        t = housing_market_targets(0.6, 100000, 0.85, {"terciario": 0.08}, 0.3, 100)
        self.assertEqual(set(t), {"demanda", "oferta", "accesibilidad", "tenencia", "year"})
        inicial = {"demanda": 0.0, "oferta": 1.0, "accesibilidad": 0.0}
        primera = update_housing_market(inicial, t)
        segunda = update_housing_market(primera, t)
        self.assertGreater(primera["demanda"], inicial["demanda"])  # inercia
        self.assertGreater(segunda["demanda"], primera["demanda"])
        self.assertLess(segunda["demanda"], t["demanda"])
        self.assertEqual(primera["tenencia"], "concentrada")

    def test_desequilibrio_aumenta_la_crisis(self):
        equilibrado = {"demanda": 0.5, "oferta": 0.5, "accesibilidad": 0.9}
        tensionado = {"demanda": 0.9, "oferta": 0.1, "accesibilidad": 0.2}
        self.assertGreater(housing_crisis_multiplier(tensionado),
                           housing_crisis_multiplier(equilibrado))

    def test_el_modulo_usa_el_multiplicador(self):
        civ = FakeCiv()
        mod = Economy2Module.__new__(Economy2Module)
        mod.housing_crisis_chance = 0.15
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        rng = Rng(value=0.0)
        state = types.SimpleNamespace(year=100, rng=rng,
                                      living_civilizations=lambda: [civ])
        mod._update_housing_and_employment(state)
        self.assertEqual(set(civ.housing_market),
                         {"demanda", "oferta", "accesibilidad", "tenencia", "year"})
        self.assertGreater(rng.probs[0], 0.15)
        self.assertLessEqual(rng.probs[0], 0.15 * 1.15 + 1e-9)


if __name__ == "__main__":
    unittest.main()
