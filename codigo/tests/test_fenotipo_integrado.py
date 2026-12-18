"""Tests de la integración del Fenotipo V2 con el motor."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.contact import effective_contact_radius_deg
from core.config import Config
from core.engine import Engine


class TestContacto(unittest.TestCase):
    def test_modalidades_amplian_el_radio(self):
        base = SimpleNamespace(tech_effects_accum={}, kardashev_composite=1.0,
                               _fenotipo_mods={})
        rich = SimpleNamespace(tech_effects_accum={}, kardashev_composite=1.0,
                               _fenotipo_mods={"contact_radius_mult": 2.0})
        r0 = effective_contact_radius_deg(base)
        r1 = effective_contact_radius_deg(rich)
        self.assertGreater(r1, r0)
        self.assertAlmostEqual(r1 / r0, 2.0)


class TestIntegracionEngine(unittest.TestCase):
    def test_corrida_corta_adjunta_fenotipo(self):
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = 42
        cfg.stop_at = 100_000
        cfg.verbose = False
        eng = Engine(cfg)
        eng.setup()
        while eng.state.year < cfg.stop_at:
            for m in eng.modules:
                m.tick(eng.state, cfg.year_step)
            eng.state.year += cfg.year_step
        sp = list(eng.state.species.values())
        self.assertTrue(sp, "debe haber especies")
        con_fenotipo = [s for s in sp if hasattr(s, "phenotype")]
        self.assertEqual(len(con_fenotipo), len(sp))
        self.assertTrue(all("modulos_ausentes" in s.phenotype for s in con_fenotipo))
        self.assertTrue(any("seleccion" in s.phenotype for s in con_fenotipo),
                        "la presión ecológica debe evaluarse en la corrida")
        civs = list(eng.state.civilizations.values())
        if civs:
            self.assertTrue(all(hasattr(c, "_fenotipo_mods") for c in civs))


    def test_mutacion_tlv_se_emite_en_corrida_corta(self):
        from core.types import EventType
        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = 7
        cfg.stop_at = 300_000
        cfg.verbose = False
        eng = Engine(cfg)
        eng.setup()
        while eng.state.year < cfg.stop_at:
            for m in eng.modules:
                m.tick(eng.state, cfg.year_step)
            eng.state.year += cfg.year_step
        muts = eng.bus.of_type(EventType.GENOME_MUTATION)
        self.assertGreater(len(muts), 0, "deben ocurrir mutaciones TLV")
        self.assertTrue(all(e.data.get("op") in
                            ("punto", "duplicacion", "delecion", "recombinacion") for e in muts))
        self.assertTrue(all("salt" in e.data and "hamming" in e.data for e in muts))
        self.assertTrue(any(hasattr(s, "genome_tlv") for s in eng.state.species.values()))


if __name__ == "__main__":
    unittest.main()
