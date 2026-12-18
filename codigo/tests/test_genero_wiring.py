"""Cat. 56 · GÉNERO: normas institucionales con efecto en movimientos."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.gender import (
    gender_pressure, gender_record, gender_movement_multiplier,
)
from core.society import SocialMovement
from modules.m21_emergence import EmergenceModule
from modules.m12_society import SocietyModule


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
    def __init__(self, norms, strength=0.1):
        self.id = 1
        self.name = "Civ"
        self.gender_norms = norms
        self.rights_index = 0.4
        self.employment_rate = 0.6
        self.institutions = {"legislador"}
        self.identity_groups = []
        self.gini = 0.6
        self.stability = 0.5
        self.social_movements = [SocialMovement(
            id=1, civ_id=1, kind="prueba", born_year=100,
            demand=0.5, strength=strength)]

    @property
    def active(self):
        return True


class TestGeneroWiring(unittest.TestCase):
    def test_presion_y_registro_tres_dimensiones(self):
        p, coeffs = gender_pressure(0.4, 0.6, {"a"}, [])
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 1.0)
        self.assertIn("f_rights", coeffs)
        r = gender_record(0.4, 0.6, {"a"}, [], 100)
        self.assertEqual(set(r), {"participacion", "division_trabajo",
                                  "representacion", "year"})

    def test_normas_restrictivas_fortalecen_movimientos(self):
        restrictivas = gender_movement_multiplier(
            {"participacion": 0.0, "representacion": 0.0})
        inclusivas = gender_movement_multiplier(
            {"participacion": 1.0, "representacion": 1.0})
        self.assertGreater(restrictivas, inclusivas)

    def test_ausencia_valida_no_escribe(self):
        civ = FakeCiv({})
        mod = EmergenceModule.__new__(EmergenceModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        mod._gender_norms(types.SimpleNamespace(year=100, rng=Rng(value=1.0)), civ)
        self.assertEqual(civ.gender_norms, {})

    def test_mutar_normas_cambia_la_fuerza_del_movimiento(self):
        finales = []
        for norms in ({"participacion": 1.0, "representacion": 1.0},
                      {"participacion": 0.0, "representacion": 0.0}):
            civ = FakeCiv(norms)
            mod = SocietyModule.__new__(SocietyModule)
            mod.movement_resolution_chance = 0.0
            mod.bus = types.SimpleNamespace(emit=lambda event: None)
            state = types.SimpleNamespace(
                year=100, rng=Rng(value=0.0),
                living_civilizations=lambda: [civ])
            mod._update_movements(state)
            finales.append(civ.social_movements[0].strength)
        # En este contexto el delta es negativo (derechos bajos, gini alto):
        # el multiplicador mayor acelera la caida, no el crecimiento.
        self.assertNotEqual(finales[0], finales[1])
        self.assertLess(finales[1], finales[0])


if __name__ == "__main__":
    unittest.main()
