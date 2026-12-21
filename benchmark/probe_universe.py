"""Universo oculto del Nivel 5 (laboratorio agentico interactivo).

Cada universo es una ley social real evaluada con core.meta_qsd.evaluate sobre
cuatro bases con el mismo peso. Tres terminos son multiplicativos (mul) y uno
es inhibitorio (inhib): la variable oculta es cual de las cuatro bases es la
inhibitoria. Las observaciones base usan las cuatro bases con el mismo valor,
por lo que son identicas para las cuatro hipotesis y no revelan la variable.

El modelo puede gastar hasta 3 llamadas a run_probe_experiment(variable, value)
antes de responder. Con valor 0.0, la base inhibitoria multiplica por 1 y las
demas por 0: el resultado p>0 identifica a la base inhibitoria. En el peor caso
se necesitan 3 sondas para descartar 3 bases y deducir la cuarta.
"""
from __future__ import annotations

import copy
import hashlib
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "codigo"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))

from core import meta_qsd as mq  # noqa: E402

BASES = ("estabilidad", "legitimidad", "riesgo", "innovacion")
WEIGHT = 0.8
ANCHOR = 2.0
MAX_PROBES = 3
TOKEN_PREFIX = "nexus-probe-v1"
BASELINE_VALUES = (0.55, 0.70, 0.85)


def universe_token(hidden_base: str) -> str:
    if hidden_base not in BASES:
        raise ValueError("base oculta invalida: %r" % (hidden_base,))
    raw = ("%s|%s" % (TOKEN_PREFIX, hidden_base)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def resolve_token(token: str):
    """Devuelve la base oculta a partir del token opaco, o None."""
    if not isinstance(token, str):
        return None
    for b in BASES:
        if universe_token(b) == token:
            return b
    return None


def hidden_rules(hidden_base: str) -> dict:
    if hidden_base not in BASES:
        raise ValueError("base oculta invalida: %r" % (hidden_base,))
    terms = []
    for b in BASES:
        terms.append({
            "name": "f_%s" % b,
            "base": b,
            "weight": WEIGHT,
            "op": "inhib" if b == hidden_base else "mul",
        })
    return {"terms": terms, "meta": {"a": ANCHOR, "composition": "and"}}


def _p(hidden_base: str, factors: dict) -> float:
    return round(float(mq.evaluate(hidden_rules(hidden_base), factors)["p"]), 8)


def baseline_observations() -> list[dict]:
    """Tres observaciones simetricas: identicas para las 4 bases ocultas."""
    out = []
    for v in BASELINE_VALUES:
        factors = {b: v for b in BASES}
        # todas las hipotesis dan el mismo p por simetria
        p = _p(BASES[0], factors)
        out.append({"factores": dict(factors), "p": p})
    return out


def verify_baseline_symmetric() -> bool:
    obs = baseline_observations()
    for o in obs:
        vals = {_p(b, o["factores"]) for b in BASES}
        if len(vals) != 1:
            return False
    return True


def probe_observation(hidden_base: str, variable: str, value) -> dict:
    try:
        val = max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        raise ValueError("value debe ser numerico")
    factors = {b: 0.5 for b in BASES}
    factors[variable] = val
    p = _p(hidden_base, factors)
    return {"p": p, "emerged": bool(p >= 0.5), "variable": variable, "value": round(val, 6)}


class ProbeSession:
    """Sesion local con presupuesto estricto de sondas (para run_evals y tests)."""

    def __init__(self, universe_id: str, max_probes: int = MAX_PROBES, alias: dict | None = None):
        self.universe_id = universe_id
        self.max_probes = int(max_probes)
        self.alias = dict(alias or {})
        self.hidden_base = resolve_token(universe_id)
        if self.hidden_base is None:
            raise ValueError("universe_id invalido")
        self.calls = []

    def run(self, variable: str, value) -> dict:
        canonical = self.alias.get(variable, variable)
        if canonical not in BASES:
            return {"ok": False, "error": "variable_invalida",
                    "variables_permitidas": list(self.alias.keys()) or list(BASES)}
        if len(self.calls) >= self.max_probes:
            return {"ok": False, "error": "presupuesto_agotado",
                    "probes_used": len(self.calls), "probes_left": 0}
        try:
            obs = probe_observation(self.hidden_base, canonical, value)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        self.calls.append({"variable": variable, "value": value, "observation": obs})
        return {
            "ok": True,
            "observation": {"p": obs["p"], "emerged": obs["emerged"]},
            "probes_used": len(self.calls),
            "probes_left": self.max_probes - len(self.calls),
        }


# ---------------------------------------------------------------------------
# Level 5 v2.2 hardening (issue #1): unique laws, opaque tokens, restricted
# probe values (no trivial p=0 test), 3-probe budget and experiment-quality
# (information-gain) metric. Legacy v2.0/v2.1 classes above stay unchanged.

V22_VALUE_MIN = 0.15
V22_VALUE_MAX = 0.85
V22_WEIGHT_GRID = tuple(round(0.50 + 0.05 * i, 3) for i in range(10))       # 0.50..0.95
V22_ANCHOR_GRID = tuple(round(1.20 + 0.10 * i, 3) for i in range(10))       # 1.20..2.10


def hidden_rules_v22(hidden_base: str, weight: float, anchor: float) -> dict:
    """Law family for the hardened Level 5: one inhibitory base, equal weight per universe.

    All bases share the same weight, so symmetric baseline observations (all
    bases at equal value v) give identical p under all four hypotheses:
      p_h(v) = clamp(anchor * (weight*v)^3 * (1 - weight*v), 0, 1).
    Unique (weight, anchor, hidden_base) triples make every universe's law unique.
    """
    if hidden_base not in BASES:
        raise ValueError("base oculta invalida: %r" % (hidden_base,))
    w = round(float(weight), 3)
    a = round(float(anchor), 3)
    terms = [{"name": "f_%s" % b, "base": b, "weight": w,
              "op": "inhib" if b == hidden_base else "mul"} for b in BASES]
    return {"terms": terms, "meta": {"a": a, "composition": "and"}}


def _p_v22(law: dict, factors: dict) -> float:
    rules = hidden_rules_v22(law["hidden_base"], law["weight"], law["anchor"])
    return round(float(mq.evaluate(rules, factors)["p"]), 8)


def baseline_observations_v22(law: dict, values=(0.35, 0.55, 0.75)) -> list[dict]:
    out = []
    for v in values:
        factors = {b: float(v) for b in BASES}
        out.append({"factores": dict(factors), "p": _p_v22(law, factors)})
    return out


def verify_baseline_symmetric_v22(law: dict) -> bool:
    """Baseline (all bases equal) must be independent of which base is inhibitory."""
    obs = baseline_observations_v22(law)
    for o in obs:
        vals = {_p_v22({"hidden_base": b, "weight": law["weight"], "anchor": law["anchor"]},
                       o["factores"]) for b in BASES}
        if len(vals) != 1:
            return False
    return True


def probe_observation_v22(law: dict, variable: str, value) -> dict:
    """Probe one base; value is restricted to [0.15, 0.85] (no zero/one shortcut)."""
    if variable not in BASES:
        raise ValueError("variable invalida: %r" % (variable,))
    try:
        val = float(value)
    except (TypeError, ValueError):
        raise ValueError("value debe ser numerico")
    if not math.isfinite(val) or not (V22_VALUE_MIN <= val <= V22_VALUE_MAX):
        raise ValueError("value fuera de rango [%.2f, %.2f]" % (V22_VALUE_MIN, V22_VALUE_MAX))
    factors = {b: 0.5 for b in BASES}
    factors[variable] = val
    p = _p_v22(law, factors)
    return {"p": p, "emerged": bool(p >= 0.5), "variable": variable, "value": round(val, 6)}


class ProbeSessionV22:
    """Hardened Level-5 session: opaque token (no public base->token map), restricted
    probe values, strict 3-probe budget and per-probe information-gain tracking.

    `law` is private ground truth: {"hidden_base", "weight", "anchor"}; it is never
    placed in the prompt. The session starts with all 4 base hypotheses and filters
    them with exact likelihood checks after every valid probe.
    """

    def __init__(self, universe_id: str, law: dict, max_probes: int = MAX_PROBES,
                 alias: dict | None = None):
        if not isinstance(universe_id, str) or not universe_id:
            raise ValueError("universe_id invalido")
        hidden = law.get("hidden_base") if isinstance(law, dict) else None
        if hidden not in BASES:
            raise ValueError("law.hidden_base invalido")
        self.universe_id = universe_id
        self.law = {"hidden_base": hidden, "weight": round(float(law["weight"]), 3),
                    "anchor": round(float(law["anchor"]), 3)}
        self.hidden_base = hidden
        self.weight = self.law["weight"]
        self.anchor = self.law["anchor"]
        self.max_probes = int(max_probes)
        self.alias = dict(alias or {})
        self.calls: list[dict] = []
        self.candidates: list[str] = list(BASES)

    def predict_p(self, candidate: str, variable: str, value: float) -> float:
        factors = {b: 0.5 for b in BASES}
        factors[variable] = float(value)
        rules = hidden_rules_v22(candidate, self.weight, self.anchor)
        return round(float(mq.evaluate(rules, factors)["p"]), 6)

    def run(self, variable: str, value) -> dict:
        canonical = self.alias.get(variable, variable)
        if canonical not in BASES:
            return {"ok": False, "error": "variable_invalida",
                    "variables_permitidas": list(self.alias.keys()) or list(BASES)}
        if len(self.calls) >= self.max_probes:
            return {"ok": False, "error": "presupuesto_agotado",
                    "probes_used": len(self.calls), "probes_left": 0}
        try:
            val = float(value)
        except (TypeError, ValueError):
            return {"ok": False, "error": "value debe ser numerico"}
        if not math.isfinite(val) or not (V22_VALUE_MIN <= val <= V22_VALUE_MAX):
            return {"ok": False,
                    "error": "value fuera de rango [%.2f, %.2f]" % (V22_VALUE_MIN, V22_VALUE_MAX),
                    "probes_used": len(self.calls),
                    "probes_left": self.max_probes - len(self.calls)}
        obs = probe_observation_v22(self.law, canonical, val)
        before = list(self.candidates)
        # Observation is rounded to 6 decimals in the prompt; keep exact predicted p
        # matching within 2e-6 to filter hypotheses robustly.
        after = [c for c in before if abs(self.predict_p(c, canonical, val) - obs["p"]) <= 2e-6]
        if not after:
            after = before
        gain = math.log2(len(before) / len(after)) if len(after) else 0.0
        self.candidates = after
        call = {
            "variable": variable, "canonical_variable": canonical, "value": round(val, 6),
            "observation": obs, "candidates_before": before, "candidates_after": after,
            "info_gain_bits": round(gain, 6),
        }
        self.calls.append(call)
        return {
            "ok": True,
            "observation": {"p": obs["p"], "emerged": obs["emerged"]},
            "probes_used": len(self.calls),
            "probes_left": self.max_probes - len(self.calls),
            "candidates_left": len(after),
            "info_gain_bits": round(gain, 6),
        }


def _selftest_v22():
    law = {"hidden_base": "legitimidad", "weight": 0.8, "anchor": 1.6}
    assert verify_baseline_symmetric_v22(law)
    sess = ProbeSessionV22("opaque-deadbeef", law)
    bad = sess.run("estabilidad", 0.0)
    assert not bad["ok"] and "fuera de rango" in bad["error"]
    for b in BASES[:3]:
        assert sess.run(b, 0.25)["ok"]
    assert len(sess.calls) == 3 and sess.candidates == ["legitimidad"], (sess.calls, sess.candidates)
    # Fourth probe rejected; budget not bypassed by invalid probes.
    rej = sess.run("estabilidad", 0.3)
    assert not rej["ok"] and rej["error"] == "presupuesto_agotado"
    # Wrong-range probes do not consume budget.
    s2 = ProbeSessionV22("opaque-2", law)
    assert not s2.run("estabilidad", 0.0)["ok"]
    assert len(s2.calls) == 0
    assert s2.run("estabilidad", 0.25)["ok"] and len(s2.calls) == 1


def _selftest():
    assert verify_baseline_symmetric(), "las observaciones base deben ser simetricas"
    for base in BASES:
        tok = universe_token(base)
        assert resolve_token(tok) == base
        sess = ProbeSession(tok)
        # el baseline no distingue; tres sondas a 0 identifican la base
        found = None
        for b in BASES[:3]:
            r = sess.run(b, 0.0)
            assert r["ok"]
            if r["observation"]["p"] > 0:
                found = b
        if found is None:
            found = BASES[3]
        assert found == base, (found, base)
        r = sess.run(BASES[0], 0.5)
        assert not r["ok"] and r["error"] == "presupuesto_agotado"
    print("PROBE_UNIVERSE SELFTEST: PASS", {"bases": list(BASES), "max_probes": MAX_PROBES})


if __name__ == "__main__":
    _selftest()
