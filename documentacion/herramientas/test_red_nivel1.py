"""Tests RED de Fase 1 — NEXUS-0.

Cada test afirma un contrato que los mecanismos diseñados requieren y que HOY NO EXISTE.
Si un test pasa, la medición está mal y hay que revisarlo.
CORRE CON:  "C:\\Program Files\\LibreOffice\\program\\python.exe" test_red_nivel1.py -v

No modifica el motor. Solo importa y lee código.
"""

import dataclasses
import importlib.util
import pathlib
import sys
import unittest

MOTOR = pathlib.Path(
    r"C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria"
)
PYLIBS = MOTOR.parent / "pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))
sys.path.insert(0, str(MOTOR))

from core.events import EventType  # noqa: E402
from core.state import SimState  # noqa: E402
from core.types import Civilization  # noqa: E402


def campos(cls):
    """Nombres de campos/atributos declarados, con o sin @dataclass."""
    names = set(getattr(cls, "__annotations__", {}))
    if dataclasses.is_dataclass(cls):
        names |= {f.name for f in dataclasses.fields(cls)}
    return names


class Contrato:
    """Helpers para las aserciones RED."""

    def campo_civ(self, nombre):
        self.assertIn(nombre, campos(Civilization), f"Falta Civilization.{nombre}")

    def campo_state(self, nombre):
        self.assertIn(nombre, campos(SimState), f"Falta SimState.{nombre}")

    def evento(self, nombre):
        self.assertTrue(hasattr(EventType, nombre), f"Falta EventType.{nombre}")

    def modulo(self, nombre):
        self.assertIsNotNone(
            importlib.util.find_spec(nombre), f"Falta el módulo {nombre}"
        )

    def en_fuente(self, archivo, texto):
        p = MOTOR / archivo
        self.assertTrue(
            texto in p.read_text(encoding="utf-8", errors="ignore"),
            f"{archivo} no contiene {texto!r} (contrato RED)",
        )


class TestBatch1(unittest.TestCase, Contrato):
    """Los 10 mecanismos desarrollados en MECANISMOS_NIVEL1.md."""

    def test_r001_filosofia(self):
        self.campo_civ("worldview")
        self.campo_state("philosophy_archives")
        self.evento("WORLDVIEW_ARTICULATED")

    def test_r002_futuro(self):
        self.campo_civ("future_imaginaries")
        self.evento("FUTURE_IMAGINARY_FORMED")

    def test_r003_etica(self):
        self.campo_civ("ethos")
        self.evento("ETHOS_CODIFIED")

    def test_r004_juegos(self):
        self.campo_civ("play_practices")
        self.evento("GAME_PRACTICE_EMERGED")

    def test_r005_ciencia_ciudadana(self):
        self.campo_civ("citizen_science")
        self.evento("CITIZEN_SCIENCE_EMERGED")

    def test_r006_open_source(self):
        self.campo_civ("commons_practices")
        self.evento("OPEN_COMMONS_FORMED")

    def test_r007_blockchain(self):
        self.campo_civ("ledger_mode")
        self.campo_state("ledger_archives")

    def test_r008_metaverso(self):
        self.campo_state("shared_worlds")

    def test_r009_sostenibilidad(self):
        self.campo_civ("sustainability_posture")
        self.campo_state("sustainability_archives")

    def test_r010_comportamiento(self):
        self.campo_civ("behavioral_bias")
        self.evento("BEHAVIORAL_BIAS_ACTED")


class TestBatch1b(unittest.TestCase, Contrato):
    """Las 11 categorías en Nivel 0 para el script (congeladas, contrato desde MATURIDAD)."""

    def test_r011_estetica(self):
        self.campo_civ("aesthetic_judgments")
        self.evento("AESTHETIC_JUDGEMENT_FORMED")

    def test_r012_arquitectura(self):
        self.campo_civ("architectural_styles")
        self.evento("ARCHITECTURE_STYLE_EMERGED")

    def test_r013_moda(self):
        self.campo_civ("fashion_cycles")
        self.evento("FASHION_CYCLE_SHIFTED")

    def test_r014_deporte(self):
        self.campo_civ("sport_practices")
        self.evento("SPORT_PRACTICE_EMERGED")

    def test_r015_ocio(self):
        self.campo_civ("leisure_patterns")
        self.evento("TOURISM_FLOW_FORMED")

    def test_r016_transporte(self):
        self.modulo("core.transport_engine")

    def test_r017_consumo(self):
        self.campo_civ("consumption_profile")

    def test_r018_complejidad(self):
        self.campo_civ("complexity_readings")

    def test_r019_teoria_juegos(self):
        self.modulo("core.game_theory")

    def test_r020_experiencia(self):
        # El emisor real es m4 (donde existe self.bus), no social.py (que no
        # tiene bus). Ver attack-R-020.md y MECANISMOS_NIVEL1B §96.
        self.en_fuente("modules/m4_evolution.py", "AGENT_LEARNED")

    def test_r021_longevidad(self):
        self.en_fuente("core/engine.py", "life_expectancy_years")


if __name__ == "__main__":
    unittest.main(verbosity=2)
