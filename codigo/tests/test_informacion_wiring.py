"""Cat. 81 · INFORMACIÓN: régimen con presión qsd y efecto en alfabetización."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.information import (
    information_pressure, information_regime, information_literacy_multiplier,
)
from modules.m14_knowledge import KnowledgeModule


class Fork:
    def chance(self, p):
        return True


class Rng:
    def fork(self, salt=""):
        return Fork()


class FakeCiv:
    def __init__(self, regime):
        self.id = 1
        self.name = "Civ"
        self.ip_regime = "patentado"
        self.literacy = {"elite": 0.5, "media": 0.3, "masa": 0.1}
        self.media_reach = 0.5
        self.rights_index = 0.4
        self.information_regime = regime
        self.gini = 0.4
        self.tech_level = 2.0
        self.researching_tech_key = None
        self.research_progress_years = 0.0
        self.citizen_science = {}


class TestInformacionWiring(unittest.TestCase):
    def test_presion_canonica_y_tres_dimensiones(self):
        p, factors = information_pressure("abierto", {"elite": 0.5, "media": 0.3,
                                                      "masa": 0.1}, 0.5, 0.4)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("a", factors)
        r = information_regime("abierto", {"elite": 0.5}, 0.5, 0.4, 100)
        self.assertEqual(set(r), {"privacidad", "soberania", "flujo", "year"})

    def test_flujo_acelera_la_alfabetizacion(self):
        abierto = information_literacy_multiplier(information_regime(
            "abierto", {"elite": 0.5}, 1.0, 0.9, 100))
        patentado = information_literacy_multiplier(information_regime(
            "patentado", {"elite": 0.5}, 0.0, 0.1, 100))
        self.assertGreater(abierto, patentado)

    def test_el_modulo_escribe_el_regimen(self):
        civ = FakeCiv({})
        mod = KnowledgeModule.__new__(KnowledgeModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        mod._maybe_information_regime(
            types.SimpleNamespace(year=100, rng=Rng(),
                                  living_civilizations=lambda: [civ]))
        self.assertEqual(set(civ.information_regime),
                         {"privacidad", "soberania", "flujo", "year"})

    def test_mutar_regimen_cambia_la_alfabetizacion(self):
        finales = []
        for regime in (information_regime("abierto", {"elite": 0.5}, 1.0, 0.9, 100),
                       information_regime("patentado", {"elite": 0.5}, 0.0, 0.1, 100)):
            civ = FakeCiv(regime)
            mod = KnowledgeModule.__new__(KnowledgeModule)
            mod.literacy_milestone_step = 0.25
            mod.bus = types.SimpleNamespace(emit=lambda event: None)
            mod._update_literacy(
                types.SimpleNamespace(year=100,
                                      living_civilizations=lambda: [civ]))
            finales.append(civ.literacy["elite"])
        self.assertNotEqual(finales[0], finales[1])


if __name__ == "__main__":
    unittest.main()
