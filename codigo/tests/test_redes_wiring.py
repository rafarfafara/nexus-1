"""Cat. 80 · REDES: agregado de red con efecto en el préstamo cultural."""
from __future__ import annotations

import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.networks import (
    network_topology_targets, update_network_topology, network_borrow_multiplier,
)
from modules.m11_culture import CultureModule


class FakeCiv:
    def __init__(self):
        self.id = 1
        self.species_id = 1
        self.network_topology = {}


class TestRedesWiring(unittest.TestCase):
    def test_topologia_tres_dimensiones_con_inercia(self):
        agents = [types.SimpleNamespace(social_network_size=n)
                  for n in (1, 2, 5, 8)]
        t = network_topology_targets(agents, 100)
        self.assertEqual(set(t), {"grado_medio", "clustering", "densidad", "year"})
        primera = update_network_topology({"grado_medio": 0.0}, t)
        segunda = update_network_topology(primera, t)
        self.assertGreater(segunda["grado_medio"], primera["grado_medio"])
        self.assertEqual(t["clustering"], 0.5)

    def test_mutar_agentes_cambia_la_topologia_y_el_prestamo(self):
        mod = CultureModule.__new__(CultureModule)
        resultados = []
        for sizes in ((0, 0, 0, 0), (6, 7, 8, 9)):
            civ = FakeCiv()
            state = types.SimpleNamespace(
                year=100,
                agents={i: types.SimpleNamespace(alive=True, species_id=1,
                                                 social_network_size=n)
                        for i, n in enumerate(sizes)},
                living_civilizations=lambda: [civ],
            )
            mod._update_network_topology(state)
            resultados.append(network_borrow_multiplier(civ.network_topology))
        self.assertGreater(resultados[1], resultados[0])


if __name__ == "__main__":
    unittest.main()
