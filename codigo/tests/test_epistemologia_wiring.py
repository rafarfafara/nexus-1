"""T0.3 (1/3): epistemologia cableada a la seleccion de investigacion.

Tests de mutacion: cambiar `worldview["epistemologia"]["kind"]` con todo lo
demas constante debe cambiar los pesos y, con el mismo RNG, la tecnologia
elegida. No son tests de existencia de funcion.
"""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.m5_civilization import CivilizationModule


class FakeTech:
    def __init__(self, key, tier, cross):
        self.key = key
        self.tier = tier
        self.requires_other_category = [("otra", 1)] if cross else []


class FakeCiv:
    def __init__(self, kind, known=()):
        self.id = 1
        self.research_allocation = {"agriculture": 10.0, "energy": 10.0}
        self.worldview = {"epistemologia": {"kind": kind}} if kind else {}
        self.literacy = {"elite": 0.5, "media": 0.5, "masa": 0.5}
        self.known_tech_keys = set(known)
        self.behavioral_bias = {}


class FakeRng:
    """Ruleta determinista: expone los pesos que recibio."""
    def __init__(self, value):
        self.value = value
        self.pesos = None

    def weighted_choice(self, seq, weights):
        self.pesos = list(weights)
        x = self.value * sum(weights)
        acc = 0.0
        for item, weight in zip(seq, weights):
            acc += weight
            if x < acc:
                return item[1].key
        return seq[-1][1].key


class TestEpistemologiaWiring(unittest.TestCase):
    def setUp(self):
        self.mod = CivilizationModule.__new__(CivilizationModule)
        # A cruza categorias y es de tier bajo; B no cruza y es de tier alto.
        self.candidates = [
            ("agriculture", FakeTech("cruzada", tier=1, cross=True)),
            ("energy", FakeTech("profunda", tier=5, cross=False)),
        ]
        self.state = types.SimpleNamespace(rng=FakeRng(0.5))

    def test_kind_cambia_los_pesos_del_motor(self):
        auto = self.mod._research_weights(self.state, FakeCiv("auto"), self.candidates)
        rule = self.mod._research_weights(self.state, FakeCiv("rule"), self.candidates)
        chaos = self.mod._research_weights(self.state, FakeCiv("chaos"), self.candidates)
        sin_campo = self.mod._research_weights(self.state, FakeCiv(None), self.candidates)
        self.assertEqual(sin_campo, [10.0, 10.0])
        self.assertGreater(auto[0], auto[1])       # exploration favorece cruzada
        self.assertGreater(rule[1], rule[0])       # profundizacion favorece tier alto
        self.assertNotEqual(auto, rule)
        self.assertNotEqual(auto, chaos)

    def test_mutar_kind_cambia_la_tecnologia_elegida(self):
        """Mismo RNG, distinto kind -> distinta decision real."""
        elegidas = {}
        for kind in ("auto", "rule"):
            rng = FakeRng(0.5)
            state = types.SimpleNamespace(rng=rng)
            pesos = self.mod._research_weights(state, FakeCiv(kind), self.candidates)
            elegidas[kind] = rng.weighted_choice(self.candidates, pesos)
        self.assertNotEqual(elegidas["auto"], elegidas["rule"])
        self.assertEqual(elegidas["auto"], "cruzada")
        self.assertEqual(elegidas["rule"], "profunda")

    def test_chaos_huye_de_categorias_ya_exploradas(self):
        nueva = self.mod._research_weights(
            self.state, FakeCiv("chaos", known=[]), self.candidates)
        explorada = self.mod._research_weights(
            self.state, FakeCiv("chaos", known=["agri_gathering"] * 10), self.candidates)
        self.assertGreater(nueva[0], explorada[0])


if __name__ == "__main__":
    unittest.main()
