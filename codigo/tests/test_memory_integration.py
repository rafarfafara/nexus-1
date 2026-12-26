"""
Test de integración: determinismo bit a bit y golden de memoria.

Corre la simulación corta (seed 42, stop 1.6M años, llega a 2 civs con
memoria colectiva) y verifica:
  * determinismo: dos corridas de la misma config producen el mismo
    snapshot canónico (sha256 del JSON idéntico), verificado offline con
    scripts/determinism_check.py (dos corridas completas dieron el mismo
    hash); acá se verifica contra el golden congelado, cuyo hash de
    eventos redondea los float para no depender del Python ni del SO;
  * golden: el snapshot coincide con tests/golden_memory.json;
  * invariantes sobre el estado real de la corrida (decay acotado,
    fingerprints de 32 bytes, saliencia acotada, oficial congela decay).

ES LENTO (~5 a 8 min: la fase de evolución domina el costo). No corre con
el resto de la suite rápida:
    python -m unittest tests.test_memory_integration
"""

from __future__ import annotations
import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

GOLDEN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "golden_memory.json")


class TestMemoryIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.determinism_check import run_summary
        cls.snap = run_summary(stop_at=1_600_000, seed=42)
        with open(GOLDEN_PATH, encoding="utf-8") as f:
            cls.golden = json.load(f)

    def test_completa(self):
        self.assertFalse(self.snap.get("incomplete"), "la corrida debe llegar a 1.6M años")

    def test_golden_bit_a_bit(self):
        """El snapshot canónico de hoy coincide con el golden congelado
        (que a su vez verificó idéntico contra una segunda corrida)."""
        mine = json.dumps(self.snap, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
        gold = json.dumps(self.golden, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
        hm = hashlib.sha256(mine).hexdigest()
        hg = hashlib.sha256(gold).hexdigest()
        self.assertEqual(hm, hg,
                         f"la corrida divergió del golden\n  mine={hm}\n  gold={hg}")

    def test_hay_civilizaciones_con_memoria(self):
        self.assertGreaterEqual(self.snap["total_civilizations"], 2)
        self.assertGreaterEqual(len(self.snap["archives"]), 2)

    def test_invariantes_en_estado_real(self):
        from core.config import Config
        from core.engine import Engine
        from core.memory_engine import salience, distortion_rate
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = 42
        cfg.stop_at = 1_600_000
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()
        engine.run()
        state = engine.state
        for civ in state.civilizations.values():
            for m in civ.collective_memory:
                # decay siempre acotado
                self.assertGreaterEqual(m.decay, 0.0)
                self.assertLessEqual(m.decay, 1.0)
                # huella de contenido presente y de 32 bytes
                fp = m.metadata.get("fingerprint")
                self.assertIsNotNone(fp)
                self.assertEqual(len(fp), 32)
                # distorsión normalizada acotada
                self.assertGreaterEqual(distortion_rate(m), 0.0)
                self.assertLessEqual(distortion_rate(m), 1.0)
                # saliencia acotada
                s = salience(m, civ, state.year)
                self.assertGreaterEqual(s, 0.0)
                self.assertLessEqual(s, 1.0)
                # institucionalizada => decay congelado
                if m.metadata.get("institutionalized"):
                    self.assertLessEqual(m.decay, 0.05)


if __name__ == "__main__":
    unittest.main()
