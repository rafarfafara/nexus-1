"""Fase 3 comportamiento, lote 8 — batalla -> trauma colectivo (m8 -> m20)."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.events import EventBus, EventType
from core.rng import Rng
from core.types import MemoryType
from modules.m8_diplomacy import DiplomacyModule
from modules.m20_memory import MemoryModule


def _civ(civ_id, nombre, militar, poblacion):
    return SimpleNamespace(
        id=civ_id, name=nombre, military_strength=militar, population=poblacion,
        stability=0.8, collective_memory=[], collapsed=False,
        literacy={"elite": 0.6, "media": 0.5, "masa": 0.4},
        culture_value=0.5, rights_index=0.6, gini=0.3,
        employment_rate=0.7, institutions=set(),
    )


class TestComportamiento7(unittest.TestCase):

    def test_c26_batalla_emite_evento_y_forma_trauma_en_ambos_bandos(self):
        bus = EventBus(verbose=False)
        cfg = SimpleNamespace(tuned={}, verbose=False)
        atacante = _civ(1, "Atacante", 0.9, 1_000_000)
        defensor = _civ(2, "Defensor", 0.5, 800_000)
        state = SimpleNamespace(
            year=50_000, rng=Rng(42),
            civilizations={1: atacante, 2: defensor},
            memory_archives={}, beliefs={},
        )
        memoria = MemoryModule(cfg, bus)
        memoria.setup(state)
        diplomacia = DiplomacyModule(cfg, bus)
        diplomacia.setup(state)

        conflicto = SimpleNamespace(
            attacker=1, defender=2, attacker_casualties=0,
            defender_casualties=0, resource_spent=0.0, battles=0,
        )
        diplomacia._resolve_battle(state, conflicto, atacante, defensor)

        batallas = [e for e in bus.log if e.type == EventType.BATTLE]
        self.assertEqual(len(batallas), 1, "una batalla debe emitir exactamente un BATTLE")
        ev = batallas[0]
        self.assertEqual(ev.data["attacker"], 1)
        self.assertEqual(ev.data["defender"], 2)
        self.assertEqual(ev.data["battles"], 1)
        self.assertGreater(
            ev.data["attacker_casualties"] + ev.data["defender_casualties"], 0,
            "la batalla debe tener bajas reales",
        )

        for civ in (atacante, defensor):
            traumas = [m for m in civ.collective_memory if m.type == MemoryType.TRAUMA]
            self.assertEqual(len(traumas), 1, f"{civ.name} debe recordar la batalla")
            self.assertEqual(len(traumas[0].metadata.get("fingerprint", b"")), 32)


if __name__ == "__main__":
    unittest.main(verbosity=2)
