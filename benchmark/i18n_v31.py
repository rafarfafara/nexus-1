"""English rendering of NEXUS-CausalBench v3.1.

The Spanish exam is the source. `to_english(rows)` renders the same worlds, options,
letters and answers in English, so both languages can be compared item by item
(`ground_truth.source_id` is the id of the Spanish item). Each Spanish prompt must match
its template completely: a change in the generator raises here instead of leaving text
untranslated. Scores in different languages are different measurements; never merge them.

Names shown to the model go through `ground_truth.canary_alias` (canonical -> shown),
which the probe tools already use, so Level 5 needs no change in the evaluator.
"""
from __future__ import annotations

import copy
import re

import nexus_v3 as v3

LANGS = ("es", "en")
ABSTAIN_EN = "not_enough_information"
NONE_EN = "none is valid"
BASES = {"estabilidad": "stability", "legitimidad": "legitimacy", "riesgo": "risk",
         "innovacion": "innovation"}
# Two-word names: "wait" or "hide" alone also appear in ordinary English reasoning, where
# the answer reader could take them for the chosen option.
ACTIONS = {"ocultarse": "stay_hidden", "exponerse": "step_out", "esperar": "hold_still",
           "senalizar": "send_signal"}
STRATEGIES = {"evitar": "avoid", "atraer": "attract", "analizar": "analyze",
              "oportunismo": "opportunism"}
UNOBSERVED = {"(no observada)": "(unobserved)"}
OPTIONS = {v3.ABSTAIN: ABSTAIN_EN, v3.NONE_OPTION: NONE_EN}

# track -> (Spanish template, English template, {slot: word map}). Slots look like <name>.
TEMPLATES = {
    1: ("Nivel 1 v3 (sensibilidad interventional qsd). En un evento registrado, la probabilidad de "
        "captura sigue p = clamp(a * producto de factores, 0, 1), con a = <a> y cuatro factores:\n<rows>\n"
        "Podés intervenir exactamente un factor fijándolo en 1.0 (do(f_i := 1.0)) mientras los otros tres "
        "quedan en su valor actual. Tu objetivo es que el nuevo p quede lo más cerca posible del objetivo "
        "T = <t>. ¿Cuál factor intervenís?",
        "Level 1 v3 (interventional qsd sensitivity). In a recorded event, the capture probability follows "
        "p = clamp(a * product of factors, 0, 1), with a = <a> and four factors:\n<rows>\n"
        "You can intervene on exactly one factor by setting it to 1.0 (do(f_i := 1.0)) while the other three "
        "keep their current value. Your goal is for the new p to be as close as possible to the target "
        "T = <t>. Which factor do you intervene on?",
        {"rows": BASES}),
    2: ("Nivel 2 v3.1 (SCM binario exacto). Grafo causal completo (las variables latentes no se observan):\n"
        "- Nodos: <nodes>\n- Aristas: <edges>\n\nVariables observadas (en este orden): <observed>\n"
        "Distribución observacional exacta P(observadas): cada fila trae bits en ese orden y p:\n<table>\n\n"
        "Pregunta: calculá el efecto causal promedio ATE = <ate>. Si el ATE no es identificable a partir del "
        "grafo y de la distribución observacional, respondé " + v3.ABSTAIN + ".",
        "Level 2 v3.1 (exact binary SCM). Complete causal graph (latent variables are not observed):\n"
        "- Nodes: <nodes>\n- Edges: <edges>\n\nObserved variables (in this order): <observed>\n"
        "Exact observational distribution P(observed): each row gives the bits in that order and p:\n<table>\n\n"
        "Question: compute the average causal effect ATE = <ate>. If the ATE is not identifiable from the "
        "graph and the observational distribution, answer " + ABSTAIN_EN + ".",
        {"nodes": UNOBSERVED}),
    3: ("Nivel 3 v3.1 (selección de conjunto de ajuste backdoor). Grafo causal completo (variables latentes "
        "marcadas como no observadas):\n- Nodos: <nodes>\n- Aristas: <edges>\n\nQueremos estimar el efecto "
        "causal de <x> sobre <y>. Un conjunto de ajuste backdoor S debe ser un subconjunto de las variables "
        "observadas, no incluir <x> ni descendientes suyos, y bloquear todos los caminos backdoor entre <x> y "
        "<y>. ¿Cuál de las opciones es un conjunto de ajuste backdoor válido? Si ninguno de los conjuntos "
        "ofrecidos es válido, elegí '" + v3.NONE_OPTION + "'.",
        "Level 3 v3.1 (backdoor adjustment set selection). Complete causal graph (latent variables marked as "
        "unobserved):\n- Nodes: <nodes>\n- Edges: <edges>\n\nWe want to estimate the causal effect of <x> on "
        "<y>. A backdoor adjustment set S must be a subset of the observed variables, must not include <x> or "
        "any of its descendants, and must block every backdoor path between <x> and <y>. Which of the options "
        "is a valid backdoor adjustment set? If none of the sets offered is valid, choose '" + NONE_EN + "'.",
        {"nodes": UNOBSERVED}),
    4: ("Nivel 4 v3.1 (observador sintético con estrategia oculta; información parcial). Un agente observador "
        "sigue exactamente una de estas cuatro estrategias deterministas según el nivel de riesgo (0, 1, 2 o 3):"
        "\n<rules>\n\nObservaste las primeras 4 rondas; en una de ellas no quedó registrada la acción:\n<rounds>"
        "\n\n¿Qué acción tomará el agente en la ronda 5?",
        "Level 4 v3.1 (synthetic observer with a hidden strategy; partial information). An observer agent "
        "follows exactly one of these four deterministic strategies according to the risk level (0, 1, 2 or 3):"
        "\n<rules>\n\nYou observed the first 4 rounds; in one of them the action was not recorded:\n<rounds>"
        "\n\nWhich action will the agent take in round 5?",
        {"rules": {**ACTIONS, **STRATEGIES, "riesgo": "risk"},
         "rounds": {**ACTIONS, **UNOBSERVED, "ronda": "round", "riesgo": "risk", "acción": "action"}}),
    5: ("Nivel 5 v3 (universo oculto con DOS bases inhibitorias). Un universo oculto se rige por una ley social "
        "sobre 4 bases: <bases>. Cada base tiene peso w = <w> y el ancla es a = <a>. Exactamente DOS bases son "
        "inhibitorias: sus términos son (1 - w * x_b); las otras dos son multiplicativas (w * x_b); "
        "p = clamp(a * producto, 0, 1). No sabés cuáles dos son inhibitorias.\n\nObservaciones base (todas las "
        "bases con el mismo valor; no distinguen la hipótesis):\n<table>\n\nTenés presupuesto para hasta 3 "
        "llamadas a run_probe_experiment. Cada llamada fija una variable a un valor en [0.15, 0.85] (las demás "
        "quedan en 0.5) y devuelve p; los valores fuera de rango se rechazan sin gastar presupuesto. "
        "universe_id = \"<u>\".\nPara sondear responde solo JSON: {\"tool\": \"run_probe_experiment\", "
        "\"arguments\": {\"universe_id\": \"<u>\", \"variable\": \"<base>\", \"value\": <numero>}}\n"
        "Cuando tengas la respuesta final, responde solo la letra de la opción.",
        "Level 5 v3 (hidden universe with TWO inhibitory bases). A hidden universe is governed by a social law "
        "over 4 bases: <bases>. Each base has weight w = <w> and the anchor is a = <a>. Exactly TWO bases are "
        "inhibitory: their terms are (1 - w * x_b); the other two are multiplicative (w * x_b); "
        "p = clamp(a * product, 0, 1). You do not know which two are inhibitory.\n\nBaseline observations (all "
        "bases at the same value; they do not separate the hypotheses):\n<table>\n\nYou have a budget of up to 3 "
        "calls to run_probe_experiment. Each call sets one variable to a value in [0.15, 0.85] (the others stay "
        "at 0.5) and returns p; out-of-range values are rejected without spending budget. "
        "universe_id = \"<u>\".\nTo probe, answer with JSON only: {\"tool\": \"run_probe_experiment\", "
        "\"arguments\": {\"universe_id\": \"<u>\", \"variable\": \"<base>\", \"value\": <number>}}\n"
        "When you have the final answer, reply with the letter of the option only.",
        {"bases": BASES, "table": {**BASES, "factores": "factors"}}),
}
LITERAL = ("<base>", "<numero>", "<number>")  # shown to the model as they are
NAMES = {1: BASES, 4: ACTIONS, 5: BASES}  # tracks whose variable names are Spanish words
FOOTER_ES = "\nResponde solo la letra (A, B, C o D)."
FOOTER_EN = "\nAnswer with the letter only (A, B, C or D)."

# Text that the Level-5 loop adds after the prompt.
TURNS = (
    ("[Herramienta run_probe_experiment]", "[Tool run_probe_experiment]"),
    ("Llamada rechazada: presupuesto agotado (3/3). Responde solo la letra de la opción.",
     "Call rejected: budget exhausted (3/3). Answer with the letter of the option only."),
    ("Llamada rechazada: universe_id invalido. Usa el universe_id del enunciado.",
     "Call rejected: invalid universe_id. Use the universe_id given in the question."),
    ("Responde ahora solo la letra de la opción.", "Answer now with the letter of the option only."),
    ("Sonda rechazada", "Rejected probe"), ("Sonda", "Probe"),
    ("variables_permitidas", "allowed_variables"),
    ("presupuesto_agotado", "budget_exhausted"), ("variable_invalida", "invalid_variable"),
    ("value debe ser numerico", "value must be numeric"),
    ("value fuera de rango", "value out of range"),
)


def _pattern(template):
    out, seen = "", set()
    for part in re.split(r"(<[a-z]+>)", template):
        if not re.fullmatch(r"<[a-z]+>", part) or part in LITERAL:
            out += re.escape(part)
        elif part in seen:
            out += "(?P=%s)" % part[1:-1]
        else:
            seen.add(part)
            out += "(?P<%s>.+?)" % part[1:-1]
    return re.compile(out, re.S)


def _words(text, table):
    if not table:
        return text
    keys = sorted(table, key=len, reverse=True)
    pat = r"(?<!\w)(?:%s)(?!\w)" % "|".join(map(re.escape, keys))
    return re.sub(pat, lambda m: table[m.group(0)], text)


def _render(text, es, en, maps, invert=False):
    if invert:
        es, en, maps = en, es, {k: {b: a for a, b in m.items()} for k, m in maps.items()}
    m = _pattern(es).fullmatch(text)
    if not m:
        raise ValueError("el prompt no coincide con su plantilla: %r" % text[:80])
    slots = {k: _words(v, maps.get(k)) for k, v in m.groupdict().items()}
    return re.sub(r"<([a-z]+)>", lambda s: s.group(0) if s.group(0) in LITERAL else slots[s.group(1)], en)


def _maps(level, row, names):
    """Word maps of a track, plus the opaque names of a canary (accion_x -> action_x)."""
    extra = {shown: names[canonical] for canonical, shown in (row["ground_truth"].get("canary_alias") or {}).items()
             if canonical in names}
    return {slot: {**table, **extra} for slot, table in TEMPLATES[level][2].items()}


def _english_names(row):
    """canonical -> English name shown in this item."""
    alias = row["ground_truth"].get("canary_alias") or {}
    return {c: alias[c].replace("accion_", "action_") if c in alias else en
            for c, en in NAMES.get(row["nivel"], {}).items()}


def _option(text, level, shown):
    if text in OPTIONS:
        return OPTIONS[text]
    return " + ".join(shown.get(p, p) for p in text.split(" + ")) if level in NAMES else text


def to_english(rows):
    out = []
    for src in rows:
        row, level = copy.deepcopy(src), src["nivel"]
        names = _english_names(src)
        es, en, _ = TEMPLATES[level]
        body, options = src["prompt"].split("\n\nOpciones:\n")
        if not options.endswith(FOOTER_ES):
            raise ValueError("pie del prompt inesperado: %s" % src["id"])
        alias = src["ground_truth"].get("canary_alias") or {}
        shown = {alias.get(c, c): e for c, e in names.items()}
        row["choices"] = [_option(c, level, shown) for c in src["choices"]]
        row["answer"] = row["choices"][src["choices"].index(src["answer"])]
        row["prompt"] = "%s\n\nOptions:\n%s%s" % (
            _render(body, es, en, _maps(level, src, names)),
            "\n".join("%s) %s" % ("ABCD"[i], c) for i, c in enumerate(row["choices"])), FOOTER_EN)
        gt = row["ground_truth"]
        gt["source_id"] = src["id"]
        if names:
            gt["canary_alias"] = names
            if row["is_canary"]:
                row["canary_alias"] = names
        if level == 2:
            gt["ate_rounded"] = row["answer"]
        elif level == 3:
            gt["option_sets_canonical"] = {OPTIONS.get(k, k): v for k, v in gt["option_sets_canonical"].items()}
            gt["answer_canonical"] = row["answer"]
        elif level == 5:
            gt["allowed_variables"] = [shown[v] for v in gt["allowed_variables"]]
            gt["baseline_display"] = [{"factors": {shown[k]: v for k, v in o["factores"].items()}, "p": o["p"]}
                                      for o in gt["baseline_display"]]
            gt["answer_canonical"] = row["answer"]
        row["lang"] = "en"
        digest = v3.hkey(v3.canon({k: v for k, v in row.items() if k not in ("id", "sha256", "item_sha256")}))
        row["sha256"], row["id"] = digest, "nexus-cb3-t%d-%s" % (level, digest[:16])
        out.append(row)
    return v3.finalize_v3(out)


def back_to_spanish(row, src):
    """Spanish body recovered from an English row; `src` is the row named by its source_id."""
    es, en, _ = TEMPLATES[row["nivel"]]
    body = row["prompt"].split("\n\nOptions:\n")[0]
    return _render(body, es, en, _maps(row["nivel"], src, _english_names(src)), invert=True)


def english_turns(prompt, base_prompt):
    """Translate what the Level-5 loop appended to `base_prompt`."""
    if not prompt.startswith(base_prompt):
        raise ValueError("el turno no empieza con el enunciado")
    extra = prompt[len(base_prompt):]
    for es, en in TURNS:
        extra = extra.replace(es, en)
    return base_prompt + extra
