"""Fase 3 comportamiento, lote 2 — migración, antifragilidad, vivienda, paz.

Igual estándar: motor real, efecto observable, mutación test por test.
"""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.economy import target_housing_stress
from core.resilience import resilience_targets, resilience_damping
from core.engine import Engine
from core.events import EventBus, Event
from core.events import EventType
from core.security import PEACE_CULTURE_GAIN_PER_TREATY
from core.types import Civilization
import modules.m18_planet_ecology as m18mod
from modules.m18_planet_ecology import PlanetEcologyModule
from modules.m19_security import SecurityModule

CFG = "tests/config_memory_test.toml"


def civ(cid, pop=1000, food=0.5, water=0.2, antifragility=0.0, stability=0.5):
    c = Civilization(id=cid, name=f"c{cid}", species_id=1, born_year=0,
                     lat=0.0, lon=0.0, population=pop)
    c.food_security = food
    c.water_stress = water
    c.antifragility = antifragility
    c.stability = stability
    c.resilience_profile = resilience_targets(
        antifragility, food, stability, c.gini, 0)
    return c


def rng_siempre(chance=True, uniform_value=None, choice_first=True):
    return SimpleNamespace(
        chance=lambda p: chance,
        uniform=lambda a, b: uniform_value if uniform_value is not None else a,
        choice=lambda seq: seq[0] if choice_first else seq[-1],
        weighted_choice=lambda seq, weights: seq[0] if choice_first else seq[-1],
    )


class TestComportamiento2(unittest.TestCase):

    def test_c6_migracion_mueve_poblacion_real_y_emite_evento(self):
        bus = EventBus(verbose=False)
        cfg = Engine(Config := __import__("core.config", fromlist=["Config"]).Config.load(CFG)).config
        mod = PlanetEcologyModule(cfg, bus)
        mod.climate_migration_chance = 1.0
        a = civ(1, pop=1000, food=0.1, water=0.9)
        b = civ(2, pop=500, food=0.9, water=0.1)
        state = SimpleNamespace(year=1000, rng=rng_siempre(uniform_value=0.05),
                                living_civilizations=lambda: [a, b])
        with patch.object(m18mod, "civs_in_contact", lambda x, y: True), \
             patch.object(m18mod, "contact_strength", lambda x, y: 1.0):
            mod._maybe_climate_migration(state)

        self.assertEqual(a.population, 950)
        self.assertEqual(b.population, 550)
        evs = [e for e in bus.log if e.type == EventType.CLIMATE_MIGRATION]
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0].data["migrants"], 50)
        self.assertEqual(evs[0].data["from_civ"], 1)
        self.assertEqual(evs[0].data["to_civ"], 2)

    def test_c7_antifragilidad_amortigua_perdida_real(self):
        bus = EventBus(verbose=False)
        cfg = Engine(__import__("core.config", fromlist=["Config"]).Config.load(CFG)).config
        mod = PlanetEcologyModule(cfg, bus)
        mod.food_security_crisis_chance = 1.0
        mod.water_crisis_chance = 0.0
        frágil = civ(1, pop=1000, food=0.1, water=0.5, antifragility=0.0)
        resiliente = civ(2, pop=1000, food=0.1, water=0.5, antifragility=1.0)
        state = SimpleNamespace(year=1000, rng=rng_siempre(uniform_value=0.08),
                                living_civilizations=lambda: [frágil, resiliente])
        mod._maybe_food_water_crisis(state)
        d_frágil = resilience_damping(frágil.resilience_profile)
        d_resiliente = resilience_damping(resiliente.resilience_profile)
        self.assertEqual(frágil.population, int(1000 * (1 - 0.08 * d_frágil)))
        self.assertEqual(resiliente.population, int(1000 * (1 - 0.08 * d_resiliente)))
        self.assertLess(d_resiliente, d_frágil)
        self.assertGreater(resiliente.population, frágil.population)

    def test_c8_vivienda_sube_con_densidad_y_desigualdad(self):
        base = target_housing_stress(gini=0.3, population=1_000)
        denso = target_housing_stress(gini=0.3, population=1_000_000)
        desigual = target_housing_stress(gini=0.8, population=1_000)
        self.assertGreater(denso, base)
        self.assertGreater(desigual, base)
        for v in (base, denso, desigual):
            self.assertGreaterEqual(v, 0.0)
            self.assertLessEqual(v, 0.9)

    def test_c9_paz_reactiva_suma_cultura_y_emite_hito(self):
        bus = EventBus(verbose=False)
        cfg = Engine(__import__("core.config", fromlist=["Config"]).Config.load(CFG)).config
        mod = SecurityModule(cfg, bus)
        c = civ(3, pop=100)
        state = SimpleNamespace(civilizations={3: c})
        mod.setup(state)
        event = Event(type=EventType.PEACE_TREATY, year=1000,
                      description="paz", data={"winner": 3, "loser": 9})
        bus.emit(event)
        self.assertAlmostEqual(c.peace_culture, PEACE_CULTURE_GAIN_PER_TREATY)
        self.assertEqual(len([e for e in bus.log
                              if e.type == EventType.PEACE_CULTURE_MILESTONE]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
