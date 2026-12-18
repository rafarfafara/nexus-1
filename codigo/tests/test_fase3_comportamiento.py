"""Fase 3, versión comportamiento — tests que ejercutan el motor, no símbolos.

Cada test construye estado real, llama al código real y afirma un efecto
observable. La mutación correspondiente se verifica test por test.
"""

import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from core.config import Config
from core.engine import Engine
from core.events import EventType
from core.memory_engine import ensure_fingerprint
from core.rng import Rng
from core.state import SimState
from core.types import Agent, Civilization, Memory
from modules.m4_evolution import EvolutionModule


CFG = "tests/config_memory_test.toml"


class TestComportamiento(unittest.TestCase):

    def test_c1_observador_no_fuerza_campo_emergente(self):
        """El veto debe impedir el write Y no emitir OBSERVER_INTERVENTION."""
        engine = Engine(Config.load(CFG))
        civ = Civilization(id=1, name="t", species_id=1, born_year=0, lat=0.0, lon=0.0)
        engine.state.civilizations[1] = civ

        n = len(engine.bus.log)
        engine.inject({"type": "civ_param", "civ_id": 1,
                       "field": "sustainability_posture", "value": "mitigacion"})
        self.assertEqual(civ.sustainability_posture, "")
        self.assertEqual(len(engine.bus.log), n, "el veto no debe emitir evento")

        engine.inject({"type": "civ_param", "civ_id": 1,
                       "field": "stability", "value": 0.9})
        self.assertAlmostEqual(civ.stability, 0.9)
        self.assertEqual(len(engine.bus.log), n + 1, "un campo normal sí se escribe")

    def test_c2_fork_es_determinista_y_no_guarda_global(self):
        """Mismo salt -> misma rama; distinto salt -> rama distinta; fork no avanza global."""
        a = [Rng(42).fork(salt="affect:1:100:x").uniform(0, 1) for _ in range(3)]
        b = [Rng(42).fork(salt="affect:1:100:x").uniform(0, 1) for _ in range(3)]
        c = [Rng(42).fork(salt="affect:2:100:x").uniform(0, 1) for _ in range(3)]
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

        base1 = Rng(42)
        seq1 = [base1.uniform(0, 1) for _ in range(4)]
        base2 = Rng(42)
        base2.fork(salt="ruido")
        seq2 = [base2.uniform(0, 1) for _ in range(4)]
        self.assertEqual(seq1, seq2, "fork no debe consumir el stream global")

    def test_c3_agente_aprendizaje_emite_evento_con_datos_reales(self):
        """_learn_from_environment debe emitir AGENT_LEARNED con datos derivados."""
        bus_log = []
        from core.events import EventBus
        bus = EventBus(verbose=False)
        engine = Engine(Config.load(CFG))
        mod = EvolutionModule(Config.load(CFG), bus)
        state = SimState(rng=Rng(42))

        encontrado = None
        for i in range(1, 400):
            ag = SimpleNamespace(
                id=i, energy=0.2, social_network_size=0,
                learning=SimpleNamespace(learned_skills={}),
                knowledge_gained=0, memories=[], max_memories=10,
                age=0, lat=0.0, lon=0.0,
            )
            mod._learn_from_environment(state, ag, {}, 0.2, {"fear": 0.0})
            found = [e for e in bus.log if e.type == EventType.AGENT_LEARNED]
            if found:
                encontrado = found[0]
                break

        self.assertIsNotNone(encontrado, "con 400 agentes debe haber un evento observado")
        d = encontrado.data
        self.assertEqual(d["skill"], "termorregulacion")
        self.assertEqual(d["kind"], "novedad")
        self.assertAlmostEqual(d["before"], 0.0)
        self.assertAlmostEqual(d["after"], 0.15)

    def test_c4_export_deriva_esperanza_de_vida(self):
        """e0 debe salir de deaths_per_year real, no de un valor fijo."""
        engine = Engine(Config.load(CFG))
        engine.setup()  # export() necesita el mundo que construyen los módulos
        civ = Civilization(id=7, name="t", species_id=1, born_year=0,
                           lat=0.0, lon=0.0, population=1000)
        civ.deaths_per_year = 20.0
        engine.state.civilizations[7] = civ
        with tempfile.TemporaryDirectory() as d:
            engine.export(d)
            civs = json.loads((Path(d) / "civilizations.json").read_text(encoding="utf-8"))
        fila = next(c for c in civs if c["id"] == 7)
        self.assertAlmostEqual(fila["life_expectancy_years"], 50.0)
        self.assertAlmostEqual(fila["deaths_per_1000"], 20.0)

    def test_c5_huella_es_determinista_y_de_32_bytes(self):
        """ensure_fingerprint debe dar 32 bytes, igual con mismo salt, distinto con otro."""
        def fp(salt):
            m = Memory(type=__import__("core.types", fromlist=["MemoryType"]).MemoryType.SOCIAL,
                       year=1, description="x", intensity=0.5)
            ensure_fingerprint(m, Rng(42).fork(salt=salt))
            return m.metadata.get("fingerprint")

        a = fp("mem_fp:1:1:x")
        b = fp("mem_fp:1:1:x")
        c = fp("mem_fp:2:1:x")
        self.assertEqual(len(a), 32)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


if __name__ == "__main__":
    unittest.main(verbosity=2)
