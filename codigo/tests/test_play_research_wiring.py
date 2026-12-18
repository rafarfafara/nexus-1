"""Rama §54: play_practices → tech_progress_speed. Test de mutación real."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.m21_emergence import EmergenceModule


class ForkRng:
    def __init__(self, form):
        self.form = form

    def chance(self, p):
        return True

    def weighted_choice(self, seq, weights):
        return self.form


class Rng:
    def __init__(self, form):
        self.form = form

    def fork(self, salt=""):
        return ForkRng(self.form)


class FakeBus:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class FakeCiv:
    def __init__(self):
        self.id = 1
        self.name = "Civ"
        self.employment_rate = 0.5
        self.cultural_output = {"ocio": 0.5}
        self.media_reach = 0.5
        self.institutions = []
        self.allies = []
        self.play_practices = {}
        self.tech_effects_accum = {}


class TestPlayResearchWiring(unittest.TestCase):
    def _speed_tras_practica(self, form):
        civ = FakeCiv()
        mod = EmergenceModule.__new__(EmergenceModule)
        mod.a = {"play": 0.08}
        mod.bus = FakeBus()
        mod._play(types.SimpleNamespace(year=100, rng=Rng(form)), civ)
        return civ.tech_effects_accum.get("tech_progress_speed")

    def test_la_forma_cambia_la_velocidad_de_investigacion(self):
        emergente = self._speed_tras_practica("emergente")
        institucional = self._speed_tras_practica("institucional")
        importada = self._speed_tras_practica("importada")
        self.assertGreater(institucional, emergente)
        self.assertGreater(emergente, importada)
        self.assertAlmostEqual(emergente, 1.08, places=5)


if __name__ == "__main__":
    unittest.main()
