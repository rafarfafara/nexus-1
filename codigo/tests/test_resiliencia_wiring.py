"""Cat. 75 · RESILIENCIA: perfil con tres dimensiones y efecto en crisis."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.resilience import (
    resilience_targets, update_resilience_profile, resilience_damping,
)
from modules.m17_history import HistoryModule
from modules.m18_planet_ecology import PlanetEcologyModule


class Rng:
    def chance(self, p):
        return True

    def uniform(self, a, b):
        return 0.08


class FakeCiv:
    def __init__(self, profile):
        self.id = 1
        self.name = "Civ"
        self.antifragility = 0.8
        self.food_security = 0.1
        self.stability = 0.8
        self.gini = 0.3
        self.water_stress = 0.0
        self.population = 100000
        self.resilience_profile = profile


class TestResilienciaWiring(unittest.TestCase):
    def test_perfil_tres_dimensiones_con_inercia(self):
        t = resilience_targets(0.8, 0.2, 0.9, 0.3, 100)
        self.assertEqual(set(t), {"absorcion", "adaptacion", "transformacion", "year"})
        inicial = {"absorcion": 0.0, "adaptacion": 0.0, "transformacion": 0.0}
        primera = update_resilience_profile(inicial, t)
        segunda = update_resilience_profile(primera, t)
        self.assertGreater(primera["absorcion"], inicial["absorcion"])
        self.assertGreater(segunda["absorcion"], primera["absorcion"])

    def test_damping_combina_las_tres_dimensiones(self):
        bajo = resilience_damping({"absorcion": 0.0, "adaptacion": 0.0,
                                   "transformacion": 0.0})
        alto = resilience_damping({"absorcion": 1.0, "adaptacion": 1.0,
                                   "transformacion": 1.0})
        self.assertLess(alto, bajo)
        self.assertGreaterEqual(alto, 0.5)

    def test_m17_escribe_el_perfil(self):
        civ = FakeCiv({})
        mod = HistoryModule.__new__(HistoryModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        mod._last_stability = {1: 0.2}
        state = types.SimpleNamespace(year=100, rng=Rng(),
                                      living_civilizations=lambda: [civ])
        mod._update_antifragility(state)
        self.assertEqual(set(civ.resilience_profile),
                         {"absorcion", "adaptacion", "transformacion", "year"})

    def test_mutar_perfil_cambia_la_perdida_de_poblacion(self):
        perfiles = [
            {"absorcion": 1.0, "adaptacion": 1.0, "transformacion": 1.0},
            {"absorcion": 0.0, "adaptacion": 0.0, "transformacion": 0.0},
        ]
        perdidas = []
        for perfil in perfiles:
            civ = FakeCiv(perfil)
            mod = PlanetEcologyModule.__new__(PlanetEcologyModule)
            mod.food_security_crisis_chance = 1.0
            mod.water_crisis_chance = 0.0
            mod.bus = types.SimpleNamespace(emit=lambda event: None)
            mod._maybe_food_water_crisis(
                types.SimpleNamespace(year=100, rng=Rng(),
                                      living_civilizations=lambda: [civ]))
            perdidas.append(100000 - civ.population)
        self.assertLess(perdidas[0], perdidas[1])


if __name__ == "__main__":
    unittest.main()
