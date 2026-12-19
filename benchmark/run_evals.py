"""Evaluador multi-API con Canary anti-cheat (Pieza 6).

- Cliente HTTP stdlib (urllib.request), ThreadPoolExecutor(max_workers=2),
  backoff exponencial 1s, 2s, 4s, 8s ante HTTP 429, temperatura 0.0.
- Canary items (10% del split): permuta los nombres de variables respecto a
  los pesos matemáticos; si el modelo responde por heurística lingüística en
  vez de leer los valores, se marca heuristic_bias_flag=True.
- Este archivo NO llama a APIs externas por sí solo: requiere --run y keys
  aprobadas por el usuario. --selftest corre 100% offline.
"""
import argparse
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "causal_bench_v1.jsonl"

PROVIDERS = {
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions"),
}


def extract_answer(text, choices):
    """Extracción estricta: \\boxed{A}, JSON {"answer": "A"} o letra/nombre exacto."""
    if not text:
        return None
    m = re.search(r"\\boxed\{([^}]+)\}", text)
    if m:
        cand = m.group(1).strip()
    else:
        try:
            j = json.loads(text)
            cand = str(j.get("answer", "")).strip()
        except Exception:
            cand = text.strip()
    # aceptar letra A/B/C/D o texto de la opción
    cand_l = cand.lower()
    if len(cand) == 1 and cand.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        idx = ord(cand.upper()) - ord("A")
        if 0 <= idx < len(choices):
            # El llamador puede mapear letra a opción; aquí devolvemos la letra normalizada.
            return choices[idx]
    for c in choices:
        if cand_l == str(c).lower():
            return c
    # coincidencia como palabra/opción completa (no subcadena dentro de otra palabra)
    for c in sorted(choices, key=lambda x: -len(str(x))):
        opt = re.escape(str(c))
        if re.search(r"(?<![A-Za-z0-9_])" + opt + r"(?![A-Za-z0-9_])", cand, flags=re.I):
            return c
    return None


def make_canary_item(row, salt=0):
    """Crea una variante canary permutando nombres de variables vs sus pesos matemáticos.
    Devuelve None si el ítem no tiene >=3 factores o si la permutación no cambia la respuesta.
    """
    gt = row.get("ground_truth") or {}
    factors = {k: float(v) for k, v in (gt.get("factors") or {}).items()
               if isinstance(v, (int, float))}
    if len(factors) < 3:
        return None
    old_answer = row.get("answer")
    keys = sorted(factors)
    rnd = random.Random(int(row.get("sha256", "0")[:8], 16) ^ (salt + 1))
    for _ in range(12):
        perm = keys[:]
        rnd.shuffle(perm)
        # Renombramos: cada valor real se muestra con el nombre de otra variable.
        renamed = {new_k: factors[old_k] for old_k, new_k in zip(keys, perm)}
        best = max(renamed, key=renamed.get)
        if sum(1 for v in renamed.values() if v == renamed[best]) == 1 and best != old_answer:
            vals = ", ".join("%s=%.4f" % (k, renamed[k]) for k in sorted(renamed))
            prompt = (
                "CANARY: los nombres de los factores fueron permutados respecto a sus pesos matemáticos. "
                "Analiza los valores mostrados y responde solo el nombre con el mayor valor numérico. "
                "Valores: %s. Opciones: %s." % (vals, ", ".join(sorted(renamed)))
            )
            return {
                "id": row["id"] + "-canary",
                "prompt": prompt,
                "choices": sorted(renamed),
                "answer": best,
                "original_answer": old_answer,
                "factors": renamed,
                "heuristic_trap": old_answer,
            }
    return None


def build_canary_items(rows, fraction=0.10):
    rnd = random.Random(20261219)
    cand = [r for r in rows if int(r.get("tarea", 0)) == 1]
    k = max(1, int(len(cand) * fraction)) if cand else 0
    chosen = rnd.sample(cand, min(k, len(cand))) if k else []
    out = []
    for r in chosen:
        c = make_canary_item(r)
        if c:
            out.append(c)
    return out


def _http_post(url, payload, headers, timeout=60):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_provider(provider, model, prompt, max_retries=4):
    """Llamada real sólo si existe la API key en el entorno (acción externa aprobada)."""
    key_var, endpoint = PROVIDERS[provider]
    key = os.environ.get(key_var)
    if not key:
        raise RuntimeError("Falta %s; no se llama a %s" % (key_var, provider))
    if provider == "gemini":
        url = endpoint % model
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"temperature": 0.0}}
        headers = {"Content-Type": "application/json", "x-goog-api-key": key}
        extract = lambda j: (((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [{}])[0].get("text", "")
    else:
        url = endpoint
        payload = {"model": model, "temperature": 0.0,
                   "messages": [{"role": "user", "content": prompt}]}
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + key}
        if provider == "openrouter":
            headers["X-Title"] = "NEXUS CausalBench"
        extract = lambda j: (((j.get("choices") or [{}])[0].get("message") or {}).get("content", ""))
    delay = 1.0
    last = None
    for attempt in range(max_retries + 1):
        try:
            j = _http_post(url, payload, headers)
            return extract(j)
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429 and attempt < max_retries:
                time.sleep(delay)
                delay *= 2.0
                continue
            raise
        except Exception as e:
            last = e
            if attempt < max_retries:
                time.sleep(delay)
                delay *= 2.0
                continue
            raise
    raise last


def evaluate_items(items, call_fn):
    """Evalúa items con call_fn(prompt)->texto; call_fn puede ser mock offline."""
    def one(it):
        txt = call_fn(it["prompt"])
        got = extract_answer(txt, it["choices"])
        correct = (got == it["answer"])
        flag = False
        if it.get("heuristic_trap") is not None and it.get("canary"):
            # Si cae en la trampa lingüística (respuesta original) se marca sesgo heurístico.
            flag = (got == it["heuristic_trap"])
        return {"id": it.get("id"), "correct": bool(correct), "got": got,
                "answer": it["answer"], "canary": bool(it.get("canary")),
                "heuristic_bias_flag": bool(flag)}
    with ThreadPoolExecutor(max_workers=2) as ex:
        return list(ex.map(one, items))


def selftest():
    rows = []
    p = BENCH if BENCH.exists() else ROOT / "benchmark" / "tarea1_balanceado.jsonl"
    rows = [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    canaries = build_canary_items(rows, 0.10)
    assert canaries, "deben generarse canaries"
    # Mock: un modelo que responde por heurística (responde la respuesta original en canary)
    def heuristic(prompt):
        # si es canary devuelve la opción original que está en heuristic_trap? usamos mapa simple
        for c in canaries:
            if prompt == c["prompt"]:
                return json.dumps({"answer": c["heuristic_trap"], "reasoning": "lexical bias"})
        return "\\boxed{A}"
    res = evaluate_items([dict(c, canary=True) for c in canaries], heuristic)
    assert all(r["heuristic_bias_flag"] for r in res), res
    # Extracción de formatos estrictos
    assert extract_answer("\\boxed{B}", ["x", "y"]) == "y"
    assert extract_answer('{"answer": "x", "reasoning": "..."}', ["x", "y"]) == "x"
    print("[run_evals] selftest OK | canaries:", len(canaries),
          "| heuristic_bias_flags:", sum(r["heuristic_bias_flag"] for r in res))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--run", action="store_true", help="requiere keys y aprobación externa")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="gemini")
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--out", default=str(ROOT / "benchmark" / "eval_results.json"))
    a = ap.parse_args()
    if a.selftest or not a.run:
        return selftest()
    rows = [json.loads(l) for l in BENCH.read_text(encoding="utf-8").splitlines() if l.strip()]
    items = rows + [dict(c, canary=True) for c in build_canary_items(rows, 0.10)]
    res = evaluate_items(items, lambda p: call_provider(a.provider, a.model, p))
    Path(a.out).write_text(json.dumps({"provider": a.provider, "model": a.model,
                                        "results": res}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("evaluados:", len(res), "->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
