"""Cat. 69 · COMERCIO: red con efecto en el beneficio percibido."""
from __future__ import annotations

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.trade_network import (
    trade_network_targets, update_trade_network, trade_benefit_multiplier,
)
from core.diplomacy import Relationship, STATUS_NEUTRAL
import modules.m7_economy as m7


class FakeCiv:
    def __init__(self, network):
        self.id = 1
        self.name = "Civ"
        self.trade_agreement_ids = []
        self.trade_network = network


class TestComercioWiring(unittest.TestCase):
    def test_red_tres_dimensiones_con_inercia(self):
        t = trade_network_targets(4, 3, 2, 100)
        self.assertEqual(set(t), {"socios", "diversificacion", "dependencia", "year"})
        primera = update_trade_network({"diversificacion": 0.0}, t)
        segunda = update_trade_network(primera, t)
        self.assertGreater(primera["diversificacion"], 0.0)
        self.assertGreater(segunda["diversificacion"], primera["diversificacion"])

    def test_diversificacion_mejora_el_beneficio(self):
        diversa = trade_benefit_multiplier(
            {"diversificacion": 1.0, "dependencia": 0.0})
        dependiente = trade_benefit_multiplier(
            {"diversificacion": 0.0, "dependencia": 1.0})
        self.assertGreater(diversa, dependiente)

    def test_el_modulo_pasa_el_multiplicador_a_payoffs(self):
        captured = {}

        def fake_payoffs(**kwargs):
            captured.update(kwargs)
            return {}

        mod = m7.EconomyModule.__new__(m7.EconomyModule)
        mod.bus = types.SimpleNamespace(emit=lambda event: None)
        rel = Relationship(civ_a=1, civ_b=2, status=STATUS_NEUTRAL, trust=0.5)
        civ = FakeCiv({"diversificacion": 1.0, "dependencia": 0.0})
        otro = FakeCiv({})
        otro.id = 2
        state = types.SimpleNamespace(
            year=100,
            get_relationship=lambda a, b: rel,
            trade_agreements={},
            relationships={},
            civ_memories={},
        )
        with mock.patch.object(m7, "payoffs", side_effect=fake_payoffs), \
             mock.patch.object(m7, "perceived_payoffs", side_effect=lambda r, relia, h: r), \
             mock.patch.object(m7, "softmax_weights",
                               return_value={"trade": 1.0, "defect": 0.0,
                                             "war": 0.0, "alliance": 0.0}), \
             mock.patch.object(m7, "contact_strength", return_value=1.0), \
             mock.patch.object(mod, "_negotiate_new_trade"):
            mod._evaluate_trade_pair(state, civ, otro)
        self.assertGreater(captured["trade_benefit"], 0.5)


if __name__ == "__main__":
    unittest.main()
