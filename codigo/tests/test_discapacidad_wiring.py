"""Categoría 38 · Tipos: el trade off de la variante por fin se aplica.

`maybe_assign_disability` (core/social.py:77-88) guarda
`disability_learning_mult` en el agente, pero nadie lo leía. Test de mutación:
misma habilidad y misma proficiency, distinto multiplicador ⇒ distinta
competencia aprendida.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.social import SocialSystem
from core.types import Agent


def agente(mult):
    a = Agent(id=1, genome=b"\x00" * 32, lat=0.0, lon=0.0)
    a.disability_learning_mult = mult
    return a


class TestDiscapacidadWiring(unittest.TestCase):
    def test_la_variante_acelera_la_habilidad_aprendida(self):
        normal = agente(1.0)
        variante = agente(1.2)
        SocialSystem.learn_skill(normal, "forrajeo", proficiency=0.1)
        SocialSystem.learn_skill(variante, "forrajeo", proficiency=0.1)
        self.assertGreater(
            variante.learning.learned_skills["forrajeo"],
            normal.learning.learned_skills["forrajeo"])
        self.assertEqual(normal.knowledge_gained, variante.knowledge_gained)

    def test_multiplicador_fuera_de_rango_no_cambia_nada(self):
        normal = agente(1.0)
        raro = agente(9.9)
        SocialSystem.learn_skill(normal, "exploracion", proficiency=0.1)
        SocialSystem.learn_skill(raro, "exploracion", proficiency=0.1)
        self.assertEqual(normal.learning.learned_skills,
                         raro.learning.learned_skills)


if __name__ == "__main__":
    unittest.main()
