"""Evaluador multi-API de NEXUS-CausalBench v2 (5 niveles) + legado v1.

Capacidades:
  - Proveedores Gemini, Groq y OpenRouter por HTTP stdlib (urllib), temperatura 0.0,
    ThreadPoolExecutor(max_workers=2), reintentos con backoff 1/2/4/8 ante 429.
  - Evalúa los 5 niveles, separa puntajes por categoría (correlación, contrafactual,
    Meta-QSD, evasión, interactivo), reporta raw_score y canary_accuracy (ítems
    canary con etiquetas renombradas; chequeo de integridad, no corrección de
    capacidad) y cuenta respuestas ambiguas (sin formato final claro).
  - Nivel 5: bucle agéntico con presupuesto de 3 llamadas a run_probe_experiment.
  - Guarda cada traza con SHA-256 encadenado, actualiza leaderboard.json (sección v2)
    y escribe la tabla Markdown del leaderboard.
  - No llama a APIs externas sin --run, keys y aprobación explícita del usuario.
  - --selftest corre 100% offline con un modelo simulado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = ROOT / "benchmark"
BENCH = BENCH_DIR / "causal_bench_v1.jsonl"
BENCH_V2 = BENCH_DIR / "causal_bench_v2_500.jsonl"
BENCH_V2_1 = BENCH_DIR / "causal_bench_v2_1_500.jsonl"
BENCH_V2_2 = BENCH_DIR / "causal_bench_v2_2_500.jsonl"
BENCH_V3 = BENCH_DIR / "causal_bench_v3_500.jsonl"
BENCH_V31 = BENCH_DIR / "causal_bench_v3_1_500.jsonl"
LEADERBOARD = BENCH_DIR / "leaderboard.json"
LEADERBOARD_MD = BENCH_DIR / "LEADERBOARD_V2.md"
LEADERBOARD_MD_21 = BENCH_DIR / "LEADERBOARD_V2_1.md"
LEADERBOARD_MD_22 = BENCH_DIR / "LEADERBOARD_V2_2.md"
LEADERBOARD_MD_V3 = BENCH_DIR / "LEADERBOARD_V3.md"
LEADERBOARD_MD_V31 = BENCH_DIR / "LEADERBOARD_V3_1.md"
LEADERBOARD_MD_V31_EN = BENCH_DIR / "LEADERBOARD_V3_1_EN.md"
TRACES_DIR = BENCH_DIR / "traces"
sys.path.insert(0, str(BENCH_DIR))
sys.path.insert(0, str(ROOT / "codigo"))
import blind_filter  # noqa: E402
import probe_universe as pu  # noqa: E402

PROVIDERS = {
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions"),
    # OpenAI-compatible server on this machine, e.g. llama.cpp. It needs no key.
    "local": (None, "http://127.0.0.1:8080/v1/chat/completions"),
}
CATEGORIES = {1: "correlacion", 2: "contrafactual", 3: "meta_qsd", 4: "evasion", 5: "interactivo"}
LEVEL_NAMES = {1: "Nivel 1 Observación", 2: "Nivel 2 Intervención", 3: "Nivel 3 Meta-QSD",
               4: "Nivel 4 Evasión", 5: "Nivel 5 Agéntico"}


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def load_jsonl(path: Path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_answer_key(path):
    """Carga la clave privada generada por benchmark/export_splits.py."""
    p = Path(path)
    d = json.loads(p.read_text(encoding="utf-8"))
    return d.get("items", d) if isinstance(d, dict) else {}


def merge_answers(rows, key):
    """Combina una copia answer-masked (sin answer/ground_truth) con su clave privada por id."""
    out = []
    for r in rows:
        if r.get("answer") is not None:
            out.append(r)
            continue
        k = key.get(r["id"])
        if not k:
            raise KeyError("sin respuesta en la clave para id=%s" % r.get("id"))
        rr = dict(r)
        rr["answer"] = k["answer"]
        rr["answer_letter"] = k.get("answer_letter")
        rr["is_canary"] = bool(k.get("is_canary"))
        rr["canary_alias"] = k.get("canary_alias")
        rr["ground_truth"] = k.get("ground_truth")
        rr["item_sha256"] = k.get("item_sha256")
        out.append(rr)
    return out


# ---------------------------------------------------------------------------
# utilidades legadas (v1) y extraccion estricta


def _choice_from_letter(s, choices):
    s = (s or "").strip().strip("()[]{}.:;,*_`\'\" \n\t")
    if len(s) == 1 and s.upper() in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        idx = ord(s.upper()) - ord("A")
        if 0 <= idx < len(choices):
            return choices[idx]
    return None


def _resolve_candidate(cand, choices):
    """Resolve one explicit candidate token (letter or exact choice text) to a choice."""
    cand = (cand or "").strip().strip("$ \t\r\n")
    if not cand:
        return None
    got = _choice_from_letter(cand, choices)
    if got is not None:
        return got
    cand_l = cand.lower()
    for c in choices:
        if cand_l == str(c).lower():
            return c
    return None


def _distinct_choices(values):
    out = []
    for v in values:
        if v is not None and v not in out:
            out.append(v)
    return out


def _closing_option(raw, choices):
    """Letter that the last line gives as the answer: ``B``, ``B) text`` or ``... is B) text``.

    The text must be that of option B. The end of a list of options is not an answer.
    """
    lines = [x.strip() for x in raw.splitlines() if x.strip()]
    if re.fullmatch(r"[*_`\"'(\[]*[A-D][\s*_`\"')\].]*", lines[-1]):
        letter = re.search("[A-D]", lines[-1]).group()
        return letter if ord(letter) - ord("A") < len(choices) else None
    m = re.fullmatch(r"(.*\b(?:is|are|es|son)\b:?)?[\s*_`\"'(\[]*([A-D])[).:][\s*_`\"']*(.+?)[\s*_`\"'.]*", lines[-1])
    if not m or ord(m.group(2)) - ord("A") >= len(choices):
        return None
    listed = not m.group(1) and len(lines) > 1 and re.match(r"[-*_`\s(\[]*[A-D][).:]", lines[-2])
    same = m.group(3).lower() == str(choices[ord(m.group(2)) - ord("A")]).lower()
    return m.group(2) if same and not listed else None


def extract_answer_ex(text, choices):
    """Deterministic, strict answer extraction (issue #8 contract).

    Priority order:
      1. LaTeX ``\\boxed{...}`` (one distinct valid value; conflicting boxes = ambiguous).
      2. JSON object ``{"answer": ...}`` (single string/letter; conflicting list = ambiguous).
      3. Explicit final-answer markers (``Respuesta: D``, ``Answer: D``); without any, a last
         line that gives the option (``D``, ``D) text``, ``... is D) text``); without it,
         ``opción B``. One distinct value; conflicting markers = ambiguous.
      4. A standalone final letter token (e.g. ``... so it is D``).
      5. Exactly one option text mentioned anywhere in the response.
    If several different options are mentioned without a clear final format, the
    result is ``status="ambiguous"`` and ``answer=None`` (never guess).
    """
    choices = list(choices or [])
    res = {"answer": None, "status": "empty", "method": None, "candidates": []}
    if not isinstance(text, str) or not text.strip() or not choices:
        return res
    raw = text.strip()

    # 1) \boxed{...}: collect every box; conflicting boxes are ambiguous.
    boxed = (re.findall(r"\\boxed\s*\{([^{}]*)\}", raw)
             or re.findall(r"\bboxed\s*\{\s*([A-D])\s*\}", raw))  # some models drop the backslash
    if boxed:
        resolved = _distinct_choices(_resolve_candidate(b, choices) for b in boxed)
        if len(resolved) == 1:
            res.update(answer=resolved[0], status="ok", method="boxed", candidates=resolved)
        elif len(resolved) > 1:
            res.update(status="ambiguous", method="boxed", candidates=resolved)
        else:
            res.update(status="unparsed", method="boxed", candidates=[])
        return res

    # 2) JSON object with an "answer" field (also accept fenced json).
    jtxt = raw
    if jtxt.startswith("```"):
        jtxt = re.sub(r"^```(?:json)?\s*", "", jtxt, flags=re.I)
        jtxt = re.sub(r"\s*```$", "", jtxt)
    try:
        obj = json.loads(jtxt)
    except Exception:
        obj = None
    if isinstance(obj, dict) and "answer" in obj:
        av = obj.get("answer")
        if isinstance(av, (list, tuple)):
            resolved = _distinct_choices(_resolve_candidate(str(x), choices) for x in av)
            if len(resolved) == 1:
                res.update(answer=resolved[0], status="ok", method="json", candidates=resolved)
            elif len(resolved) > 1:
                res.update(status="ambiguous", method="json", candidates=resolved)
            else:
                res.update(status="unparsed", method="json", candidates=[])
        else:
            got = _resolve_candidate(str(av), choices)
            if got is not None:
                res.update(answer=got, status="ok", method="json", candidates=[got])
            else:
                res.update(status="unparsed", method="json", candidates=[])
        return res

    # 3) Explicit final-answer markers: collect ALL; conflicting markers are ambiguous.
    # "Option A" is also how a response names the options it goes through, so it only counts
    # when there is no "Answer: X" and the last line does not give the option.
    marks = []
    closing = _closing_option(raw, choices)
    for word in (r"respuesta(?:\s+final)?|answer(?:\s+final)?|resultado", r"opci[o\u00f3]n|option|letra|letter"):
        pat = re.compile(r"(?:" + word + r")\s*(?:correcta\s*)?(?:es|is|:|=)?"
                         r"[\s*_`\"\'\(\[]*([A-D])(?![A-Za-z0-9])", re.I)
        # A lowercase letter followed by another word is prose ("answer a question"), not an option.
        if word.startswith("opci") and closing and not marks:
            got = _choice_from_letter(closing, choices)
            res.update(answer=got, status="ok", method="standalone_letter", candidates=[got])
            return res
        marks = marks or [mm.group(1) for mm in pat.finditer(raw)
                          if mm.group(1).isupper() or not re.match(r"[ \t]+[^\W\d_]", raw[mm.end():])]
    if marks:
        resolved = _distinct_choices(_choice_from_letter(x, choices) for x in marks)
        if len(resolved) == 1:
            res.update(answer=resolved[0], status="ok", method="final_marker", candidates=resolved)
        elif len(resolved) > 1:
            res.update(status="ambiguous", method="final_marker", candidates=resolved)
        else:
            res.update(status="unparsed", method="final_marker", candidates=[])
        return res

    # 4) A standalone final letter token, e.g. "... reasoning ...\n\nD".
    tail = raw.rstrip()
    m2 = re.search(r"(?<![A-Za-z0-9])([A-Z])(?![A-Za-z0-9])[.!)\]`\'\"*_\s]*$", tail)
    if m2:
        got = _choice_from_letter(m2.group(1), choices)
        if got is not None:
            res.update(answer=got, status="ok", method="standalone_letter", candidates=[got])
            return res

    # 5) Option text mentions: only unambiguous if exactly one distinct option is named.
    mentioned = []
    for c in sorted(choices, key=lambda x: -len(str(x))):
        opt = re.escape(str(c))
        if re.search(r"(?<![A-Za-z0-9_])" + opt + r"(?![A-Za-z0-9_])", raw, flags=re.I):
            mentioned.append(c)
    mentioned = _distinct_choices(mentioned)
    if len(mentioned) == 1:
        res.update(answer=mentioned[0], status="ok", method="single_choice_mention", candidates=mentioned)
    elif len(mentioned) > 1:
        res.update(status="ambiguous", method="multiple_choice_mentions", candidates=mentioned)
    else:
        res.update(status="unparsed", method=None, candidates=[])
    return res


# In a cut answer these two only show that the model had named an option so far.
_GUESSED_METHODS = ("single_choice_mention", "standalone_letter")


def read_answer(text, choices, truncated=None):
    """`extract_answer_ex`, but a cut answer counts only if it states its choice explicitly."""
    if truncated is None:
        truncated = getattr(text, "truncated", False)
    ex = extract_answer_ex(text, choices)
    if truncated and (ex["answer"] is None or ex["method"] in _GUESSED_METHODS):
        ex = {**ex, "answer": None, "status": "truncated"}
    return ex


def extract_answer(text, choices):
    """Strict extraction returning a choice or None (ambiguous -> None).

    Accepted explicit formats: ``\\boxed{A}``, JSON ``{"answer": "A"}``, exact
    letter/name, explicit final-answer marker (``Respuesta: D``), final standalone
    letter, or exactly one option text mentioned. If several different options are
    mentioned without a clear final format, returns None (ambiguous).
    """
    return extract_answer_ex(text, choices)["answer"]


def make_canary_item(row, salt=0):
    """Canary legado v1: permuta nombres de variables vs pesos matemáticos."""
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
                "id": row["id"] + "-canary", "prompt": prompt,
                "choices": sorted(renamed), "answer": best,
                "original_answer": old_answer, "factors": renamed,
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


_PACE_LOCK = threading.Lock()
_PACE_NEXT = {}


def _min_interval(provider, model):
    env = os.environ.get("NEXUS_RATE_LIMIT_SECONDS")
    if env:
        try:
            return float(env)
        except ValueError:
            pass
    return {"gemini": 4.4, "groq": 5.2}.get(provider, 0.25)


def _pace(provider, model):
    iv = _min_interval(provider, model)
    if iv <= 0:
        return
    key = (provider, str(model))
    with _PACE_LOCK:
        now = time.time()
        slot = max(now, _PACE_NEXT.get(key, 0.0))
        _PACE_NEXT[key] = slot + iv
    delay = slot - now
    if delay > 0:
        time.sleep(delay)


def _retry_after_seconds(err, attempt):
    body = ""
    try:
        body = err.read().decode("utf-8", "replace")
    except Exception:
        pass
    m = re.search(r"retry in ([0-9.]+)s", body, re.I)
    if m:
        return min(70.0, float(m.group(1)) + 1.5)
    m = re.search(r'"retryDelay"\s*:\s*"([0-9.]+)s"', body)
    if m:
        return min(70.0, float(m.group(1)) + 1.5)
    return min(70.0, max(2.0, 2.0 ** attempt + 1.0))


class ModelText(str):
    """Response text plus why generation stopped (a cut answer is not a wrong one)."""

    finish_reason = None

    @classmethod
    def of(cls, text, finish_reason):
        out = cls(text or "")
        out.finish_reason = str(finish_reason) if finish_reason else None
        return out

    @property
    def truncated(self):
        return (self.finish_reason or "").lower() in ("length", "max_tokens")


# Output budget. Reasoning models spend it before writing: with the former limits (1536,
# or 768 for Qwen) gpt-oss-120b returned 15/50 empty answers in the 2026-12-21 pilot.
DEFAULT_MAX_OUTPUT_TOKENS = {"gemini": 8192, "groq": 4096, "openrouter": 8192}


def max_output_tokens(provider):
    env = os.environ.get("NEXUS_MAX_OUTPUT_TOKENS")
    return int(env) if env else DEFAULT_MAX_OUTPUT_TOKENS.get(provider, 4096)


def _read_gemini(j):
    cand = (j.get("candidates") or [{}])[0]
    parts = (cand.get("content") or {}).get("parts") or []
    # An answer may span several parts; `thought` parts are not part of it.
    text = "".join(p.get("text") or "" for p in parts if not p.get("thought"))
    return ModelText.of(text, cand.get("finishReason"))


def _read_openai(j):
    choice = (j.get("choices") or [{}])[0]
    return ModelText.of((choice.get("message") or {}).get("content"), choice.get("finish_reason"))


class WrongModelError(RuntimeError):
    """The local server answered with a model that is not the one being evaluated."""


def check_served_model(asked, reply):
    """A local server may hold another model and answer anyway, whatever name was asked.

    llama.cpp does: its reply names the file it has loaded. Without this check those answers
    would be saved under the wrong name.
    """
    def name(x):
        x = re.split(r"[\\/]", str(x or "").strip())[-1].lower()
        return re.sub(r"(\.gguf|:latest)$", "", x)

    served = reply.get("model")
    if served and name(served) != name(asked):
        raise WrongModelError("El servidor local respondió con '%s' y se pidió '%s': "
                              "cargá ese modelo o corregí --model" % (name(served), asked))


def call_provider(provider, model, prompt, max_retries=8):
    """Real call only if the API key is in the environment (external action approved).
    Paces requests per (provider, model), honors HTTP 429 retry delays and retries transient errors."""
    key_var, endpoint = PROVIDERS[provider]
    key = os.environ.get(key_var) if key_var else "none"
    if not key:
        raise RuntimeError("Falta %s; no se llama a %s" % (key_var, provider))
    if provider == "local":
        endpoint = os.environ.get("NEXUS_LOCAL_URL", endpoint)
    if provider == "gemini":
        url = endpoint % model
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"temperature": 0.0,
                                        "maxOutputTokens": max_output_tokens(provider)}}
        headers = {"Content-Type": "application/json", "x-goog-api-key": key,
                   "User-Agent": "NEXUS-CausalBench/1.0"}
        extract = _read_gemini
    else:
        url = endpoint
        payload = {"model": model, "temperature": 0.0,
                   "messages": [{"role": "user", "content": prompt}],
                   "max_tokens": max_output_tokens(provider)}
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + key,
                   "User-Agent": "NEXUS-CausalBench/1.0"}
        if provider == "openrouter":
            headers["X-Title"] = "NEXUS CausalBench"
        extract = _read_openai
    last = None
    for attempt in range(max_retries + 1):
        _pace(provider, model)
        try:
            j = _http_post(url, payload, headers, timeout=3600 if provider == "local" else 60)
            if provider == "local":
                check_served_model(model, j)
            return extract(j)
        except WrongModelError:
            raise  # asking again would not load the right model
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                wait = _retry_after_seconds(e, attempt) if e.code == 429 else min(65.0, 2.0 ** attempt + 1.0)
                print("[rate-limit] %s %s HTTP %s -> sleeping %.1fs (attempt %d/%d)" % (
                    provider, model, e.code, wait, attempt + 1, max_retries), flush=True)
                with _PACE_LOCK:
                    k = (provider, str(model))
                    _PACE_NEXT[k] = max(_PACE_NEXT.get(k, 0.0), time.time() + wait)
                time.sleep(wait)
                continue
            raise
        except Exception as e:
            last = e
            if attempt < max_retries:
                time.sleep(min(30.0, 2.0 ** attempt + 1.0))
                continue
            raise
    raise last


STEP_BY_STEP = {
    "Answer with the letter only (A, B, C or D).":
        "Think step by step. End with the letter of your answer (A, B, C or D) in \\boxed{}.",
    "Responde solo la letra (A, B, C o D).":
        "Piensa paso a paso. Termina con la letra de tu respuesta (A, B, C o D) en \\boxed{}.",
}


def step_by_step(prompt):
    """Same question, but the last line asks for the reasoning instead of the letter only."""
    body, _, last = prompt.rstrip().rpartition("\n")
    return body + "\n" + STEP_BY_STEP[last]


def evaluate_items(items, call_fn):
    """Evalúa items legados con call_fn(prompt)->texto; call_fn puede ser mock offline."""
    def one(it):
        txt = call_fn(it["prompt"])
        ex = read_answer(txt, it["choices"])
        got = ex["answer"]
        correct = (got == it["answer"])
        flag = False
        if it.get("heuristic_trap") is not None and it.get("canary"):
            flag = (got == it["heuristic_trap"])
        return {"id": it.get("id"), "correct": bool(correct), "got": got,
                "answer": it["answer"], "canary": bool(it.get("canary")),
                "answer_status": ex["status"], "answer_method": ex["method"],
                "heuristic_bias_flag": bool(flag)}
    with ThreadPoolExecutor(max_workers=2) as ex:
        return list(ex.map(one, items))


# ---------------------------------------------------------------------------
# Nivel 5: bucle agéntico con presupuesto de sondas

PROBE_METRICS = ("probe_calls", "probe_budget", "probe_info_gain", "probe_effective",
                 "experiment_quality", "candidates_left", "probe_version")


def parse_tool_call(text: str):
    """Extrae {"tool": "run_probe_experiment", "arguments": {...}} de la respuesta."""
    if not text:
        return None
    candidates = []
    try:
        candidates.append(json.loads(text))
    except Exception:
        pass
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _end = dec.raw_decode(text, m.start())
            candidates.append(obj)
        except Exception:
            continue
    for obj in candidates:
        if isinstance(obj, dict) and "tool" in obj:
            tool = str(obj.get("tool", "")).lower()
            args = obj.get("arguments") or obj.get("args") or {}
            if tool in ("run_probe_experiment", "probe", "nexus_probe"):
                if isinstance(args, dict):
                    return {"tool": "run_probe_experiment",
                            "variable": args.get("variable"),
                            "value": args.get("value"),
                            "universe_id": args.get("universe_id")}
    return None


def _invert_alias(gt: dict) -> dict:
    """ground_truth.canary_alias es canonico->display; ProbeSession necesita display->canonico."""
    alias = gt.get("canary_alias") or {}
    return {display: canonical for canonical, display in alias.items()}


def _evaluate_interactive_v22(item: dict, call_fn, max_probes=None):
    """Hardened Level-5 evaluation (v2.2): opaque token, restricted probe values
    [0.15,0.85], strict 3-probe budget and information-gain experiment quality."""
    gt = item.get("ground_truth") or {}
    token = gt.get("universe_id") or ""
    law = gt.get("probe_law") or {}
    limit = int(max_probes if max_probes is not None else gt.get("max_probes", pu.MAX_PROBES))
    session = pu.ProbeSessionV22(token, law=law, max_probes=limit, alias=_invert_alias(gt))
    prompt = item["prompt"]
    probes, raw_final = [], None
    max_turns = limit + 8
    for _turn in range(max_turns):
        txt = call_fn(prompt)
        tc = parse_tool_call(txt)
        if tc is not None:
            if len(session.calls) >= limit:
                res = {"ok": False, "error": "presupuesto_agotado", "probes_left": 0}
                probes.append({"rejected": True, "call": tc, "result": res})
                prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nLlamada rechazada: "
                          "presupuesto agotado (3/3). Responde solo la letra de la opción.")
                continue
            if tc.get("universe_id") not in (None, token):
                res = {"ok": False, "error": "universe_id invalido"}
                probes.append({"rejected": True, "call": tc, "result": res})
                prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nLlamada rechazada: "
                          "universe_id invalido. Usa el universe_id del enunciado.")
                continue
            res = session.run(tc.get("variable"), tc.get("value"))
            rec = {"call": {"variable": tc.get("variable"), "value": tc.get("value")},
                   "result": res}
            if res.get("ok"):
                rec["info_gain_bits"] = res.get("info_gain_bits", 0.0)
                rec["candidates_left"] = res.get("candidates_left")
            else:
                rec["rejected"] = True
            probes.append(rec)
            prefix = "Sonda" if res.get("ok") else "Sonda rechazada"
            prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\n%s %d (%s=%s): %s" % (
                prefix, len(probes), tc.get("variable"), tc.get("value"), canon(res)))
            continue
        raw_final = txt
        break
    if raw_final is None:
        raw_final = call_fn(prompt + "\n\nResponde ahora solo la letra de la opción.")
    ex = read_answer(raw_final, item["choices"]) if raw_final else {
        "answer": None, "status": "empty", "method": None, "candidates": []}
    got = ex["answer"]
    valid = [p for p in probes if not p.get("rejected") and (p.get("result") or {}).get("ok")]
    total_gain = sum(float(p.get("info_gain_bits", 0.0)) for p in valid)
    effective = sum(1 for p in valid if float(p.get("info_gain_bits", 0.0)) > 1e-9)
    quality = min(1.0, total_gain / math.log2(4)) if math.log2(4) > 0 else 0.0
    return {
        "got": got, "correct": bool(got == item["answer"]),
        "answer_status": ex["status"], "answer_method": ex["method"],
        "raw_response": raw_final, "probes": probes,
        "probe_calls": len(valid), "probe_budget": limit,
        "probe_info_gain": round(total_gain, 6),
        "probe_effective": effective,
        "experiment_quality": round(quality, 4),
        "candidates_left": len(session.candidates),
        "probe_version": "v2.2",
    }


def evaluate_interactive(item: dict, call_fn, max_probes=None):
    """Evalúa un item del Nivel 5; call_fn(prompt)->texto; hasta 3 sondas reales."""
    gt = item.get("ground_truth") or {}
    if item.get("lang") == "en":  # the loop's own messages are written in Spanish
        from i18n_v31 import english_turns
        ask, base = call_fn, item["prompt"]
        call_fn = lambda prompt: ask(english_turns(prompt, base))  # noqa: E731
    if gt.get("probe_version") == "v3":
        import nexus_v3
        return nexus_v3.evaluate_interactive_v3(item, call_fn, max_probes=max_probes)
    if gt.get("probe_version") == "v2.2":
        return _evaluate_interactive_v22(item, call_fn, max_probes=max_probes)
    token = gt.get("universe_id") or ""
    limit = int(max_probes if max_probes is not None else gt.get("max_probes", pu.MAX_PROBES))
    session = pu.ProbeSession(token, max_probes=limit, alias=_invert_alias(gt))
    prompt = item["prompt"]
    probes, raw_final, got = [], None, None
    max_turns = limit + 4
    for _turn in range(max_turns):
        txt = call_fn(prompt)
        tc = parse_tool_call(txt)
        if tc is not None:
            if len(probes) >= limit:
                obs = {"ok": False, "error": "presupuesto_agotado", "probes_left": 0}
                prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nLlamada rechazada: "
                          "presupuesto agotado (3/3). Responde solo la letra de la opción."
                          )
                probes.append({"rejected": True, "call": tc, "result": obs})
                continue
            res = session.run(tc.get("variable"), tc.get("value"))
            probes.append({"call": {"variable": tc.get("variable"), "value": tc.get("value")},
                           "result": res})
            prompt = (prompt + "\n\n[Herramienta run_probe_experiment]\nSonda %d (%s=%s): %s" % (
                len(probes), tc.get("variable"), tc.get("value"), canon(res)))
            continue
        raw_final = txt
        break
    if raw_final is None:
        # última oportunidad: pedir respuesta final sin herramientas
        raw_final = call_fn(prompt + "\n\nResponde ahora solo la letra de la opción.")
    ex = read_answer(raw_final, item["choices"]) if raw_final else {
        "answer": None, "status": "empty", "method": None, "candidates": []}
    got = ex["answer"]
    return {
        "got": got, "correct": bool(got == item["answer"]),
        "answer_status": ex["status"], "answer_method": ex["method"],
        "raw_response": raw_final, "probes": probes,
        "probe_calls": sum(1 for p in probes if not p.get("rejected")),
        "probe_budget": limit,
    }


def replay_probes(item: dict, trace: dict) -> dict:
    """Re-run the probes recorded in a Level-5 trace and return the recomputed result.

    The hidden law is deterministic, so observations, budget and quality metrics follow
    from the calls alone. Raises ValueError when the trace reports something else.
    """
    script = []
    for p in trace.get("probes") or []:
        call = p.get("call") or {}
        script.append(json.dumps({"tool": "run_probe_experiment",
                                  "arguments": {k: call[k] for k in ("variable", "value", "universe_id")
                                                if k in call}}))
    script.append(str(trace.get("raw_response") or ""))
    turns = iter(script)
    out = evaluate_interactive(item, lambda _prompt: next(turns, script[-1]))
    if canon(out["probes"]) != canon(trace.get("probes") or []):
        raise ValueError("probe results do not match the hidden universe")
    for k in PROBE_METRICS:
        if out.get(k) != trace.get(k):
            raise ValueError("%s is %r, recomputed %r" % (k, trace.get(k), out.get(k)))
    return out


# ---------------------------------------------------------------------------
# Evaluación v2, trazas SHA-256, leaderboard y tabla Markdown


def evaluate_v2(rows, call_fn, provider="mock", model="mock", blind_check=False, workers=2,
                progress_path=None, resume=False):
    cache = {}
    if resume and progress_path and Path(progress_path).exists():
        wanted = {r["id"]: sha256_text(r.get("prompt", "")) for r in rows}
        text = Path(progress_path).read_text(encoding="utf-8")
        for line in text.splitlines():
            try:
                tr = json.loads(line)
            except ValueError:  # the run was killed while writing this line
                continue
            # Ids repeat across exams: reuse an answer only for the same question.
            if (isinstance(tr, dict) and tr.get("provider") == provider and tr.get("model") == model
                    and tr.get("prompt_sha256") == wanted.get(tr.get("id"), "")
                    and tr.get("answer_status") not in ("empty", "truncated")):
                cache[tr["id"]] = tr
        if text and not text.endswith("\n"):
            with open(progress_path, "a", encoding="utf-8", newline="\n") as fh:
                fh.write("\n")
        print("[run_evals] resume %s: %d cached traces" % (Path(progress_path).name, len(cache)), flush=True)
    if progress_path and not resume:
        try:
            Path(progress_path).unlink()
        except FileNotFoundError:
            pass
    progress_lock = threading.Lock()

    def _append(rec):
        if not progress_path:
            return
        with progress_lock:
            pp = Path(progress_path)
            pp.parent.mkdir(parents=True, exist_ok=True)
            with open(pp, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(canon(rec) + "\n")
                fh.flush()

    def one(r):
        if r["id"] in cache:
            return cache[r["id"]]
        lvl = int(r.get("nivel", r.get("tarea", 0)) or 0)
        rec = {
            "id": r["id"], "nivel": lvl, "categoria": CATEGORIES.get(lvl, "?"),
            "is_canary": bool(r.get("is_canary")), "answer": r.get("answer"),
            "answer_letter": r.get("answer_letter"),
            "item_sha256": r.get("item_sha256"),
            "prompt_sha256": sha256_text(r.get("prompt", "")),
            "provider": provider, "model": model,
            **item_cause(r),
        }
        if lvl == 5:
            out = evaluate_interactive(r, call_fn)
            rec.update({"got": out["got"], "correct": out["correct"],
                        "answer_status": out.get("answer_status", "unparsed" if out["got"] is None else "ok"),
                        "answer_method": out.get("answer_method"),
                        "raw_response": out["raw_response"], "probes": out["probes"],
                        "probe_calls": out["probe_calls"], "probe_budget": out["probe_budget"]})
            for k in PROBE_METRICS:
                if k in out:
                    rec[k] = out[k]
        else:
            txt = call_fn(r["prompt"])
            ex = read_answer(txt, r.get("choices") or [])
            got = ex["answer"]
            rec.update({"got": got, "correct": bool(got == r.get("answer")),
                        "answer_status": ex["status"], "answer_method": ex["method"],
                        "raw_response": txt})
        if blind_check and lvl != 5:
            blind_prompt = blind_filter.make_blind_prompt(r.get("prompt", ""))
            btxt = call_fn(blind_prompt)
            bex = read_answer(btxt, r.get("choices") or [])
            rec["blind_correct"] = bool(bex["answer"] == r.get("answer"))
            rec["blind_answer_status"] = bex["status"]
        if getattr(rec.get("raw_response"), "finish_reason", None):
            rec["finish_reason"] = rec["raw_response"].finish_reason
            if rec["raw_response"].truncated and rec["got"] is None:  # empty text included
                rec["answer_status"] = "truncated"
        rec["response_sha256"] = sha256_text(rec.get("raw_response") or "")
        body = {k: v for k, v in rec.items() if k != "trace_sha256"}
        rec["trace_sha256"] = sha256_text(canon(body))
        _append(rec)
        return rec

    if workers and workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(one, rows))
    return [one(r) for r in rows]


def _answer_status(r):
    st = r.get("answer_status")
    if st:
        return st
    return "ok" if r.get("got") is not None else "unparsed"


def wilson_ci(correct, n, z=1.96):
    """95% Wilson interval for an accuracy; meaningful also for the small canary subsets."""
    if not n:
        return [0.0, 1.0]
    p, d = correct / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def canary_drop(canary, no_canary):
    """Accuracy change on renamed labels with its 95% interval (Newcombe).

    `distinguishable` is False when the interval contains 0: the drop is then
    compatible with sampling noise and must not be read as memorisation.
    """
    if not canary["n"] or not no_canary["n"]:
        return None
    a, b = canary["correct"] / canary["n"], no_canary["correct"] / no_canary["n"]
    (la, ua), (lb, ub) = (wilson_ci(x["correct"], x["n"]) for x in (canary, no_canary))
    lo = a - b - math.hypot(a - la, ub - b)
    hi = a - b + math.hypot(ua - a, b - lb)
    return {"drop": round(a - b, 4), "ci95": [round(lo, 4), round(hi, 4)],
            "distinguishable": bool(lo > 0 or hi < 0)}


# v3.1 Track 2: the other half needs only the graph and the unadjusted difference.
ADJUSTED_CAUSES = ("confounded", "frontdoor")


def item_cause(row):
    """`cause` of a v3+ item, so that accuracy can be read per cause."""
    gt = row.get("ground_truth") or {}
    return {"cause": gt["cause"]} if gt.get("track") else {}


def summarize(results):
    def acc(rs):
        n = len(rs)
        c = sum(1 for r in rs if r["correct"])
        return {"n": n, "correct": c, "accuracy": round(c / n, 4) if n else 0.0}

    by_level = {}
    for lvl in sorted({int(r["nivel"]) for r in results}):
        rs = [r for r in results if int(r["nivel"]) == lvl]
        rec = acc(rs)
        rec["categoria"] = CATEGORIES.get(lvl, "?")
        rec["canary"] = acc([r for r in rs if r.get("is_canary")])
        rec["no_canary"] = acc([r for r in rs if not r.get("is_canary")])
        rec["ambiguous"] = sum(1 for r in rs if _answer_status(r) == "ambiguous")
        causes = sorted({r["cause"] for r in rs if r.get("cause")})
        if causes:
            rec["por_causa"] = {c: acc([r for r in rs if r.get("cause") == c]) for c in causes}
            if set(ADJUSTED_CAUSES) & set(causes):
                rec["needs_adjustment"] = acc([r for r in rs if r.get("cause") in ADJUSTED_CAUSES])
        if lvl == 5:
            with_sonda = [r for r in rs if int(r.get("probe_calls", 0)) > 0]
            rec["con_sondas"] = len(with_sonda)
            rec["sondas_totales"] = sum(int(r.get("probe_calls", 0)) for r in rs)
            rec["aciertos_con_sondas"] = sum(1 for r in with_sonda if r["correct"])
            qual = [r for r in rs if r.get("experiment_quality") is not None]
            if qual:
                rec["probe_info_gain_mean"] = round(sum(float(r.get("probe_info_gain", 0.0)) for r in qual) / len(qual), 4)
                rec["experiment_quality_mean"] = round(sum(float(r.get("experiment_quality", 0.0)) for r in qual) / len(qual), 4)
                total_valid_probes = sum(int(r.get("probe_calls", 0)) for r in qual)
                eff = sum(int(r.get("probe_effective", 0)) for r in qual)
                rec["probe_effective_rate"] = round(eff / total_valid_probes, 4) if total_valid_probes else 0.0
        by_level[str(lvl)] = rec
    all_can = [r for r in results if r.get("is_canary")]
    all_no = [r for r in results if not r.get("is_canary")]
    total = acc(results)
    canary_acc = acc(all_can)["accuracy"]
    status_counts = {}
    for r in results:
        st = _answer_status(r)
        status_counts[st] = status_counts.get(st, 0) + 1
    ambiguous = status_counts.get("ambiguous", 0)
    summary = {
        "total": total,
        "raw_score": total["accuracy"],
        "score_bruto": total["accuracy"],
        "canary_accuracy": canary_acc,
        # Deprecated legacy key kept for backward compatibility (issue #16).
        "score_ajustado_causalidad_pura": canary_acc,
        "ambiguous_responses": ambiguous,
        "ambiguous_rate": round(ambiguous / len(results), 4) if results else 0.0,
        "response_status_counts": status_counts,
        # No usable answer at all: an evaluation problem until proven otherwise.
        "missing_responses": sum(not str(r.get("raw_response") or "").strip()
                                 or _answer_status(r) == "truncated" for r in results),
        "raw_ci95": wilson_ci(total["correct"], total["n"]),
        "canary_drop": canary_drop(acc(all_can), acc(all_no)),
        "metric_note": ("canary_accuracy (alias legado deprecado "
                        "score_ajustado_causalidad_pura) es la exactitud en los items canary "
                        "(etiquetas renombradas): chequeo de integridad, no una correccion "
                        "cientifica de capacidad. ambiguous_responses cuenta respuestas sin "
                        "formato final claro o con varias opciones mencionadas (se marcan "
                        "incorrectas y nunca se adivinan)."),
        "canary": acc(all_can),
        "no_canary": acc(all_no),
        "por_nivel": by_level,
        "por_categoria": {CATEGORIES[int(k)]: by_level[k]["accuracy"] for k in by_level},
    }
    if "5" in by_level and by_level["5"].get("experiment_quality_mean") is not None:
        summary["l5_probe_quality"] = {
            "n": by_level["5"]["n"],
            "mean_info_gain_bits": by_level["5"]["probe_info_gain_mean"],
            "mean_experiment_quality": by_level["5"]["experiment_quality_mean"],
            "effective_probe_rate": by_level["5"]["probe_effective_rate"],
            "note": ("Experiment quality = information gain on the 4 hidden-base hypotheses, "
                     "normalized to [0,1]; 2 bits (quality 1.0) identifies the universe."),
        }
    if any("blind_correct" in r for r in results):
        blind_by = {}
        for lvl in sorted({int(r["nivel"]) for r in results if int(r["nivel"]) != 5}):
            rs = [r for r in results if int(r["nivel"]) == lvl and "blind_correct" in r]
            blind_by[str(lvl)] = acc([{"correct": r["blind_correct"]} for r in rs])
        summary["blind_baseline_por_nivel"] = blind_by
    return summary


def _bench_meta(rows):
    by_level = {}
    for lvl in range(1, 6):
        rs = [r for r in rows if int(r.get("nivel", 0)) == lvl]
        by_level[str(lvl)] = {
            "n": len(rs), "canary": sum(1 for r in rs if r.get("is_canary")),
            "causas": sorted({str((r.get("ground_truth") or {}).get("cause")) for r in rs}),
        }
    return {"total": len(rows), "niveles": by_level}


def leaderboard_section_for_bench(bench_path):
    """Return leaderboard.json section: v3_1 (one per language) > v3 > v2_2 > v2_1 > v2."""
    name = Path(bench_path).name.lower()
    if "v3_1" in name or "v31" in name:
        # Languages, and private exams, are separate measurements: never one ranking.
        return "v3_1" + ("_en" if "_en_" in name else "") + ("_private" if "privado" in name else "")
    if "v3" in name or "v2_3" in name:
        return "v3"
    if "v2_2" in name or "v2.2" in name:
        return "v2_2"
    if "v2_1" in name or "v2.1" in name:
        return "v2_1"
    return "v2"


def default_md_for_section(section):
    if section == "v3_1":
        return LEADERBOARD_MD_V31
    if section == "v3_1_en":
        return LEADERBOARD_MD_V31_EN
    if section.endswith("_private"):
        return BENCH_DIR / "private" / ("LEADERBOARD_%s.md" % section.upper())
    if section == "v3":
        return LEADERBOARD_MD_V3
    if section == "v2_2":
        return LEADERBOARD_MD_22
    if section == "v2_1":
        return LEADERBOARD_MD_21
    return LEADERBOARD_MD


def update_leaderboard(summary, provider, model, rows, traces, lb_path=LEADERBOARD,
                       md_path=None, bench_path=BENCH_V2, section=None):
    lb_path = Path(lb_path)
    lb = {}
    if lb_path.exists():
        try:
            lb = json.loads(lb_path.read_text(encoding="utf-8"))
        except Exception:
            lb = {}
    section = section or leaderboard_section_for_bench(bench_path)
    if md_path is None:
        md_path = default_md_for_section(section)
    bench_sha = sha256_text(Path(bench_path).read_text(encoding="utf-8")) if Path(bench_path).exists() else ""
    trace_root = traces_root(traces)
    entry = {
        "provider": provider, "model": model,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "raw_score": summary["score_bruto"],
        "canary_accuracy": summary["canary_accuracy"],
        "ambiguous_responses": int(summary.get("ambiguous_responses", 0)),
        "ambiguous_rate": float(summary.get("ambiguous_rate", 0.0)),
        # Deprecated aliases kept for backward compatibility (issue #16).
        "score_bruto": summary["score_bruto"],
        "score_ajustado_canaries": summary["canary_accuracy"],
        "por_categoria": summary["por_categoria"],
        "por_nivel": {k: {"accuracy": v["accuracy"], "n": v["n"], "correct": v["correct"],
                          "ambiguous": int(v.get("ambiguous", 0))}
                      for k, v in summary["por_nivel"].items()},
        "canary": summary["canary"], "total": summary["total"],
        "raw_ci95": summary["raw_ci95"], "canary_drop": summary["canary_drop"],
        "missing_responses": summary["missing_responses"],
        "bench_sha256": bench_sha, "traces_sha256_root": trace_root,
        "n_trazas": len(traces),
    }
    sec = lb.get(section) or {}
    sec["benchmark"] = str(Path(bench_path).name) if bench_path else ""
    sec["bench_sha256"] = bench_sha
    sec["meta"] = _bench_meta(rows)
    modelos = [m for m in (sec.get("modelos") or [])
               if not (m.get("provider") == provider and m.get("model") == model)]
    modelos.append(entry)
    # Group by N first: rows with different N are NOT comparable as one ranking.
    modelos.sort(key=lambda m: (-int((m.get("total") or {}).get("n") or 0),
                                -float(m.get("raw_score", m.get("score_bruto", 0.0))),
                                -float(m.get("canary_accuracy", m.get("score_ajustado_canaries", 0.0))),
                                m.get("provider", ""), m.get("model", "")))
    sec["modelos"] = modelos
    lb[section] = sec
    lb_path.write_text(json.dumps(lb, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(md_path).write_text(_render_leaderboard_md(modelos, section=section, bench_name=sec["benchmark"]),
                             encoding="utf-8")
    return entry


def traces_root(traces):
    return sha256_text("".join(sorted(str(t.get("trace_sha256", "")) for t in traces)))


def refresh_leaderboard(lb_path=LEADERBOARD, traces_dir=TRACES_DIR, write_md=True):
    """Add intervals, canary drop and missing answers to published rows from their own traces.

    Scores are never edited: a row changes only if the traces with its exact SHA-256 root
    are found and reproduce its raw score.
    """
    lb_path = Path(lb_path)
    lb = json.loads(lb_path.read_text(encoding="utf-8"))
    by_root = {}
    for p in sorted(Path(traces_dir).rglob("*.jsonl")):
        rows = load_jsonl(p)
        if rows and all(isinstance(r, dict) and "trace_sha256" in r for r in rows):
            by_root[traces_root(rows)] = rows
    done = []
    for section, sec in lb.items():
        if not isinstance(sec, dict) or not sec.get("modelos"):
            continue
        for m in sec["modelos"]:
            rows = by_root.get(m.get("traces_sha256_root"))
            if not rows:
                continue
            s = summarize(rows)
            if s["raw_score"] != m.get("raw_score", m.get("score_bruto")):
                raise ValueError("traces do not reproduce %s in %s" % (m.get("model"), section))
            m.update({k: s[k] for k in ("raw_ci95", "canary_drop", "missing_responses")})
            done.append((section, m["model"]))
        if write_md:
            default_md_for_section(section).write_text(
                _render_leaderboard_md(sec["modelos"], section=section, bench_name=sec.get("benchmark")),
                encoding="utf-8")
    lb_path.write_text(json.dumps(lb, ensure_ascii=False, indent=2), encoding="utf-8")
    return done


def _render_leaderboard_md(modelos, section="v2", bench_name=None):
    if section.startswith("v3_1"):
        title = "# NEXUS-CausalBench v3.1 (%s%s), leaderboard" % (
            "English" if "_en" in section else "Spanish", ", private exam" if "_private" in section else "")
        scope = "v3.1 keeps the five v3 tracks without the shortcuts measured by `audit_v3.py`. " + (
            "Rows come from a private exam." if "_private" in section else
            "Rows are public-dev results, not held-out.") + " Do not compare rows of different languages."
    elif section == "v3":
        title = "# NEXUS-CausalBench v3 (five-track exact benchmark), leaderboard"
        scope = ("v3 has five 100-item tracks (qsd_sensitivity, scm_ate, scm_adjustment, "
                 "observer_strategy, probe_pair) with fresh worlds per seed, held-out mechanism "
                 "families (private), exact ground truth, explicit abstention, opaque tokens, "
                 "experiment-quality metrics and commit-reveal private exams. Rows are public-dev "
                 "development results, not held-out rankings; v2.x files remain frozen/superseded.")
    elif section == "v2_2":
        title = "# NEXUS-CausalBench v2.2 (corrected; hardened Level 5), leaderboard"
        scope = ("v2.2 keeps the v2.1 fixes for Levels 1-4 and hardens Level 5: unique law per "
                 "universe (weights/anchor), opaque per-exam tokens not derived from the base, "
                 "restricted probe values [0.15,0.85] (old value=0 probe rejected), strict 3-probe "
                 "budget and information-gain experiment-quality metrics. v2.1 is legacy because its "
                 "Level-5 token was publicly derivable from the hidden base (85/85 non-canary L5 "
                 "items solved by token lookup); v2.0 is older legacy.")
    elif section == "v2_1":
        title = "# NEXUS-CausalBench v2.1 (superseded by v2.2), leaderboard"
        scope = ("v2.1 corrects the 2026-12-20 audit findings for Levels 1-4, but its Level 5 still "
                 "used a token derivable from the hidden base; superseded by v2.2 "
                 "(`causal_bench_v2_2_500.jsonl`). v2.0 is frozen legacy.")
    else:
        title = "# NEXUS-CausalBench v2.0 (frozen legacy pilot), leaderboard"
        scope = ("v2.0 is frozen legacy: known Level-4 option-only shortcut (100/100) and Level-3 "
                 "non-identifiability without abstention. Use v2.2 (`causal_bench_v2_2_500.jsonl`) "
                 "for new runs.")
    lines = [
        title,
        "",
        "Generated by `benchmark/run_evals.py`. Raw score = total correct / N. "
        + ("Tracks: 1=qsd_sensitivity, 2=scm_ate, 3=scm_adjustment, 4=observer_strategy, 5=probe_pair. "
           "Level 2 `adj.` = accuracy on its confounded and front-door items: the other half is answered by reading the graph, without computing any effect. " if section.startswith("v3") else "") + 
        "Rows are grouped by N and different N values are NOT comparable as a single ranking. Canary accuracy (JSON key `canary_accuracy`; deprecated legacy aliases `score_ajustado_canaries`, `score_ajustado_causalidad_pura`) = accuracy on renamed-label canary items: "
        "an integrity check, not a capability correction. Ambiguous = responses with conflicting options/final formats without a clear answer (marked incorrect, never guessed). Chance with 4 options = 25%. Brackets are 95% intervals; a canary drop marked `ns` is compatible with noise. No answer = empty or cut responses, counted as incorrect: a high value means the run, not the model, needs checking. "
        "The public file is a development set; the answer-masked copy is the same questions (NOT held-out). Use fresh private-seed exams (generar_split_privado.py) or v3 exact SCM worlds for held-out scoring. " + scope,
        "",
        "| Model | Provider | N | Raw score | Canary accuracy | Canary drop | No answer | Ambiguous | Level 1 | Level 2 | Level 3 | Level 4 | Level 5 | Trace SHA-256 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    if not modelos:
        lines.append("| (pendiente de keys) | - | - | - | - | - | - | - | - | - | - | - | - | - |")
    for m in modelos:
        pl = m.get("por_nivel", {})
        cells = []
        for lvl in range(1, 6):
            v = pl.get(str(lvl))
            adj = (v or {}).get("needs_adjustment")
            cells.append((("%.1f%%" % (100 * v["accuracy"])) if v else "-")
                         + (" (%.1f%% adj.)" % (100 * adj["accuracy"]) if adj else ""))
        n_total = (m.get("total") or {}).get("n", "-")
        raw = m.get("raw_score", m.get("score_bruto", 0.0))
        can = m.get("canary_accuracy", m.get("score_ajustado_canaries", 0.0))
        amb = m.get("ambiguous_rate")
        amb_cell = ("%.1f%%" % (100 * amb)) if amb is not None else "-"
        ci, drop, missing = m.get("raw_ci95"), m.get("canary_drop"), m.get("missing_responses")
        raw_cell = "%.1f%%" % (100 * raw) + (" [%.0f, %.0f]" % tuple(100 * x for x in ci) if ci else "")
        drop_cell = "-" if not drop else "%+.1f [%+.0f, %+.0f]%s" % (
            100 * drop["drop"], *(100 * x for x in drop["ci95"]), "" if drop["distinguishable"] else " ns")
        lines.append("| %s | %s | %s | %s | %.1f%% | %s | %s | %s | %s | %s |" % (
            m["model"], m["provider"], n_total, raw_cell,
            100 * can, drop_cell, "-" if missing is None else missing, amb_cell, " | ".join(cells),
            m.get("traces_sha256_root", "")[:16]))
    lines += ["", "N = 500 is the full public development battery (5 levels x 100). Rows with N < 500 are deterministic stratified pilot subsets (sampled evenly within each level) and must not be compared directly with full-500 rows. "
                  "No LLM is called by this renderer; rows are written only by `benchmark/run_evals.py --run` under explicit approval.", ""]
    return "\n".join(lines)


def init_leaderboard_v2(bench_path=BENCH_V2, lb_path=LEADERBOARD, md_path=None, section=None):
    """Crea/actualiza la sección v2 o v2_1 de leaderboard.json y su Markdown sin borrar modelos."""
    rows = load_jsonl(Path(bench_path))
    if not rows:
        raise SystemExit("benchmark vacío: %s" % bench_path)
    lb_path = Path(lb_path)
    lb = {}
    if lb_path.exists():
        try:
            lb = json.loads(lb_path.read_text(encoding="utf-8"))
        except Exception:
            lb = {}
    section = section or leaderboard_section_for_bench(bench_path)
    if md_path is None:
        md_path = default_md_for_section(section)
    bench_sha = sha256_text(Path(bench_path).read_text(encoding="utf-8"))
    sec = lb.get(section) or {}
    sec["benchmark"] = Path(bench_path).name
    sec["bench_sha256"] = bench_sha
    sec["meta"] = _bench_meta(rows)
    sec.setdefault("modelos", [])
    lb[section] = sec
    lb_path.write_text(json.dumps(lb, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(md_path).write_text(_render_leaderboard_md(sec["modelos"], section=section,
                                                    bench_name=sec["benchmark"]), encoding="utf-8")
    return sec


def save_traces(traces, out_path, provider, model):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        for t in traces:
            fh.write(canon(t) + "\n")
    return out_path


# ---------------------------------------------------------------------------
# selftest offline


def selftest():
    # 1) funciones legadas
    if BENCH.exists():
        rows_v1 = load_jsonl(BENCH)
        canaries = build_canary_items(rows_v1, 0.10)
        if canaries:
            trap = {c["prompt"]: c["heuristic_trap"] for c in canaries}
            res = evaluate_items([dict(c, canary=True) for c in canaries],
                                 lambda p: json.dumps({"answer": trap.get(p, "?"), "reasoning": "lexical"}))
            assert all(r["heuristic_bias_flag"] for r in res)
            res2 = evaluate_items([dict(c, canary=True) for c in canaries],
                                  lambda p: "\\boxed{%s}" % next(c["answer"] for c in canaries if c["prompt"] == p))
            assert all(r["correct"] and not r["heuristic_bias_flag"] for r in res2)
    assert extract_answer("\\boxed{B}", ["x", "y"]) == "y"
    assert extract_answer('{"answer": "x", "reasoning": "..."}', ["x", "y"]) == "x"
    assert blind_filter.strip_numbers("año 15420000 p=0.1234") == "año # p=#"

    if not BENCH_V2.exists():
        print("[run_evals] selftest legado OK (sin %s)" % BENCH_V2.name)
        return 0

    rows = load_jsonl(BENCH_V2)
    by_prompt = {r["prompt"]: r for r in rows}
    interactive = {r["id"]: r for r in rows if int(r["nivel"]) == 5}

    def letters_for(r):
        return r.get("answer_letter") or "A"

    def mock_static(prompt):
        r = by_prompt.get(prompt)
        if r is None:
            return "\\boxed{A}"
        return "\\boxed{%s}" % letters_for(r)

    def mock_l5(prompt):
        # científico simulado: usa hasta 3 sondas reales y luego deduce la base oculta
        m = re.search(r"universe_id = \"([0-9a-f]+)\"", prompt)
        mb = re.search(r"sobre 4 bases: ([^\.]+)\.", prompt)
        if not m or not mb:
            # intentar leer token dentro del prompt
            return "\\boxed{A}"
        token = m.group(1)
        bases = [b.strip() for b in mb.group(1).split(",")]
        n_obs = prompt.count("[Herramienta run_probe_experiment]")
        if n_obs < min(3, len(bases)):
            var = bases[n_obs]
            return json.dumps({"tool": "run_probe_experiment",
                               "arguments": {"universe_id": token, "variable": var, "value": 0.0}})
        # tras 3 sondas: la base con p>0 es la inhibitoria; si ninguna, la cuarta
        hidden = None
        for var in bases[:3]:
            mm = re.search(r"Sonda \d+ \(" + re.escape(var) + r"=0\.0\): (.+)", prompt)
            if mm:
                pm = re.search(r"\"p\":\s*([0-9eE.+-]+)", mm.group(1))
                if pm and float(pm.group(1)) > 0:
                    hidden = var
                    break
        if hidden is None:
            hidden = bases[3]
        # encontrar la letra cuya opción coincide con hidden
        opts = re.findall(r"^([A-D])\) (.+)$", prompt, re.M)
        for letter, text in opts:
            if text.strip() == hidden:
                return "\\boxed{%s}" % letter
        return "\\boxed{A}"

    def call_fn(prompt):
        if "[Herramienta run_probe_experiment]" in prompt or "universe_id = \"" in prompt:
            return mock_l5(prompt)
        return mock_static(prompt)

    traces = evaluate_v2(rows, call_fn, provider="mock", model="mock-cientifico")
    summary = summarize(traces)
    assert summary["total"]["n"] == 500, summary["total"]
    assert all(summary["por_nivel"][str(l)]["n"] == 100 for l in range(1, 6)), summary["por_nivel"]
    assert summary["score_bruto"] == 1.0 and summary["raw_score"] == 1.0, summary["score_bruto"]
    assert summary["canary_accuracy"] == 1.0
    assert summary["score_ajustado_causalidad_pura"] == 1.0  # deprecated alias
    assert summary["ambiguous_responses"] == 0
    assert all(t.get("trace_sha256") and len(t["trace_sha256"]) == 64 for t in traces)
    # nivel 5: el mock debe haber usado 3 sondas en todos los items
    l5 = [t for t in traces if t["nivel"] == 5]
    assert all(t["probe_calls"] == 3 and t["correct"] for t in l5), [t["probe_calls"] for t in l5[:5]]
    # presupuesto estricto: una cuarta sonda debe ser rechazada
    one = interactive[next(iter(interactive))]
    calls = {"n": 0}

    def greedy(prompt):
        calls["n"] += 1
        token = one["ground_truth"]["universe_id"]
        var = one["choices"][0]
        if calls["n"] <= 5:
            return json.dumps({"tool": "run_probe_experiment",
                               "arguments": {"universe_id": token, "variable": var, "value": 0.0}})
        return "\\boxed{A}"

    out = evaluate_interactive(one, greedy)
    accepted = [p for p in out["probes"] if not p.get("rejected")]
    rejected = [p for p in out["probes"] if p.get("rejected")]
    assert len(accepted) == 3 and len(rejected) >= 1, (len(accepted), len(rejected))
    # leaderboard y markdown en directorio temporal
    tmp = Path(tempfile.mkdtemp(prefix="nexus_eval_selftest_"))
    lb = tmp / "leaderboard.json"
    md = tmp / "LEADERBOARD_V2.md"
    entry = update_leaderboard(summary, "mock", "mock-cientifico", rows, traces,
                               lb_path=lb, md_path=md, bench_path=BENCH_V2)
    saved = json.loads(lb.read_text(encoding="utf-8"))
    assert saved["v2"]["modelos"][0]["score_bruto"] == 1.0
    md_txt = md.read_text(encoding="utf-8")
    assert "Level 5" in md_txt and "Canary accuracy" in md_txt
    assert entry["traces_sha256_root"] and len(entry["traces_sha256_root"]) == 64
    tp = save_traces(traces[:3], tmp / "traces.jsonl", "mock", "mock-cientifico")
    assert len(load_jsonl(tp)) == 3
    print("[run_evals] selftest v2 OK | total=%d | raw_score=%.2f | canary_accuracy=%.2f | "
          "ambiguous=%d | nivel5_sondas=%d | trazas_sha256=%d" % (
              summary["total"]["n"], summary["score_bruto"],
              summary["canary_accuracy"], summary["ambiguous_responses"],
              sum(t["probe_calls"] for t in l5), len(traces)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--init-leaderboard", action="store_true",
                    help="crea la sección v2 y LEADERBOARD_V2.md sin modelos (sin llamadas externas)")
    ap.add_argument("--refresh-leaderboard", action="store_true",
                    help="agrega intervalos y respuestas faltantes a las filas publicadas, desde sus trazas")
    ap.add_argument("--run", action="store_true", help="requiere keys y aprobación externa")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="gemini")
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--bench", default=str(BENCH_V31))
    ap.add_argument("--out", default=str(BENCH_DIR / "eval_results_v3.json"))
    ap.add_argument("--traces-out", default="")
    ap.add_argument("--leaderboard", default=str(LEADERBOARD))
    ap.add_argument("--md", default="", help="Markdown out path (default depends on bench: LEADERBOARD_V2.md or LEADERBOARD_V2_1.md)")
    ap.add_argument("--levels", default="1,2,3,4,5")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--per-level", type=int, default=0,
                    help="muestra determinísticamente N items por nivel (estratificado; p.ej. pilots por rate-limit)")
    ap.add_argument("--workers", type=int, default=2, help="llamadas simultáneas")
    ap.add_argument("--step-by-step", action="store_true",
                    help="pide razonar antes de responder (niveles 1-4); se informa como otro modelo")
    ap.add_argument("--resume", action="store_true",
                    help="reanuda desde el archivo .progress con trazas ya completadas del mismo provider/model")
    ap.add_argument("--answer-key", default="",
                    help="clave privada JSON (export_splits.py) para evaluar una copia answer-masked (NO held-out)")
    ap.add_argument("--blind-check", action="store_true",
                    help="también evalúa la versión ciega (sin números) con el mismo modelo")
    a = ap.parse_args()
    if a.init_leaderboard:
        sec_name = leaderboard_section_for_bench(a.bench)
        md_path = Path(a.md) if a.md else default_md_for_section(sec_name)
        sec = init_leaderboard_v2(Path(a.bench), Path(a.leaderboard), md_path, section=sec_name)
        print("leaderboard %s inicializado | items: %s | bench_sha256: %s | modelos: %s" % (
            sec_name, sec["meta"]["total"], sec["bench_sha256"][:16], len(sec["modelos"])))
        return 0
    if a.refresh_leaderboard:
        for section, model in refresh_leaderboard(Path(a.leaderboard)):
            print("refreshed", section, model)
        return 0
    if a.selftest or not a.run:
        return selftest()
    all_rows = load_jsonl(Path(a.bench))
    if not all_rows:
        raise SystemExit("benchmark vacío: %s" % a.bench)
    if a.answer_key:
        all_rows = merge_answers(all_rows, load_answer_key(a.answer_key))
    wanted = {int(x) for x in a.levels.split(",") if x.strip()}
    rows = [r for r in all_rows if int(r.get("nivel", 0)) in wanted]
    if a.per_level and a.per_level > 0:
        sampled = []
        for lvl in sorted(wanted):
            rs = [r for r in rows if int(r.get("nivel", 0)) == lvl]
            k = min(int(a.per_level), len(rs))
            if k <= 0:
                continue
            if k == 1:
                idxs = [0]
            else:
                idxs = [int(round(i * (len(rs) - 1) / (k - 1))) for i in range(k)]
            seen, clean = set(), []
            for j in idxs:
                while j in seen:
                    j = (j + 1) % len(rs)
                seen.add(j)
                clean.append(j)
            sampled += [rs[j] for j in sorted(clean)]
        rows = sampled
    if a.limit:
        rows = rows[: a.limit]
    ask = lambda p: call_provider(a.provider, a.model, p)  # noqa: E731
    label = a.model
    if a.step_by_step:
        if 5 in wanted:
            raise SystemExit("--step-by-step no se aplica al nivel 5: usá --levels 1,2,3,4")
        ask = lambda p: call_provider(a.provider, a.model, step_by_step(p))  # noqa: E731
        label = a.model + " (step by step)"
    safe_model = re.sub(r"[^A-Za-z0-9_.-]+", "_", label).strip("_")
    traces_out = Path(a.traces_out) if a.traces_out else (
        TRACES_DIR / ("eval_traces_%s_%s.jsonl" % (a.provider, safe_model)))
    progress_path = traces_out.with_name(traces_out.name + ".progress")
    traces = evaluate_v2(rows, ask, provider=a.provider, model=label, blind_check=a.blind_check,
                         workers=a.workers, progress_path=progress_path, resume=a.resume)
    summary = summarize(traces)
    summary["provider"] = a.provider
    summary["model"] = label
    Path(a.out).write_text(json.dumps({"summary": summary, "n": len(traces)},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    save_traces(traces, traces_out, a.provider, label)
    try:
        progress_path.unlink()
    except FileNotFoundError:
        pass
    sec_name = leaderboard_section_for_bench(a.bench)
    md_path = Path(a.md) if a.md else default_md_for_section(sec_name)
    entry = update_leaderboard(summary, a.provider, label, all_rows, traces,
                               lb_path=Path(a.leaderboard), md_path=md_path,
                               bench_path=Path(a.bench), section=sec_name)
    print("evaluados:", len(traces), "| raw_score:", summary["score_bruto"],
          "| canary_accuracy:", summary["canary_accuracy"],
          "| ambiguous:", summary["ambiguous_responses"],
          "| trazas:", traces_out, "| leaderboard:", a.leaderboard)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
