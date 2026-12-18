"""Fase C: efectos mecanicos de VII-X (tests de mutacion)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.reflex_engine import (
    REFLEX_VII, REFLEX_VIII, REFLEX_IX, REFLEX_X,
    can_persist_as_information, collective_coherence, inherit_eternal,
    seed_legacy, store_eternal,
)
from core.types import EventType


class FakeType:
    def __init__(self, value):
        self.value = value


class FakeMemory:
    def __init__(self, kind="triumph"):
        self.type = FakeType(kind)
        self.description = "memoria de prueba"
        self.metadata = {"fingerprint": b"x" * 32}
        self.year = 1
        self.intensity = 0.5


class FakeCiv:
    def __init__(self, level=0.0):
        self.id = 1
        self.name = "civ"
        self.planet = "earth"
        self.population = 0
        self.stability = 0.1
        self.government = "imperio"
        self.kardashev_reflexive = level
        self.reflex_capacities = {"cohesion": 0.7, "agency": 0.8, "transmission": 0.6}
        self.collective_memory = [FakeMemory(), FakeMemory("trauma")]
        self.worldview = {"epistemologia": {"kind": "auto"}}
        self.lineage_archives = {}
        self.information_persistence = False
        self.extinct_year = None
        self.collapse_reason = None
        self.faction_ids = []
        self.ruler_id = None
        self.dynasty_name = ""


class FakeRng:
    def __init__(self, value):
        self.value = value

    def chance(self, p):
        return self.value < p

    def uniform(self, a, b):
        return (a + b) / 2

    def choice(self, seq):
        return seq[0]

    def randint(self, a, b):
        return a


class FakeConfig:
    tuned = {"revolution_chance_if_unstable": 0.3}


class FakeState:
    def __init__(self, year=3_000_000, value=0.5):
        self.year = year
        self.rng = FakeRng(value)
        self.config = FakeConfig()
        self.civilizations = {}
        self.factions = {}
        self.rulers = {}
        self.alive_civilization_ids = {1}
        self.eternal_archives = {}
        self._civs = []

    def living_civilizations(self):
        return self._civs

    def next_id(self, kind):
        return 100 + len(self.rulers)


class FakeBus:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class TestFaseCEfectos(unittest.TestCase):
    def test_coherencia_crece_con_nivel_y_agencia(self):
        civ = FakeCiv(level=0.0)
        base = collective_coherence(civ)
        civ.kardashev_reflexive = 9.4
        self.assertGreater(collective_coherence(civ), base)
        civ.reflex_capacities["agency"] = 0.1
        self.assertLess(collective_coherence(civ), 0.95)

    def test_viii_siembra_solo_con_nivel(self):
        civ = FakeCiv(level=REFLEX_VIII - 0.1)
        state = FakeState()
        self.assertIsNone(seed_legacy(civ, state, "moon", state.year))
        civ.kardashev_reflexive = REFLEX_VIII
        legacy = seed_legacy(civ, state, "moon", state.year)
        self.assertIsNotNone(legacy)
        self.assertEqual(len(legacy["memory_fingerprints"]), 2)
        self.assertIn("moon", civ.lineage_archives)

    def test_ix_archivo_eterno_y_herencia(self):
        civ = FakeCiv(level=REFLEX_IX - 0.1)
        state = FakeState()
        self.assertIsNone(store_eternal(state, civ))
        civ.kardashev_reflexive = REFLEX_IX
        record = store_eternal(state, civ)
        self.assertIsNotNone(record)
        self.assertEqual(len(record["memories"]), 2)
        hijo = FakeCiv(level=0.0)
        hijo.id = 2
        hijo.collective_memory = []
        hijo.worldview = {}
        hijo.reflex_capacities = {}
        heredado = inherit_eternal(state, hijo)
        self.assertIsNotNone(heredado)
        self.assertEqual(len(hijo.collective_memory), 2)
        self.assertIn("epistemologia", hijo.worldview)
        self.assertGreater(hijo.reflex_capacities["cohesion"], 0.0)

    def test_x_persistencia_informativa_en_colapso(self):
        from modules.m5_civilization import CivilizationModule

        civ = FakeCiv(level=REFLEX_X)
        state = FakeState()
        state._civs = [civ]
        mod = CivilizationModule.__new__(CivilizationModule)
        mod.bus = FakeBus()
        mod._collapse_civilization(state, civ, "colapso poblacional")
        self.assertTrue(civ.information_persistence)
        self.assertIn(1, state.alive_civilization_ids)
        self.assertEqual(len(mod.bus.events), 1)
        self.assertEqual(mod.bus.events[0].type, EventType.REFLEX_PERSISTENCE)

        # Mutacion: sin nivel X, colapsa de verdad y guarda archivo eterno.
        civ2 = FakeCiv(level=REFLEX_IX)
        state2 = FakeState()
        state2._civs = [civ2]
        mod2 = CivilizationModule.__new__(CivilizationModule)
        mod2.bus = FakeBus()
        mod2._collapse_civilization(state2, civ2, "epidemia")
        self.assertNotIn(1, state2.alive_civilization_ids)
        self.assertIn(1, state2.eternal_archives)
        self.assertEqual(mod2.bus.events[0].type, EventType.REFLEX_ETERNITY)

    def test_vii_la_coherencia_cambia_la_revolucion(self):
        from modules.m9_politics import PoliticsModule

        def correr(coherencia):
            civ = FakeCiv(level=0.0)
            civ.reflex_capacities["cohesion"] = coherencia
            civ.reflex_capacities["agency"] = 1.0
            state = FakeState(value=0.06)  # entre 0.036 y 0.09
            state._civs = [civ]
            state.civilizations[1] = civ
            mod = PoliticsModule.__new__(PoliticsModule)
            mod.config = FakeConfig()
            mod.bus = FakeBus()
            mod._maybe_revolution(state)
            return len(mod.bus.events)

        self.assertEqual(correr(0.0), 1, "sin coherencia debe haber revolucion")
        self.assertEqual(correr(1.0), 0, "con coherencia no debe haberla")


if __name__ == "__main__":
    unittest.main()
