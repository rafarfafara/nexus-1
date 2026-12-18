"""Regresion del fix de determinismo: iteracion ordenada de `set`s.

El 25/11/2026 `m18` iteraba `civ.unlocked_planets` (un set de strings) y el
orden dependia de PYTHONHASHSEED, cambiando que planeta recibia el sorteo.
Este test muta el estado y verifica el ORDEN de los eventos, no que la
funcion exista.
"""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import Config
from core.events import EventBus
from core.types import EventType
from modules.m18_planet_ecology import PlanetEcologyModule


class TestOrdenDeterminista(unittest.TestCase):
    def test_terraformacion_recorre_planetas_en_orden_alfabetico(self):
        bus = EventBus(verbose=False)
        mod = PlanetEcologyModule(Config(), bus)
        mod.setup(SimpleNamespace())
        mod.terraform_chance = 1.0  # fuerza el sorteo en todos los planetas

        planets = {
            "zeta": SimpleNamespace(habitability=0.2, climate=None),
            "alpha": SimpleNamespace(habitability=0.3, climate=None),
            "mars": SimpleNamespace(habitability=0.4, climate=None),
        }
        # set con orden de insercion distinto al alfabetico
        civ = SimpleNamespace(
            id=1,
            tech_level=2.0,
            unlocked_planets={"mars", "zeta", "alpha", "earth"},
            name="civ-x",
        )
        state = SimpleNamespace(
            year=50_000,
            living_civilizations=lambda: [civ],
            planets=planets,
            rng=SimpleNamespace(chance=lambda p: True),
        )

        mod._maybe_terraform(state)
        emitidos = [e.data["planet"] for e in bus.of_type(EventType.PLANET_TERRAFORMED)]
        self.assertEqual(emitidos, ["alpha", "mars", "zeta"])

    def test_difusion_tecnologica_ordena_la_lista_de_technologias(self):
        from core.diplomacy import STATUS_NEUTRAL
        from core.tech_tree import TECH_DEFS
        from modules.m8_diplomacy import DiplomacyModule

        claves = [k for k in ("mat_stone", "energy_fire", "agri_terraforming")
                  if k in TECH_DEFS]
        esperado = sorted(claves)
        bus = EventBus(verbose=False)
        mod = DiplomacyModule(Config(), bus)
        mod.espionage_base_success_rate = 0.0

        def civ(cid, conocidas):
            return SimpleNamespace(id=cid, name="civ-%d" % cid, planet="earth",
                                   unlocked_planets={"earth"}, lat=0.0, lon=0.0,
                                   tech_effects_accum={}, kardashev_composite=0.0,
                                   known_tech_keys=set(conocidas),
                                   ip_regime="open", commons_practices={})

        a = civ(1, [])
        b = civ(2, list(reversed(claves)))  # orden de insercion inverso al esperado
        capturado = []

        class Rng:
            def chance(self, p):
                return False

            def choice(self, xs):
                capturado.append(list(xs))
                return xs[0]

        state = SimpleNamespace(
            year=20_000,
            living_civilizations=lambda: [a, b],
            get_relationship=lambda x, y: SimpleNamespace(
                status=STATUS_NEUTRAL, trust=0.5, tech_shared=[]),
            rng=Rng(),
        )
        mod._espionage_and_leakage(state)
        self.assertTrue(capturado, "debe consultar rng.choice con tecnologias faltantes")
        self.assertEqual(capturado[0], esperado)


if __name__ == "__main__":
    unittest.main()
