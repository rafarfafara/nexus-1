"""Fase B: capacidades reflexivas y novelty (tests de mutacion)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.reflex_engine import (
    REFLEX_GATES, REFLEX_CHECK_YEARS, adjust_capacities, next_gate,
    novelty_value, reflex_pressure, target_capacities,
)


class FakeType:
    def __init__(self, value):
        self.value = value


class FakeMemory:
    def __init__(self, kind):
        self.type = FakeType(kind)


class FakeArchive:
    def __init__(self):
        self.official = []
        self.monuments = []
        self.total_retellings = 0
        self.myths = []


class FakeCiv:
    def __init__(self):
        self.id = 1
        self.name = "civ"
        self.institutions = {}
        self.literacy = {"elite": 0.3, "masa": 0.1}
        self.known_tech_keys = set()
        self.collective_memory = []
        self.simulation_awareness = 0.0
        self.stability = 0.5
        self.gini = 0.3
        self.ai_level = 0.0
        self.tech_level = 0.0
        self.identity_groups = []
        self.future_imaginaries = {}
        self.worldview = {}
        self.culture_value = 0.2
        self.rights_index = 0.3
        self.corruption = 0.1
        self.cultural_output = {}
        self.play_practices = {}
        self.aesthetic_judgments = {}
        self.fashion_cycles = {}
        self.sport_practices = {}
        self.leisure_patterns = {}
        self.consumption_profile = {}
        self.complexity_readings = {}
        self.kardashev_reflexive = 0.0
        self.reflex_capacities = {}


class FakeRng:
    def __init__(self, always=True):
        self.always = always
        self.salts = []

    def chance(self, p):
        return self.always

    def fork(self, salt=""):
        self.salts.append(salt)
        return self


class FakeState:
    def __init__(self, year=0, always=True):
        self.year = year
        self.rng = FakeRng(always)
        self.memory_archives = {}
        self.ai_entities = {}
        self.kardashev_reflexive = 0.0
        self._civs = []

    def living_civilizations(self):
        return self._civs


class TestFaseBReflex(unittest.TestCase):
    def test_target_crece_con_instituciones_y_alfabetizacion(self):
        civ = FakeCiv()
        state = FakeState()
        base = target_capacities(civ, state)["self_model"]
        civ.institutions = {"universidad", "academia"}
        con_inst = target_capacities(civ, state)["self_model"]
        self.assertGreater(con_inst, base)
        civ.literacy = {"elite": 0.95, "masa": 0.8}
        con_lit = target_capacities(civ, state)["self_model"]
        self.assertGreater(con_lit, con_inst)

    def test_anomaly_y_cohesion_reaccionan_al_contexto(self):
        civ = FakeCiv()
        state = FakeState()
        base = target_capacities(civ, state)
        civ.simulation_awareness = 0.9
        civ.collective_memory = [FakeMemory("trauma")] * 5
        mas = target_capacities(civ, state)
        self.assertGreater(mas["anomaly"], base["anomaly"])
        civ.stability = 0.95
        civ.culture_value = 0.9
        cohesion = target_capacities(civ, state)["cohesion"]
        self.assertGreater(cohesion, base["cohesion"])

    def test_novelty_lee_los_campos_abiertos_de_m21(self):
        civ = FakeCiv()
        base = novelty_value(civ)
        civ.play_practices = {"emergente": {"year": 1}, "institucional": {"year": 2}}
        mas = novelty_value(civ)
        self.assertGreater(mas, base)
        civ.aesthetic_judgments = {"clasico": 1}
        civ.fashion_cycles = {"ciclo1": 1}
        self.assertGreater(novelty_value(civ), mas)

    def test_inercia_y_monotonia_de_gates(self):
        objetivo = {k: 1.0 for k in ("self_model", "anomaly", "agency",
                                     "transmission", "cohesion")}
        ajustado = adjust_capacities({}, objetivo)
        self.assertLess(ajustado["self_model"], 0.1, "no debe saltar al target")
        gates = [g[0] for g in REFLEX_GATES]
        self.assertEqual(gates, sorted(gates))
        self.assertIsNone(next_gate(12.4))

    def test_ancla_decrece_y_presion_sube_con_capacidad(self):
        bajas = {k: 0.2 for k in ("self_model", "anomaly", "agency",
                                  "transmission", "cohesion")}
        altas = {k: 0.95 for k in bajas}
        a0, p0, _ = reflex_pressure(altas, REFLEX_GATES[0])
        a1, p1, _ = reflex_pressure(altas, REFLEX_GATES[-1])
        self.assertLess(a1, a0, "el ultimo escalon debe ser mas facil")
        _, p_baja, _ = reflex_pressure(bajas, REFLEX_GATES[0])
        self.assertGreater(p0, p_baja, "mas capacidad = mas presion")

    def test_modulo_avanza_con_coeffs_y_reporta_no_emergencia(self):
        from core.types import EventType
        from modules.m22_reflex import ReflexModule

        class FakeBus:
            def __init__(self):
                self.events = []

            def emit(self, event):
                self.events.append(event)

        civ = FakeCiv()
        civ.institutions = {"universidad", "academia", "observatorio"}
        civ.literacy = {"elite": 0.95, "masa": 0.8}
        state = FakeState(year=REFLEX_CHECK_YEARS, always=True)
        state._civs = [civ]
        mod = ReflexModule.__new__(ReflexModule)
        mod.bus = FakeBus()
        mod.tick(state, 100)
        self.assertEqual(len(mod.bus.events), 1)
        ev = mod.bus.events[0]
        self.assertEqual(ev.type, EventType.REFLEX_LEVEL_ADVANCED)
        self.assertEqual(ev.data["level"], 0.5)
        self.assertGreater(ev.data["coeffs"]["p"], 0.0)
        self.assertIn("novelty", ev.data)
        self.assertIn("self_model", civ.reflex_capacities)
        self.assertEqual(state.kardashev_reflexive, 0.5)
        self.assertTrue(any(s.startswith("reflex:") for s in state.rng.salts))

        # Mutacion: rng siempre falso -> no hay nivel nuevo, pero si capacidad.
        civ2 = FakeCiv()
        state2 = FakeState(year=REFLEX_CHECK_YEARS, always=False)
        state2._civs = [civ2]
        mod2 = ReflexModule.__new__(ReflexModule)
        mod2.bus = FakeBus()
        mod2.tick(state2, 100)
        self.assertEqual(len(mod2.bus.events), 0)
        self.assertEqual(civ2.kardashev_reflexive, 0.0)
        self.assertIn("self_model", civ2.reflex_capacities)


if __name__ == "__main__":
    unittest.main()
