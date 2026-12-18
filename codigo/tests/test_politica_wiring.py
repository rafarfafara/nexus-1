"""Cat. 16: instituciones políticas canalizan el conflicto antes de la guerra civil."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.political_institutions import (
    political_pressure, political_record, civil_war_damping,
)
from modules.m9_politics import PoliticsModule


class Fork:
    def __init__(self, chance=True):
        self.chance_value = chance

    def chance(self, p):
        return self.chance_value


class Rng:
    def __init__(self, chance=True):
        self.chance_value = chance
        self.probs = []

    def fork(self, salt=""):
        return Fork(self.chance_value)

    def chance(self, p):
        self.probs.append(p)
        return self.chance_value

    def uniform(self, a, b):
        return 0.1


class FakeFaction:
    def __init__(self, fid, support):
        self.id = fid
        self.ideology = "ideologia"
        self.population_support = support
        self.military_strength = 0.5
        self.name = "f"


class FakeCiv:
    def __init__(self, inst, n_inst=4):
        self.id = 1
        self.name = "Civ"
        self.political_institutions = inst
        self.government = "estado"
        self.institutions = set(range(n_inst))
        self.rights_index = 0.8
        self.literacy = {"elite": 0.9, "media": 0.5, "masa": 0.2}
        self.population = 10000
        self.stability = 0.2
        self.faction_ids = [1, 2]
        self.ruler_id = None
        self.dynasty_name = ""


class TestPoliticaWiring(unittest.TestCase):
    def test_presion_y_registro(self):
        state = types.SimpleNamespace(factions={})
        civ = FakeCiv({})
        p, coeffs = political_pressure(civ, state)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("a", coeffs)
        rec = political_record(civ, state, 100)
        self.assertEqual(set(rec), {"poderes", "sufragio", "burocracia",
                                    "representacion", "forma", "year"})

    def test_ausencia_valida_y_escritura(self):
        state = types.SimpleNamespace(factions={})
        civ = FakeCiv({})
        mod = PoliticsModule.__new__(PoliticsModule)
        mod.bus = types.SimpleNamespace(emit=lambda e: None)
        mod._maybe_political_institutions(
            types.SimpleNamespace(year=100, rng=Rng(chance=False),
                                  living_civilizations=lambda: [civ],
                                  factions={}))
        self.assertEqual(civ.political_institutions, {})
        mod._maybe_political_institutions(
            types.SimpleNamespace(year=100, rng=Rng(chance=True),
                                  living_civilizations=lambda: [civ],
                                  factions={}))
        self.assertIn("sufragio", civ.political_institutions)

    def test_representacion_caniza_la_guerra_civil(self):
        alta = civil_war_damping({"sufragio": 1.0, "representacion": 1.0,
                                  "poderes": "separado"})
        baja = civil_war_damping({"sufragio": 0.0, "representacion": 0.0,
                                  "poderes": "unificado"})
        self.assertLess(alta, baja)

    def test_mutar_instituciones_cambia_la_probabilidad(self):
        probs = []
        for inst in ({"sufragio": 1.0, "representacion": 1.0, "poderes": "separado"},
                     {"sufragio": 0.0, "representacion": 0.0, "poderes": "unificado"}):
            civ = FakeCiv(inst)
            mod = PoliticsModule.__new__(PoliticsModule)
            mod.bus = types.SimpleNamespace(emit=lambda e: None)
            mod.config = types.SimpleNamespace(tuned={})
            rng = Rng(chance=False)
            state = types.SimpleNamespace(
                year=100, rng=rng,
                living_civilizations=lambda: [civ],
                factions={1: FakeFaction(1, 0.5), 2: FakeFaction(2, 0.4)},
                rulers={})
            mod._maybe_civil_war(state)
            probs.append(rng.probs[0])
        self.assertLess(probs[0], probs[1])


if __name__ == "__main__":
    unittest.main()
