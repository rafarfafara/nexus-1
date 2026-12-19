"""Lectores de los campos abiertos que `m21` escribe y el motor no consumía.

FUNCIONES PURAS: no leen ni mutan `SimState`. Reciben el valor del campo y el
contexto que el motor ya calcula, y devuelven modificadores acotados.

Anclas (no números inventados):
  * ethos: ancla `0.04` de `MECANISMOS_NIVEL1.md §3` (codificación ética).
  * behavioral_bias: ancla `behavioral_asym_anchor=0.02` de `difficulty.py`.
  * citizen_science: `MECANISMOS_NIVEL1.md §5`, ciencia ciudadana cierra la
    brecha de `masa=0.1` en `literacy_research_multiplier`.
  * commons_practices: `MECANISMOS_NIVEL1.md §6`, multiplicador extra sobre
    `tech_leakage_chance`, tope `0.02 × 2.5 = 0.05`.
  * ledger_mode: `MECANISMOS_NIVEL1.md §7`, `ledger_mode` modula
    `currency_value` / `m19`.
  * shared_worlds: `MECANISMOS_NIVEL1.md §8`, `mode` cohesivo/fragmentado
    modula `media_reach` y convergencia cultural.
  * sustainability_posture: `MECANISMOS_NIVEL1.md §9`, tres lecturas con
    umbrales del motor, sin `sustainability_index` nuevo.

   * epistemologia: `MECANISMOS_NIVEL1.md §24`, ancla `a_filo≈2e-2/check` y
     conexión 24 → 14 TECNOLOGÍA; sus tres `kind` sesgan la selección de
     investigación en `m5`, sin `philosophy_score` ni enum.
   * future_imaginaries: `MECANISMOS_NIVEL1.md §32`, ancla `a_imag≈1e-2/check`;
     reordena `research_allocation` en `m5` sin `optimism_index` ni lista
     cerrada de futuros.
   * play_practices: `MECANISMOS_NIVEL1.md §54`, ancla `A_play=0.08`
     (`art_movement_chance`); la forma abierta sesga arte/ocio en `m11`,
     sin catálogo de géneros ni `civs_fun_index`.
   * disability_learning_mult: `core/social.py:77-88`, el trade off ya se
     calcula al nacer (fitness 0.85 a 0.97, aprendizaje 1.05 a 1.25) pero el
     segundo multiplicador nunca se aplicaba.
   * utopía: rama de `MECANISMOS_NIVEL1.md §32`, `salience` del imaginario
     alimenta `peace_culture`, sin `optimism_index`.

Ninguna función sortea: si el campo no está activo, devuelve el neutro (1.0)
o los pesos originales. El efecto es siempre acotado y verificable.
"""
from __future__ import annotations

ETHOS_ANCHOR = 0.04
BIAS_ANCHOR = 0.02
CITIZEN_SCIENCE_MAX_MASS_WEIGHT = 0.4
COMMONS_LEAKAGE_CAP = 2.5
LEDGER_VALUE_CAP = 1.25
SHARED_WORLD_BORROW_CAP = 1.6
SUSTAINABILITY_CLEAN_CAP = 0.20
EPISTEMOLOGY_ANCHOR = 0.02  # MECANISMOS_NIVEL1.md §24: a_filo ≈ 2e-2/check
FORESIGHT_ANCHOR = 0.01  # MECANISMOS_NIVEL1.md §32: a_imag ≈ 1e-2/check
PLAY_ANCHOR = 0.08  # MECANISMOS_NIVEL1.md §54: A_play = art_movement_chance
DISABILITY_LEARNING_CAP = 1.25  # core/social.py:87 (rng.uniform(1.05, 1.25))


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def normative_modifiers(ethos: dict, context: dict) -> dict:
    """Ética codificada → moderador de agresión, corrupción y alineamiento.

    `rule` es texto libre abierto: reglas desconocidas caen al neutro. La
    intensidad depende de cuánto contexto tenga la civ (derechos, estabilidad,
    eficacia judicial), no de un valor fijo por civilización.
    """
    rule = (ethos or {}).get("normativa", {}).get("rule", "")
    salience = clamp(ETHOS_ANCHOR * (
        1.0 + float(context.get("rights_index", 0.0))
        + float(context.get("justice_effectiveness", 0.0))
    ))
    rule_effects = {
        "consecuencialista": {"aggression": 1.10, "corruption": 1.08, "alignment": 0.98},
        "deontologica":      {"aggression": 0.85, "corruption": 0.80, "alignment": 1.05},
        "cuidado":           {"aggression": 0.80, "corruption": 0.85, "alignment": 1.08},
    }
    base = rule_effects.get(rule, {"aggression": 1.0, "corruption": 1.0, "alignment": 1.0})
    return {
        key: round(1.0 + (value - 1.0) * salience / ETHOS_ANCHOR * 0.25, 4)
        for key, value in base.items()
    }


def bias_modifiers(behavioral_bias: dict, context: dict) -> dict:
    """Sesgos conductuales → inercia de precios, foco de investigación y
    susceptibilidad a propaganda. Cada intensidad acotada a [0,1].
    """
    out = {"price_inertia": 1.0, "research_shift": 0.0, "propaganda": 1.0}
    for kind, record in (behavioral_bias or {}).items():
        intensity = clamp(float(record.get("intensidad", 0.0)))
        weight = intensity * BIAS_ANCHOR / 0.02
        if kind == "anclaje":
            out["price_inertia"] = round(clamp(out["price_inertia"] + 0.15 * weight, 0.8, 1.25), 4)
        elif kind == "marco":
            out["propaganda"] = round(clamp(out["propaganda"] + 0.20 * weight, 0.8, 1.35), 4)
        elif kind == "_aversion":
            out["research_shift"] = round(clamp(out["research_shift"] + 0.10 * weight, 0.0, 0.3), 4)
    return out


def citizen_science_weights(literacy: dict, citizen_science: dict) -> dict:
    """Ciencia ciudadana eleva el peso de la masa en la investigación.

    Los pesos base son los de `core/knowledge.py` (0.6 / 0.3 / 0.1); la
    participación observada traslada peso desde la elite hacia la masa sin
    cambiar la suma (1.0).
    """
    base = {"elite": 0.6, "media": 0.3, "masa": 0.1}
    participation = clamp(float((citizen_science or {}).get("participation", 0.0)))
    shift = min(participation, CITIZEN_SCIENCE_MAX_MASS_WEIGHT)
    base["masa"] = round(base["masa"] + shift, 4)
    base["elite"] = round(max(0.1, base["elite"] - shift), 4)
    total = sum(base.values())
    return {k: round(v / total, 4) for k, v in base.items()}


def commons_leakage_multiplier(ip_multiplier: float, commons: dict) -> float:
    """Prácticas comunes aumentan la fuga tecnológica del régimen de PI.

    Tope `COMMONS_LEAKAGE_CAP`: un régimen patentado con commons abiertos
    nunca supera la fuga de un régimen abierto sin commons.
    """
    gov = (commons or {}).get("governance", "")
    factor = {"abierta": 1.8, "comunitaria": 2.5, "restringida": 1.0}.get(gov, 1.0)
    contributors = clamp(float((commons or {}).get("contributors_est", 0)) / 3.0)
    return round(max(1.0, min(COMMONS_LEAKAGE_CAP, float(ip_multiplier) * (1.0 + (factor - 1.0) * contributors))), 4)


def ledger_value_multiplier(ledger_mode: str) -> float:
    """Modo de registro → estabilidad percibida de la moneda."""
    factors = {"emergente": 0.85, "institucional": LEDGER_VALUE_CAP, "importada": 1.10}
    return round(factors.get(ledger_mode, 1.0), 4)


def shared_worlds_borrow_multiplier(shared_worlds: dict, civ_id: int) -> float:
    """Un mundo compartido cohesivo acelera el préstamo léxico; uno
    fragmentado lo frena. Participaciones abiertas, sin enum nuevo.
    """
    for record in (shared_worlds or {}).values():
        participants = record.get("participants", {}) or {}
        if civ_id not in participants:
            continue
        mode = record.get("mode", "")
        factors = {"cohesivo": SHARED_WORLD_BORROW_CAP,
                   "fragmentado": 0.6, "hibrido": 1.0}
        return round(factors.get(mode, 1.0), 4)
    return 1.0


def sustainability_modifiers(posture: str) -> dict:
    """Postura de sostenibilidad → sesgo de la mezcla energética y de la
    adopción de economía circular. Sin índice compuesto nuevo.
    """
    table = {
        "mitigacion": {"clean_bonus": SUSTAINABILITY_CLEAN_CAP, "circular": 1.5},
        "adaptacion": {"clean_bonus": 0.05, "circular": 1.1},
        "negacion":   {"clean_bonus": -0.10, "circular": 0.5},
    }
    return table.get(posture, {"clean_bonus": 0.0, "circular": 1.0})


def epistemology_research_modifier(worldview: dict, features: dict) -> float:
    """Epistemología articulada → peso de selección de investigación.

    `MECANISMOS_NIVEL1.md §24` prescribe la conexión 24 → 14 TECNOLOGÍA.
    Los tres `kind` son texto libre abierto (sin enum) y sesgan la elección:

      * `auto` → tecnologías que cruzan categorías (exploración);
      * `rule` → mayor `tier` (profundización incremental);
      * `chaos` → categorías poco presentes en lo ya conocido (cambio).

    La intensidad replica la forma de la presión de articulación de §24
    (`0.3 + 2·lit`), acotada por el ancla empírica. Sin campo o con `kind`
    desconocido devuelve el neutro 1.0. No sortea: el sorteo sigue siendo
    `state.rng.weighted_choice` en `m5`.
    """
    rec = (worldview or {}).get("epistemologia", {}) or {}
    kind = rec.get("kind", "")
    feat = features or {}
    lit = clamp(float(feat.get("literacy", 0.0)))
    intensity = EPISTEMOLOGY_ANCHOR * (0.3 + 2.0 * lit)
    if kind == "auto":
        boost = 1.0 if feat.get("cross_category") else 0.0
    elif kind == "rule":
        boost = clamp(float(feat.get("tier", 0.0)) / 5.0)
    elif kind == "chaos":
        boost = 1.0 - clamp(float(feat.get("known_in_category", 0.0)) / 10.0)
    else:
        return 1.0
    return round(1.0 + intensity * boost, 4)


def future_research_weights(allocation: dict, imaginaries: dict) -> dict:
    """Imaginarios del futuro → reordenamiento de `research_allocation` (§32).

    El campo es `dict` abierto: solo se reconocen las claves con consecuencia
    prescrita en `MECANISMOS_NIVEL1.md §32`; cualquier otra se ignora sin
    enum ni error. La intensidad es la `salience` observada, acotada, sobre
    el ancla `a_imag≈1e-2`. Devuelve un dict nuevo: nunca muta el estado.
    """
    out = dict(allocation or {})
    boosts = {
        "colapso": ("medicine", "agriculture"),
        "transhumanismo": ("communication", "materials"),
        "eternidad": ("communication",),
    }
    for kind, targets in boosts.items():
        rec = (imaginaries or {}).get(kind, {}) or {}
        salience = clamp(float(rec.get("salience", 0.0)))
        if salience <= 0.0:
            continue
        intensity = FORESIGHT_ANCHOR * salience
        for target in targets:
            out[target] = out.get(target, 10.0) * (1.0 + intensity)
    return out


def play_culture_output_weights(output: dict, play_practices: dict) -> dict:
    """Prácticas lúdicas → peso de arte/ocio en la salida cultural (§54).

    La forma es `str` abierto: `emergente` favorece el ocio, `institucional`
    favorece el arte, `importada` reparte. Formas desconocidas no alteran
    nada. Devuelve copia: no muta `civ.cultural_output`.
    """
    out = dict(output or {})
    biases = {
        "emergente": {"arte": 0.0, "ocio": 1.0},
        "institucional": {"arte": 1.0, "ocio": 0.0},
        "importada": {"arte": 0.5, "ocio": 0.5},
    }
    for form in (play_practices or {}):
        bias = biases.get(form)
        if not bias:
            continue
        for key, share in bias.items():
            if key in out:
                out[key] = out[key] * (1.0 + PLAY_ANCHOR * share)
    return out


def disability_learning_modifier(learning_mult: float) -> float:
    """Variante neurodivergente → ganancia de aprendizaje.

    `core/social.py:maybe_assign_disability` ya calcula el trade off real
    (fitness penalizado, aprendizaje acelerado) y guarda el segundo valor en
    `Agent.disability_learning_mult`, que hasta ahora nadie leía. Este lector
    solo lo aplica, acotado al rango observado; fuera de él vuelve al neutro.
    """
    try:
        value = float(learning_mult)
    except (TypeError, ValueError):
        return 1.0
    if not (1.0 < value <= DISABILITY_LEARNING_CAP):
        return 1.0
    return value


def utopia_peace_bonus(imaginaries: dict) -> float:
    """Utopía con `salience` alta → ganancia extra de `peace_culture` (§32).

    No hay `optimism_index` ni lista cerrada de futuros: solo la `salience`
    observada del imaginario `utopia`, acotada por el ancla `a_imag≈1e-2`.
    """
    rec = (imaginaries or {}).get("utopia", {}) or {}
    return round(FORESIGHT_ANCHOR * clamp(float(rec.get("salience", 0.0))), 6)


def play_research_multiplier(play_practices: dict) -> float:
    """Práctica lúdica → bonus de velocidad de investigación (§54).

    `MECANISMOS_NIVEL1.md §54` prescribe `accumulate_mult_effect(
    "tech_progress_speed", 1+k)`. Los pesos de la forma abierta se derivan
    del ancla `A_play=0.08`; formas desconocidas aportan cero.
    """
    weights = {"emergente": 1.0, "institucional": 1.5, "importada": 0.5}
    total = sum(weights.get(form, 0.0) for form in (play_practices or {}))
    return round(1.0 + PLAY_ANCHOR * total, 6)
