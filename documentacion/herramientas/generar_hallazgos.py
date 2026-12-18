"""Genera un archivo por hallazgo RED de Fase 1. No toca el motor."""

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "hallazgos"
OUT.mkdir(exist_ok=True)

HALLAZGOS = {
    "R-001": ("24 FILOSOFÍA", "Civilization.worldview, SimState.philosophy_archives, WORLDVIEW_ARTICULATED", "MECANISMOS_NIVEL1.md §1"),
    "R-002": ("32 FUTURO", "future_imaginaries, FUTURE_IMAGINARY_FORMED", "MECANISMOS_NIVEL1.md §2"),
    "R-003": ("33 ÉTICA", "ethos, ETHOS_CODIFIED", "MECANISMOS_NIVEL1.md §3"),
    "R-004": ("54 JUEGOS Y GAMIFICACIÓN", "play_practices, GAME_PRACTICE_EMERGED", "MECANISMOS_NIVEL1.md §4"),
    "R-005": ("84 CIENCIA CIUDADANA", "citizen_science, CITIZEN_SCIENCE_EMERGED", "MECANISMOS_NIVEL1.md §5"),
    "R-006": ("85 OPEN SOURCE", "commons_practices, OPEN_COMMONS_FORMED", "MECANISMOS_NIVEL1.md §6"),
    "R-007": ("86 BLOCKCHAIN", "ledger_mode, SimState.ledger_archives", "MECANISMOS_NIVEL1.md §7"),
    "R-008": ("87 METAVERSO", "SimState.shared_worlds", "MECANISMOS_NIVEL1.md §8"),
    "R-009": ("92 DESARROLLO SOSTENIBLE", "sustainability_posture, sustainability_archives (no sustainability_index)", "MECANISMOS_NIVEL1.md §9"),
    "R-010": ("94 ECONOMÍA DEL COMPORTAMIENTO", "behavioral_bias, BEHAVIORAL_BIAS_ACTED", "MECANISMOS_NIVEL1.md §10"),
    "R-011": ("34 ESTÉTICA", "aesthetic_judgments, AESTHETIC_JUDGEMENT_FORMED", "MATURIDAD.md (juicio estético)"),
    "R-012": ("50 ARQUITECTURA", "architectural_styles, ARCHITECTURE_STYLE_EMERGED", "MATURIDAD.md (estilos/materiales)"),
    "R-013": ("51 MODA", "fashion_cycles, FASHION_CYCLE_SHIFTED", "MATURIDAD.md (ciclos/industria)"),
    "R-014": ("52 DEPORTE", "sport_practices, SPORT_PRACTICE_EMERGED", "MATURIDAD.md (megaeventos/profesionalización)"),
    "R-015": ("53 OCIO Y TURISMO", "leisure_patterns, TOURISM_FLOW_FORMED", "MATURIDAD.md (flujos)"),
    "R-016": ("66 TRANSPORTE", "core.transport_engine (flujo/infraestructura)", "MATURIDAD.md (métrica de flujo)"),
    "R-017": ("72 CONSUMO", "consumption_profile", "MATURIDAD.md (lente de consumo)"),
    "R-018": ("77 COMPLEJIDAD", "complexity_readings", "MATURIDAD.md (métrica propia)"),
    "R-019": ("79 TEORÍA DE JUEGOS", "core.game_theory (pagos/estrategias)", "MATURIDAD.md (código con pagos)"),
    "R-020": ("96 ECONOMÍA DE LA EXPERIENCIA", "AGENT_LEARNED emitido desde core/social.py", "MATURIDAD.md (evento + skills)"),
    "R-021": ("97 ECONOMÍA DE LA LONGEVIDAD", "life_expectancy_years en core/engine.py", "MATURIDAD.md (corrida/tech)"),
}

for rid, (cat, contrato, fuente) in HALLAZGOS.items():
    texto = (
        f"# Hallazgo {rid} — {cat}\n\n"
        f"**Fase:** 1 (RED)  \n"
        f"**Contrato que falta:** {contrato}  \n"
        f"**Fuente del diseño:** {fuente}  \n"
        f"**Resultado:** ❌ RED confirmado — el test falla con el código actual.\n\n"
        "## Cierre (se completa al pasar a GREEN)\n\n"
        "- Fixer: —\n"
        "- Reviewer: —\n"
        "- A1 ataque (`attack-" + rid.lower() + ".md`): —\n"
        "- Gate verify: —\n"
    )
    (OUT / f"hallazgo-{rid}.md").write_text(texto, encoding="utf-8")

print(f"Generados {len(HALLAZGOS)} hallazgos en {OUT}")
