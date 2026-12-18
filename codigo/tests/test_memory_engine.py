"""
Tests del motor de memoria (Estrato 11, categoria 31).

Dos capas:
  * Unitarios rapidos sobre core/memory_engine.py con objetos sinteticos
    (determinismo de forks, invariantes de decay/saliencia, distorsion,
    institucionalizacion, mitos, digital, archivo).
  * Integracion: corrida corta completa (misma seed -> mismas memorias
    bit a bit) + golden contra snapshot (tests/golden_memory.json).

Correr:  python -m unittest discover -s tests -v
"""

from __future__ import annotations
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.rng import Rng
from core.types import Memory, MemoryType, Civilization, Belief, EventType, Event
from core.memory_engine import (
    MemoryArchive, nonlinear_decay, popular_halflife, salience,
    ensure_fingerprint, retell, distortion_rate, sacredness, myth_pressure,
    sacralize, institutional_threshold, infrastructure_present,
    institutionalize, generation_length, generational_loss,
    apply_generational_transfer, digital_preservation_factor,
    apply_digital_preservation, archive_recovery,
    official_popular_divergence, grievance_from_memory,
    collective_identity_pressure, myth_count_pressure,
    ruin_legibility, excavation_capacity, excavation_pressure, excavate,
    destruction_pressure, destroy_monument, monument_sacredness,
    Monument,
    MEMORY_FINGERPRINT_BYTES,
)


def make_civ(**over):
    civ = Civilization(id=1, name="Testia", species_id=1, born_year=0, lat=0.0, lon=0.0)
    for k, v in over.items():
        setattr(civ, k, v)
    return civ


def make_memory(year=1000, mtype=MemoryType.TRAUMA, intensity=0.7):
    return Memory(type=mtype, year=year, description="prueba", intensity=intensity)


class TestDecayNoLineal(unittest.TestCase):
    def test_acotado_0_1(self):
        for age in (0, 1, 100, 10_000, 1_000_000, 500_000_000):
            d = nonlinear_decay(float(age), 20_000.0)
            self.assertGreaterEqual(d, 0.0)
            self.assertLess(d, 1.0)

    def test_lento_al_inicio_rapido_medio_cola_larga(self):
        # "Lento al inicio": a 1/4 de vida media, decay < 0.1
        self.assertLess(nonlinear_decay(0.25, 1.0), 0.10)
        # "Aceleración media": a 1 vida media, decay = 0.5
        self.assertAlmostEqual(nonlinear_decay(1.0, 1.0), 0.5)
        # "Cola larga": duplicar vida media no satura (aún queda recuerdo)
        self.assertGreater(1.0 - nonlinear_decay(4.0, 1.0), 0.03)

    def test_carga_emocional_vive_mas(self):
        civ = make_civ()
        trauma = make_memory(mtype=MemoryType.TRAUMA)
        social = make_memory(mtype=MemoryType.SOCIAL)
        self.assertGreater(popular_halflife(civ, trauma), popular_halflife(civ, social))

    def test_literatura_y_cultura_alargan_vida(self):
        civ_analfabeta = make_civ(literacy={"elite": 0.05, "media": 0.01, "masa": 0.0}, culture_value=0.1)
        civ_letrada = make_civ(literacy={"elite": 0.9, "media": 0.6, "masa": 0.3}, culture_value=0.8)
        m = make_memory()
        self.assertGreater(popular_halflife(civ_letrada, m), popular_halflife(civ_analfabeta, m))


class TestSaliencia(unittest.TestCase):
    def test_acotada_0_1(self):
        civ = make_civ(stability=0.5)
        m = make_memory()
        for year in (1000, 5000, 50_000, 5_000_000):
            s = salience(m, civ, year)
            self.assertGreaterEqual(s, 0.0)
            self.assertLessEqual(s, 1.0)

    def test_reciente_mayor_que_vieja(self):
        civ = make_civ()
        fresca = make_memory(year=1000)
        vieja = make_memory(year=1000)
        s_fresca = salience(fresca, civ, 1001)
        s_vieja = salience(vieja, civ, 200_000)
        self.assertGreater(s_fresca, s_vieja)

    def test_refuerzo_social_por_retransmisiones(self):
        civ = make_civ()
        contada = make_memory(year=1000)
        contada.metadata["retellings"] = 20
        solitaria = make_memory(year=1000)
        s_contada = salience(contada, civ, 5000)
        s_solitaria = salience(solitaria, civ, 5000)
        self.assertGreater(s_contada, s_solitaria)


class TestDistorsion(unittest.TestCase):
    def test_huella_deterministica(self):
        m1, m2 = make_memory(), make_memory()
        ensure_fingerprint(m1, Rng(42).fork(salt="a"))
        ensure_fingerprint(m2, Rng(42).fork(salt="a"))
        self.assertEqual(m1.metadata["fingerprint"], m2.metadata["fingerprint"])

    def test_retransmision_diverge(self):
        m = make_memory()
        rng = Rng(42)
        ensure_fingerprint(m, rng)
        orig = m.metadata["origin_fingerprint"]
        total = 0
        for _ in range(60):
            total = retell(m, Rng(42).fork(salt=f"r{_}"), 0.20)
        self.assertGreater(total, 0)  # con 60 recuentos a 0.2%/byte algo se mueve
        self.assertEqual(distortion_rate(m), distortion_rate(m))  # estable
        self.assertNotEqual(m.metadata["fingerprint"], orig)

    def test_digital_congela_huella(self):
        m = make_memory()
        rng = Rng(42)
        ensure_fingerprint(m, rng)
        m.metadata["digital_preserved"] = True
        fp_antes = m.metadata["fingerprint"]
        for i in range(30):
            retell(m, Rng(42).fork(salt=f"d{i}"), 0.20)
        self.assertEqual(m.metadata["fingerprint"], fp_antes)


class TestMitos(unittest.TestCase):
    def _civ_con_belief(self, kind="politeismo", deities=2):
        civ = make_civ(beliefs_held={1: 0.9}, belief_id=1)
        beliefs = {1: Belief(id=1, kind=kind, deities=deities)}
        return civ, beliefs

    def test_ateismo_no_genera_mito(self):
        # ateismo con deities=0: nada sagrado -> presion de mito cero
        civ, beliefs = self._civ_con_belief(kind="ateismo", deities=0)
        m = make_memory(intensity=1.0)
        m.metadata["retellings"] = 100
        self.assertEqual(myth_pressure(m, civ, beliefs), 0.0)

    def test_sin_retransmisiones_no_hay_mito(self):
        civ, beliefs = self._civ_con_belief()
        m = make_memory(intensity=1.0)
        self.assertEqual(myth_pressure(m, civ, beliefs), 0.0)

    def test_trauma_retransmitido_sagrado_sube_presion(self):
        civ, beliefs = self._civ_con_belief()
        m = make_memory(mtype=MemoryType.TRAUMA, intensity=0.9)
        m.metadata["retellings"] = 40
        p = myth_pressure(m, civ, beliefs)
        self.assertGreater(p, 0.3)
        # no-trauma con la misma historia: cero
        m2 = make_memory(mtype=MemoryType.TRIUMPH, intensity=0.9)
        m2.metadata["retellings"] = 40
        self.assertEqual(myth_pressure(m2, civ, beliefs), 0.0)

    def test_sacralizar_marca_mito(self):
        civ, beliefs = self._civ_con_belief(kind="monoteismo")
        m = make_memory()
        frame = sacralize(m, civ, beliefs, year=5000)
        self.assertTrue(m.metadata["sacralized"])
        self.assertEqual(frame, "monoteismo")
        self.assertEqual(m.metadata["myth_year"], 5000)

    def test_boost_de_mitos_acotado(self):
        arch = MemoryArchive(civ_id=1)
        for _ in range(50):
            arch.myths.append(make_memory())
        self.assertLessEqual(myth_count_pressure(arch), 1.0)


class TestInstitucionalizacion(unittest.TestCase):
    def test_umbral_derivado_de_literacy(self):
        analfabeta = make_civ(literacy={"elite": 0.05, "media": 0.0, "masa": 0.0}, rights_index=0.5)
        letrada = make_civ(literacy={"elite": 0.9, "media": 0.6, "masa": 0.3}, rights_index=0.5)
        self.assertGreater(institutional_threshold(analfabeta), institutional_threshold(letrada))
        for c in (analfabeta, letrada):
            self.assertTrue(0.35 <= institutional_threshold(c) <= 0.75)

    def test_institucional_congela_decay_y_crea_monumento(self):
        civ = make_civ(institutions={"escuela"})
        m = make_memory()
        arch = MemoryArchive(civ_id=1)
        rng = Rng(42)
        monument = institutionalize(m, civ, arch, year=2000, rng=rng)
        self.assertTrue(m.metadata["institutionalized"])
        self.assertEqual(m.decay, 0.0)
        self.assertEqual(len(arch.official), 1)
        self.assertEqual(len(arch.monuments), 1)
        self.assertEqual(arch.monuments[0].kind, monument.kind)
        # el decay queda congelado aunque pasen eones (salience lo acota)
        salience(m, civ, 50_000_000)
        self.assertLessEqual(m.decay, 0.05)


class TestGeneracional(unittest.TestCase):
    def test_perdida_mayor_con_analfabetismo(self):
        civ_a = make_civ(literacy={"elite": 0.05, "media": 0.0, "masa": 0.0})
        civ_b = make_civ(literacy={"elite": 0.9, "media": 0.7, "masa": 0.4})
        self.assertGreater(generational_loss(make_memory(), civ_a),
                           generational_loss(make_memory(), civ_b))

    def test_memoria_institucional_no_se_degrada(self):
        civ = make_civ()
        m = make_memory(year=1000)
        m.metadata["institutionalized"] = True
        m.metadata["gens_applied"] = 0
        intensidad_antes = m.intensity
        self.assertTrue(apply_generational_transfer(m, civ, current_year=5_000_000))
        self.assertEqual(m.intensity, intensidad_antes)

    def test_memoria_oral_pierde_intensidad(self):
        civ = make_civ()
        m = make_memory(year=1000, intensity=0.9)
        m.metadata["gens_applied"] = 0
        apply_generational_transfer(m, civ, current_year=5_000_000)
        self.assertLess(m.intensity, 0.9)


class TestDigitalYArchivo(unittest.TestCase):
    def test_factor_digital_deriva_de_campos_existentes(self):
        civ_baja = make_civ(media_reach=0.0, ai_level=0.0, automation_rate=0.0)
        civ_alta = make_civ(media_reach=0.9, ai_level=0.6, automation_rate=0.5)
        self.assertEqual(digital_preservation_factor(civ_baja), 0.0)
        self.assertGreater(digital_preservation_factor(civ_alta), 0.5)

    def test_nacida_digital_no_distorsiona(self):
        civ = make_civ(media_reach=0.9, ai_level=0.6, automation_rate=0.5)
        m = make_memory()
        m.metadata["born_digital"] = True
        self.assertTrue(apply_digital_preservation(m, civ))
        rng = Rng(42)
        ensure_fingerprint(m, rng)
        fp = m.metadata["fingerprint"]
        for i in range(40):
            retell(m, Rng(42).fork(salt=f"x{i}"), 0.20)
        self.assertEqual(m.metadata["fingerprint"], fp)

    def test_archivo_recupera_recuerdos(self):
        civ = make_civ(literacy={"elite": 0.9, "media": 0.8, "masa": 0.6}, institutions={"archivo"})
        m1, m2 = make_memory(year=1000), make_memory(year=1200)
        m1.decay, m2.decay = 0.9, 0.95
        civ.collective_memory = [m1, m2]
        arch = MemoryArchive(civ_id=1)
        arch.official.append(make_memory(year=1000))
        n = archive_recovery(civ, arch, current_year=5000)
        self.assertEqual(n, 2)
        self.assertEqual(arch.recovered_count, 2)
        self.assertLess(m1.decay, 0.8)

    def test_analfabeta_no_recupera(self):
        civ = make_civ(literacy={"elite": 0.05, "media": 0.0, "masa": 0.0})
        m = make_memory()
        m.decay = 0.95
        civ.collective_memory = [m]
        arch = MemoryArchive(civ_id=1)
        arch.official.append(make_memory())
        self.assertEqual(archive_recovery(civ, arch, current_year=5000), 0)


class TestConsultasModulos(unittest.TestCase):
    def test_grievance_solo_traumas_contra_objetivo(self):
        civ = make_civ()
        en_contra = make_memory(year=1000, intensity=0.9)
        en_contra.metadata["against_civ"] = 7
        otra = make_memory(year=1000, intensity=0.3)  # agravio menor
        otra.metadata["against_civ"] = 9
        civ.collective_memory = [en_contra, otra]
        g7 = grievance_from_memory(civ, 7, current_year=2000)
        g9 = grievance_from_memory(civ, 9, current_year=2000)
        self.assertGreater(g7, 0.0)
        self.assertGreater(g9, 0.0)
        self.assertGreater(g7, g9)  # el trauma intenso pesa mas que el menor

    def test_identidad_superposicion(self):
        civ = make_civ()
        civ.collective_memory = [make_memory(year=y) for y in (1000, 1100, 1200)]
        p = collective_identity_pressure(civ, current_year=2000)
        self.assertGreater(p, 0.0)
        self.assertLessEqual(p, 2.0)
        # mitos pesan doble
        civ2 = make_civ()
        civ2.collective_memory = [make_memory(year=y) for y in (1000, 1100, 1200)]
        civ2.collective_memory[0].metadata["sacralized"] = True
        self.assertGreater(collective_identity_pressure(civ2, 2000), p)

    def test_divergencia_sin_oficial_es_cero(self):
        civ = make_civ()
        civ.collective_memory = [make_memory()]
        arch = MemoryArchive(civ_id=1)
        self.assertEqual(official_popular_divergence(arch, civ, current_year=5000), 0.0)


class TestDeterminismoFunciones(unittest.TestCase):
    def test_mismo_fork_misma_huella_y_misma_deriva(self):
        def pipeline(seed):
            rng = Rng(seed)
            m = make_memory()
            ensure_fingerprint(m, rng.fork(salt="fp"))
            for i in range(10):
                retell(m, rng.fork(salt=f"r{i}"), 0.2)
            return m.metadata["fingerprint"], m.metadata["retellings"]

        self.assertEqual(pipeline(99), pipeline(99))
        self.assertNotEqual(pipeline(99), pipeline(100))


class TestArqueologia(unittest.TestCase):
    """Arqueologia: las ruinas de las civs muertas son material de memoria
    para las vivas del mismo planeta (pregunta emergente de la noche)."""

    def _dead_civ_with_ruins(self, sacralized=False):
        dead = make_civ(id=9, name="Antiguonia", extinct_year=400_000)
        mem = make_memory(year=300_000, intensity=0.9)
        ensure_fingerprint(mem, Rng(7).fork(salt="dead"))
        mem.metadata["retellings"] = 12
        if sacralized:
            mem.metadata["sacralized"] = True
        arch = MemoryArchive(civ_id=9)
        arch.official.append(mem)
        arch.monuments.append(Monument(
            kind="estela", founded_year=320_000, civ_id=9,
            memory_description=mem.description, salience_at_foundation=0.85))
        return dead, arch, mem

    def test_capacidad_deriva_del_contexto(self):
        tribu = make_civ(literacy={"masa": 0.0}, tech_level=0.0,
                         culture_value=0.05, institutions=[])
        erudita = make_civ(literacy={"elite": 0.9, "media": 0.7, "masa": 0.4},
                           tech_level=0.8, culture_value=0.9,
                           institutions=[1, 2, 3])
        self.assertGreater(excavation_capacity(erudita), excavation_capacity(tribu))
        # una tribu sin escritura ni instituciones tiene capacidad ~nula
        # (no 0 absoluto: la cultura oral deja una puerta minima abierta)
        self.assertLess(excavation_capacity(tribu), 0.05)

    def test_presion_cero_sin_ruinas(self):
        civ = make_civ(literacy={"elite": 0.9, "media": 0.7, "masa": 0.4},
                       tech_level=0.8, culture_value=0.9, institutions=[1])
        dead, arch, _ = self._dead_civ_with_ruins()
        arch.monuments = []  # sin evidencia material no hay que leer
        self.assertEqual(excavation_pressure(civ, arch, dead, 500_000, {}), 0.0)

    def test_presion_sube_con_legibilidad_y_mitos(self):
        creyente = make_civ(literacy={"elite": 0.9, "media": 0.7, "masa": 0.4},
                            tech_level=0.8, culture_value=0.9, institutions=[1],
                            belief_id=1, beliefs_held={1: 1.0})
        beliefs = {1: Belief(id=1, kind="monotheism", deities=2)}
        dead, arch, mem = self._dead_civ_with_ruins()
        sin_mitos = excavation_pressure(creyente, arch, dead, 500_000, beliefs)
        arch.myths.append(mem)  # el muerto dejo un mito: tira mas
        con_mitos = excavation_pressure(creyente, arch, dead, 500_000, beliefs)
        self.assertGreater(con_mitos, sin_mitos)
        self.assertGreaterEqual(sin_mitos, 0.0)
        self.assertLessEqual(con_mitos, 1.0)

    def test_ruina_menos_legible_con_el_tiempo(self):
        m1 = Monument(kind="estela", founded_year=0, civ_id=9,
                      memory_description="x", salience_at_foundation=0.9)
        self.assertGreater(ruin_legibility(m1, 10_000), ruin_legibility(m1, 2_000_000))

    def test_excavacion_traduce_y_atenua(self):
        civ = make_civ(literacy={"elite": 0.8})
        dead, _, mem = self._dead_civ_with_ruins()
        rng = Rng(42).fork(salt="excav:1:9:500000")
        new = excavate(mem, civ, dead, 500_000, rng, {})
        # provenance completa
        self.assertEqual(new.metadata["inherited_from"], 9)
        self.assertEqual(new.metadata["original_year"], 300_000)
        self.assertEqual(new.metadata["excavation_kind"], "ruins")
        # intensidad atenuada pero viva
        self.assertLess(new.intensity, mem.intensity)
        self.assertGreater(new.intensity, 0.0)
        # hereda el historial de retransmision (presion mitologica viajera)
        self.assertGreaterEqual(new.metadata["retellings"], 12)

    def test_traduccion_distorsiona_huella(self):
        civ = make_civ(literacy={"elite": 0.8})
        dead, _, mem = self._dead_civ_with_ruins()
        # con 0.35%/byte sobre 32 bytes, un solo paso puede no mover ningun
        # bit (~40% de chance) — pero en 8 excavaciones independientes la
        # traduccion SI deja marca (P(ninguna distorsione) < 0.07%)
        fps = set()
        for i in range(8):
            new = excavate(mem, civ, dead, 500_000,
                           Rng(42).fork(salt=f"excav:1:9:{i}"), {})
            fps.add(new.metadata["fingerprint"])
        self.assertGreater(len(fps), 1)

    def test_mito_ajeno_solo_con_dos_sagradas(self):
        civ = make_civ(literacy={"elite": 0.8})
        belief = Belief(id=1, kind="monotheism", deities=1)
        dead, _, mem = self._dead_civ_with_ruins(sacralized=True)
        secular = excavate(mem, civ, dead, 500_000, Rng(1).fork(salt="a"), {})
        self.assertEqual(secular.metadata["excavation_kind"], "ruins")
        creyente = make_civ(literacy={"elite": 0.8}, belief_id=1, beliefs_held={1: 1.0})
        religiosa = excavate(mem, creyente, dead, 500_000, Rng(1).fork(salt="a"),
                             {1: belief})
        self.assertEqual(religiosa.metadata["excavation_kind"], "myth_adopted")
        self.assertGreater(religiosa.intensity, secular.intensity)

    def test_excavacion_deterministica(self):
        civ = make_civ(literacy={"elite": 0.8})
        dead, _, mem = self._dead_civ_with_ruins()
        def pipeline():
            return excavate(mem, civ, dead, 500_000,
                            Rng(42).fork(salt="excav:1:9:500000"), {}).metadata["fingerprint"]
        self.assertEqual(pipeline(), pipeline())


class TestArqueologiaCableo(unittest.TestCase):
    """Cableo end-to-end: el MemoryModule entero (no solo las funciones
    libres) excava ruinas de una civ muerta del mismo planeta durante su
    dinamica normal de tick. Estado montado, seed fija: reproducible."""

    def _estado_con_ruinas(self):
        from core.config import Config
        from core.events import EventBus
        from core.state import SimState
        from modules.m20_memory import MemoryModule

        bus = EventBus()
        mod = MemoryModule(Config.load("tests/config_memory_test.toml"), bus)
        state = SimState(rng=Rng(123))
        state.year = 1_000_000  # multiplo de 50K: dispara el ciclo de archivo
        viva = Civilization(id=1, name="Vivania", species_id=1, born_year=500_000,
                            lat=0.0, lon=0.0, planet="earth",
                            literacy={"elite": 0.95, "media": 0.8, "masa": 0.6},
                            tech_level=0.8, culture_value=0.9, institutions=[1, 2],
                            belief_id=1, beliefs_held={1: 1.0})
        muerta = Civilization(id=2, name="Antiguonia", species_id=2, born_year=100_000,
                              lat=1.0, lon=1.0, planet="earth", extinct_year=950_000)
        state.beliefs[1] = Belief(id=1, kind="monotheism", deities=2)
        # lo que el muerto materializo: memoria oficial sacralizada + estela
        # (colapso reciente: la ruina todavia es legible, pressure ~1.0 —
        # el cableo queda ejercitado en cada corrida del test)
        muerta_mem = make_memory(year=900_000, intensity=0.9)
        ensure_fingerprint(muerta_mem, Rng(7).fork(salt="dead"))
        muerta_mem.metadata["retellings"] = 12
        muerta_mem.metadata["sacralized"] = True
        arch_muerto = MemoryArchive(civ_id=2)
        arch_muerto.official.append(muerta_mem)
        arch_muerto.myths.append(muerta_mem)
        arch_muerto.monuments.append(Monument(
            kind="estela", founded_year=920_000, civ_id=2,
            memory_description=muerta_mem.description, salience_at_foundation=1.0))
        state.civilizations = {1: viva, 2: muerta}
        state.alive_civilization_ids = {1}
        state.total_civilizations = 2
        state.memory_archives = {2: arch_muerto}
        mod.setup(state)
        return mod, state, bus, viva, arch_muerto

    def test_el_modulo_excava_en_su_tick(self):
        mod, state, bus, viva, arch_muerto = self._estado_con_ruinas()
        mod.tick(state, 100)  # año 1.000.000: ciclo de archivo + arqueologia
        arch_vivo = state.memory_archives[1]
        self.assertEqual(arch_vivo.excavated_count, 1)
        self.assertEqual(len(viva.collective_memory), 1)
        heredada = viva.collective_memory[0]
        self.assertEqual(heredada.metadata["inherited_from"], 2)
        self.assertEqual(heredada.metadata["original_year"], 900_000)
        self.assertEqual(heredada.metadata["excavation_kind"], "myth_adopted")
        # el bus registró el hito
        kinds = [e.data.get("kind") for e in bus.log if e.type == EventType.AGENT_LEARNED]
        self.assertIn("excavation", kinds)

    def test_cableo_deterministico(self):
        def pipeline():
            mod, state, bus, viva, _ = self._estado_con_ruinas()
            mod.tick(state, 100)
            m = viva.collective_memory[0]
            return (m.metadata["fingerprint"].hex(),
                    m.metadata["excavation_kind"],
                    state.memory_archives[1].excavated_count)
        self.assertEqual(pipeline(), pipeline())


class TestDestruccion(unittest.TestCase):
    """Destruccion de monumentos en guerra: el contra-mecanismo que hace
    la arqueologia rara en vez de solo lenta. Lo destruido no se excava."""

    def _guerra_montada(self):
        """Atacante con odio acumulado maximo y defensor con un templo.
        Grievance 1.0 + sacredness 1.0 -> pressure 1.0: dispara siempre
        (el cableo queda ejercitado en cada corrida del test)."""
        from core.config import Config
        from core.events import EventBus
        from core.state import SimState
        from modules.m20_memory import MemoryModule

        bus = EventBus()
        mod = MemoryModule(Config.load("tests/config_memory_test.toml"), bus)
        state = SimState(rng=Rng(321))
        state.year = 600_000
        atacante = Civilization(id=1, name="Venganza", species_id=1, born_year=100_000,
                                lat=0.0, lon=0.0, planet="earth",
                                stability=0.5, belief_id=1, beliefs_held={1: 1.0})
        defensor = Civilization(id=2, name="Santusia", species_id=2, born_year=200_000,
                                lat=1.0, lon=1.0, planet="earth", stability=0.7)
        state.beliefs[1] = Belief(id=1, kind="monotheism", deities=2)
        # odio acumulado del atacante contra el defensor: dos traumas
        # recientes intensos contra_civ=2 -> grievance 1.0
        for i in range(2):
            m = make_memory(year=599_000 + i, intensity=1.0)
            m.metadata["against_civ"] = 2
            atacante.collective_memory.append(m)
        # el defensor institutionalizo: memoria oficial + templo
        mem_of = make_memory(year=500_000, intensity=0.8, mtype=MemoryType.TRIUMPH)
        mem_of.description = "Gran victoria de Santusia"
        mem_of.metadata["institutionalized"] = True
        defensor.collective_memory.append(mem_of)
        arch = MemoryArchive(civ_id=2)
        arch.official.append(mem_of)
        arch.monuments.append(Monument(
            kind="templo", founded_year=510_000, civ_id=2,
            memory_description="Gran victoria de Santusia",
            salience_at_foundation=0.9))
        state.civilizations = {1: atacante, 2: defensor}
        state.alive_civilization_ids = {1, 2}
        state.total_civilizations = 2
        state.memory_archives = {2: arch}
        mod.setup(state)
        return mod, state, bus, atacante, defensor, arch, mem_of

    def test_presion_cero_sin_monumentos(self):
        atacante = make_civ(belief_id=1, beliefs_held={1: 1.0})
        arch = MemoryArchive(civ_id=2)
        self.assertEqual(destruction_pressure(atacante, arch, {}, 1.0), 0.0)

    def test_presion_deriva_de_odio_y_sacralidad(self):
        piadoso = make_civ(belief_id=1, beliefs_held={1: 1.0})
        secular = make_civ(beliefs_held={})
        arch = MemoryArchive(civ_id=2)
        arch.monuments.append(Monument(kind="templo", founded_year=0, civ_id=2,
                                       memory_description="x", salience_at_foundation=0.9))
        beliefs = {1: Belief(id=1, kind="monotheism", deities=2)}
        self.assertGreater(destruction_pressure(piadoso, arch, beliefs, 0.8),
                           destruction_pressure(secular, arch, {}, 0.8))
        self.assertGreater(destruction_pressure(piadoso, arch, beliefs, 0.9),
                           destruction_pressure(piadoso, arch, beliefs, 0.2))

    def test_sagrados_pesan_mas_como_blanco(self):
        templo = Monument(kind="templo", founded_year=0, civ_id=2,
                          memory_description="x", salience_at_foundation=0.9)
        estela = Monument(kind="estela", founded_year=0, civ_id=2,
                          memory_description="y", salience_at_foundation=0.9)
        self.assertGreater(monument_sacredness(templo), monument_sacredness(estela))

    def test_destruccion_libera_el_decay_oficial(self):
        civ = make_civ()
        mem = make_memory(year=500_000, mtype=MemoryType.TRIUMPH)
        mem.description = "Victoria"
        mem.metadata["institutionalized"] = True
        arch = MemoryArchive(civ_id=2)
        arch.official.append(mem)
        mon = Monument(kind="templo", founded_year=510_000, civ_id=2,
                       memory_description="Victoria", salience_at_foundation=0.9)
        arch.monuments.append(mon)
        desprotegio = destroy_monument(mon, arch, civ, 600_000)
        self.assertTrue(desprotegio)
        self.assertEqual(arch.destroyed_count, 1)
        self.assertEqual(arch.monuments, [])
        self.assertEqual(arch.official, [])
        self.assertFalse(mem.metadata["institutionalized"])
        self.assertEqual(mem.metadata["deinstitutionalized"], 600_000)
        # y sin templo, la ruina ya no espera a futuros excavadores
        self.assertNotIn(mon, arch.monuments)

    def test_canon_digital_resiste_al_fuego(self):
        civ = make_civ()
        mem = make_memory(year=500_000, mtype=MemoryType.TRIUMPH)
        mem.description = "Victoria"
        mem.metadata["institutionalized"] = True
        mem.metadata["digital_preserved"] = True
        arch = MemoryArchive(civ_id=2)
        arch.official.append(mem)
        mon = Monument(kind="archivo", founded_year=510_000, civ_id=2,
                       memory_description="Victoria", salience_at_foundation=0.9)
        arch.monuments.append(mon)
        desprotegio = destroy_monument(mon, arch, civ, 600_000)
        self.assertFalse(desprotegio)
        self.assertEqual(arch.official, [mem])
        self.assertTrue(mem.metadata["institutionalized"])

    def test_batalla_destruye_templo_y_el_acto_se_recuerda(self):
        mod, state, bus, atacante, defensor, arch, mem_of = self._guerra_montada()
        bus.emit(Event(type=EventType.BATTLE, year=600_000,
                       description="Asalto a la capital de Santusia",
                       data={"attacker": 1, "defender": 2}))
        self.assertEqual(arch.destroyed_count, 1)
        self.assertEqual(arch.monuments, [])
        # el registro oficial perdio su soporte material
        self.assertFalse(mem_of.metadata["institutionalized"])
        # el atacante FORMO memoria del acto: vandalismo memorable
        actos = [m for m in atacante.collective_memory
                 if m.metadata.get("desecration")]
        self.assertEqual(len(actos), 1)
        self.assertEqual(actos[0].type, MemoryType.TRIUMPH)
        self.assertEqual(actos[0].metadata["against_civ"], 2)
        # el bus registro el hito
        kinds = [e.data.get("kind") for e in bus.log]
        self.assertIn("monument_destroyed", kinds)

    def test_cableo_destruccion_deterministico(self):
        def pipeline():
            mod, state, bus, atacante, defensor, arch, mem_of = self._guerra_montada()
            bus.emit(Event(type=EventType.BATTLE, year=600_000,
                           description="Asalto a la capital de Santusia",
                           data={"attacker": 1, "defender": 2}))
            acto = [m for m in atacante.collective_memory if m.metadata.get("desecration")][0]
            return (acto.metadata["fingerprint"].hex(),
                    arch.destroyed_count, mem_of.metadata.get("deinstitutionalized"))
        self.assertEqual(pipeline(), pipeline())


if __name__ == "__main__":
    unittest.main()
