"""T0.3 (3/3): play_practices cableado a culture_value en m11.

Test de mutacion: cambiar la forma de la practica ludica con todo lo demas
constante debe cambiar el culture_value resultante.
"""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.m11_culture import CultureModule


class FakeCiv:
    def __init__(self, forms):
        self.id = 1
        self.culture_value = 0.5
        self.rights_index = 0.5
        self.gini = 0.3
        self.stability = 0.6
        self.employment_rate = 0.7
        self.play_practices = {f: {"year": 0} for f in forms}
        self.cultural_output = {}


class TestPlayPracticesWiring(unittest.TestCase):
    def setUp(self):
        self.mod = CultureModule.__new__(CultureModule)
        self.mod.art_movement_chance = 0.08

    def _valor_tras_tick(self, forms):
        civ = FakeCiv(forms)
        state = types.SimpleNamespace(living_civilizations=lambda: [civ])
        self.mod._update_cultural_output(state)
        return civ.culture_value, dict(civ.cultural_output)

    def test_la_forma_cambia_el_valor_cultural(self):
        sin, salida = self._valor_tras_tick([])
        emergente, _ = self._valor_tras_tick(["emergente"])
        institucional, _ = self._valor_tras_tick(["institucional"])
        self.assertGreater(emergente, sin)
        self.assertGreater(institucional, sin)
        self.assertNotEqual(emergente, institucional)
        # La salida cultural real no se muta: solo se reutiliza su promedio.
        self.assertEqual(set(salida), {"arte", "moda", "deporte", "ocio"})

    def test_forma_desconocida_no_cambia_nada(self):
        sin, _ = self._valor_tras_tick([])
        desconocida, _ = self._valor_tras_tick(["formina_inexistente"])
        self.assertEqual(sin, desconocida)


if __name__ == "__main__":
    unittest.main()
