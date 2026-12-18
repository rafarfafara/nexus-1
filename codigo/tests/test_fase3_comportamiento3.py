"""Fase 3 comportamiento, lote 4 — memoria→guerra, PI, economía circular."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.events import EventBus, EventType
from core.knowledge import ip_regime_leakage_multiplier, ip_regime_weights
from core.rng import Rng
from core.types import Memory, MemoryType
from modules.m15_economy2 import (CIRCULAR_EMISSIONS_CUT, CIRCULAR_RESEARCH_PENALTY,
                                  CIRCULAR_ECONOMY_TECH_THRESHOLD, Economy2Module)
from modules.m8_diplomacy import evaluate_war_option


class TestComportamiento3(unittest.TestCase):

    def test_c11_memoria_traumatica_eleva_valor_de_guerra(self):
        def atacante(con_memoria):
            c = SimpleNamespace(id=1, military_strength=1.0, stability=0.8, gini=0.2,
                                government="imperio", peace_culture=0.0,
                                belief_id=None, collective_memory=[], beliefs_held={},
                                literacy={"elite": 0.5, "media": 0.4, "masa": 0.3},
                                rights_index=0.5, institutions=set(), culture_value=0.5,
                                justice_effectiveness=0.5, population=1000)
            if con_memoria:
                m = Memory(type=MemoryType.TRAUMA, year=900_000,
                           description="masacre", intensity=0.9)
                m.metadata = {"against_civ": 2, "distortion_bits": 8}
                c.collective_memory = [m]
            return c

        def state_for():
            return SimpleNamespace(
                year=1_000_000, rng=Rng(42),
                beliefs={}, memory_archives={},
                territory=SimpleNamespace(contested_tiles_between=lambda a, b: []),
            )

        defensa = SimpleNamespace(id=2, military_strength=1.0, stability=0.8,
                                  beliefs_held={})
        rel = SimpleNamespace(war_count=0)
        sin = evaluate_war_option(state_for(), atacante(False), defensa, rel)
        con = evaluate_war_option(state_for(), atacante(True), defensa, rel)
        self.assertGreater(con, sin,
                           "la memoria distorsionada debe pesar en la decisión de guerra")

    def test_c12_regimen_abierto_multiplica_fuga_y_derechos_inclinan_pesos(self):
        self.assertGreater(ip_regime_leakage_multiplier("abierto"),
                           ip_regime_leakage_multiplier("patentado"))
        claves_bajos, pesos_bajos = ip_regime_weights("codificado", 0.0)
        claves_altos, pesos_altos = ip_regime_weights("codificado", 1.0)
        i_bajo = claves_bajos.index("abierto")
        i_alto = claves_altos.index("abierto")
        self.assertGreater(pesos_altos[i_alto], pesos_bajos[i_bajo])

    def test_c13_economia_circular_corta_emisiones_y_penaliza_investigacion(self):
        bus = EventBus(verbose=False)
        cfg = SimpleNamespace(tuned={"circular_economy_adoption_chance": 1.0})
        mod = Economy2Module(cfg, bus)
        mod.circular_adoption_chance = 1.0
        civ = SimpleNamespace(id=1, name="t", circular_economy=False,
                              tech_level=CIRCULAR_ECONOMY_TECH_THRESHOLD + 0.1,
                              rights_index=0.9, emissions_rate=1.0,
                              tech_effects_accum={})
        state = SimpleNamespace(year=20_000, rng=Rng(42),
                                living_civilizations=lambda: [civ])
        mod._maybe_adopt_circular_economy(state)
        self.assertTrue(civ.circular_economy)
        self.assertAlmostEqual(civ.emissions_rate, CIRCULAR_EMISSIONS_CUT)
        self.assertIn("tech_progress_speed", civ.tech_effects_accum)
        self.assertEqual(len([e for e in bus.log
                              if e.type == EventType.CIRCULAR_ECONOMY_ADOPTED]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
