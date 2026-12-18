"""Rama §32: utopía → peace_culture. Test de mutación en el call site real."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.m19_security import SecurityModule


class FakeCiv:
    def __init__(self, imaginaries):
        self.id = 1
        self.name = "Civ"
        self.peace_culture = 0.0
        self.future_imaginaries = imaginaries


class FakeBus:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class TestUtopiaPazWiring(unittest.TestCase):
    def _cultura_tras_tratado(self, imaginaries):
        civ = FakeCiv(imaginaries)
        mod = SecurityModule.__new__(SecurityModule)
        mod._state = types.SimpleNamespace(civilizations={1: civ})
        mod.bus = FakeBus()
        mod._on_peace_treaty(types.SimpleNamespace(
            data={"winner": 1, "loser": None}, year=100))
        return civ.peace_culture

    def test_mutar_salience_cambia_la_cultura_de_paz(self):
        sin = self._cultura_tras_tratado({})
        con_utopia = self._cultura_tras_tratado({"utopia": {"salience": 1.0}})
        self.assertGreater(con_utopia, sin)
        otro = self._cultura_tras_tratado({"colapso": {"salience": 1.0}})
        self.assertEqual(sin, otro)


if __name__ == "__main__":
    unittest.main()
