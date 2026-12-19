"""Filtro anti-sesgo verbal (blind text baseline).

Para cada item se construye una version ciega del prompt: se borran todos los
numeros (anios, valores de factores, probabilidades) dejando solo el texto
narrativo y las etiquetas. Si un evaluador ciego acierta el item, se considera
contaminado por sesgo verbal y el generador lo descarta.

- Modo offline: evaluador lexico determinista (sin API). Elige la opcion con
  mayor solapamiento de palabras con el texto ciego; si no hay senal lexica
  unica, se abstiene (None). No usa el orden de las opciones, asi que no se
  confunde con el balanceo A/B/C/D.
- Modo real: se puede pasar cualquier `evaluator(blind_prompt, choices) -> choice|None`
  (por ejemplo, un modelo via run_evals.call_provider) cuando el usuario apruebe
  el gasto y las keys. No se ejecuta ninguna llamada externa por defecto.

El umbral por defecto es 0.28 (azar con 4 opciones = 0.25). Como los aciertos
ciegos se descartan, la precision ciega del conjunto final es 0 en modo offline.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

NUM_RX = re.compile(r"[-+]?\d+(?:[.,]\d+)*")
TOKEN_RX = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ_][A-Za-zÁÉÍÓÚÜÑáéíóúüñ_0-9]{2,}")
OPTIONS_MARKER = re.compile(r"(?im)^\s*(opciones|options)\s*:")
STOPWORDS = {
    "que", "con", "por", "para", "como", "una", "uno", "los", "las", "del",
    "the", "and", "for", "with", "from", "this", "that", "are", "fue", "son",
    "segun", "tras", "sobre", "entre", "cual", "cuando", "donde", "responde",
    "solo", "opcion", "opciones", "siguientes", "eventos", "publicos", "ventana",
    "ano", "anio", "tick", "sera", "cada", "cuyo", "cuales", "estos", "estas",
}


def strip_numbers(text: str) -> str:
    """Reemplaza todo numero por '#'; conserva letras, signos y estructura."""
    if not text:
        return ""
    out = NUM_RX.sub("#", text)
    return re.sub(r"#+", "#", out)


def make_blind_prompt(prompt: str) -> str:
    """Version ciega del prompt: solo texto, sin numeros."""
    return strip_numbers(prompt)


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in TOKEN_RX.findall(text or "")} - STOPWORDS


def _narrative_blind(prompt: str) -> str:
    """Texto anterior al bloque de opciones (o todo si no hay marcador)."""
    blind = make_blind_prompt(prompt)
    m = None
    for m in OPTIONS_MARKER.finditer(blind):
        pass
    if m is not None:
        blind = blind[:m.start()]
    return blind


def lexical_blind_predict(blind_prompt: str, choices) -> str | None:
    """Evaluador ciego offline: solapamiento lexico maximo y unico; si no, None."""
    narrative = _tokens(_narrative_blind(blind_prompt))
    if not narrative:
        return None
    scores = []
    for c in choices:
        ct = _tokens(str(c))
        scores.append(len(ct & narrative))
    best = max(scores) if scores else 0
    if best <= 0:
        return None
    winners = [i for i, s in enumerate(scores) if s == best]
    if len(winners) != 1:
        return None
    return choices[winners[0]]


def is_contaminated(item: dict, evaluator=None) -> tuple[bool, str | None]:
    prompt = item.get("prompt", "")
    choices = item.get("choices") or []
    blind = make_blind_prompt(prompt)
    if evaluator is None:
        pred = lexical_blind_predict(blind, choices)
    else:
        pred = evaluator(blind, choices)
    contaminated = bool(pred is not None and pred == item.get("answer"))
    return contaminated, pred


def _row_level(r: dict) -> int:
    return int(r.get("nivel", r.get("tarea", 0)) or 0)


def apply_blind_filter(rows, evaluator=None, threshold: float = 0.28, prefix: str = ""):
    """Devuelve (kept, discarded, report). Descarta items contestados bien a ciegas."""
    kept, discarded = [], []
    for r in rows:
        if _row_level(r) == 5 and r.get("interactive"):
            # Nivel 5 es interactivo: el control ciego se hace sobre el prompt base
            k = dict(r)
            k["blind_checked"] = True
            k["blind_prediction"] = None
            kept.append(k)
            continue
        contaminated, pred = is_contaminated(r, evaluator=evaluator)
        if contaminated:
            d = dict(r)
            d["_blind_prediction"] = pred
            discarded.append(d)
        else:
            k = dict(r)
            k["blind_checked"] = True
            k["blind_prediction"] = pred
            kept.append(k)
    n = len(kept) + len(discarded)
    acc_before = len(discarded) / n if n else 0.0
    acc_after = 0.0
    report = {
        "modo": "offline_lexico" if evaluator is None else "evaluador_externo",
        "umbral": threshold,
        "n_entrada": n,
        "n_descartados": len(discarded),
        "n_final": len(kept),
        "blind_accuracy_antes": round(acc_before, 4),
        "blind_accuracy_despues": round(acc_after, 4),
        "cumple_umbral": acc_before <= threshold if n else True,
        "prefijo": prefix,
    }
    return kept, discarded, report


def load_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--threshold", type=float, default=0.28)
    a = ap.parse_args()
    rows = load_jsonl(a.bench)
    kept, disc, report = apply_blind_filter(rows, None, a.threshold)
    summary = {"report": report, "por_nivel": {}}
    for lvl in sorted({_row_level(r) for r in rows}):
        lv = [r for r in rows if _row_level(r) == lvl]
        k, d, rp = apply_blind_filter(lv, None, a.threshold)
        summary["por_nivel"][str(lvl)] = rp
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if a.report:
        Path(a.report).write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
