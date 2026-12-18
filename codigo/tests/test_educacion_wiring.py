"""Cat. 22: sistema educativo con efecto real en la alfabetización."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.education_system import (
    education_pressure, education_record, education_literacy_multiplier,
)
from modules.m14_knowledge import KnowledgeModule


class Fork:
    def __init__(self, chance=True):
        self.chance_value = chance

    def chance(self, p):
        return self.chance_value


class Rng:
    def __init__(self, chance=True):
        self.chance_value = chance

    def fork(self, salt=""):
        return Fork(self.chance_value)


class FakeCiv:
    def __init__(self, system):
        self.id = 1
        self.name = "Civ"
        self.education_system = system
        self.information_regime = {}
        self.literacy = {"elite": 0.5, "media": 0.3, "masa": 0.1}
        self.institutions = {"biblioteca", "universidad", "academia", "observatorio"}
        self.rights_index = 0.8
        self.gini = 0.3
        self.research_allocation = {"energy": 40.0, "medicine": 10.0}
        self.tech_level = 3.0
        self.researching_tech_key = None
        self.research_progress_years = 0.0
        self.citizen_science = {}


class TestEducacionWiring(unittest.TestCase):
    def test_presion_y_registro(self):
        civ = FakeCiv({})
        p, coeffs = education_pressure(civ)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("a", coeffs)
        rec = education_record(civ, 100)
        self.assertEqual(set(rec), {"cobertura", "curriculo", "metodo",
                                    "evaluacion", "credenciales", "year"})

    def test_ausencia_valida_y_escritura(self):
        civ = FakeCiv({})
        mod = KnowledgeModule.__new__(KnowledgeModule)
        mod.bus = types.SimpleNamespace(emit=lambda e: None)
        mod._maybe_education_system(
            types.SimpleNamespace(year=100, rng=Rng(chance=False),
                                  living_civilizations=lambda: [civ]))
        self.assertEqual(civ.education_system, {})
        mod._maybe_education_system(
            types.SimpleNamespace(year=100, rng=Rng(chance=True),
                                  living_civilizations=lambda: [civ]))
        self.assertIn("curriculo", civ.education_system)

    def test_metodo_dialogico_acelera_mas(self):
        dialogico = education_literacy_multiplier(
            {"cobertura": 1.0, "metodo": "dialogico"})
        memoristico = education_literacy_multiplier(
            {"cobertura": 1.0, "metodo": "memoristico"})
        self.assertGreater(dialogico, memoristico)

    def test_mutar_sistema_cambia_la_alfabetizacion(self):
        finales = []
        for system in ({"cobertura": 1.0, "metodo": "dialogico"},
                       {"cobertura": 0.0, "metodo": "memoristico"}):
            civ = FakeCiv(system)
            mod = KnowledgeModule.__new__(KnowledgeModule)
            mod.literacy_milestone_step = 0.25
            mod.bus = types.SimpleNamespace(emit=lambda e: None)
            mod._update_literacy(
                types.SimpleNamespace(year=100,
                                      living_civilizations=lambda: [civ]))
            finales.append(civ.literacy["elite"])
        self.assertNotEqual(finales[0], finales[1])


if __name__ == "__main__":
    unittest.main()
