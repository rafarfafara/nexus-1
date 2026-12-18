"""
Tests del motor de creencias (categoría 21: RELIGIÓN).

La fe tiene los mismos estandares que la memoria (Estrato 11): presiones
continuas derivadas del contexto, rng solo por fork (determinismo por
construccion), y un cableo end-to-end que ejercita el CultureModule real.

Correr:  python -m unittest tests.test_belief_engine -v
"""

from __future__ import annotations
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.rng import Rng
from core.types import Memory, MemoryType, Civilization, Belief, Event, EventType
from core.memory_engine import MemoryArchive, ensure_fingerprint
from core.belief_engine import (
    BeliefArchive, diffusion_rate, apply_diffusion, secularization_pressure,
    apply_secularization, fundamentalism_pressure, apply_fundamentalism,
    holy_war_pressure, syncretism_candidates, form_syncretism,
    civil_religion_detected, new_movement_pressure, form_new_movement,
)


def make_civ(**over):
    civ = Civilization(id=1, name="Testia", species_id=1, born_year=0, lat=0.0, lon=0.0)
    civ.literacy = {"elite": 0.3, "media": 0.2, "masa": 0.1}
    civ.cultural_output = {}
    civ.rights_index = 0.5
    civ.employment_rate = 0.5
    for k, v in over.items():
        setattr(civ, k, v)
    return civ


def make_belief(bid=1, kind="monoteismo", deities=1):
    return Belief(id=bid, kind=kind, deities=deities, core_value="prueba")


class TestDifusion(unittest.TestCase):
    def test_odio_cierra_la_puerta(self):
        piadoso = make_civ(belief_id=1, beliefs_held={1: 0.9})
        receptor = make_civ(id=2, beliefs_held={})
        beliefs = {1: make_belief()}
        tranquilo = diffusion_rate(piadoso, receptor, beliefs, grievance=0.0)
        odio = diffusion_rate(piadoso, receptor, beliefs, grievance=1.0)
        self.assertGreater(tranquilo, odio)

    def test_sacralidad_contagia_mas(self):
        fervoroso = make_civ(belief_id=1, beliefs_held={1: 1.0})
        laico = make_civ(id=3, belief_id=1, beliefs_held={1: 0.1})
        receptor = make_civ(id=2, beliefs_held={})
        beliefs = {1: make_belief()}
        self.assertGreater(diffusion_rate(fervoroso, receptor, beliefs, 0.0),
                           diffusion_rate(laico, receptor, beliefs, 0.0))

    def test_transferencia_suma_al_receptor_sin_agotar_al_emisor(self):
        emisor = make_civ(belief_id=1, beliefs_held={1: 0.8})
        receptor = make_civ(id=2, beliefs_held={})
        beliefs = {1: make_belief()}
        antes_e = emisor.beliefs_held[1]
        transfers = apply_diffusion(emisor, receptor, beliefs, 1000, 0.0,
                                    Rng(42).fork(salt="d"))
        self.assertTrue(transfers)
        self.assertEqual(emisor.beliefs_held[1], antes_e)  # la fe no se agota
        self.assertGreater(receptor.beliefs_held[1], 0.0)
        self.assertEqual(receptor.beliefs_held[1], transfers[0][1])

    def test_determinismo(self):
        def pipe():
            emisor = make_civ(belief_id=1, beliefs_held={1: 0.8})
            receptor = make_civ(id=2, beliefs_held={})
            apply_diffusion(emisor, receptor, {1: make_belief()}, 1000, 0.0,
                            Rng(42).fork(salt="d"))
            return receptor.beliefs_held[1]
        self.assertEqual(pipe(), pipe())


class TestSecularizacion(unittest.TestCase):
    def test_mitos_vivos_frenan(self):
        letrada = make_civ(literacy={"elite": 0.9, "media": 0.8, "masa": 0.6},
                           tech_level=30.0, stability=0.9)
        sin_mitos = MemoryArchive(civ_id=1)
        con_mitos = MemoryArchive(civ_id=1)
        for _ in range(6):  # myth_count_pressure = min(1, n*0.1)
            con_mitos.myths.append(None)
        self.assertGreater(secularization_pressure(letrada, sin_mitos, {}),
                           secularization_pressure(letrada, con_mitos, {}))

    def test_la_inestabilidad_frena(self):
        letrada = make_civ(tech_level=30.0, stability=0.95)
        asustada = make_civ(tech_level=30.0, stability=0.1)
        arch = MemoryArchive(civ_id=1)
        self.assertGreater(secularization_pressure(letrada, arch, {}),
                           secularization_pressure(asustada, arch, {}))

    def test_dilucion_y_extincion_local(self):
        civ = make_civ(belief_id=1, beliefs_held={1: 0.06, 2: 0.9},
                       literacy={"elite": 1.0, "media": 1.0, "masa": 1.0},
                       tech_level=60.0, stability=0.9)
        beliefs = {1: make_belief(1), 2: make_belief(2)}
        for _ in range(6):  # varios ciclos: la debil muere, la fuerte sobrevive
            lost = apply_secularization(civ, MemoryArchive(civ_id=1), beliefs)
        self.assertNotIn(1, civ.beliefs_held)  # la de 0.06 se extingue
        self.assertIn(2, civ.beliefs_held)
        self.assertNotEqual(civ.belief_id, 1)  # el dominante renueva


class TestFundamentalismo(unittest.TestCase):
    def _radical(self):
        return make_civ(belief_id=1, beliefs_held={1: 0.9, 2: 0.1},
                        stability=0.1, gini=0.9)

    def test_presion_alta_con_sacralidad_inestabilidad_y_mitos(self):
        arch = MemoryArchive(civ_id=1)
        for _ in range(8):
            arch.myths.append(None)
        alta = fundamentalism_pressure(self._radical(), {1: make_belief()}, arch)
        baja = fundamentalism_pressure(make_civ(stability=0.9, gini=0.1,
                                                beliefs_held={1: 0.1}),
                                       {1: make_belief()}, MemoryArchive(civ_id=1))
        self.assertGreater(alta, 0.5)
        self.assertLess(baja, 0.3)

    def test_concentracion_absorbe_las_demas(self):
        civ = self._radical()
        arch = MemoryArchive(civ_id=1)
        for _ in range(8):
            arch.myths.append(None)
        antes = civ.beliefs_held[1]
        entro = apply_fundamentalism(civ, {1: make_belief()}, arch,
                                     Rng(1).fork(salt="f"))
        self.assertTrue(entro)
        self.assertGreater(civ.beliefs_held[1], antes)
        self.assertLess(civ.beliefs_held.get(2, 0.0), 0.1)

    def test_guerra_santa_necesita_los_dos_lados(self):
        atacante = self._radical()
        arch = MemoryArchive(civ_id=1)
        for _ in range(8):
            arch.myths.append(None)
        pio = make_civ(id=2, belief_id=3, beliefs_held={3: 1.0})
        laico = make_civ(id=4, beliefs_held={})
        beliefs = {1: make_belief(1), 3: make_belief(3)}
        self.assertGreater(holy_war_pressure(atacante, pio, beliefs, arch),
                           holy_war_pressure(atacante, laico, beliefs, arch))
        # sin fundamentalismo no hay guerra santa aunque el blanco sea pio
        calmo = make_civ(id=5, beliefs_held={1: 0.1}, stability=0.9, gini=0.1)
        self.assertEqual(holy_war_pressure(calmo, pio, beliefs,
                                           MemoryArchive(civ_id=5)), 0.0)


class TestSincretismo(unittest.TestCase):
    def _civ_con_mito_ajeno(self, retellings=15):
        civ = make_civ(belief_id=1, beliefs_held={1: 0.9})
        m = Memory(type=MemoryType.TRAUMA, year=500, description="Relato heredado",
                   intensity=0.8)
        ensure_fingerprint(m, Rng(9).fork(salt="m"))
        m.metadata.update({"excavation_kind": "myth_adopted",
                           "inherited_from": 9, "retellings": retellings})
        civ.collective_memory.append(m)
        return civ, m

    def test_candidato_requiere_mito_ajeno_circulado(self):
        civ, m = self._civ_con_mito_ajeno()
        arch = MemoryArchive(civ_id=1)
        self.assertEqual(syncretism_candidates(civ, arch), [m])
        m.metadata["retellings"] = 3  # poco circulado: aun no
        self.assertEqual(syncretism_candidates(civ, arch), [])
        m.metadata["retellings"] = 15
        m.metadata["syncretized"] = 1000  # ya fusionado: no repite
        self.assertEqual(syncretism_candidates(civ, arch), [])

    def test_fusion_crea_belief_hija_y_mueve_fraccion(self):
        civ, m = self._civ_con_mito_ajeno()
        beliefs = {1: make_belief(1)}

        class FakeState:
            year = 2000
            def rng(self):  # no usado: form_syncretism usa state.rng.fork
                raise NotImplementedError
        from core.state import SimState
        state = SimState(rng=Rng(42))
        state.year = 2000
        state._counters["belief"] = 10
        nueva = form_syncretism(civ, m, beliefs, state)
        self.assertIsNotNone(nueva)
        self.assertEqual(nueva.parent_id, 1)
        self.assertIn(nueva.id, civ.beliefs_held)
        self.assertLess(civ.beliefs_held[1], 0.9)
        self.assertEqual(m.metadata["syncretized"], 2000)
        self.assertEqual(nueva.syncretic_source, 9)  # genealogia viva

    def test_determinismo(self):
        def pipe():
            civ, m = self._civ_con_mito_ajeno()
            beliefs = {1: make_belief(1)}
            from core.state import SimState
            state = SimState(rng=Rng(42))
            state.year = 2000
            state._counters["belief"] = 10
            n = form_syncretism(civ, m, beliefs, state)
            return n.kind, civ.beliefs_held[n.id]
        self.assertEqual(pipe(), pipe())


class TestReligionCivil(unittest.TestCase):
    def test_deteccion_culto_sin_dios(self):
        civ = make_civ(belief_id=1, beliefs_held={1: 1.0})
        arch = MemoryArchive(civ_id=1)
        m1 = Memory(type=MemoryType.TRIUMPH, year=100, description="Fundacion",
                    intensity=0.9)
        m2 = Memory(type=MemoryType.SOCIAL, year=200, description="Ley sagrada",
                    intensity=0.8)
        arch.myths.extend([m1, m2])
        sin_dios = {1: make_belief(1, deities=0)}
        con_dios = {1: make_belief(1, deities=3)}
        self.assertTrue(civil_religion_detected(civ, sin_dios, arch))
        self.assertFalse(civil_religion_detected(civ, con_dios, arch))

    def test_mitos_traumaticos_descartan(self):
        civ = make_civ(belief_id=1, beliefs_held={1: 1.0})
        arch = MemoryArchive(civ_id=1)
        arch.myths.append(Memory(type=MemoryType.TRAUMA, year=1,
                                 description="Colapso mitificado", intensity=0.9))
        beliefs = {1: make_belief(1, deities=0)}
        self.assertFalse(civil_religion_detected(civ, beliefs, arch))


class TestCableoModulo(unittest.TestCase):
    """El CultureModule real corre la dinamica de creencias en su tick."""

    def _estado(self):
        from core.config import Config
        from core.events import EventBus
        from core.state import SimState
        from modules.m11_culture import CultureModule
        bus = EventBus()
        mod = CultureModule(Config.load("tests/config_memory_test.toml"), bus)
        state = SimState(rng=Rng(77))
        state.year = 20_000  # multiplo del ciclo de dinamicas de creencia
        a = make_civ(id=1, name="Alfa", belief_id=1, beliefs_held={1: 0.95},
                     lat=0.0, lon=0.0)
        b = make_civ(id=2, name="Beta", belief_id=None, beliefs_held={},
                     lat=0.01, lon=0.01)
        state.beliefs[1] = make_belief(1)
        state.civilizations = {1: a, 2: b}
        state.alive_civilization_ids = {1, 2}
        state.total_civilizations = 2
        state.memory_archives = {}
        state.belief_archives = {}
        mod.setup(state)
        return mod, state, bus, a, b

    def test_dinamica_corre_en_tick_y_deja_metricas(self):
        mod, state, bus, a, b = self._estado()
        mod.tick(state, 100)
        self.assertIn(1, state.belief_archives)
        self.assertIn(2, state.belief_archives)
        # Alfa es muy piadoso y esta en contacto: contagia a Beta
        self.assertGreater(state.belief_archives[1].conversions_out, 0)
        self.assertGreater(state.belief_archives[2].conversions_in, 0)
        self.assertGreater(b.beliefs_held.get(1, 0.0), 0.0)

    def test_cableo_deterministico(self):
        def pipe():
            mod, state, bus, a, b = self._estado()
            mod.tick(state, 100)
            return (round(b.beliefs_held.get(1, 0.0), 8),
                    state.belief_archives[1].conversions_out)
        self.assertEqual(pipe(), pipe())


class TestNuevosMovimientos(unittest.TestCase):
    """El ciclo que el brazo C mostró abierto: secularizacion total sin
    renacimiento. La presion de nuevo movimiento cierra el ciclo: vacío
    religioso + estrés social = predicación."""

    def test_presion_viene_del_vacio_y_el_estres(self):
        vacia_estresada = make_civ(beliefs_held={}, stability=0.1, gini=0.9)
        vacia_calmada = make_civ(id=2, beliefs_held={}, stability=0.9, gini=0.1)
        creyente = make_civ(id=3, beliefs_held={1: 1.0}, stability=0.1, gini=0.9)
        self.assertGreater(new_movement_pressure(vacia_estresada, {}),
                           new_movement_pressure(vacia_calmada, {}))
        self.assertGreater(new_movement_pressure(vacia_estresada, {}),
                           new_movement_pressure(creyente, {}))

    def test_formacion_crea_belief_sin_padre(self):
        civ = make_civ(beliefs_held={}, belief_id=None)
        from core.state import SimState
        state = SimState(rng=Rng(5))
        state.year = 500
        state._counters["belief"] = 3
        beliefs = {}
        b = form_new_movement(civ, beliefs, state,
                              ("animismo", "monoteismo", "panteismo"))
        self.assertIsNone(b.parent_id)  # fundación, no cisma
        self.assertIn(b.id, beliefs)
        self.assertGreater(civ.beliefs_held[b.id], 0.0)
        self.assertEqual(civ.belief_id, b.id)  # la primera fe es dominante

    def test_determinismo(self):
        def pipe():
            civ = make_civ(beliefs_held={}, belief_id=None)
            from core.state import SimState
            state = SimState(rng=Rng(5))
            state.year = 500
            state._counters["belief"] = 3
            b = form_new_movement(civ, {}, state, ("animismo", "monoteismo"))
            return b.kind, civ.beliefs_held[b.id]
        self.assertEqual(pipe(), pipe())


if __name__ == "__main__":
    unittest.main()
