"""Cat. 40: aparato penal con efecto real en la ola de crimen."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.justice_apparatus import (
    justice_pressure, justice_record, justice_damping,
)
from modules.m13_law import LawModule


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

    def chance(self, p):
        return self.chance_value

    def uniform(self, a, b):
        return 0.05


class FakeCiv:
    def __init__(self, apparatus, crime=0.9):
        self.id = 1
        self.name = "Civ"
        self.justice_apparatus = apparatus
        self.crime_rate = crime
        self.justice_effectiveness = 0.6
        self.rights_index = 0.5
        self.corruption = 0.4
        self.gini = 0.5
        self.institutions = {"a"}
        self.resilience_profile = {}
        self.population = 1000
        self.stability = 0.5


class TestJusticiaWiring(unittest.TestCase):
    def test_presion_canonica_y_dimensiones(self):
        civ = FakeCiv({})
        p, coeffs = justice_pressure(civ)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("a", coeffs)
        rec = justice_record(civ, 100)
        self.assertEqual(set(rec), {"cobertura", "encarcelamiento",
                                    "organizado", "penas", "year"})

    def test_ausencia_valida_y_escritura(self):
        civ = FakeCiv({})
        mod = LawModule.__new__(LawModule)
        mod.bus = types.SimpleNamespace(emit=lambda e: None)
        mod._maybe_justice_apparatus(
            types.SimpleNamespace(year=100, rng=Rng(chance=False),
                                  living_civilizations=lambda: [civ]))
        self.assertEqual(civ.justice_apparatus, {})
        mod._maybe_justice_apparatus(
            types.SimpleNamespace(year=100, rng=Rng(chance=True),
                                  living_civilizations=lambda: [civ]))
        self.assertIn("cobertura", civ.justice_apparatus)

    def test_cobertura_reduce_el_dano(self):
        alta = justice_damping({"cobertura": 1.0, "penas": "restaurativa"})
        baja = justice_damping({"cobertura": 0.0, "penas": "retributiva"})
        self.assertLess(alta, baja)

    def test_mutar_aparato_cambia_la_perdida(self):
        perdidas = []
        for aparato in ({"cobertura": 1.0, "penas": "restaurativa"},
                        {"cobertura": 0.0, "penas": "retributiva"}):
            civ = FakeCiv(aparato)
            mod = LawModule.__new__(LawModule)
            mod.crime_wave_chance = 1.0
            mod.bus = types.SimpleNamespace(emit=lambda e: None)
            mod._maybe_crime_wave(
                types.SimpleNamespace(year=100, rng=Rng(),
                                      living_civilizations=lambda: [civ]))
            perdidas.append(1000 - civ.population)
        self.assertLess(perdidas[0], perdidas[1])


if __name__ == "__main__":
    unittest.main()
