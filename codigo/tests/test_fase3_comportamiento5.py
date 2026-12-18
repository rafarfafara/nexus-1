"""Fase 3 comportamiento, lote 6 — precios, cisma, desigualdad, Kardashev."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.culture import schism_probability
from core.economy import compute_market_price
from core.kardashev_extended import kardashev_to_energy
from core.society import target_gini


class TestComportamiento5(unittest.TestCase):

    def test_c18_precio_sube_con_escasez_y_baja_con_abundancia(self):
        caro = compute_market_price(supply=1.0, demand=4.0)
        barato = compute_market_price(supply=8.0, demand=1.0)
        self.assertGreater(caro, 1.0)
        self.assertLess(barato, 1.0)
        self.assertGreater(caro, barato)

    def test_c19_cisma_sube_con_inestabilidad_y_desigualdad(self):
        estable = schism_probability(0.9, 0.8, 0.2)
        inestable = schism_probability(0.1, 0.8, 0.2)
        desigual = schism_probability(0.9, 0.8, 0.9)
        self.assertGreater(inestable, estable)
        self.assertGreater(desigual, estable)

    def test_c20_gini_objetivo_tiene_joroba_tecnologica_y_sube_con_guerra(self):
        # La funcion es deliberadamente no monotonica (docstring society.py:43):
        # industrializacion concentra; automatizacion post-escasez (tech>8) alivia.
        paz = target_gini(0.5, "democracia", 0.5, 0)
        guerra = target_gini(0.5, "democracia", 0.5, 5)
        industrial = target_gini(2.0, "democracia", 0.5, 0)
        post_escasez = target_gini(20.0, "democracia", 0.5, 0)
        self.assertGreater(guerra, paz)
        self.assertGreater(industrial, paz)
        self.assertLess(post_escasez, industrial)

    def test_c21_energia_kardashev_es_creciente(self):
        e0 = kardashev_to_energy(0.0)
        e1 = kardashev_to_energy(1.0)
        e2 = kardashev_to_energy(2.0)
        self.assertGreater(e1, e0)
        self.assertGreater(e2, e1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
