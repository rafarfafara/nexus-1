"""Fase D: dos vias al XI y contacto bilateral XII (tests de mutacion)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.reflex_engine import (
    REFLEX_XI, REFLEX_XII, REFLEX_CHECK_YEARS, apply_proposal,
    contact_record, intervention_pressure, make_proposal, signal_intent,
    theory_pressure,
)
from core.types import EventType
from modules.m22_reflex import ReflexModule


class FakeType:
    def __init__(self, value):
        self.value = value


class FakeMemory:
    def __init__(self, kind="triumph"):
        self.type = FakeType(kind)
        self.description = "memoria"
        self.metadata = {}
        self.year = 1
        self.intensity = 0.5


class FakeFigure:
    def __init__(self, archetype):
        self.civ_id = 1
        self.archetype = archetype


class FakeCiv:
    def __init__(self, level=0.0):
        self.id = 1
        self.name = "civ"
        self.planet = "earth"
        self.population = 100
        self.stability = 0.8
        self.rights_index = 0.4
        self.military_strength = 1.0
        self.gini = 0.3
        self.corruption = 0.1
        self.culture_value = 0.5
        self.identity_groups = []
        self.government = "estado"
        self.kardashev_reflexive = level
        self.revelation_mode = ""
        self.reflex_capacities = {
            "self_model": 0.9, "anomaly": 0.9, "agency": 0.9,
            "transmission": 0.9, "cohesion": 0.9, "novelty": 0.2,
        }
        self.collective_memory = [FakeMemory() for _ in range(25)]
        self.literacy = {"elite": 0.9, "masa": 0.7}
        self.known_tech_keys = {"t" + str(i) for i in range(250)}
        self.institutions = {"universidad"}
        self.ai_level = 0.0
        self.tech_level = 10.0
        self.simulation_awareness = 0.5
        self.future_imaginaries = {}
        self.worldview = {}
        self.tech_effects_accum = {}


class FakeRng:
    def __init__(self, value=0.0):
        self.value = value

    def chance(self, p):
        return self.value < p

    def fork(self, salt=""):
        return self


class FakeState:
    def __init__(self, year=10_000_000, value=0.0):
        self.year = year
        self.rng = FakeRng(value)
        self.config = None
        self.intervention_log = []
        self.nexus_contact = {}
        self.civilizations = {}
        self.era_log = [{"year": i, "era": "transicion"} for i in range(6)]
        self.figures = {1: FakeFigure("sabio"), 2: FakeFigure("filosofo-simulacionista")}
        self.kardashev_reflexive = 0.0
        self._civs = []

    def living_civilizations(self):
        return self._civs


class FakeBus:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class TestFaseD(unittest.TestCase):
    def test_via_intervencion_crece_con_rastro_y_memoria(self):
        civ, state = FakeCiv(), FakeState()
        a0, p0, _ = intervention_pressure(civ, state)
        self.assertEqual(p0, 0.0, "sin rastro no hay via A")
        state.intervention_log = [{"year": 1, "kind": "civ_param", "civ_id": 1}] * 3
        _, p1, _ = intervention_pressure(civ, state)
        self.assertGreater(p1, p0)
        civ.collective_memory = [FakeMemory()] * 40
        _, p2, _ = intervention_pressure(civ, state)
        self.assertGreaterEqual(p2, p1)

    def test_via_teoria_crece_con_ciencia_y_eras(self):
        civ, state = FakeCiv(), FakeState()
        _, p0, f0 = theory_pressure(civ, state)
        civ.literacy = {"elite": 0.1, "masa": 0.05}
        civ.known_tech_keys = set()
        state.era_log = []
        state.figures = {}
        _, p1, f1 = theory_pressure(civ, state)
        self.assertGreater(p0, p1)
        self.assertIn("invariant_constants", f0)

    def test_vias_compiten_y_revelation_mode(self):
        civ, state = FakeCiv(level=REFLEX_XI - 0.1), FakeState()
        state._civs = [civ]
        state.intervention_log = [{"year": 1, "kind": "narrative", "civ_id": 1}] * 3
        mod = ReflexModule.__new__(ReflexModule)
        mod.bus = FakeBus()
        mod._try_revelation(state, civ, civ.reflex_capacities)
        self.assertEqual(civ.kardashev_reflexive, REFLEX_XI)
        self.assertEqual(civ.revelation_mode, "both")
        ev = mod.bus.events[0]
        self.assertEqual(ev.type, EventType.REFLEX_REVELATION)
        self.assertIn("intervention", ev.data)
        self.assertIn("theory", ev.data)
        self.assertIn("ontologia", civ.worldview)

    def test_xii_requiere_reconocimiento_del_observador(self):
        civ, state = FakeCiv(level=REFLEX_XI), FakeState(value=0.0)
        state._civs = [civ]
        mod = ReflexModule.__new__(ReflexModule)
        mod.bus = FakeBus()
        mod.tick(state, 100)
        self.assertLess(civ.kardashev_reflexive, REFLEX_XII,
                        "sin acknowledge no debe cruzar a XII")
        self.assertFalse(any(e.type == EventType.NEXUS_CONTACT_ESTABLISHED
                             for e in mod.bus.events))

        rec = contact_record(state, civ.id)
        rec["acknowledged_year"] = state.year
        state2 = FakeState(year=state.year + REFLEX_CHECK_YEARS, value=0.0)
        state2._civs = [civ]
        state2.nexus_contact = state.nexus_contact
        mod2 = ReflexModule.__new__(ReflexModule)
        mod2.bus = FakeBus()
        mod2.tick(state2, 100)
        self.assertEqual(civ.kardashev_reflexive, REFLEX_XII)
        self.assertTrue(any(e.type == EventType.NEXUS_CONTACT_ESTABLISHED
                            for e in mod2.bus.events))

    def test_acknowledge_y_propuesta_bilateral_en_engine(self):
        from core.engine import Engine

        state, bus = FakeState(), FakeBus()
        civ = FakeCiv()
        state.civilizations[1] = civ
        engine = Engine.__new__(Engine)
        engine.state = state
        engine.bus = bus
        engine.inject({"type": "acknowledge", "civ_id": 1})
        rec = contact_record(state, 1)
        self.assertEqual(rec["acknowledged_year"], state.year)
        self.assertEqual(rec["status"], "acknowledged")
        self.assertEqual(len(state.intervention_log), 1)

        proposal = make_proposal(civ, state, state.year)
        rec["proposals"].append(proposal)
        base = civ.tech_effects_accum.get("tech_progress_speed", 1.0)
        engine.inject({"type": "accept_proposal", "civ_id": 1})
        self.assertEqual(rec["status"], "co_creating")
        self.assertEqual(rec["accepted"], 1)
        self.assertGreater(civ.tech_effects_accum.get("tech_progress_speed", 1.0), base)

    def test_contacto_no_se_emite_si_el_escalon_xii_falla(self):
        from core.reflex_engine import contact_record
        civ, state = FakeCiv(level=REFLEX_XI), FakeState(value=1.0)
        state._civs = [civ]
        contact_record(state, civ.id)["acknowledged_year"] = 1
        rng_falso = FakeRng(value=1.0)
        rng_falso.chance = lambda p: False
        state.rng = rng_falso
        mod = ReflexModule.__new__(ReflexModule)
        mod.bus = FakeBus()
        mod.tick(state, 100)
        self.assertFalse(any(e.type == EventType.NEXUS_CONTACT_ESTABLISHED
                             for e in mod.bus.events))
        self.assertEqual(civ.kardashev_reflexive, REFLEX_XI)

    def test_senal_y_propuesta_son_observables(self):
        civ, state = FakeCiv(level=REFLEX_XII), FakeState(value=0.0)
        state._civs = [civ]
        contact_record(state, civ.id)["acknowledged_year"] = 1
        mod = ReflexModule.__new__(ReflexModule)
        mod.bus = FakeBus()
        mod.tick(state, 100)
        tipos = [e.type for e in mod.bus.events]
        self.assertIn(EventType.NEXUS_SIGNAL, tipos)
        self.assertIn(EventType.NEXUS_PROPOSAL, tipos)
        self.assertEqual(signal_intent(civ), "attract")
        self.assertTrue(contact_record(state, 1)["proposals"])


if __name__ == "__main__":
    unittest.main()
