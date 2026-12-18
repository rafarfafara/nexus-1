"""Regresion: Config.load no debe caer silenciosamente a defaults.

El 25/11/2026 dos corridas se hicieron con seed 42 porque el path pasado a
Config.load no existia y el fallback silencioso no avisaba.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import Config


class TestConfigStrict(unittest.TestCase):
    def test_config_inexistente_levanta(self):
        with self.assertRaises(FileNotFoundError):
            Config.load("tests/no_existe_config.toml")

    def test_config_valida_carga_seed(self):
        cfg = Config.load("tests/config_memory_test.toml")
        self.assertEqual(cfg.world.seed, 42)
        self.assertEqual(cfg.year_step, 100)


if __name__ == "__main__":
    unittest.main()
