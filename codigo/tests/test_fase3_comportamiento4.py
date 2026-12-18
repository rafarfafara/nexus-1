"""Fase 3 comportamiento, lote 5 — IA, fe, simulación y memoria."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.ai_entity import alignment_drift
from core.belief_engine import fundamentalism_pressure
from core.events import EventBus, EventType
from core.memory_engine import ensure_fingerprint, retell
from core.rng import Rng
from core.types import Memory, MemoryType
from modules.m17_history import HistoryModule


RNG_CERO = SimpleNamespace(uniform=lambda a, b: 0.0)


class TestComportamiento4(unittest.TestCase):

    def test_c14_deriva_ia_sube_con_autonomia_y_baja_con_justicia(self):
        baja = alignment_drift(0.1, 0.5, RNG_CERO)
        alta = alignment_drift(0.9, 0.5, RNG_CERO)
        justa = alignment_drift(0.9, 1.0, RNG_CERO)
        self.assertLess(alta, baja, "más autonomía = más desalineación")
        self.assertGreater(justa, alta, "instituciones fuertes frenan la deriva")

    def test_c15_fundamentalismo_sube_con_mitos_y_estres(self):
        creencia = SimpleNamespace(kind="monoteista", deities=2)
        base = SimpleNamespace(id=1, belief_id=1, beliefs_held={1: 1.0},
                               stability=0.8, gini=0.2, institutions=set())
        estres = SimpleNamespace(id=1, belief_id=1, beliefs_held={1: 1.0},
                                 stability=0.1, gini=0.9, institutions=set())
        beliefs = {1: creencia}
        sin_mitos = fundamentalism_pressure(estres, beliefs, None)
        con_mitos = fundamentalism_pressure(estres, beliefs, SimpleNamespace(myths=[1, 2, 3]))
        self.assertGreater(sin_mitos, fundamentalism_pressure(base, beliefs, None))
        self.assertGreater(con_mitos, sin_mitos)

    def test_c16_hipotesis_de_simulacion_dispara_una_sola_vez(self):
        bus = EventBus(verbose=False)
        cfg = SimpleNamespace(tuned={"simulation_hypothesis_chance": 1.0})
        mod = HistoryModule(cfg, bus)
        mod.simulation_hypothesis_chance = 1.0
        civ = SimpleNamespace(id=1, name="t", simulation_awareness=0.99,
                              tech_level=2.5, research_allocation={},
                              stability=0.9, tech_effects_accum={})
        state = SimpleNamespace(year=1_000_000, rng=Rng(42),
                                living_civilizations=lambda: [civ])
        mod._discovered_civs = set()
        mod._update_simulation_awareness(state)
        mod._update_simulation_awareness(state)
        evs = [e for e in bus.log if e.type == EventType.SIMULATION_HYPOTHESIS_DISCOVERED]
        self.assertEqual(len(evs), 1, "no debe repetirse para la misma civ")
        self.assertLess(civ.stability, 0.9)
        self.assertIn("tech_progress_speed", civ.tech_effects_accum)

    def test_c17_memoria_digital_congela_huella_al_relatar(self):
        m = Memory(type=MemoryType.SOCIAL, year=1, description="x", intensity=0.5)
        ensure_fingerprint(m, Rng(42).fork(salt="fp"))
        before = bytes(m.metadata["fingerprint"])
        m.metadata["digital_preserved"] = True
        d = retell(m, Rng(42).fork(salt="retell"), 50.0)
        self.assertEqual(d, 0)
        self.assertEqual(bytes(m.metadata["fingerprint"]), before)

        m2 = Memory(type=MemoryType.SOCIAL, year=1, description="x", intensity=0.5)
        ensure_fingerprint(m2, Rng(42).fork(salt="fp"))
        d2 = retell(m2, Rng(7).fork(salt="retell"), 50.0)
        self.assertGreater(d2, 0, "la memoria oral sí debe distorsionarse")


if __name__ == "__main__":
    unittest.main(verbosity=2)
