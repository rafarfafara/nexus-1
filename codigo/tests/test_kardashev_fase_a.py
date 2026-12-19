"""Fase A del rediseño de Kardashev.

Tests de MUTACION: cambian la potencia / el valor del campo y verifican que
la consecuencia observada cambia. No son tests de "la función existe".
"""
from __future__ import annotations

import io
import os
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.kardashev_extended import energy_to_kardashev, K_ENERGY_MAX
from modules.m6_figures import KARDASHEV_MILESTONES
from core.state import SimState
from core.types import Civilization


class TestKardashevFaseA(unittest.TestCase):
    def test_potencia_extrema_no_salta_a_nivel_especulativo(self):
        # Mutacion: potencia absurda. Antes devolvia 12.4 ("Nexus absoluto").
        nivel, nombre, _ = energy_to_kardashev(1e200)
        self.assertLessEqual(nivel, K_ENERGY_MAX)
        self.assertNotIn("absoluto", nombre.lower())

    def test_curva_fisica_es_monotona_y_sin_brecha_gigante(self):
        potencias = [1e6, 1e9, 1e12, 1e16, 1e20, 1e26, 1e36, 1e46]
        niveles = [energy_to_kardashev(p)[0] for p in potencias]
        self.assertEqual(niveles, sorted(niveles))
        for a, b in zip(niveles, niveles[1:]):
            self.assertLessEqual(b - a, 2.0, f"salto brusco: {a} -> {b}")
        self.assertEqual(niveles[-1], 4.4)
        # Mutacion: potencia por encima del tope no aumenta el nivel.
        self.assertEqual(energy_to_kardashev(1e80)[0], niveles[-1])

    def test_hitos_especulativos_quedan_fuera_de_la_escala_fisica(self):
        especulativos = [t for t in KARDASHEV_MILESTONES if t > K_ENERGY_MAX]
        self.assertTrue(especulativos)
        alcanzable = energy_to_kardashev(1e200)[0]
        self.assertLess(alcanzable, min(especulativos))

    def test_campos_separados_existen_y_empiezan_en_cero(self):
        from core.rng import Rng
        estado = SimState(rng=Rng(42))
        self.assertEqual(estado.kardashev_energy, 0.0)
        self.assertEqual(estado.kardashev_reflexive, 0.0)
        self.assertEqual(
            Civilization(id=1, name="x", species_id=1, born_year=0, lat=0.0, lon=0.0)
            .kardashev_reflexive, 0.0)

    def test_ancla_crece_con_el_nivel_y_contexto_suma(self):
        """Mutacion: subir el nivel y las instituciones debe subir la presion."""
        from modules.m6_figures import milestone_pressure

        class Civ:
            tech_effects_accum = {}
            institutions = []
            literacy = {"elite": 0.5, "masa": 0.2}

        a0, p0, _ = milestone_pressure(Civ, 0)
        a9, p9, _ = milestone_pressure(Civ, 9)
        self.assertGreater(a9, a0, "la segunda vez debe ser mas facil")
        self.assertGreater(p9, p0)
        Civ.institutions = ["universidad", "academia"]
        _, p_contexto, _ = milestone_pressure(Civ, 0)
        self.assertGreater(p_contexto, p0, "mas instituciones = reconocimiento mas rapido")

    def test_hitos_secuenciales_con_coeffs_y_fork(self):
        """Mutacion: energia maxima sostenida concede uno por vez, con coeffs."""
        from modules.m6_figures import (
            FiguresModule, K_MILESTONE_MIN_TICKS, K_PHYSICAL_MILESTONES,
        )

        class FakeBus:
            def __init__(self):
                self.events = []

            def emit(self, event):
                self.events.append(event)

        class FakeRng:
            def chance(self, p):
                return True

            def fork(self, salt=""):
                return self

        class FakeState:
            year = 0
            rng = FakeRng()

        class FakeCiv:
            id = 1
            name = "civ"
            tech_effects_accum = {}
            institutions = []
            literacy = {"elite": 0.5}

        mod = FiguresModule.__new__(FiguresModule)
        mod._next_milestone = {}
        mod._capability_ticks = {}
        mod.bus = FakeBus()

        # Anti destello: antes de MIN_TICKS no se concede nada.
        for _ in range(K_MILESTONE_MIN_TICKS - 1):
            mod._check_milestones(FakeState, FakeCiv, 4.4)
        self.assertEqual(len(mod.bus.events), 0)
        mod._check_milestones(FakeState, FakeCiv, 4.4)
        self.assertEqual(len(mod.bus.events), 1)
        self.assertEqual(mod.bus.events[0].data["level"], K_PHYSICAL_MILESTONES[0])
        coeffs = mod.bus.events[0].data["coeffs"]
        self.assertEqual(set(("a", "p", "ticks", "tech", "inst", "literacy")),
                         set(coeffs))

        # Siguiente hito: de nuevo necesita sus propios ticks.
        for _ in range(K_MILESTONE_MIN_TICKS - 1):
            mod._check_milestones(FakeState, FakeCiv, 4.4)
        self.assertEqual(len(mod.bus.events), 1)
        mod._check_milestones(FakeState, FakeCiv, 4.4)
        self.assertEqual(len(mod.bus.events), 2)
        self.assertEqual(mod.bus.events[1].data["level"], K_PHYSICAL_MILESTONES[1])
        self.assertGreater(mod.bus.events[1].data["coeffs"]["a"],
                           mod.bus.events[0].data["coeffs"]["a"])

        # Mutacion: energia cae -> no avanza y se reinicia el contador.
        mod._check_milestones(FakeState, FakeCiv, 0.0)
        self.assertEqual(len(mod.bus.events), 2)

    def test_report_muestra_dos_escalas_y_no_el_viejo_promedio(self):
        from core.config import Config
        from core.engine import Engine

        cfg = Config.load("tests/config_memory_test.toml")
        cfg.world.seed = 42
        cfg.stop_at = 100_000
        cfg.verbose = False
        engine = Engine(cfg)
        engine.setup()
        out = io.StringIO()
        with redirect_stdout(out):
            engine.report()
        texto = out.getvalue()
        self.assertIn("K_energía", texto)
        self.assertIn("K_reflexivo", texto)
        self.assertIn("Índice desarrollo", texto)
        self.assertNotIn("Kardashev max:", texto)


if __name__ == "__main__":
    unittest.main()
