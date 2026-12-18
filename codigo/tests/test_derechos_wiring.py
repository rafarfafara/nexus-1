"""Cat. 55 · DERECHOS HUMANOS: registro con efecto en el drift de derechos."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.rights import (
    rights_registry_targets, update_rights_registry, rights_drift_multiplier,
)
from modules.m12_society import SocietyModule


class FakeCiv:
    def __init__(self, registry):
        self.id = 1
        self.tech_level = 2.0
        self.government = "estado"
        self.culture_value = 0.5
        self.wars = 0
        self.gini = 0.7
        self.stability = 0.4
        self.rights_index = 0.5
        self.justice_effectiveness = 0.6
        self.corruption = 0.5
        self.institutions = {"legislador"}
        self.identity_groups = []
        self.rights_registry = registry


class TestDerechosWiring(unittest.TestCase):
    def test_registro_cuatro_dimensiones_con_inercia(self):
        t = rights_registry_targets(0.5, 0.6, 0.5, {"a"}, [], 100)
        self.assertEqual(set(t), {"universalidad", "proteccion", "violaciones",
                                  "defensores", "year"})
        primera = update_rights_registry({"universalidad": 0.0}, t)
        segunda = update_rights_registry(primera, t)
        self.assertGreater(segunda["universalidad"], primera["universalidad"])

    def test_defensores_amortiguan_la_erosion(self):
        protegido = rights_drift_multiplier(
            {"universalidad": 1.0, "proteccion": 1.0,
             "defensores": 1.0, "violaciones": 0.0})
        expuesto = rights_drift_multiplier(
            {"universalidad": 0.0, "proteccion": 0.0,
             "defensores": 0.0, "violaciones": 1.0})
        self.assertLess(protegido, expuesto)

    def test_mutar_registro_cambia_el_drift(self):
        finales = []
        for registry in (
            {"universalidad": 1.0, "proteccion": 1.0, "defensores": 1.0,
             "violaciones": 0.0},
            {"universalidad": 0.0, "proteccion": 0.0, "defensores": 0.0,
             "violaciones": 1.0},
        ):
            civ = FakeCiv(registry)
            mod = SocietyModule.__new__(SocietyModule)
            mod._update_gini_and_rights(
                types.SimpleNamespace(year=100,
                                      living_civilizations=lambda: [civ]))
            finales.append(civ.rights_index)
        self.assertNotEqual(finales[0], finales[1])


if __name__ == "__main__":
    unittest.main()
