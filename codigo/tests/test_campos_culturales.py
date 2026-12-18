"""T0.4: los siete campos culturales dejan de ser promesa incumplida.

Presion qsd canonica, fork propio, registro abierto, ausencia valida y
lector con efecto real. Test de mutacion por campo.
"""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.cultural_fields import (
    FIELDS, PRESSURES, make_records,
    aesthetic_modifier, architectural_modifier, fashion_modifier,
    sport_modifier, leisure_modifier, consumption_modifier,
    complexity_modifier,
)
from modules.m21_emergence import EmergenceModule


class Fork:
    def __init__(self, chance=True):
        self.chance_value = chance

    def chance(self, p):
        return self.chance_value

    def weighted_choice(self, seq, weights):
        return seq[0]


class Rng:
    def __init__(self, chance=True):
        self.chance_value = chance

    def fork(self, salt=""):
        return Fork(self.chance_value)


class FakeCiv:
    def __init__(self):
        self.id = 1
        self.name = "Civ"
        self.literacy = {"elite": 0.5, "media": 0.3, "masa": 0.1}
        self.culture_value = 0.6
        self.institutions = {"a", "b"}
        self.tech_level = 3.0
        self.population = 10000
        self.sectors = {"primario": 0.3, "secundario": 0.2, "terciario": 0.4}
        self.media_reach = 0.6
        self.allies = [1, 2]
        self.stability = 0.7
        self.employment_rate = 0.8
        self.food_security = 0.7
        self.gini = 0.3
        self.gdp = 5000000
        self.known_tech_keys = {"t1", "t2", "t3"}
        for f in FIELDS:
            setattr(self, f, {})


class TestCamposCulturales(unittest.TestCase):
    def test_presion_canonica_de_los_siete(self):
        civ = FakeCiv()
        for field in FIELDS:
            p, coeffs = PRESSURES[field](civ)
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)
            self.assertIn("a", coeffs)
            self.assertGreater(coeffs["a"], 0.0)

    def test_registros_tienen_dimensiones_abiertas(self):
        recs = make_records(FakeCiv(), Fork(), 100)
        self.assertEqual(set(recs), set(FIELDS))
        self.assertIn("criterion", recs["aesthetic_judgments"])
        self.assertIn("material", recs["architectural_styles"])
        self.assertIn("phase", recs["fashion_cycles"])
        self.assertIn("scope", recs["sport_practices"])
        self.assertIn("flows", recs["leisure_patterns"])
        self.assertIn("lectura", recs["consumption_profile"])
        self.assertIn("components", recs["complexity_readings"])

    def test_writer_respeta_ausencia_valida_y_escribe(self):
        civ = FakeCiv()
        mod = EmergenceModule.__new__(EmergenceModule)
        mod.bus = types.SimpleNamespace(emit=lambda e: None)
        mod._cultural_fields(types.SimpleNamespace(year=100, rng=Rng(chance=False)), civ)
        self.assertTrue(all(getattr(civ, f) == {} for f in FIELDS))
        mod._cultural_fields(types.SimpleNamespace(year=100, rng=Rng(chance=True)), civ)
        self.assertFalse(any(getattr(civ, f) == {} for f in FIELDS))

    def test_cada_lector_muta_su_decision(self):
        cases = [
            (aesthetic_modifier, {"criterion": "originalidad"}, {"criterion": "funcion"}),
            (architectural_modifier, {"prestige": 1.0}, {"prestige": 0.0}),
            (fashion_modifier, {"adoption": 1.0}, {"adoption": 0.0}),
            (sport_modifier, {"scope": "global"}, {"scope": "local"}),
            (leisure_modifier, {"flows": 1.0}, {"flows": 0.0}),
            (consumption_modifier, {"lectura": "opulenta"}, {"lectura": "austera"}),
            (complexity_modifier, {"value": 1.0}, {"value": 0.0}),
        ]
        for fn, alto, bajo in cases:
            self.assertGreater(fn(alto), fn(bajo), fn.__name__)


if __name__ == "__main__":
    unittest.main()
