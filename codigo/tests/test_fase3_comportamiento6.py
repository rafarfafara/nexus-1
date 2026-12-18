"""Fase 3 comportamiento, lote 7 — lenguaje, fe, alfabetización, ciber."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.belief_engine import diffusion_rate
from core.culture import drift_vocabulary
from core.knowledge import literacy_research_multiplier
from core.rng import Rng
from core.security import cyber_attack_feasible


def creyente():
    return SimpleNamespace(id=1, belief_id=1, beliefs_held={1: 1.0},
                           culture_value=0.6, rights_index=0.6, gini=0.3,
                           stability=0.8, employment_rate=0.7,
                           institutions=set())


class TestComportamiento6(unittest.TestCase):

    def test_c22_deriva_linguistica_es_determinista_y_cambia_vocabulario(self):
        vocab = bytes(range(32))
        a = drift_vocabulary(vocab, Rng(42).fork(salt="lang"), 10.0)
        b = drift_vocabulary(vocab, Rng(42).fork(salt="lang"), 10.0)
        self.assertEqual(a, b)
        self.assertNotEqual(a, vocab)

    def test_c23_odio_cierra_la_puerta_a_la_difusion_de_fe(self):
        origen = creyente()
        destino = creyente()
        beliefs = {1: SimpleNamespace(kind="monoteista", deities=2)}
        sin_odio = diffusion_rate(origen, destino, beliefs, 0.0)
        con_odio = diffusion_rate(origen, destino, beliefs, 0.8)
        self.assertGreater(sin_odio, 0.0)
        self.assertLess(con_odio, sin_odio)

    def test_c24_alfabetizacion_pesada_a_la_elite_multiplica_investigacion(self):
        bajo = literacy_research_multiplier({"elite": 0.1, "media": 0.1, "masa": 0.1})
        alto = literacy_research_multiplier({"elite": 0.9, "media": 0.8, "masa": 0.7})
        self.assertGreater(alto, bajo)
        elite_sola = literacy_research_multiplier({"elite": 1.0, "media": 0.0, "masa": 0.0})
        masa_sola = literacy_research_multiplier({"elite": 0.0, "media": 0.0, "masa": 1.0})
        self.assertGreater(elite_sola, masa_sola)

    def test_c25_ciberataque_exige_piso_tecnologico(self):
        self.assertFalse(cyber_attack_feasible(0.2))
        self.assertTrue(cyber_attack_feasible(1.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
