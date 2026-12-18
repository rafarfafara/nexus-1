"""Tests de mutación: nicho, semiosis, reflexividad y render."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.niche import niche_vector, selection_pressure, apply_selection, construct_niche
from core.semiosis import pattern, transmit, persistence, institution, innovation
from core.reflexivity import build_model, surprise, detection_pressure, choose_response, revelation_event
from core.render_graph import render_phenotype
from core.phenotype import build_phenotype
from core.genome_tlv import encode_genome, LEGACY_BYTES


class FakeRng:
    def __init__(self, chance=True, value=0.02):
        self.chance_value = chance
        self.value = value

    def chance(self, p):
        return self.chance_value

    def uniform(self, a, b):
        return self.value

    def randint(self, a, b):
        return a


def genome():
    return encode_genome({
        0: bytes(LEGACY_BYTES),
        1: bytes((1, 2, 3, 4)),
        4: bytes((10, 20, 30, 40)),
        7: bytes((5, 6, 7, 8, 9, 10)),
    })


class TestNicho(unittest.TestCase):
    def test_vector_acotado(self):
        v = niche_vector(temperature_c=45, humidity=2, resources=-1, competitors=5)
        self.assertLessEqual(v["estres"], 1.0)
        self.assertEqual(v["escasez"], 1.0)

    def test_seleccion_cambia_campo_en_direccion(self):
        f = build_phenotype(genome(), niche={"estres": 1.0, "escasez": 1.0,
                                             "competencia": 1.0, "depredacion": 1.0})
        rep = selection_pressure({"estres": 1.0, "escasez": 1.0,
                                  "competencia": 1.0, "depredacion": 1.0}, f)
        after = apply_selection(f, rep)
        before_iso = f["modulos"]["thermoregulation"]["aislamiento"]
        after_iso = after["modulos"]["thermoregulation"]["aislamiento"]
        self.assertGreaterEqual(after_iso, before_iso)
        self.assertIn("coeffs", after["seleccion"])

    def test_construccion_modifica_nicho(self):
        n = niche_vector(temperature_c=20, humidity=0.4)
        f = build_phenotype(genome(), niche=n)
        new, rep = construct_niche(n, f, {"canales": True, "monticulos": True})
        self.assertGreater(new["humedad"], n["humedad"])
        self.assertEqual(new["bioma"], "nicho_construido")
        self.assertIn("canales", rep["constructores"])


class TestSemiosis(unittest.TestCase):
    def test_transmision_deriva_con_fork(self):
        p = pattern({"fuerza": 0.5}, "senal")
        q, rep = transmit(p, FakeRng(chance=True), salt="copy:1")
        self.assertNotEqual(p["id"], q["id"])
        self.assertIn("fuerza", rep["cambios"])

    def test_tradicion_requiere_persistencia(self):
        p = pattern({"x": 1}, "rito")
        p["copias"] = 9
        t = persistence(p, 10)
        self.assertTrue(t["emerged"])
        p["copias"] = 1
        self.assertFalse(persistence(p, 10)["emerged"])

    def test_institucion_y_innovacion(self):
        p = pattern({"norma": 0.8}, "institucion")
        p["copias"] = 9
        self.assertTrue(institution(p, 1.0)["emerged"])
        a = pattern({"canto": 0.1}, "senal")
        b = pattern({"canto": 0.9}, "senal")
        self.assertTrue(innovation(b, a)["emerged"])
        self.assertFalse(innovation(a, a)["emerged"])


class TestReflexividad(unittest.TestCase):
    def test_sorpresa_de_novedad(self):
        model = build_model(["a", "a", "a", "b"])
        self.assertGreater(surprise(model, "z"), surprise(model, "a"))

    def test_deteccion_por_anomalia(self):
        model = build_model(["constante"] * 30)
        rep = detection_pressure(model, "anomalia_imposible", memory=1.0, integration=1.0)
        self.assertTrue(rep["emerged"])
        self.assertIn("surprise_nats", rep)

    def test_respuesta_y_evento_tienen_coeficientes(self):
        model = build_model(["x"] * 30)
        rep = detection_pressure(model, "y", memory=1.0, integration=1.0)
        resp = choose_response(rep, FakeRng(), salt="observer:1")
        ev = revelation_event(rep, resp, "chemical")
        self.assertNotEqual(resp, "none")
        self.assertEqual(ev["type"], "reflex_revelation")
        self.assertIn("coeffs", ev)
        self.assertIn("p", ev["coeffs"])


class TestRender(unittest.TestCase):
    def test_png_determinista_y_leyenda(self):
        f = build_phenotype(genome(), niche={"estres": 1.0, "escasez": 1.0})
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a.png")
            b = os.path.join(td, "b.png")
            ma = render_phenotype(f, a)
            mb = render_phenotype(f, b)
            self.assertEqual(ma["sha256"], mb["sha256"])
            self.assertGreater(os.path.getsize(a), 0)
            self.assertEqual(ma["genome_hash"], f["genome_hash"])
            self.assertIn("modulos_ausentes", ma)


if __name__ == "__main__":
    unittest.main()
