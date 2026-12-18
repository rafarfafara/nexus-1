"""Traductores narrativos EXTERNOS — NUNCA se ejecutan dentro del motor.

El motor determinista (Rust/Python) sólo produce vectores, grafos y ecuaciones
numéricas. Este módulo lee el archivo `institutions.json` exportado y construye:
  - un brief estructurado para un LLM externo (puede pegarlo en cualquier chat
    o API, fuera de la simulación), o
  - una traducción local determinista por plantilla (sin LLM ni red).

No importa nada de `codigo/` ni de la API de ningún proveedor. No hace
peticiones HTTP. La reproducibilidad de la simulación no depende de este
archivo: si usted borra `narrative/`, el motor sigue siendo byte-idéntico.
"""
from __future__ import annotations

import argparse
import json
import sys

PRIMITIVES = {
    "politica": ("concentracion_decision", "velocidad_respuesta", "costo_coercion",
                 "dependencia_algoritmica", "memoria_colectiva"),
    "economia": ("concentracion_asignacion", "velocidad_ajuste", "costo_transaccion",
                 "dependencia_algoritmica", "memoria_contable"),
    "ia": ("autonomia", "alineamiento", "opacidad", "dependencia_memoria",
           "capacidad_colectiva"),
}
ROLE_DISPLAY = {
    "humano": "humano", "archivo": "archivo", "agente_autonomo": "agente autónomo",
    "consenso": "consenso", "autonomo": "autónomo",
}

LEGIBLE = {
    "concentracion_decision": "concentración de la decisión",
    "velocidad_respuesta": "velocidad de respuesta",
    "costo_coercion": "costo de coerción",
    "dependencia_algoritmica": "dependencia algorítmica",
    "memoria_colectiva": "capacidad de memoria colectiva",
    "concentracion_asignacion": "concentración de la asignación",
    "velocidad_ajuste": "velocidad de ajuste",
    "costo_transaccion": "costo de transacción",
    "memoria_contable": "memoria contable",
    "autonomia": "autonomía",
    "alineamiento": "alineamiento",
    "opacidad": "opacidad",
    "dependencia_memoria": "dependencia de memoria",
    "capacidad_colectiva": "capacidad colectiva",
}


def _level(v: float) -> str:
    if v < 0.34:
        return "bajo"
    if v < 0.67:
        return "medio"
    return "alto"


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def extract_civ(data: dict, civ_id: int) -> dict:
    """Acepta institutions.json o un registro individual ya extraído."""
    if "vector" in data and "hash" in data:
        return data
    inst = (data.get("institutions") or {}).get(str(civ_id)) or \
        (data.get("institutions") or {}).get(civ_id)
    mq = (data.get("meta_qsd") or {}).get(str(civ_id)) or \
        (data.get("meta_qsd") or {}).get(civ_id)
    if inst is None and mq is None:
        raise KeyError(f"civilización {civ_id} no encontrada en institutions.json")
    out = {}
    if inst:
        out.update(inst)
    if mq:
        out["meta_qsd"] = mq
    return out


def build_brief(record: dict) -> dict:
    """Brief determinista para un LLM externo (no llama a ningún LLM)."""
    vec = record.get("vector") or {}
    graph = record.get("graph") or []
    lines = []
    for dom, keys in PRIMITIVES.items():
        vals = vec.get(dom, {})
        for k in keys:
            if k in vals:
                lines.append(f"- {dom}.{k} ({LEGIBLE.get(k, k)}): {float(vals[k]):.3f}")
    edges = [f"{a} -> {b}" for a, b in graph]
    history = record.get("history") or []
    mq = record.get("meta_qsd") or {}
    return {
        "instrucciones": (
            "Traduzca la estructura matemática a lenguaje humano en español. "
            "Describa sólo propiedades estructurales presentes en los datos; no "
            "invente nombres de gobiernos ni presuponga historia humana. No es un "
            "pronóstico: es una simulación. No agregue cifras que no aparezcan."
        ),
        "civ_id": record.get("civ_id"),
        "hash_estructural": record.get("hash"),
        "vector": lines,
        "grafo_aristas": edges,
        "historial_cambios": [
            {"year": h.get("year"), "op": h.get("op"), "novel": h.get("novel"),
             "leap": h.get("leap"), "before": h.get("before_hash"),
             "after": h.get("after_hash")}
            for h in history[-20:]
        ],
        "ecuacion_social": mq.get("equation") or mq.get("last_report", {}).get("equation"),
        "ultimo_reporte_meta_qsd": mq.get("last_report"),
        "novedad_estructural": bool(record.get("novel_count", 0) > 0 or
                                    any(h.get("novel") for h in history)),
    }


def template_translate(record: dict) -> str:
    """Traducción local determinista, sin LLM ni red (fallback honesto)."""
    vec = record.get("vector") or {}
    graph = record.get("graph") or []
    parts = [f"Estructura institucional {record.get('hash', '?')} "
             f"(civilización {record.get('civ_id', '?')}; simulación, no pronóstico)."]
    for dom, keys in PRIMITIVES.items():
        vals = vec.get(dom, {})
        if not vals:
            continue
        desc = ", ".join(
            f"{LEGIBLE.get(k, k)} {_level(float(vals[k]))} ({float(vals[k]):.2f})"
            for k in keys if k in vals
        )
        parts.append(f"{dom.capitalize()}: {desc}.")
    deciders = sorted({a for a, b in graph if a.startswith("decision:")})
    if deciders:
        parts.append("Roles que deciden en el grafo: " + ", ".join(
            ROLE_DISPLAY.get(d.split(":", 1)[1], d.split(":", 1)[1].replace("_", " "))
            for d in deciders) + ".")
    non_human = sorted({b for a, b in graph
                        if b in ("decision:archivo", "decision:agente_autonomo",
                                 "decision:consenso")})
    if non_human:
        parts.append("La decisión incorpora nodos no humanos: " + ", ".join(
            ROLE_DISPLAY.get(n.split(":", 1)[1], n.split(":", 1)[1].replace("_", " "))
            for n in non_human) + ".")
    hist = record.get("history") or []
    if hist:
        last = hist[-1]
        parts.append(f"Último cambio estructural en el año {last.get('year')} "
                     f"({last.get('op')}); novedad estructural: "
                     f"{'sí' if last.get('novel') else 'no'}.")
    mq = record.get("meta_qsd") or {}
    eq = mq.get("equation") or (mq.get("last_report") or {}).get("equation")
    if eq:
        parts.append(f"Ecuación social vigente: {eq}.")
    return " ".join(parts)


def translate_with_llm(record: dict, llm_call=None) -> str:
    """Traducción con un LLM EXTERNO inyectado.

    `llm_call` es un callable(prompt:str)->str que el usuario provee fuera del
    motor (CLI, chat manual, API propia). Este módulo no trae red ni claves.
    """
    if llm_call is None:
        raise RuntimeError(
            "Traductor LLM externo no configurado. Use --mode brief para obtener "
            "el prompt y pegarlo en un LLM, o --mode template para la traducción local."
        )
    prompt = json.dumps(build_brief(record), ensure_ascii=False, indent=2)
    out = llm_call(prompt)
    if not isinstance(out, str):
        raise TypeError("llm_call debe devolver str")
    return out


def main():
    ap = argparse.ArgumentParser(description="Traductor narrativo externo (no es parte del motor)")
    ap.add_argument("institutions_json")
    ap.add_argument("--civ-id", type=int, required=True)
    ap.add_argument("--mode", choices=("brief", "template"), default="template")
    a = ap.parse_args()
    data = load(a.institutions_json)
    rec = extract_civ(data, a.civ_id)
    if a.mode == "brief":
        print(json.dumps(build_brief(rec), ensure_ascii=False, indent=2))
    else:
        print(template_translate(rec))


if __name__ == "__main__":
    main()
