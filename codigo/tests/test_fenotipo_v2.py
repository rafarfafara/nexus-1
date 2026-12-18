"""Tests de mutación del Fenotipo V2 (módulos nuevos, aislados del motor)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.genome_tlv import (
    encode_genome, decode_genome, legacy_prefix, hamming_bits, mutate, LEGACY_BYTES,
)
from core.qsd_pressure import pressure, compose_and, compose_or, compose_inhib, QsdState
from core.morphogenesis import develop, OPERATIONS
from core.phenotype import build_phenotype, MODULES


class FakeRng:
    """Rng mínimo con randint, como el que devuelve state.rng.fork(salt)."""
    def __init__(self, seed=7):
        self.n = seed

    def randint(self, low, high):
        self.n = (self.n * 1103515245 + 12345) & 0x7FFFFFFF
        return low + (self.n % (high - low + 1))


def sample_genome(extra=True):
    blocks = {0: bytes(range(LEGACY_BYTES))}
    if extra:
        blocks[1] = bytes((1, 2, 3, 4, 5, 6, 7, 8))
        blocks[2] = bytes((9, 10, 11, 12))
        blocks[7] = bytes((20, 21, 22, 23, 24))
    return encode_genome(blocks)


class TestGenomeTLV(unittest.TestCase):
    def test_roundtrip_y_prefijo_legado(self):
        g = sample_genome()
        blocks = decode_genome(g)
        self.assertEqual(legacy_prefix(blocks), bytes(range(LEGACY_BYTES)))
        self.assertEqual(set(blocks), {0, 1, 2, 7})

    def test_checksum_detecta_corrupcion(self):
        g = bytearray(sample_genome())
        g[-1] ^= 1
        with self.assertRaises(ValueError):
            decode_genome(bytes(g))

    def test_mutacion_cambia_genoma_y_reporta_hamming(self):
        g = sample_genome()
        for op in ("punto", "duplicacion", "delecion", "recombinacion"):
            new, rep = mutate(g, op, FakeRng(), salt=op)
            self.assertGreater(hamming_bits(g, new), 0, op)
            self.assertEqual(rep["op"], op)
            self.assertEqual(rep["salt"], op)
            self.assertIn("hamming", rep)

    def test_delecion_no_toca_bloque_0(self):
        new, rep = mutate(sample_genome(), "delecion", FakeRng(), tag=0)
        self.assertFalse(rep["removed"])
        self.assertIn(0, decode_genome(new))


class TestQSD(unittest.TestCase):
    def test_composicion_and_or_inhibicion(self):
        self.assertAlmostEqual(compose_and([0.5, 0.4]), 0.2)
        self.assertAlmostEqual(compose_or([0.5, 0.4]), 0.7)
        self.assertAlmostEqual(compose_inhib(0.25), 0.75)

    def test_presion_respeta_forma_canonica(self):
        r = pressure(0.2, {"a": 0.5, "b": 0.4}, composition="and")
        self.assertAlmostEqual(r["p"], 0.04)
        self.assertFalse(r["emerged"])

    def test_histeresis_acumulacion_y_disparador(self):
        st = QsdState()
        first = pressure(0.5, {"x": 1.0}, mode="history", state=st)
        second = pressure(0.5, {"x": 0.0}, mode="history", state=st)
        self.assertGreater(second["p"], 0.0)  # la memoria sigue empujando
        st2 = QsdState()
        a = pressure(0.5, {"x": 1.0}, mode="accum", state=st2, dt=0.4)
        b = pressure(0.5, {"x": 1.0}, mode="accum", state=st2, dt=0.4)
        self.assertGreater(b["p"], a["p"])
        st3 = QsdState()
        t = pressure(0.5, {"x": 0.2}, mode="trigger", state=st3)
        self.assertGreaterEqual(t["p"], 0.0)


class TestMorfogenesis(unittest.TestCase):
    def test_mismo_genoma_misma_forma(self):
        g = sample_genome()
        a = develop(g, 12.0)
        b = develop(g, 12.0)
        self.assertEqual(a["hash_forma"], b["hash_forma"])
        self.assertEqual(a["metrics"], b["metrics"])

    def test_genoma_distinto_forma_distinta(self):
        a = develop(bytes((1, 2, 3, 4)), 12.0)
        b = develop(bytes((9, 8, 7, 6)), 12.0)
        self.assertNotEqual(a["hash_forma"], b["hash_forma"])

    def test_escasez_trunca_desarrollo(self):
        big = develop(sample_genome(), 40.0)
        small = develop(sample_genome(), 2.0)
        self.assertLessEqual(len(small["nodes"]), len(big["nodes"]))
        self.assertTrue(small["truncado"])
        self.assertIn("ciclos_aprox", big["metrics"])

    def test_operaciones_son_las_declaradas(self):
        self.assertEqual(len(OPERATIONS), 8)


class TestFenotipo(unittest.TestCase):
    def test_modulos_ausentes_se_reportan(self):
        g = encode_genome({0: bytes(LEGACY_BYTES)})
        f = build_phenotype(g)
        self.assertEqual(set(f["modulos_ausentes"]), set(MODULES.values()))
        self.assertEqual(f["modulos"], {})

    def test_cambiar_bloque_cambia_campo(self):
        base = {0: bytes(LEGACY_BYTES), 1: bytes((1,) * 8)}
        alt = {0: bytes(LEGACY_BYTES), 1: bytes((200,) * 8)}
        fa = build_phenotype(encode_genome(base), niche={"estres": 1.0, "escasez": 1.0})
        fb = build_phenotype(encode_genome(alt), niche={"estres": 1.0, "escasez": 1.0})
        self.assertNotEqual(fa["forma"]["hash_forma"], fb["forma"]["hash_forma"])

    def test_nicho_cambia_emergencia(self):
        g = sample_genome()
        hostile = build_phenotype(g, niche={"estres": 1.0, "escasez": 1.0, "competencia": 1.0})
        calm = build_phenotype(g, niche={"estres": 0.0, "escasez": 0.0, "competencia": 0.0})
        self.assertNotEqual(hostile["modulos_ausentes"], calm["modulos_ausentes"])

    def test_fenotipo_determinista(self):
        g = sample_genome()
        n = {"estres": 0.7, "escasez": 0.4, "competencia": 0.6}
        self.assertEqual(build_phenotype(g, niche=n), build_phenotype(g, niche=n))


if __name__ == "__main__":
    unittest.main()
