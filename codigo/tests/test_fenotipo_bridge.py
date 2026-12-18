"""Tests del puente (sin integrarlo todavía en el motor)."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.genome_tlv import encode_genome, LEGACY_BYTES
from core.fenotipo_bridge import (
    attach_phenotype, modifiers, niche_from_state, mutate_for_birth,
    mate_choice, recombine_genomes, culture_effect,
)


class Rng:
    def fork(self, salt):
        return self

    def randint(self, a, b):
        return a

    def chance(self, p):
        return False


class Rng:
    def fork(self, salt):
        return self

    def chance(self, p):
        return False

    def uniform(self, a, b):
        return a

    def randint(self, a, b):
        return a


def genome(extra=True):
    blocks = {0: bytes(LEGACY_BYTES)}
    if extra:
        blocks.update({2: bytes((1, 2, 3, 4)), 4: bytes((5, 6)),
                       7: bytes((9, 9, 9)), 8: bytes((3, 4)), 10: bytes((7, 8))})
    return encode_genome(blocks)


class TestBridge(unittest.TestCase):
    def test_attach_y_modifiers(self):
        sp = SimpleNamespace(id=1, name="civ-x")
        pheno = attach_phenotype(sp, genome(), {"estres": 1.0, "escasez": 1.0,
                                                "competencia": 1.0}, energy=20.0)
        self.assertIn("phenotype", vars(sp))
        m = modifiers(pheno)
        self.assertGreaterEqual(m["contact_radius_mult"], 0.5)
        self.assertLess(m["food_need_mult"], 1.3)
        self.assertIn("modulos_ausentes", m)

    def test_nicho_desde_estado(self):
        planet = SimpleNamespace(climate=SimpleNamespace(avg_temp_c=35.0),
                                 humidity=0.2, biome="desierto_tropical")
        state = SimpleNamespace(planets={"earth": planet},
                                living_civilizations=lambda: [1] * 4)
        n = niche_from_state(state)
        self.assertEqual(n["bioma"], "desierto_tropical")
        self.assertGreater(n["estres"], 0.0)

    def test_mutacion_usa_fork(self):
        g = genome()
        new, rep = mutate_for_birth(g, Rng(), agent_id=4, year=1000)  # punto
        self.assertIn("salt", rep)
        self.assertIn(":4:1000", rep["salt"])
        self.assertNotEqual(g, new)


    def test_apareamiento_por_senales(self):
        from core.phenotype import build_phenotype
        from core.genome_tlv import encode_genome, LEGACY_BYTES
        g = encode_genome({0: bytes(LEGACY_BYTES), 7: bytes((5, 10, 15, 20, 25, 30))})
        ph = build_phenotype(g, niche={"estres": 1.0, "escasez": 1.0})
        a = SimpleNamespace(id=1)
        cands = [SimpleNamespace(id=2), SimpleNamespace(id=3), SimpleNamespace(id=4)]
        chosen = mate_choice(a, cands, ph, Rng())
        self.assertIn(chosen, cands)

    def test_recombinacion_cambia_genoma(self):
        a = b"abcdefgh"
        b = b"12345678"
        out = recombine_genomes(a, b, Rng())
        self.assertEqual(len(out), len(a))
        self.assertNotEqual(out, a)

    def test_cultura_modifica_nicho(self):
        from core.phenotype import build_phenotype
        from core.genome_tlv import encode_genome, LEGACY_BYTES
        sp = SimpleNamespace(phenotype=build_phenotype(
            encode_genome({0: bytes(LEGACY_BYTES)}),
            niche={"estres": 1.0, "escasez": 1.0}), id=1)
        civ = SimpleNamespace(sustainability_posture="mitigacion",
                              commons_practices={"open": True}, future_imaginaries=None)
        niche = niche_from_state(SimpleNamespace(
            planets={"earth": SimpleNamespace(climate=SimpleNamespace(avg_temp_c=15.0),
                                               humidity=0.5, biome="estepa_templada")},
            living_civilizations=lambda: [1]))
        eff = culture_effect(civ, sp, niche)
        self.assertLessEqual(eff["water_mult"], 1.0)
        self.assertIn("canales", eff["constructores"])


if __name__ == "__main__":
    unittest.main()
