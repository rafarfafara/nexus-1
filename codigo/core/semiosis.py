"""
Semiosis: señales, tradición, institución e innovación — Fenotipo V2.

La cultura son patrones estabilizados por qsd, transmitidos con copia
imperfecta mediante un rng forkeado. No supone lenguaje humano ni individuos.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib
from core.qsd_pressure import pressure, report_dict, clamp


def pattern(content: dict, kind: str = "senal") -> dict:
    """Crea un patrón con identidad determinista."""
    h = hashlib.sha256(repr((kind, sorted(content.items()))).encode("utf-8")).hexdigest()[:16]
    return {"id": h, "kind": kind, "content": dict(content), "copias": 0, "edad": 0}


def transmit(pat: dict, rng, salt: str = "") -> tuple[dict, dict]:
    """Copia con deriva. `rng` debe venir de fork(salt=...)."""
    new = dict(pat)
    new["content"] = dict(pat["content"])
    changed = []
    for key in sorted(new["content"]):
        val = new["content"][key]
        if isinstance(val, (int, float)) and getattr(rng, "chance", lambda p: False)(0.15):
            step = getattr(rng, "uniform", lambda a, b: a)(-0.05, 0.05)
            new["content"][key] = round(float(val) + step, 6)
            changed.append(key)
    new["copias"] = pat.get("copias", 0) + 1
    new["id"] = hashlib.sha256(
        repr((new["kind"], sorted(new["content"].items()))).encode("utf-8")).hexdigest()[:16]
    return new, {"salt": salt, "cambios": changed}


def persistence(pat: dict, generations: int, theta: float = 0.6) -> dict:
    """¿Es tradición? Persistencia = copias / generaciones posibles."""
    p = clamp(pat.get("copias", 0) / max(1, generations))
    return pressure(0.75, {"copias": p, "edad": clamp(1.0 - pat.get("edad", 0) / 100.0)},
                    composition="and", state=None) if p >= theta else {
        "emerged": False, "p": p, "factors": {"copias": p}}


def institution(pat: dict, enforcement: float) -> dict:
    """Institución = patrón con mecanismo de enforcement (qsd propio)."""
    return pressure(0.72, {"enforcement": clamp(enforcement),
                           "persistencia": clamp(pat.get("copias", 0) / 10.0)},
                    composition="and")


def innovation(pat: dict, previous: dict | None, threshold: float = 0.25) -> dict:
    """Novelty = distancia del contenido respecto al patrón anterior."""
    if previous is None:
        return {"emerged": True, "p": 1.0, "novelty": 1.0,
                "factors": {"novelty": 1.0}, "composition": "and"}
    keys = set(pat["content"]) | set(previous["content"])
    diff = 0.0
    for k in keys:
        a = pat["content"].get(k, 0.0)
        b = previous["content"].get(k, 0.0)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            diff += abs(float(a) - float(b))
        elif a != b:
            diff += 1.0
    novelty = clamp(diff / max(1, len(keys)))
    rep = pressure(0.70, {"novelty": novelty}, composition="and")
    rep["novelty"] = round(novelty, 6)
    return rep
