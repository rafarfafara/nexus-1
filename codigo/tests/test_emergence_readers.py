"""Lectores de campos emergentes: tests de mutación, uno por mecanismo."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.emergence_readers import (
    normative_modifiers, bias_modifiers, citizen_science_weights,
    commons_leakage_multiplier, ledger_value_multiplier,
    shared_worlds_borrow_multiplier, sustainability_modifiers,
    epistemology_research_modifier, future_research_weights,
    play_culture_output_weights, disability_learning_modifier, utopia_peace_bonus,
    play_research_multiplier,
)
from core.knowledge import literacy_research_multiplier
from core.law import target_corruption
from core.economy import Currency, currency_value, check_currency_collapse
from core.transport_engine import coverage, measure_flow


class FakeRng:
    def __init__(self, value=0.0):
        self.value = value

    def chance(self, p):
        return self.value < p


class TestEmergenceReaders(unittest.TestCase):
    def test_ethos_cambia_agresion_y_corrupcion(self):
        ctx = {"rights_index": 0.8, "justice_effectiveness": 0.8}
        deont = normative_modifiers({"normativa": {"rule": "deontologica"}}, ctx)
        cons = normative_modifiers({"normativa": {"rule": "consecuencialista"}}, ctx)
        self.assertLess(deont["aggression"], 1.0)
        self.assertGreater(cons["aggression"], 1.0)
        self.assertLess(deont["corruption"], cons["corruption"])
        neutro = normative_modifiers({"normativa": {"rule": "desconocida"}}, ctx)
        self.assertEqual(neutro["aggression"], 1.0)
        # mutación: menos contexto ⇒ efecto más débil
        poco = normative_modifiers({"normativa": {"rule": "deontologica"}},
                                   {"rights_index": 0.0, "justice_effectiveness": 0.0})
        self.assertLess(deont["aggression"], poco["aggression"])

    def test_bias_modifica_inercia_y_propaganda(self):
        base = bias_modifiers({}, {})
        anclaje = bias_modifiers({"anclaje": {"intensidad": 0.9}}, {})
        marco = bias_modifiers({"marco": {"intensidad": 0.9}}, {})
        self.assertGreater(anclaje["price_inertia"], base["price_inertia"])
        self.assertGreater(marco["propaganda"], base["propaganda"])
        self.assertEqual(marco["price_inertia"], base["price_inertia"])

    def test_ciencia_ciudadana_traslada_peso_a_la_masa(self):
        literacy = {"elite": 0.9, "media": 0.5, "masa": 0.1}
        base = literacy_research_multiplier(literacy)
        mas = literacy_research_multiplier(literacy, {"participation": 0.4})
        pesos = citizen_science_weights(literacy, {"participation": 0.4})
        self.assertGreater(pesos["masa"], 0.1)
        self.assertLess(pesos["elite"], 0.6)
        self.assertAlmostEqual(sum(pesos.values()), 1.0, places=3)
        self.assertNotEqual(base, mas)

    def test_commons_aumenta_fuga_pero_con_tope(self):
        self.assertEqual(commons_leakage_multiplier(1.0, {}), 1.0)
        abierta = commons_leakage_multiplier(
            1.0, {"governance": "abierta", "contributors_est": 3})
        restringida = commons_leakage_multiplier(
            1.0, {"governance": "restringida", "contributors_est": 3})
        self.assertGreater(abierta, restringida)
        self.assertLessEqual(abierta, 2.5)

    def test_ledger_mode_cambia_valor_de_moneda(self):
        cur = Currency(id=1, civ_id=1, name="m", year_created=0,
                       backing_type="energy", backing_reserves={"energy": 100.0},
                       total_supply=100.0, accepted_by={1, 2})
        base = currency_value(cur, 0.9, 5, 100)
        inst = currency_value(cur, 0.9, 5, 100, "institucional")
        emer = currency_value(cur, 0.9, 5, 100, "emergente")
        self.assertGreater(inst, base)
        self.assertLess(emer, base)

    def test_shared_worlds_afecta_prestamo_y_no_participantes(self):
        worlds = {1: {"mode": "cohesivo", "participants": {1: 1.0}}}
        self.assertGreater(shared_worlds_borrow_multiplier(worlds, 1), 1.0)
        self.assertEqual(shared_worlds_borrow_multiplier(worlds, 2), 1.0)
        worlds[1]["mode"] = "fragmentado"
        self.assertLess(shared_worlds_borrow_multiplier(worlds, 1), 1.0)

    def test_sustentabilidad_cambia_mezcla_y_adopcion(self):
        self.assertGreater(sustainability_modifiers("mitigacion")["clean_bonus"], 0)
        self.assertLess(sustainability_modifiers("negacion")["clean_bonus"], 0)
        self.assertGreater(sustainability_modifiers("mitigacion")["circular"],
                           sustainability_modifiers("negacion")["circular"])

    def test_epistemologia_sesga_la_seleccion_de_investigacion(self):
        ctx = {"literacy": 0.5}
        auto = {"epistemologia": {"kind": "auto"}}
        self.assertGreater(
            epistemology_research_modifier(auto, {**ctx, "cross_category": True}), 1.0)
        self.assertEqual(
            epistemology_research_modifier(auto, {**ctx, "cross_category": False}), 1.0)
        rule = {"epistemologia": {"kind": "rule"}}
        self.assertGreater(
            epistemology_research_modifier(rule, {**ctx, "tier": 5}),
            epistemology_research_modifier(rule, {**ctx, "tier": 1}))
        chaos = {"epistemologia": {"kind": "chaos"}}
        self.assertGreater(
            epistemology_research_modifier(chaos, {**ctx, "known_in_category": 0}),
            epistemology_research_modifier(chaos, {**ctx, "known_in_category": 10}))
        self.assertEqual(epistemology_research_modifier({}, ctx), 1.0)
        self.assertEqual(
            epistemology_research_modifier({"epistemologia": {"kind": "otro"}}, ctx), 1.0)

    def test_imaginarios_reordenan_la_investigacion(self):
        base = {c: 10.0 for c in ("medicine", "agriculture", "communication",
                                   "materials", "energy")}
        original = dict(base)
        colapso = future_research_weights(
            base, {"colapso": {"salience": 1.0}})
        self.assertGreater(colapso["medicine"], base["medicine"])
        self.assertGreater(colapso["agriculture"], base["agriculture"])
        self.assertEqual(colapso["energy"], base["energy"])
        trans = future_research_weights(
            base, {"transhumanismo": {"salience": 1.0}})
        self.assertGreater(trans["communication"], base["communication"])
        self.assertGreater(trans["materials"], base["materials"])
        self.assertEqual(base, original)  # funcion pura: no muta la entrada
        sin_salience = future_research_weights(
            base, {"colapso": {"salience": 0.0}})
        self.assertEqual(sin_salience, base)
        desconocido = future_research_weights(
            base, {"utopia": {"salience": 1.0}})
        self.assertEqual(desconocido, base)

    def test_juegos_sesgan_arte_y_ocio(self):
        salida = {"arte": 1.0, "moda": 0.5, "deporte": 0.5, "ocio": 1.0}
        original = dict(salida)
        emergente = play_culture_output_weights(salida, {"emergente": {}})
        institucional = play_culture_output_weights(salida, {"institucional": {}})
        importada = play_culture_output_weights(salida, {"importada": {}})
        self.assertGreater(emergente["ocio"], salida["ocio"])
        self.assertEqual(emergente["arte"], salida["arte"])
        self.assertGreater(institucional["arte"], salida["arte"])
        self.assertEqual(institucional["ocio"], salida["ocio"])
        self.assertGreater(importada["arte"], salida["arte"])
        self.assertGreater(importada["ocio"], salida["ocio"])
        self.assertEqual(play_culture_output_weights(salida, {"desconocida": {}}), salida)
        self.assertEqual(salida, original)  # funcion pura

    def test_variante_acelera_aprendizaje_dentro_del_rango(self):
        self.assertEqual(disability_learning_modifier(1.0), 1.0)
        self.assertGreater(disability_learning_modifier(1.2), 1.0)
        self.assertEqual(disability_learning_modifier(1.3), 1.0)  # fuera de 1.05 a 1.25
        self.assertEqual(disability_learning_modifier(None), 1.0)

    def test_utopia_alimenta_la_cultura_de_paz(self):
        self.assertEqual(utopia_peace_bonus({}), 0.0)
        self.assertGreater(utopia_peace_bonus({"utopia": {"salience": 1.0}}), 0.0)
        self.assertEqual(utopia_peace_bonus({"utopia": {"salience": 0.0}}), 0.0)
        self.assertEqual(utopia_peace_bonus({"colapso": {"salience": 1.0}}), 0.0)

    def test_juegos_aceleran_la_investigacion(self):
        self.assertEqual(play_research_multiplier({}), 1.0)
        self.assertGreater(play_research_multiplier({"institucional": {}}),
                           play_research_multiplier({"emergente": {}}))
        self.assertGreater(play_research_multiplier({"emergente": {}}),
                           play_research_multiplier({"importada": {}}))
        self.assertEqual(play_research_multiplier({"desconocida": {}}), 1.0)

    def test_corruption_responde_al_ethos(self):
        base = target_corruption("imperio", 0.2, 0.1)
        cuidado = target_corruption("imperio", 0.2, 0.1, 0.8)
        self.assertLess(cuidado, base)

    def test_transporte_cobertura_y_flujo(self):
        self.assertEqual(coverage(float("inf"), 1000.0), 1.0)
        cerca = coverage(100.0, 10.0)
        lejos = coverage(100.0, 400.0)
        self.assertGreater(cerca, lejos)
        flujo_cerca = measure_flow(cerca, 500.0, 0.0, 10000)
        flujo_lejos = measure_flow(lejos, 500.0, 0.0, 10000)
        self.assertGreater(flujo_cerca, flujo_lejos)

    def test_colapso_moneda_considera_valor_bajo(self):
        cur = Currency(id=2, civ_id=1, name="m", year_created=0,
                       backing_type="energy", backing_reserves={"energy": 0.0},
                       total_supply=100.0, accepted_by={1})
        rng = FakeRng(0.06)  # entre 0.05 (base) y 0.08 (con registro emergente)
        self.assertTrue(check_currency_collapse(cur, 0.2, 100, rng, ledger_value=0.01))
        cur2 = Currency(id=3, civ_id=1, name="m", year_created=0,
                        backing_type="energy", backing_reserves={"energy": 0.0},
                        total_supply=100.0, accepted_by={1})
        self.assertFalse(check_currency_collapse(cur2, 0.2, 100, rng, ledger_value=1.0))


if __name__ == "__main__":
    unittest.main()
