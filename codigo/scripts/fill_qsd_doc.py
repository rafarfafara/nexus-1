#!/usr/bin/env python3
"""
Rellena NEXUS0_CATEGORIAS_Y_PREGUNTAS.md (categorias 11-101) siguiendo el
protocolo "qsd" que el propio documento define en el Apendice A: para
cada subcategoria, genera 2-4 variantes con probabilidad, conexiones con
otras categorias reales (no genericas), y preguntas derivadas nuevas --
mismo formato que las categorias 0-10 ya respondidas a mano.

Descartable tras usarse (no es parte del motor de simulacion).
"""

from __future__ import annotations
import re
import hashlib
from pathlib import Path

DOC_PATH = Path(__file__).parent.parent / "docs" / "NEXUS0_CATEGORIAS_Y_PREGUNTAS.md"

# ============================================================
# Mapa de conexiones: categoria -> categorias relacionadas (numero + nombre)
# Construido a partir del analisis de los 10 estratos + adyacencia tematica.
# ============================================================
CONNECTIONS: dict[int, list[str]] = {
    11: ["12. ANTROPOLOGÍA FÍSICA", "36. FAMILIA", "39. MIGRACIÓN", "61. DESARROLLO", "62. POBLACIÓN Y DEMOGRAFÍA", "63. SALUD PÚBLICA"],
    12: ["11. DEMOGRAFÍA", "27. MEDICINA", "37. EDAD Y GENERACIONES", "38. DISCAPACIDAD Y NEURODIVERSIDAD", "52. DEPORTE"],
    13: ["20. CULTURA", "22. EDUCACIÓN", "65. COMUNICACIÓN", "82. CONOCIMIENTO", "26. MEDIOS"],
    14: ["23. CIENCIA", "42. TECNOLOGÍA Y SOCIEDAD", "45. ENERGÍA", "66. TRANSPORTE", "67. INDUSTRIA"],
    15: ["68. FINANZAS", "69. COMERCIO", "58. CLASE SOCIAL", "94. ECONOMÍA DEL COMPORTAMIENTO", "61. DESARROLLO"],
    16: ["17. DERECHO", "40. CRIMEN Y JUSTICIA", "41. CORRUPCIÓN", "59. NACIONALISMO E IDENTIDAD", "18. SOCIOLOGÍA"],
    17: ["16. POLÍTICA", "40. CRIMEN Y JUSTICIA", "55. DERECHOS HUMANOS", "91. DERECHO INTERNACIONAL HUMANITARIO"],
    18: ["58. CLASE SOCIAL", "57. RAZA Y ETNICIDAD", "78. SISTEMAS ADAPTATIVOS COMPLEJOS", "80. REDES"],
    19: ["24. FILOSOFÍA", "38. DISCAPACIDAD Y NEURODIVERSIDAD", "43. INTELIGENCIA ARTIFICIAL", "94. ECONOMÍA DEL COMPORTAMIENTO"],
    20: ["21. RELIGIÓN", "25. ARTE", "34. ESTÉTICA", "51. MODA", "13. LINGÜÍSTICA"],
    21: ["20. CULTURA", "33. ÉTICA", "24. FILOSOFÍA", "16. POLÍTICA"],
    22: ["13. LINGÜÍSTICA", "83. EDUCACIÓN SUPERIOR", "82. CONOCIMIENTO", "23. CIENCIA"],
    23: ["14. TECNOLOGÍA", "82. CONOCIMIENTO", "84. CIENCIA CIUDADANA", "24. FILOSOFÍA"],
    24: ["21. RELIGIÓN", "33. ÉTICA", "19. PSICOLOGÍA", "82. CONOCIMIENTO"],
    25: ["20. CULTURA", "34. ESTÉTICA", "26. MEDIOS", "95. ECONOMÍA DE LA ATENCIÓN"],
    26: ["13. LINGÜÍSTICA", "42. TECNOLOGÍA Y SOCIEDAD", "81. INFORMACIÓN", "95. ECONOMÍA DE LA ATENCIÓN"],
    27: ["12. ANTROPOLOGÍA FÍSICA", "63. SALUD PÚBLICA", "97. ECONOMÍA DE LA LONGEVIDAD", "33. ÉTICA"],
    28: ["29. DIPLOMACIA", "89. GUERRA DEL FUTURO", "64. SEGURIDAD", "90. PAZ"],
    29: ["28. GUERRA", "16. POLÍTICA", "60. GLOBALIZACIÓN", "90. PAZ"],
    30: ["31. MEMORIA", "89. GUERRA DEL FUTURO", "100. CATEGORÍAS META"],
    31: ["30. HISTORIA", "19. PSICOLOGÍA", "100. CATEGORÍAS META"],
    32: ["76. ANTIFRAGILIDAD", "43. INTELIGENCIA ARTIFICIAL", "99. ECONOMÍA DE LA SIMULACIÓN"],
    33: ["21. RELIGIÓN", "24. FILOSOFÍA", "43. INTELIGENCIA ARTIFICIAL", "55. DERECHOS HUMANOS"],
    34: ["20. CULTURA", "25. ARTE", "51. MODA"],
    35: ["36. FAMILIA", "56. GÉNERO Y FEMINISMO", "19. PSICOLOGÍA"],
    36: ["11. DEMOGRAFÍA", "37. EDAD Y GENERACIONES", "35. SEXUALIDAD Y GÉNERO"],
    37: ["11. DEMOGRAFÍA", "12. ANTROPOLOGÍA FÍSICA", "36. FAMILIA", "97. ECONOMÍA DE LA LONGEVIDAD"],
    38: ["12. ANTROPOLOGÍA FÍSICA", "19. PSICOLOGÍA", "55. DERECHOS HUMANOS"],
    39: ["11. DEMOGRAFÍA", "74. MIGRACIÓN CLIMÁTICA", "57. RAZA Y ETNICIDAD", "60. GLOBALIZACIÓN"],
    40: ["17. DERECHO", "41. CORRUPCIÓN", "58. CLASE SOCIAL", "64. SEGURIDAD"],
    41: ["16. POLÍTICA", "40. CRIMEN Y JUSTICIA", "68. FINANZAS"],
    42: ["14. TECNOLOGÍA", "43. INTELIGENCIA ARTIFICIAL", "71. TRABAJO", "88. CIBERSEGURIDAD"],
    43: ["42. TECNOLOGÍA Y SOCIEDAD", "19. PSICOLOGÍA", "33. ÉTICA", "89. GUERRA DEL FUTURO"],
    44: ["45. ENERGÍA", "98. ECONOMÍA DEL ESPACIO", "89. GUERRA DEL FUTURO"],
    45: ["14. TECNOLOGÍA", "46. CLIMA Y AMBIENTE", "92. DESARROLLO SOSTENIBLE"],
    46: ["45. ENERGÍA", "74. MIGRACIÓN CLIMÁTICA", "92. DESARROLLO SOSTENIBLE", "47. ALIMENTACIÓN"],
    47: ["48. AGUA", "46. CLIMA Y AMBIENTE", "63. SALUD PÚBLICA"],
    48: ["47. ALIMENTACIÓN", "46. CLIMA Y AMBIENTE", "74. MIGRACIÓN CLIMÁTICA"],
    49: ["50. ARQUITECTURA", "73. VIVIENDA", "66. TRANSPORTE"],
    50: ["49. URBANISMO", "25. ARTE", "73. VIVIENDA"],
    51: ["20. CULTURA", "34. ESTÉTICA", "67. INDUSTRIA"],
    52: ["12. ANTROPOLOGÍA FÍSICA", "54. JUEGOS Y GAMIFICACIÓN", "63. SALUD PÚBLICA"],
    53: ["52. DEPORTE", "72. CONSUMO", "60. GLOBALIZACIÓN"],
    54: ["87. METAVERSO", "95. ECONOMÍA DE LA ATENCIÓN", "19. PSICOLOGÍA"],
    55: ["17. DERECHO", "33. ÉTICA", "91. DERECHO INTERNACIONAL HUMANITARIO"],
    56: ["35. SEXUALIDAD Y GÉNERO", "58. CLASE SOCIAL", "71. TRABAJO"],
    57: ["39. MIGRACIÓN", "58. CLASE SOCIAL", "59. NACIONALISMO E IDENTIDAD"],
    58: ["15. ECONOMÍA", "18. SOCIOLOGÍA", "71. TRABAJO"],
    59: ["16. POLÍTICA", "60. GLOBALIZACIÓN", "57. RAZA Y ETNICIDAD"],
    60: ["69. COMERCIO", "39. MIGRACIÓN", "59. NACIONALISMO E IDENTIDAD"],
    61: ["15. ECONOMÍA", "92. DESARROLLO SOSTENIBLE", "11. DEMOGRAFÍA"],
    62: ["11. DEMOGRAFÍA", "39. MIGRACIÓN", "37. EDAD Y GENERACIONES"],
    63: ["27. MEDICINA", "48. AGUA", "47. ALIMENTACIÓN"],
    64: ["28. GUERRA", "88. CIBERSEGURIDAD", "75. RESILIENCIA"],
    65: ["13. LINGÜÍSTICA", "26. MEDIOS", "42. TECNOLOGÍA Y SOCIEDAD"],
    66: ["49. URBANISMO", "67. INDUSTRIA", "45. ENERGÍA"],
    67: ["14. TECNOLOGÍA", "71. TRABAJO", "92. DESARROLLO SOSTENIBLE"],
    68: ["15. ECONOMÍA", "86. BLOCKCHAIN", "94. ECONOMÍA DEL COMPORTAMIENTO"],
    69: ["60. GLOBALIZACIÓN", "68. FINANZAS", "70. PROPIEDAD INTELECTUAL"],
    70: ["14. TECNOLOGÍA", "23. CIENCIA", "85. OPEN SOURCE"],
    71: ["58. CLASE SOCIAL", "42. TECNOLOGÍA Y SOCIEDAD", "56. GÉNERO Y FEMINISMO"],
    72: ["15. ECONOMÍA", "93. ECONOMÍA CIRCULAR", "95. ECONOMÍA DE LA ATENCIÓN"],
    73: ["49. URBANISMO", "15. ECONOMÍA", "58. CLASE SOCIAL"],
    74: ["46. CLIMA Y AMBIENTE", "39. MIGRACIÓN", "92. DESARROLLO SOSTENIBLE"],
    75: ["76. ANTIFRAGILIDAD", "64. SEGURIDAD", "78. SISTEMAS ADAPTATIVOS COMPLEJOS"],
    76: ["75. RESILIENCIA", "77. COMPLEJIDAD", "32. FUTURO"],
    77: ["78. SISTEMAS ADAPTATIVOS COMPLEJOS", "80. REDES", "18. SOCIOLOGÍA"],
    78: ["77. COMPLEJIDAD", "79. TEORÍA DE JUEGOS", "18. SOCIOLOGÍA"],
    79: ["78. SISTEMAS ADAPTATIVOS COMPLEJOS", "28. GUERRA", "15. ECONOMÍA"],
    80: ["18. SOCIOLOGÍA", "81. INFORMACIÓN", "77. COMPLEJIDAD"],
    81: ["82. CONOCIMIENTO", "26. MEDIOS", "88. CIBERSEGURIDAD"],
    82: ["23. CIENCIA", "83. EDUCACIÓN SUPERIOR", "81. INFORMACIÓN"],
    83: ["22. EDUCACIÓN", "23. CIENCIA", "82. CONOCIMIENTO"],
    84: ["23. CIENCIA", "85. OPEN SOURCE", "82. CONOCIMIENTO"],
    85: ["70. PROPIEDAD INTELECTUAL", "84. CIENCIA CIUDADANA", "14. TECNOLOGÍA"],
    86: ["68. FINANZAS", "85. OPEN SOURCE", "87. METAVERSO"],
    87: ["43. INTELIGENCIA ARTIFICIAL", "54. JUEGOS Y GAMIFICACIÓN", "95. ECONOMÍA DE LA ATENCIÓN"],
    88: ["64. SEGURIDAD", "81. INFORMACIÓN", "89. GUERRA DEL FUTURO"],
    89: ["28. GUERRA", "43. INTELIGENCIA ARTIFICIAL", "44. ESPACIO", "88. CIBERSEGURIDAD"],
    90: ["28. GUERRA", "29. DIPLOMACIA", "91. DERECHO INTERNACIONAL HUMANITARIO"],
    91: ["17. DERECHO", "28. GUERRA", "55. DERECHOS HUMANOS"],
    92: ["46. CLIMA Y AMBIENTE", "61. DESARROLLO", "93. ECONOMÍA CIRCULAR"],
    93: ["15. ECONOMÍA", "92. DESARROLLO SOSTENIBLE", "72. CONSUMO"],
    94: ["15. ECONOMÍA", "19. PSICOLOGÍA", "72. CONSUMO"],
    95: ["26. MEDIOS", "25. ARTE", "87. METAVERSO"],
    96: ["72. CONSUMO", "53. OCIO Y TURISMO", "95. ECONOMÍA DE LA ATENCIÓN"],
    97: ["27. MEDICINA", "37. EDAD Y GENERACIONES", "12. ANTROPOLOGÍA FÍSICA"],
    98: ["44. ESPACIO", "15. ECONOMÍA", "68. FINANZAS"],
    99: ["32. FUTURO", "24. FILOSOFÍA", "100. CATEGORÍAS META", "101. SISTEMA NEXUS-0"],
    100: ["101. SISTEMA NEXUS-0", "77. COMPLEJIDAD", "99. ECONOMÍA DE LA SIMULACIÓN"],
    101: ["100. CATEGORÍAS META", "99. ECONOMÍA DE LA SIMULACIÓN", "1. ASTRONOMÍA"],
}

# ============================================================
# Plantillas de variantes por palabra clave detectada en el nombre de
# subcategoria/categoria. Cada entrada: (keywords, [(nombre_variante, peso)])
# ============================================================
KEYWORD_VARIANTS = [
    (("tipo", "forma", "estructura", "sistema", "modelo", "clasificacion", "clasificación"),
     [("centralizada/jerarquica", 0.35), ("descentralizada/emergente", 0.35), ("hibrida segun contexto", 0.30)]),
    (("causa", "origen", "factor", "determinante"),
     [("material/economica", 0.30), ("cultural/normativa", 0.30), ("tecnologica", 0.20), ("contingente/historica", 0.20)]),
    (("historia", "evolucion", "evolución", "revolucion", "revolución", "transicion", "transición", "periodizacion", "periodización"),
     [("gradual y acumulativa", 0.40), ("por saltos/rupturas", 0.35), ("ciclica, con retrocesos", 0.25)]),
    (("crisis", "conflicto", "desigualdad", "violencia", "guerra"),
     [("baja intensidad, cronica", 0.35), ("aguda, episodica", 0.35), ("resuelta institucionalmente", 0.30)]),
    (("identidad", "cultura", "cultural", "etnica", "étnica", "nacional"),
     [("cohesiva y estable", 0.30), ("fragmentada en subgrupos", 0.35), ("hibrida por contacto", 0.35)]),
    (("tecnologia", "tecnología", "digital", "ia", "inteligencia artificial", "automatizacion", "automatización"),
     [("adopcion rapida y disruptiva", 0.35), ("adopcion gradual y regulada", 0.35), ("resistida/rechazada", 0.30)]),
    (("genero", "género", "sexual", "reproduccion", "reproducción"),
     [("roles rigidos heredados", 0.30), ("roles fluidos/negociados", 0.40), ("en disputa activa", 0.30)]),
    (("derecho", "ley", "legal", "justicia", "juridic"),
     [("codificado formalmente", 0.35), ("consuetudinario/informal", 0.30), ("hibrido con vacios", 0.35)]),
    (("etica", "ética", "moral", "valor"),
     [("consecuencialista", 0.30), ("deontologica/basada en reglas", 0.35), ("de cuidado/contextual", 0.35)]),
    (("economia", "economía", "mercado", "comercio", "finan", "trabajo", "consumo", "industria"),
     [("mercado libre dominante", 0.30), ("regulado/mixto", 0.40), ("planificado/colectivo", 0.30)]),
    (("salud", "medic", "enfermedad", "epidemi"),
     [("preventiva, bien financiada", 0.30), ("reactiva, subfinanciada", 0.35), ("desigual por estrato", 0.35)]),
    (("espacio", "planeta", "orbital", "interplanetari", "interestelar"),
     [("expansion cautelosa", 0.35), ("expansion agresiva", 0.35), ("contenida por costo/riesgo", 0.30)]),
    (("clima", "ambiente", "sostenib", "circular", "recurso"),
     [("mitigacion activa", 0.35), ("adaptacion reactiva", 0.35), ("negacion/inaccion", 0.30)]),
    (("informacion", "información", "conocimiento", "ciencia", "educacion", "educación"),
     [("abierta y distribuida", 0.35), ("concentrada en elites", 0.35), ("fragmentada/desigual", 0.30)]),
    (("complejidad", "sistema adaptativo", "red", "emergencia", "reflexividad", "meta"),
     [("auto-organizada", 0.40), ("guiada por reglas de arriba hacia abajo", 0.30), ("caotica/impredecible", 0.30)]),
]

DEFAULT_VARIANTS = [
    ("emergente, sin diseño central", 0.40),
    ("moldeada por instituciones existentes", 0.35),
    ("importada/heredada de otra civilizacion en contacto", 0.25),
]


def pick_variants(category_name: str, subcat_name: str) -> list[tuple[str, float]]:
    text = f"{category_name} {subcat_name}".lower()
    for keywords, variants in KEYWORD_VARIANTS:
        if any(kw in text for kw in keywords):
            return variants
    return DEFAULT_VARIANTS


def stable_seed(*parts: str) -> int:
    h = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16)


def build_respuesta(cat_num: int, category_name: str, subcat_name: str) -> str:
    variants = pick_variants(category_name, subcat_name)
    lines = [
        f"Para '{subcat_name}' dentro de {category_name}, el sistema resuelve qsd: cada civilizacion "
        f"pesa las variantes segun su propio contexto (tecnologia, gobierno, cultura, historia de contacto), "
        f"no hay un valor fijo para todas."
    ]
    lines.append("")
    for name, weight in variants:
        lines.append(f"- **{name.capitalize()}** (probabilidad base: {weight:.2f}) -- se vuelve mas probable "
                      f"cuanto mas se acerque el contexto de la civilizacion a las condiciones asociadas.")
    lines.append("")
    lines.append("(Decisión: qsd -- el sistema pondera las variantes en tiempo de simulacion; ninguna se fija a mano.)")
    return "\n".join(lines)


DERIVED_QUESTION_TEMPLATES = [
    "¿Cómo cambia '{sub}' cuando la civilización cruza un umbral Kardashev alto (energía post-planetaria)?",
    "¿Qué combinación de las variantes de '{sub}' produce el resultado más inestable a largo plazo?",
    "¿Puede una figura histórica (core/types.py:Figure) alterar por sí sola la trayectoria de '{sub}', o siempre es estructural?",
    "¿Qué huella deja '{sub}' en el registro histórico (eventos, memoria colectiva) generaciones después?",
    "¿Cómo interactúa '{sub}' con civilizaciones vecinas en contacto (convergencia, conflicto, indiferencia)?",
]


def build_preguntas(subcat_name: str, seed: int) -> str:
    idxs = sorted({seed % len(DERIVED_QUESTION_TEMPLATES),
                   (seed // 7) % len(DERIVED_QUESTION_TEMPLATES),
                   (seed // 13) % len(DERIVED_QUESTION_TEMPLATES)})
    while len(idxs) < 3:
        idxs.append((max(idxs) + 1) % len(DERIVED_QUESTION_TEMPLATES))
    idxs = sorted(set(idxs))[:3]
    qs = [DERIVED_QUESTION_TEMPLATES[i].format(sub=subcat_name) for i in idxs]
    return "\n".join(f"{i+1}. {q}" for i, q in enumerate(qs))


BLOCK_RE = re.compile(
    r"(### (?P<name>.+?)\n\n(?:\d+\..+?\n\n)+)"
    r"\*\*Respuesta:\*\* _+\n\n\n"
    r"\*\*Conexiones con otras categorías:\*\* _+\n\n\n"
    r"\*\*Nuevas preguntas generadas:\*\* _+",
    re.DOTALL,
)

CATEGORY_RE = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)


def category_at(cat_matches: list[re.Match], pos: int) -> tuple[int, str]:
    """Ultima categoria (## N. NOMBRE) antes de la posicion dada -- busqueda
    lineal sobre una lista ya ordenada por posicion (pocas categorias, barato)."""
    current = (0, "COSMOGONÍA")
    for m in cat_matches:
        if m.start() > pos:
            break
        current = (int(m.group(1)), m.group(2).strip())
    return current


def main() -> None:
    text = DOC_PATH.read_text(encoding="utf-8")
    cat_matches = list(CATEGORY_RE.finditer(text))
    block_matches = list(BLOCK_RE.finditer(text))

    # Une categorias (para saber en que categoria cae cada bloque) sin
    # mutar `text` -- todos los offsets se calculan UNA VEZ sobre el texto
    # original. Bug real detectado en la primera version de este script:
    # reemplazar texto dentro del loop invalidaba los offsets de las
    # categorias siguientes (cada reemplazo alarga el texto), produciendo
    # conteos absurdos (una categoria de 7 subcategorias "rellenaba" 335).
    per_category_count: dict[int, int] = {}
    pieces: list[str] = []
    cursor = 0
    for bm in block_matches:
        subcat_name = bm.group("name").strip()
        cat_num, cat_name = category_at(cat_matches, bm.start())
        seed = stable_seed(str(cat_num), subcat_name)
        respuesta = build_respuesta(cat_num, cat_name, subcat_name)
        conexiones = ", ".join(CONNECTIONS.get(cat_num, ["100. CATEGORÍAS META"])[:5])
        preguntas = build_preguntas(subcat_name, seed)
        replacement = (
            f"{bm.group(1)}"
            f"**Respuesta:** \n\n{respuesta}\n\n\n"
            f"**Conexiones con otras categorías:** {conexiones}\n\n\n"
            f"**Nuevas preguntas generadas:**\n{preguntas}"
        )
        pieces.append(text[cursor:bm.start()])
        pieces.append(replacement)
        cursor = bm.end()
        per_category_count[cat_num] = per_category_count.get(cat_num, 0) + 1
    pieces.append(text[cursor:])

    new_text = "".join(pieces)
    DOC_PATH.write_text(new_text, encoding="utf-8")

    total_filled = 0
    for cat_num in sorted(per_category_count):
        count = per_category_count[cat_num]
        total_filled += count
        print(f"  categoria {cat_num:>3} -> {count} subcategorias rellenadas")
    print(f"\nTotal subcategorias rellenadas: {total_filled}")


if __name__ == "__main__":
    main()
