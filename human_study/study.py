"""Human baseline: build a self-contained exam page, and score the answers that people send back.

  python human_study/study.py build --out DIR [--forms 3] [--per-track 5] [--lang en] [--seed N]
  python human_study/study.py score --key DIR/key.json ANSWERS.json [ANSWERS.json ...] [--json report.json]

`build` writes one HTML page per form and key.json. Give the pages to the participants, never the key.
A page works without a network and sends nothing: at the end the participant saves one file and
sends it back by hand. Questions come from a new private exam, Tracks 1 to 4. See PROTOCOL.md.
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import math
import random
import secrets
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import nexus_v31 as v31  # noqa: E402
from run_evals import wilson_ci  # noqa: E402

TEXT = {
    "en": {"title": "Causal reasoning study", "intro": "There are %d questions. You may use paper, a calculator and the notes in your head, but no AI, no search and no other person. "
           "The page measures the time per question. Nothing is sent: at the end you save a file and send it yourself. You can stop whenever you want.",
           "code": "Participant code (the one you were given, not your name)", "level": "Your training in causal inference",
           "levels": ["none", "one course", "I use it in my work", "I do research on it"], "start": "Start", "next": "Next", "sure": "How sure are you? (25 = guessing, 100 = certain)",
           "why": "One line on how you solved it (optional)", "save": "Save my answers", "end": "Finished. Save the file and send it to the organiser.", "of": "Question %a of %b"},
    "es": {"title": "Estudio de razonamiento causal", "intro": "Son %d preguntas. Podés usar papel y calculadora, pero no IA, ni buscadores, ni la ayuda de otra persona. "
           "La página mide el tiempo de cada pregunta. No se envía nada: al final guardás un archivo y lo mandás vos. Podés dejar cuando quieras.",
           "code": "Código de participante (el que te dieron, no tu nombre)", "level": "Tu formación en inferencia causal",
           "levels": ["ninguna", "un curso", "la uso en mi trabajo", "investigo sobre el tema"], "start": "Empezar", "next": "Siguiente", "sure": "¿Qué tan seguro estás? (25 = al azar, 100 = certeza)",
           "why": "Una línea sobre cómo la resolviste (opcional)", "save": "Guardar mis respuestas", "end": "Listo. Guardá el archivo y mandáselo a quien organiza.", "of": "Pregunta %a de %b"}}

PAGE = """<!DOCTYPE html>
<html lang="%(lang)s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s</title>
<style>
body{font:17px/1.55 system-ui,sans-serif;max-width:46rem;margin:0 auto;padding:1.5rem 1rem 4rem;color:#1a1a1a;background:#fff}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;margin:1rem 0}
label{display:block;margin:.8rem 0}.opt{border:1px solid #767676;border-radius:6px;padding:.6rem .8rem;margin:.5rem 0;cursor:pointer;overflow-wrap:anywhere}
.opt:has(input:checked){border-color:#0b57d0;background:#e8f0fe}input[type=text],select{font:inherit;width:100%%;box-sizing:border-box;padding:.5rem;margin-top:.3rem}
button{font:inherit;padding:.6rem 1.4rem;border:0;border-radius:6px;background:#0b57d0;color:#fff;cursor:pointer}button:disabled{background:#767676;cursor:default}
:focus-visible{outline:3px solid #0b57d0;outline-offset:2px}[hidden]{display:none}
</style></head><body><h1>%(title)s</h1>
<main id="intro"><p>%(intro)s</p><label>%(code)s<input type="text" id="code" autocomplete="off"></label><label>%(level)s<select id="level">%(levels)s</select></label>
<button id="start">%(start)s</button></main>
<main id="quiz" hidden><h2 id="count" tabindex="-1"></h2><pre id="text"></pre><div id="opts" role="radiogroup"></div>
<label>%(sure)s: <output id="pct">50</output><input type="range" id="sure" min="25" max="100" step="5" value="50" style="width:100%%"></label>
<label>%(why)s<input type="text" id="why" autocomplete="off"></label><button id="next" disabled>%(next)s</button></main>
<main id="end" hidden><p>%(end)s</p><button id="save">%(save)s</button></main>
<script>
const D=%(data)s,$=i=>document.getElementById(i),A=[];let n=0,t0=0;
const show=i=>['intro','quiz','end'].forEach(k=>$(k).hidden=k!==i);
function ask(){const q=D.items[n];$('count').textContent=D.of.replace('%%a',n+1).replace('%%b',D.items.length);$('text').textContent=q.text;
 $('opts').replaceChildren(...q.choices.map((c,i)=>{const l=document.createElement('label'),r=document.createElement('input');l.className='opt';r.type='radio';r.name='o';r.value=i;
 r.onchange=()=>$('next').disabled=false;l.append(r,' '+'ABCD'[i]+') '+c);return l}));$('next').disabled=true;$('sure').value=50;$('pct').value=50;$('why').value='';show('quiz');$('count').focus();scrollTo(0,0);t0=performance.now()}
$('start').onclick=ask;$('sure').oninput=()=>$('pct').value=$('sure').value;
$('next').onclick=()=>{const o=document.querySelector('input[name=o]:checked');A.push({id:D.items[n].id,choice:+o.value,sure:+$('sure').value,seconds:Math.round((performance.now()-t0)/1000),why:$('why').value});
 if(++n<D.items.length)ask();else show('end')};
$('save').onclick=()=>{const b=new Blob([JSON.stringify({form:D.form,code:$('code').value.trim(),level:$('level').selectedIndex,answers:A},null,1)],{type:'application/json'}),a=document.createElement('a');
 a.href=URL.createObjectURL(b);a.download='answers_'+(($('code').value.trim()||'x').replace(/[^\\w-]/g,''))+'.json';a.click()};
</script></body></html>
"""


def build(out, forms, per_track, lang, seed):
    rng = random.Random(seed)
    rows, t = [r for r in v31.build_benchmark(seed, split="private", lang=lang) if r["nivel"] <= 4 and not r["is_canary"]], TEXT[lang]
    key = {"seed": str(seed), "lang": lang, "answers": {}, "tracks": {}, "items": {}}
    out.mkdir(parents=True, exist_ok=True)
    pools = {}
    for track in (1, 2, 3, 4):  # each form takes the same number of items of every answer category, as far as it divides
        causes = collections.defaultdict(list)
        for r in rows:
            if r["nivel"] == track:
                causes[r["ground_truth"]["cause"]].append(r)
        for v in causes.values():
            rng.shuffle(v)
        pools[track] = [r for group in zip(*causes.values()) for r in rng.sample(group, len(group))]
    for f in range(forms):
        items = [r for track in pools for r in pools[track][f * per_track:(f + 1) * per_track]]
        rng.shuffle(items)
        marker = "\nOptions:" if lang == "en" else "\nOpciones:"
        data = {"form": f + 1, "of": t["of"], "items": []}
        for i, r in enumerate(items):  # the page names no track and no original identifier
            name = "f%dq%02d" % (f + 1, i + 1)
            data["items"].append({"id": name, "text": r["prompt"].split(marker)[0], "choices": r["choices"]})
            key["answers"][name], key["tracks"][name], key["items"][name] = r["choices"].index(r["answer"]), r["nivel"], r["id"]
        fields = {k: html.escape(v) for k, v in t.items() if isinstance(v, str)}
        page = PAGE % {**fields, "lang": lang, "intro": html.escape(t["intro"] % len(items)), "levels": "".join("<option>%s</option>" % html.escape(x) for x in t["levels"]),
                       "data": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")}
        (out / ("form_%d.html" % (f + 1))).write_text(page, encoding="utf-8")
    (out / "key.json").write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
    return forms * per_track * 4


def t_quantile(df, level=0.975):
    """Quantile of Student's t, from its density with Simpson's rule and bisection. No scipy needed."""
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)

    def below(x, steps=2000):
        h = x / steps
        area = sum((1 if i in (0, steps) else 4 if i % 2 else 2) * (1 + (i * h) ** 2 / df) ** (-(df + 1) / 2) for i in range(steps + 1))
        return 0.5 + c * area * h / 3

    lo, hi = 0.0, 100.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if below(mid) < level else (lo, mid)
    return lo


def score(key, sheets):
    people, by_track, seconds, by_level = [], collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    calibration = collections.defaultdict(list)
    for s in sheets:
        right = [a["choice"] == key["answers"][a["id"]] for a in s["answers"]]
        people.append({"code": s["code"], "level": s["level"], "right": sum(right), "of": len(right), "minutes": round(sum(a["seconds"] for a in s["answers"]) / 60, 1)})
        for a, ok in zip(s["answers"], right):
            by_track[key["tracks"][a["id"]]].append(ok)
            seconds[key["tracks"][a["id"]]].append(a["seconds"])
            by_level[s["level"]].append(ok)
            calibration[a["sure"] // 25 * 25].append(ok)
    cell = lambda v: {"right": sum(v), "of": len(v), "accuracy": round(sum(v) / len(v), 4), "ci95": [round(x, 4) for x in wilson_ci(sum(v), len(v))[:2]]}  # noqa: E731
    shares = [p["right"] / p["of"] for p in people]
    n, half = len(shares), None
    if n > 1:
        half = t_quantile(n - 1) * statistics.stdev(shares) / math.sqrt(n)
    mean = statistics.mean(shares)
    return {"people": people, "mean of people": round(mean, 4), "mean of people, 95% t interval": [round(max(0, mean - half), 4), round(min(1, mean + half), 4)] if half is not None else None, "spread between people": round(statistics.stdev(shares), 4) if len(shares) > 1 else None,
            "by track": {"T%d" % t: {**cell(v), "median seconds": statistics.median(seconds[t])} for t, v in sorted(by_track.items())},
            "by training": {TEXT["en"]["levels"][k]: cell(v) for k, v in sorted(by_level.items())}, "right when this sure": {str(k): cell(v) for k, v in sorted(calibration.items())}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--forms", type=int, default=3)
    b.add_argument("--per-track", type=int, default=5)
    b.add_argument("--lang", choices=list(TEXT), default="en")
    b.add_argument("--seed", type=int)
    s = sub.add_parser("score")
    s.add_argument("--key", type=Path, required=True)
    s.add_argument("sheets", type=Path, nargs="+")
    s.add_argument("--json", type=Path)
    a = ap.parse_args()
    if a.do == "build":
        print(build(a.out, a.forms, a.per_track, a.lang, a.seed or secrets.randbits(256)), "questions in", a.forms, "forms. Keep key.json private.")
    else:
        res = score(json.loads(a.key.read_text(encoding="utf-8")), [json.loads(p.read_text(encoding="utf-8")) for p in a.sheets])
        print(json.dumps(res, indent=1))
        if a.json:
            a.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
