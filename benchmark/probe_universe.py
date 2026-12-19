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

import hashlib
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
