"""T0.3 (2/3): future_imaginaries cableado a research_allocation en m5.

Test de mutacion: cambiar el imaginario con todo lo demas constante debe
cambiar la categoria de investigacion elegida con el mismo RNG.
"""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.m5_civilization import CivilizationModule

CATEGORIAS = ("medicine", "agriculture", "communication", "materials", "energy")


class FakeCiv:
    def __init__(self, imaginaries):
        self.id = 1
        self.research_allocation = {c: 10.0 for c in CATEGORIAS}
        self.future_imaginaries = imaginaries


class FakeRng:
    def __init__(self, value):
        self.value = value

    def weighted_choice(self, seq, weights):
        x = self.value * sum(weights)
        acc = 0.0
        for item, weight in zip(seq, weights):
            acc += weight
            if x < acc:
                return item
        return seq[-1]


class TestFutureImaginariesWiring(unittest.TestCase):
    def setUp(self):
        self.mod = CivilizationModule.__new__(CivilizationModule)

    def test_ajuste_no_muta_el_estado(self):
        civ = FakeCiv({"colapso": {"salience": 1.0}})
        original = dict(civ.research_allocation)
        ajustada = self.mod._adjusted_allocation(civ)
        self.assertGreater(ajustada["medicine"], original["medicine"])
        self.assertEqual(civ.research_allocation, original)
        self.assertIsNot(ajustada, civ.research_allocation)

    def test_mutar_imaginario_cambia_la_categoria_elegida(self):
        sin_imaginario = FakeCiv({})
        con_colapso = FakeCiv({"colapso": {"salience": 1.0}})
        # Umbral entre 0.2000 (uniforme) y 0.2012 (con colapso).
        rng1, rng2 = FakeRng(0.2005), FakeRng(0.2005)
        elegida_sin = self.mod._pick_focus_category(
            types.SimpleNamespace(rng=rng1), sin_imaginario)
        elegida_con = self.mod._pick_focus_category(
            types.SimpleNamespace(rng=rng2), con_colapso)
        self.assertNotEqual(elegida_sin, elegida_con)
        self.assertEqual(elegida_sin, "agriculture")
        self.assertEqual(elegida_con, "medicine")

    def test_salience_cero_no_cambia_nada(self):
        civ = FakeCiv({"colapso": {"salience": 0.0}})
        self.assertEqual(self.mod._adjusted_allocation(civ), civ.research_allocation)


if __name__ == "__main__":
    unittest.main()
