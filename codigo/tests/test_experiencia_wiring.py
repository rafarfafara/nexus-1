"""Cat. 96 · ECONOMÍA DE LA EXPERIENCIA: campo qsd con efecto cultural."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.experience import (
    experience_pressure, experience_record, experience_culture_multiplier,
)
from modules.m21_emergence import EmergenceModule
from modules.m11_culture import CultureModule


class Fork:
    def __init__(self, value):
        self.value = value

    def chance(self, p):
        return self.value < p


class Rng:
    def __init__(self, value=0.0):
        self.value = value

    def fork(self, salt=""):
        return Fork(self.value)


class FakeCiv:
    def __init__(self, economy, output=None):
        self.id = 1
        self.name = "Civ"
        self.experience_economy = economy
        self.cultural_output = output or {}
        self.play_practices = {}
        self.sectors = {"terciario": 0.3}
        self.media_reach = 0.6
        self.culture_value = 0.5
        self.rights_index = 0.5
        self.gini = 0.3
        self.stability = 0.6
        self.employment_rate = 0.7


class TestExperienciaWiring(unittest.TestCase):
    def test_presion_y_registro_tres_dimensiones(self):
        p, coeffs = experience_pressure(
            {"ocio": 0.6, "arte": 0.5}, 0.3, 0.6, 0.5)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("f_ocio", coeffs)
        r = experience_record({"ocio": 0.6, "deporte": 0.4, "arte": 0.2}, 0.3, 0.6, 100)
        self.assertEqual(set(r), {"peso_experiencia", "diversidad", "acceso", "year"})

    def test_ausencia_valida_no_escribe(self):
        civ = FakeCiv({})
        mod = EmergenceModule.__new__(EmergenceModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        mod._experience(types.SimpleNamespace(year=100, rng=Rng(value=1.0)), civ)
        self.assertEqual(civ.experience_economy, {})

    def test_el_modulo_escribe_con_fork(self):
        civ = FakeCiv({})
        mod = EmergenceModule.__new__(EmergenceModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        mod._experience(types.SimpleNamespace(year=100, rng=Rng(value=0.0)), civ)
        self.assertEqual(set(civ.experience_economy),
                         {"peso_experiencia", "diversidad", "acceso", "year"})

    def test_mutar_experiencia_cambia_el_valor_cultural(self):
        finales = []
        for economy in ({}, experience_record(
                {"ocio": 1.0, "deporte": 1.0, "arte": 1.0}, 1.0, 1.0, 100)):
            civ = FakeCiv(economy)
            mod = CultureModule.__new__(CultureModule)
            mod._update_cultural_output(
                types.SimpleNamespace(year=100,
                                      living_civilizations=lambda: [civ]))
            finales.append(civ.culture_value)
        self.assertGreater(finales[1], finales[0])


if __name__ == "__main__":
    unittest.main()
