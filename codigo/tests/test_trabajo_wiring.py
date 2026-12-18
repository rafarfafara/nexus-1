"""Cat. 71 · TRABAJO: condiciones laborales con efecto en el malestar."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.labor import labor_targets, update_labor_conditions, labor_unrest_multiplier
from modules.m16_technosociety import TechnosocietyModule


class Rng:
    def __init__(self):
        self.probs = []

    def chance(self, p):
        self.probs.append(p)
        return False


class FakeCiv:
    def __init__(self, conditions):
        self.id = 1
        self.name = "Civ"
        self.automation_rate = 0.9
        self.employment_rate = 0.3
        self.rights_index = 0.2
        self.gini = 0.5
        self.stability = 0.8
        self.labor_conditions = conditions


class TestTrabajoWiring(unittest.TestCase):
    def test_condiciones_tres_dimensiones_con_inercia(self):
        t = labor_targets(0.9, 0.3, 0.2, 0.5, 100)
        self.assertEqual(set(t), {"salario", "seguridad", "contrato", "year"})
        inicial = {"salario": 0.0, "seguridad": 1.0}
        primera = update_labor_conditions(inicial, t)
        segunda = update_labor_conditions(primera, t)
        self.assertGreater(primera["salario"], inicial["salario"])
        self.assertGreater(segunda["salario"], primera["salario"])
        self.assertLess(segunda["salario"], t["salario"])
        self.assertEqual(primera["contrato"], "informal")

    def test_peores_condiciones_aumentan_el_malestar(self):
        buenas = labor_unrest_multiplier({"salario": 1.0, "seguridad": 1.0})
        malas = labor_unrest_multiplier({"salario": 0.0, "seguridad": 0.0})
        self.assertGreater(malas, buenas)

    def test_el_modulo_usa_el_multiplicador(self):
        mod = TechnosocietyModule.__new__(TechnosocietyModule)
        mod.automation_unrest_chance = 0.15
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        probs = []
        for conditions in ({"salario": 1.0, "seguridad": 1.0},
                           {"salario": 0.0, "seguridad": 0.0}):
            rng = Rng()
            civ = FakeCiv(conditions)
            mod._maybe_automation_unrest(
                types.SimpleNamespace(year=100, rng=rng,
                                      living_civilizations=lambda: [civ]))
            probs.append(rng.probs[0])
        self.assertGreater(probs[1], probs[0])


if __name__ == "__main__":
    unittest.main()
