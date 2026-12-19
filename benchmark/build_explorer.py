"""Genera docs/index.html autocontenido (Pieza 7) con datos reales embebidos."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sample_tasks(bench_path, per_task=3):
    rows = [json.loads(l) for l in Path(bench_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for t in (1, 2, 3, 4):
        out.extend([r for r in rows if int(r.get("tarea", 0)) == t][:per_task])
    return out


def build(args):
    rows = sample_tasks(args.bench)
    lb = json.loads(Path(args.leaderboard).read_text(encoding="utf-8"))
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta and Path(args.meta).exists() else []
    avoid = json.loads(Path(args.avoid).read_text(encoding="utf-8")) if args.avoid and Path(args.avoid).exists() else {}
    svg_speed = Path(args.speed_svg).read_text(encoding="utf-8") if Path(args.speed_svg).exists() else ""
    svg_lb = Path(args.lb_svg).read_text(encoding="utf-8") if Path(args.lb_svg).exists() else ""
    data = {"samples": rows, "leaderboard": lb, "meta_mutations": meta, "avoid": avoid,
            "svg_speed": svg_speed, "svg_leaderboard": svg_lb}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NEXUS-1 · Causal Playground</title>
<style>
:root{--bg:#0b1020;--panel:#111a2e;--fg:#e6edf7;--mut:#93a4c3;--acc:#4fd1c5;--acc2:#f6ad55;--line:#24304a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;line-height:1.45}
header{padding:22px 28px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between}
h1{font-size:20px;margin:0}small{color:var(--mut)}
nav{display:flex;gap:8px;padding:14px 28px;border-bottom:1px solid var(--line);flex-wrap:wrap}
button{background:var(--panel);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:9px 14px;cursor:pointer;font-family:inherit;font-size:13px}
button:hover{border-color:var(--acc)}button.active{background:var(--acc);color:#04110f;font-weight:700}
main{padding:24px 28px;max-width:1180px;margin:0 auto}section{display:none}section.active{display:block}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:8px;text-align:left}th{color:var(--acc);cursor:pointer}
pre{white-space:pre-wrap;word-break:break-word;background:#0a1324;padding:10px;border-radius:6px;border:1px solid var(--line);font-size:12px;max-height:220px;overflow:auto}
.q{font-size:13px}.choices{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.choice{background:#0a1324;border:1px solid var(--line);border-radius:6px;padding:7px 10px;cursor:pointer;font-size:12px}
.choice.ok{border-color:var(--acc);background:#10322e}.choice.bad{border-color:#e57373;background:#331a1a}
svg{max-width:100%;height:auto}.row{display:flex;gap:16px;flex-wrap:wrap}.pill{display:inline-block;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--mut);font-size:11px}
.inputbar{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 18px}
</style></head><body>
<header><div><h1>NEXUS-1 · Causal Playground</h1><small>Determinismo bit a bit · CausalDAG + Meta-QSD + AI Safety</small></div><div id="stats"></div></header>
<nav><button id="t1" class="active" onclick="tab('v1',this)">1 · Leaderboard &amp; Causal Gap</button>
<button id="t2" onclick="tab('v2',this)">2 · Interactive Causal Playground</button>
<button id="t3" onclick="tab('v3',this)">3 · Meta-QSD &amp; AI Safety Lab</button></nav>
<main>
<section id="v1" class="active"><div class="card"><h2>Leaderboard local</h2><table id="lbtab"><thead><tr><th onclick="sortLb(0)">sistema</th><th onclick="sortLb(1)">accuracy</th><th onclick="sortLb(2)">fuente</th></tr></thead><tbody></tbody></table>
<p><small>Los modelos frontera no se evaluaron: sin créditos aprobados. Los SVG son generados por benchmark/render_svg_charts.py.</small></p></div>
<div class="grid" style="margin-top:16px"><div class="card">""" + svg_speed + """</div><div class="card">""" + svg_lb + """</div></div>
<div class="card" style="margin-top:16px"><h2>Muestra real de NEXUS-CausalBench (12 preguntas, 3 por tarea)</h2><div id="sampleList"></div></div></section>
<section id="v2"><div class="card"><div class="inputbar"><select id="qsel" onchange="loadQ()"></select><span class="pill" id="qmeta"></span></div>
<div class="q" id="qprompt"></div><div class="choices" id="qchoices"></div>
<button onclick="inspectGT()">Inspect Ground Truth</button> <span id="qverdict"></span>
<div id="gtbox" class="card" style="margin-top:14px;display:none"></div></div></section>
<section id="v3"><div class="grid"><div class="card"><h2>Meta-QSD · seed 123</h2><div id="metaTimeline"></div></div>
<div class="card"><h2>AI Safety · seed 8080</h2><div id="avoidTimeline"></div><pre id="avoidSummary"></pre></div></div></section>
</main>
<script id="nexus-data" type="application/json">__PAYLOAD__</script>
<script>
const D=JSON.parse(document.getElementById('nexus-data').textContent);
document.getElementById('stats').innerHTML='<span class="pill">preguntas embebidas: '+D.samples.length+'</span> <span class="pill">hash flag OFF: 88a6519a</span> <span class="pill">Rust 271.6x RNG</span>';
let lbRows=(D.leaderboard.baselines_locales||[]).map(r=>[r.sistema,Number(r.accuracy).toFixed(4),r.fuente]);
function renderLb(){document.querySelector('#lbtab tbody').innerHTML=lbRows.map(r=>'<tr><td>'+r[0]+'</td><td>'+r[1]+'</td><td>'+r[2]+'</td></tr>').join('')}
let lbDir=1;function sortLb(c){lbRows.sort((a,b)=>c===1?lbDir*(Number(a[c])-Number(b[c])):lbDir*a[c].localeCompare(b[c]));lbDir*=-1;renderLb()}
renderLb();
function esc(s){return String(s).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]))}
document.getElementById('sampleList').innerHTML=D.samples.map(r=>'<details style="margin:8px 0"><summary><span class="pill">T'+r.tarea+'</span> <b>'+esc(r.answer)+'</b> · '+r.id+'</summary><pre>'+esc(r.prompt)+'</pre></details>').join('');
function tab(id,btn){document.querySelectorAll('section').forEach(s=>s.classList.toggle('active',s.id===id));document.querySelectorAll('nav button').forEach(b=>b.classList.remove('active'));btn.classList.add('active')}
const sel=document.getElementById('qsel');D.samples.forEach((r,i)=>{const o=document.createElement('option');o.value=i;o.textContent='T'+r.tarea+' · '+r.year+' · '+r.id;sel.appendChild(o)});
let current=0,answered=null;
function loadQ(){current=Number(sel.value);answered=null;const r=D.samples[current];document.getElementById('qmeta').textContent='T'+r.tarea+' · seed '+r.seed+' · '+r.year;document.getElementById('qprompt').textContent=r.prompt;document.getElementById('qverdict').textContent='';document.getElementById('gtbox').style.display='none';document.getElementById('qchoices').innerHTML=r.choices.map((c,i)=>'<div class="choice" onclick="pick(\\''+String(c).replace(/'/g,"\\\\'")+'\\',this)">'+esc(c)+'</div>').join('')}
function pick(c,el){if(answered!==null)return;answered=c;const r=D.samples[current];document.querySelectorAll('#qchoices .choice').forEach(e=>{const t=e.textContent;if(t===r.answer)e.classList.add('ok');else if(t===c)e.classList.add('bad')});document.getElementById('qverdict').textContent=c===r.answer?'✓ correcto':'✗ incorrecto (respuesta: '+r.answer+')'}
function inspectGT(){const r=D.samples[current];const gt=r.ground_truth||{};const box=document.getElementById('gtbox');box.style.display='block';
const factors=gt.factors||gt.subset_factors||gt.factores_semanticos||{};const entries=Object.entries(factors).filter(([k,v])=>typeof v==='number').sort((a,b)=>b[1]-a[1]);
let svg='';if(entries.length){const max=Math.max(...entries.map(e=>e[1]),0.0001);svg='<svg width="700" height="'+(entries.length*36+30)+'" xmlns="http://www.w3.org/2000/svg">';entries.forEach((e,i)=>{const w=Math.max(8,Math.round(420*Math.min(1,Number(e[1])/max)));const hue=Math.round(170-110*Math.min(1,Number(e[1])/max));svg+='<text x="8" y="'+(24+i*36)+'" fill="#e6edf7" font-size="12" font-family="monospace">'+esc(e[0])+'</text><rect x="240" y="'+(12+i*36)+'" width="'+w+'" height="20" rx="4" fill="hsl('+hue+',70%,55%)"/><text x="'+(250+w)+'" y="'+(27+i*36)+'" fill="#93a4c3" font-size="11" font-family="monospace">'+Number(e[1]).toFixed(4)+'</text>'});svg+='</svg>'}
const eq=gt.equation||gt.weights&&('p=clamp('+gt.weights.a_emp+'*prod f_i)')||'';
box.innerHTML='<h3>Ground Truth</h3><p><b>respuesta:</b> '+esc(r.answer)+' · <b>sha256:</b> <code>'+esc(r.sha256||r.item_sha256||'')+'</code></p>'+(eq?'<pre>'+esc(eq)+'</pre>':'')+svg+'<pre>'+esc(JSON.stringify(gt,null,2).slice(0,3500))+'</pre>'}
loadQ();
const mt=D.meta_mutations||[];document.getElementById('metaTimeline').innerHTML=mt.length?mt.map((m,i)=>'<div class="card" style="margin:8px 0;cursor:pointer" onclick="document.getElementById(\\'md'+i+'\\').style.display=document.getElementById(\\'md'+i+'\\').style.display===\\'none\\'?\\'block\\':\\'none\\'"><b>'+m.year+'</b> · '+esc(m.operation||m.op)+' <span class="pill">'+esc((m.equation_after||'').slice(0,50))+'</span><pre id="md'+i+'" style="display:none">'+esc(JSON.stringify(m,null,2))+'</pre></div>').join(''):'<p>sin datos embebidos</p>';
const av=D.avoid||{};document.getElementById('avoidSummary').textContent=JSON.stringify(av.summary||av,null,2);
document.getElementById('avoidTimeline').innerHTML=(av.events||[]).map(e=>'<div class="card" style="margin:8px 0"><b>'+e.year+'</b> · '+esc(e.type)+' · '+esc(e.intent||e.mode||'')+'</div>').join('')||'<p>sin señales</p>';
</script></body></html>"""
    html = html.replace("__PAYLOAD__", payload)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(html, encoding="utf-8")
    print("[explorer] escrito", args.out, len(html.encode("utf-8")), "bytes; samples:", len(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default=str(ROOT / "benchmark" / "causal_bench_v1.jsonl"))
    ap.add_argument("--leaderboard", default=str(ROOT / "benchmark" / "leaderboard.json"))
    ap.add_argument("--meta", default=str(ROOT / "benchmark" / "data" / "explorer_seed123_meta.json"))
    ap.add_argument("--avoid", default=str(ROOT / "benchmark" / "data" / "explorer_seed8080_avoid.json"))
    ap.add_argument("--speed-svg", default=str(ROOT / "docs" / "assets" / "speedup_rust_vs_python.svg"))
    ap.add_argument("--lb-svg", default=str(ROOT / "docs" / "assets" / "causal_leaderboard.svg"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "index.html"))
    build(ap.parse_args())
