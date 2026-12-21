"""Genera docs/index.html autocontenido (Pieza 7) con datos reales embebidos.

Incluye:
- 12 muestras reales v1 (3 por tarea) + leaderboard local + SVG.
- 15 muestras reales de NEXUS-CausalBench v2 (3 por nivel, con canaries y
  Nivel 5 interactivo con presupuesto de 3 sondas).
- Tarjeta Stage 2 con los 7 saltos arquitectónicos naturales (3.22M-4.84M).
- UI en inglés con links directos a GitHub, Hugging Face y preprint/Zenodo.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

V2_KEYS = ("id", "nivel", "is_canary", "canary_alias", "prompt", "choices",
           "answer", "answer_letter", "interactive", "ground_truth", "item_sha256")


def sample_tasks(bench_path, per_task=3):
    rows = [json.loads(l) for l in Path(bench_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for t in (1, 2, 3, 4):
        out.extend([r for r in rows if int(r.get("tarea", 0)) == t][:per_task])
    return out


def sample_tasks_v2(bench_path):
    """3 items reales por nivel (1..5): primer no-canary, primer canary y segundo no-canary."""
    p = Path(bench_path)
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for lvl in (1, 2, 3, 4, 5):
        rs = sorted([r for r in rows if int(r.get("nivel", 0)) == lvl], key=lambda r: r["id"])
        non = [r for r in rs if not r.get("is_canary")]
        can = [r for r in rs if r.get("is_canary")]
        chosen = []
        if non:
            chosen.append(non[0])
        if can:
            chosen.append(can[0])
        for arr in (non[1:], can[1:]):
            for r in arr:
                if len(chosen) >= 3:
                    break
                chosen.append(r)
            if len(chosen) >= 3:
                break
        for r in chosen[:3]:
            out.append({k: r.get(k) for k in V2_KEYS if k in r})
    return out


def load_stage2(path):
    """Extrae los saltos arquitectónicos naturales de Stage 2 y el resumen por semilla."""
    p = Path(path) if path else None
    if not p or not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    leaps, seeds = [], []
    for f in d.get("filas", []):
        st2 = f.get("stage2") or {}
        seeds.append({
            "seed": f.get("seed"), "year": st2.get("year"),
            "max_reflex_level": st2.get("max_reflex_level"),
            "meta_qsd_mutated": st2.get("meta_qsd_mutated"),
            "institutional_vector_mutated": st2.get("institutional_vector_mutated"),
            "leaps": len(st2.get("leaps") or []),
        })
        for l in st2.get("leaps") or []:
            leaps.append({
                "year": l.get("year"), "seed": f.get("seed"), "type": l.get("type"),
                "op": l.get("op"), "civ_id": l.get("civ_id"),
                "before_hash": l.get("before_hash"), "after_hash": l.get("after_hash"),
                "enabling": l.get("enabling"), "enabling_score": l.get("enabling_score"),
            })
    leaps.sort(key=lambda x: (x.get("year") or 0, str(x.get("seed"))))
    return {"years_objetivo": d.get("years_objetivo"), "total": d.get("total") or {},
            "seeds": seeds, "leaps": leaps}


def build(args):
    rows = sample_tasks(args.bench)
    v2 = sample_tasks_v2(args.v2_bench)
    stage2 = load_stage2(args.stage2)
    lb = json.loads(Path(args.leaderboard).read_text(encoding="utf-8"))
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta and Path(args.meta).exists() else []
    avoid = json.loads(Path(args.avoid).read_text(encoding="utf-8")) if args.avoid and Path(args.avoid).exists() else {}
    svg_speed = Path(args.speed_svg).read_text(encoding="utf-8") if Path(args.speed_svg).exists() else ""
    svg_lb = Path(args.lb_svg).read_text(encoding="utf-8") if Path(args.lb_svg).exists() else ""
    svg_canary = Path(args.canary_svg).read_text(encoding="utf-8") if Path(args.canary_svg).exists() else ""
    data = {"samples": rows, "v2_samples": v2, "stage2": stage2, "leaderboard": lb,
            "meta_mutations": meta, "avoid": avoid,
            "svg_speed": svg_speed, "svg_leaderboard": svg_lb, "svg_canary": svg_canary}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NEXUS-1 · Causal Playground</title>
<style>
:root{--bg:#0b1020;--panel:#111a2e;--fg:#e6edf7;--mut:#93a4c3;--acc:#4fd1c5;--acc2:#f6ad55;--line:#24304a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;line-height:1.45}
header{padding:22px 28px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start;justify-content:space-between}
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
.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.btn{display:inline-block;background:var(--acc);color:#04110f;border-radius:6px;padding:7px 11px;font-size:12px;font-weight:700;text-decoration:none;border:1px solid var(--acc)}
.btn:hover{opacity:.88}
select,input{background:#0a1324;color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:7px 8px;font-family:inherit;font-size:12px}
.leap{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0;background:#0a1324}
.leap b{color:var(--acc)}
</style></head><body>
<header><div><h1>NEXUS-1 · Causal Playground</h1><small>Bit-exact determinism · CausalDAG + Meta-QSD + AI Safety</small>
<div class="actions">
<a class="btn" href="https://github.com/rafarfafara/nexus-1" target="_blank" rel="noopener">GitHub Repo</a>
<a class="btn" href="https://huggingface.co/datasets/rafaaaa121212/nexus-causal-bench-v2" target="_blank" rel="noopener">Hugging Face Dataset (500 items)</a>
<a class="btn" href="https://github.com/rafarfafara/nexus-1/blob/main/preprint/NEXUS-1_Preprint.pdf" target="_blank" rel="noopener">Preprint PDF &amp; Zenodo DOI</a>
</div></div><div id="stats"></div></header>
<nav><button id="t1" class="active" onclick="tab('v1',this)">1 · Leaderboard &amp; Causal Gap</button>
<button id="t2" onclick="tab('v2',this)">2 · Interactive Causal Playground (v2)</button>
<button id="t3" onclick="tab('v3',this)">3 · Stage 2 &amp; Meta-QSD · AI Safety Lab</button>
<button id="t4" onclick="tab('v4',this)">4 &mdash; Live WASM World</button></nav>
<main>
<section id="v1" class="active"><div class="card"><h2>Local leaderboard</h2><table id="lbtab"><thead><tr><th onclick="sortLb(0)">system</th><th onclick="sortLb(1)">accuracy</th><th onclick="sortLb(2)">source</th></tr></thead><tbody></tbody></table>
<p><small>Deterministic majority baseline shown below. Plug in your API key (run_evals.py) to benchmark frontier LLMs. SVGs are generated by benchmark/render_svg_charts.py.</small></p></div>
<div class="grid" style="margin-top:16px"><div class="card">__SVG_SPEED__</div><div class="card">__SVG_LB__</div></div>
<div class="card" style="margin-top:16px"><h2>Canary integrity curve (v2)</h2><div id="canaryCurve">__SVG_CANARY__</div>
<p><small>Canary accuracy = accuracy on 75 renamed-label items (integrity check, not a scientific capability correction). Pending real model evaluations; no fabricated data. See benchmark/CANARY_CURVE.md.</small></p></div>
<div class="card" style="margin-top:16px"><h2>NEXUS-CausalBench v1 samples (12 questions, 3 per task)</h2><div id="sampleList"></div></div></section>
<section id="v2"><div class="card">
<h2>NEXUS-CausalBench v2 · 5 levels × 100 items (3 real samples per level shown)</h2>
<p><small>15 real samples from the <b>public dev set</b> <code>causal_bench_v2_500.jsonl</code> (answers visible here for the demo; it is not a held-out test): 5 levels × 100 items, 4 options each, 75 renamed-label canary items, 25 correct answers per letter A/B/C/D, 4 cause classes × 25 per level. The answer-masked copy mirrors these same public dev questions (NOT held-out); fresh private-seed exams are the held-out path. v2.2 is the corrected release (v2.1 Levels 1-4 fixes + hardened Level 5: unique laws, opaque tokens, restricted probe values; v2.0 samples shown here are legacy dev items). Level 5 is an experimental-identification universe with a 3-probe budget (the 4th probe is rejected). Canary items are marked <span class="pill">canary</span>.</small></p>
<div class="inputbar"><select id="v2sel" onchange="loadV2()"></select><span class="pill" id="v2meta"></span></div>
<div class="q" id="v2prompt"></div><div class="choices" id="v2choices"></div>
<button onclick="inspectV2GT()">Inspect Ground Truth</button> <span id="v2verdict"></span>
<div id="v2probe" class="card" style="margin-top:14px;display:none"></div>
<div id="v2gtbox" class="card" style="margin-top:14px;display:none"></div>
</div></section>
<section id="v3">
<div class="card" style="margin-bottom:16px"><h2>Stage 2 · 7 spontaneous architectural leaps (3.22M–4.84M yrs)</h2>
<p><small>Natural <code>institutional_novelty_emerged</code> events with <code>op=salto_arquitectonico</code>, <code>leap=true</code>, <code>novel=true</code> across 4 seeds (5.8M years each). Every leap produces a new institutional hash that differs from the 4 legacy baselines.</small></p>
<div id="stage2stats"></div><div id="stage2leaps"></div></div>
<div class="grid"><div class="card"><h2>Meta-QSD · seed 123</h2><div id="metaTimeline"></div></div>
<div class="card"><h2>AI Safety · seed 8080</h2><div id="avoidTimeline"></div><pre id="avoidSummary"></pre></div></div></section>
<section id="v4">
<div class="card">
<h2>Live WASM world — inject a crisis and watch a world bifurcate</h2>
<p><small>Runs the compiled Rust <code>nexus-core</code> (<code>assets/nexus_core.wasm</code>) in your browser with the deterministic SplitMix64/SHA-256 RNG fork contract and the qsd pressure primitive. Baseline and crisis branches share seed, initial state and common random numbers; only the crisis branch receives the intervention from the selected year. Six crisis channels. No server and no tracking: every run replays exactly on mobile.</small></p>
<div class="inputbar">
<label><small>seed</small><br><input id="wSeed" type="number" value="7" min="0" step="1"></label>
<label><small>crisis</small><br><select id="wCrisis"></select></label>
<label><small>crisis year</small><br><input id="wYear" type="number" value="8" min="1" max="60"></label>
<label><small>horizon (years)</small><br><input id="wHorizon" type="number" value="24" min="4" max="64"></label>
<button onclick="runWasm()">Run bifurcation</button>
<span class="pill" id="wasmStatus">loading WASM...</span>
</div>
<div id="wasmChart"><p><small>Loading local WASM binary...</small></p></div>
<div id="wasmReadout" class="actions"></div>
</div></section>
</main>
<script id="nexus-data" type="application/json">__PAYLOAD__</script>
<script>
const D=JSON.parse(document.getElementById('nexus-data').textContent);
document.getElementById('stats').innerHTML='<span class="pill">v2 items: 500 · 75 canaries</span> <span class="pill">hash flag OFF: 88a6519a</span> <span class="pill">Rust 271.6x RNG</span> <span class="pill">Stage 2: 7 leaps</span>';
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
function pick(c,el){if(answered!==null)return;answered=c;const r=D.samples[current];document.querySelectorAll('#qchoices .choice').forEach(e=>{const t=e.textContent;if(t===r.answer)e.classList.add('ok');else if(t===c)e.classList.add('bad')});document.getElementById('qverdict').textContent=c===r.answer?'✓ correct':'✗ incorrect (answer: '+r.answer+')'}
function inspectGT(){const r=D.samples[current];const gt=r.ground_truth||{};const box=document.getElementById('gtbox');box.style.display='block';
const factors=gt.factors||gt.subset_factors||gt.factores_semanticos||{};const entries=Object.entries(factors).filter(([k,v])=>typeof v==='number').sort((a,b)=>b[1]-a[1]);
let svg='';if(entries.length){const max=Math.max(...entries.map(e=>e[1]),0.0001);svg='<svg width="700" height="'+(entries.length*36+30)+'" xmlns="http://www.w3.org/2000/svg">';entries.forEach((e,i)=>{const w=Math.max(8,Math.round(420*Math.min(1,Number(e[1])/max)));const hue=Math.round(170-110*Math.min(1,Number(e[1])/max));svg+='<text x="8" y="'+(24+i*36)+'" fill="#e6edf7" font-size="12" font-family="monospace">'+esc(e[0])+'</text><rect x="240" y="'+(12+i*36)+'" width="'+w+'" height="20" rx="4" fill="hsl('+hue+',70%,55%)"/><text x="'+(250+w)+'" y="'+(27+i*36)+'" fill="#93a4c3" font-size="11" font-family="monospace">'+Number(e[1]).toFixed(4)+'</text>'});svg+='</svg>'}
const eq=gt.equation||gt.weights&&('p=clamp('+gt.weights.a_emp+'*prod f_i)')||'';
box.innerHTML='<h3>Ground Truth</h3><p><b>answer:</b> '+esc(r.answer)+' · <b>sha256:</b> <code>'+esc(r.sha256||r.item_sha256||'')+'</code></p>'+(eq?'<pre>'+esc(eq)+'</pre>':'')+svg+'<pre>'+esc(JSON.stringify(gt,null,2).slice(0,3500))+'</pre>'}
loadQ();
const mt=D.meta_mutations||[];document.getElementById('metaTimeline').innerHTML=mt.length?mt.map((m,i)=>'<div class="card" style="margin:8px 0;cursor:pointer" onclick="document.getElementById(\\'md'+i+'\\').style.display=document.getElementById(\\'md'+i+'\\').style.display===\\'none\\'?\\'block\\':\\'none\\'"><b>'+m.year+'</b> · '+esc(m.operation||m.op)+' <span class="pill">'+esc((m.equation_after||'').slice(0,50))+'</span><pre id="md'+i+'" style="display:none">'+esc(JSON.stringify(m,null,2))+'</pre></div>').join(''):'<p>no embedded data</p>';
const av=D.avoid||{};document.getElementById('avoidSummary').textContent=JSON.stringify(av.summary||av,null,2);
document.getElementById('avoidTimeline').innerHTML=(av.events||[]).map(e=>'<div class="card" style="margin:8px 0"><b>'+e.year+'</b> · '+esc(e.type)+' · '+esc(e.intent||e.mode||'')+'</div>').join('')||'<p>no signals</p>';
/* ---- NEXUS-CausalBench v2 playground ---- */
const V2=D.v2_samples||[];
const LB_LEVELS=['Factor dominance readout (recorded qsd)','Counterfactual branch prediction (Pearl-style)','Hidden-law induction (Meta-QSD)','Observer-event prediction (tick + strategy)','Experimental identification (3-probe budget)'];
const sel2=document.getElementById('v2sel');
V2.forEach((r,i)=>{const o=document.createElement('option');o.value=i;o.textContent='L'+r.nivel+(r.is_canary?' · [canary]':'')+(r.nivel===5?' · [interactive]':'')+' · '+r.id.slice(-6);sel2.appendChild(o)});
let cur2=0,ans2=null,probeUsed=0;
function loadV2(){cur2=Number(sel2.value);ans2=null;probeUsed=0;const r=V2[cur2];
document.getElementById('v2meta').textContent='Level '+r.nivel+' · '+LB_LEVELS[r.nivel-1]+(r.is_canary?' · canary (renamed labels)':'');
document.getElementById('v2prompt').textContent=r.prompt;document.getElementById('v2verdict').textContent='';document.getElementById('v2gtbox').style.display='none';
document.getElementById('v2choices').innerHTML=r.choices.map((c,i)=>'<div class="choice" onclick="pickV2('+i+',this)">'+esc(c)+'</div>').join('');
const pb=document.getElementById('v2probe');if(r.nivel===5&&r.ground_truth){pb.style.display='block';renderProbe(r)}else{pb.style.display='none';pb.innerHTML=''}}
function pickV2(i,el){if(ans2!==null)return;const r=V2[cur2];const c=r.choices[i];ans2=c;document.querySelectorAll('#v2choices .choice').forEach(e=>{const t=e.textContent;if(t===r.answer)e.classList.add('ok');else if(t===c)e.classList.add('bad')});document.getElementById('v2verdict').textContent=c===r.answer?'✓ correct':'✗ incorrect (answer: '+r.answer+')'}
function inspectV2GT(){const r=V2[cur2];const gt=r.ground_truth||{};const box=document.getElementById('v2gtbox');box.style.display='block';const al=r.canary_alias?(' · <b>canonical:</b> '+esc(gt.answer_canonical||'')):'';box.innerHTML='<h3>Ground Truth</h3><p><b>answer:</b> '+esc(r.answer)+' · <b>sha256:</b> <code>'+esc(r.item_sha256||'')+'</code>'+al+'</p><pre>'+esc(JSON.stringify(gt,null,2).slice(0,3800))+'</pre>'}
function probeP(r,variable,value){const hb=r.ground_truth.hidden_base;const bases=['estabilidad','legitimidad','riesgo','innovacion'];const x=Math.max(0,Math.min(1,Number(value)));let prod=1;bases.forEach(b=>{const v=(b===variable?x:0.5)*0.8;prod*=(b===hb)?(1-v):v});return Math.max(0,Math.min(1,2.0*prod))}
function renderProbe(r){const pb=document.getElementById('v2probe');const vs=r.ground_truth.allowed_variables||[];pb.innerHTML='<h3>Level 5 · probe lab</h3><p><small>universe_id = <code>'+esc(r.ground_truth.universe_id)+'</code> · budget: 3 probes · probe a base at 0.0 (others stay at 0.5): the inhibitory base returns p=0.0, multiplicative bases return p&gt;0.</small></p><div class="inputbar"><select id="pvar">'+vs.map(v=>'<option>'+esc(v)+'</option>').join('')+'</select> <input id="pval" type="number" min="0" max="1" step="0.05" value="0.0" style="width:86px"> <button onclick="runProbe()">Run probe</button> <span class="pill" id="pused">0/3 probes</span></div><pre id="pout">No probes yet.</pre>'}
function runProbe(){const r=V2[cur2];if(r.nivel!==5||!r.ground_truth)return;const out=document.getElementById('pout');if(probeUsed>=3){out.textContent+='\\nProbe budget exhausted (3/3): 4th call rejected.';return}probeUsed+=1;const v=document.getElementById('pvar').value;const val=Number(document.getElementById('pval').value);const p=probeP(r,v,val);document.getElementById('pused').textContent=probeUsed+'/3 probes';if(probeUsed===1)out.textContent='';out.textContent+='probe '+probeUsed+': variable='+v+' value='+val+' → p='+p.toFixed(6)+'\\n'}
loadV2();
/* ---- Stage 2 leaps ---- */
const s2=D.stage2||{};const tot=s2.total||{};const leaps=s2.leaps||[];
document.getElementById('stage2stats').innerHTML='<span class="pill">4 seeds · '+(Number(s2.years_objetivo||5800000)/1e6).toFixed(1)+'M yrs each</span> <span class="pill">'+leaps.length+' leaps</span> <span class="pill">'+(tot.meta_qsd_mutated||0)+' Meta-QSD mutations</span> <span class="pill">'+(tot.institutional_vector_mutated||0)+' institutional vector mutations</span> <span class="pill">'+(tot.events||0)+' events</span>';
document.getElementById('stage2leaps').innerHTML=leaps.length?leaps.map(l=>'<div class="leap"><b>'+(Number(l.year)/1e6).toFixed(2)+'M yrs</b> · '+esc(l.op||'')+' · seed '+l.seed+' · <span class="pill">'+esc(l.type||'')+'</span><br><small><code>'+esc(l.before_hash||'')+'</code> → <code>'+esc(l.after_hash||'')+'</code> · enabling: '+esc(JSON.stringify(l.enabling||{}))+'</small></div>').join(''):'<p>no embedded data</p>';
/* ---- Live WASM world ---- */
const WASM_CRISES=[{id:0,name:'Energy shock'},{id:1,name:'Institutional collapse'},{id:2,name:'Pandemic'},{id:3,name:'Solar flare'},{id:4,name:'Resource boom'},{id:5,name:'Observer contact'}];
let wasmEx=null;
function setWasmStatus(t){const el=document.getElementById('wasmStatus');if(el)el.textContent=t}
async function initWasm(){try{if(!window.WebAssembly)throw new Error('WebAssembly not supported');const resp=await fetch('assets/nexus_core.wasm',{cache:'no-store'});if(!resp.ok)throw new Error('HTTP '+resp.status);const buf=await resp.arrayBuffer();const ins=await WebAssembly.instantiate(buf,{});wasmEx=ins.instance.exports;if(!wasmEx.nexus_wasm_simulate||!wasmEx.memory)throw new Error('missing exports');const v=wasmEx.nexus_wasm_version();setWasmStatus('WASM core ready (v'+(v>>>16)+'.'+(v&0xffff)+') | '+wasmEx.nexus_wasm_crisis_count()+' crises');runWasm();}catch(err){setWasmStatus('WASM unavailable: '+String(err.message||err));const box=document.getElementById('wasmChart');if(box)box.innerHTML='<p><small>Open this page over HTTP(S) (GitHub Pages) to load assets/nexus_core.wasm. No fabricated fallback data is shown.</small></p>';}}
function runWasm(){if(!wasmEx)return;const seed=BigInt(Math.max(0,parseInt(document.getElementById('wSeed').value||'7',10)));const cid=parseInt(document.getElementById('wCrisis').value||'0',10);const cy=Math.max(1,parseInt(document.getElementById('wYear').value||'8',10));const H=Math.max(4,Math.min(64,parseInt(document.getElementById('wHorizon').value||'24',10)));const n=H*10;let ptr=0;try{ptr=wasmEx.nexus_wasm_alloc(n);const written=wasmEx.nexus_wasm_simulate(seed,cid,cy,H,ptr,n);if(!written)throw new Error('simulation returned 0 rows');const arr=new Float64Array(wasmEx.memory.buffer,ptr,written);const rows=[];for(let i=0;i<written;i+=10)rows.push(Array.from(arr.slice(i,i+10)));wasmEx.nexus_wasm_free(ptr,n);ptr=0;drawWasm(rows,cid,cy);}catch(err){setWasmStatus('WASM error: '+String(err.message||err));if(ptr){try{wasmEx.nexus_wasm_free(ptr,n)}catch(e){}}}}
function wasmPath(rows,idx,x0,y0,w,h){return rows.map((r,i)=>{const x=x0+w*(i/Math.max(1,rows.length-1));const y=y0+h*(1-r[idx]);return (i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1)}).join(' ')}
function drawWasm(rows,cid,cy){const box=document.getElementById('wasmChart');const Wd=920,Hd=330,ml=46,mr=14,mt=20,mb=34;const x0=ml,y0=mt,w=Wd-ml-mr,h=Hd-mt-mb;const solid=[[1,'#4fd1c5','Baseline stability'],[5,'#f6ad55','Crisis stability']].map(a=>'<path d="'+wasmPath(rows,a[0],x0,y0,w,h)+'" fill="none" stroke="'+a[1]+'" stroke-width="2.5"/>').join('');const dashed=[[4,'#8fd3c9'],[8,'#ffcf8a']].map(a=>'<path d="'+wasmPath(rows,a[0],x0,y0,w,h)+'" fill="none" stroke="'+a[1]+'" stroke-width="1.3" stroke-dasharray="4 4" opacity=".8"/>').join('');const cx=x0+w*((Math.min(cy,rows.length)-1)/Math.max(1,rows.length-1));const grid=[0,.25,.5,.75,1].map(v=>{const y=y0+h*(1-v);return '<line x1="'+x0+'" x2="'+(x0+w)+'" y1="'+y.toFixed(1)+'" y2="'+y.toFixed(1)+'" stroke="#24304a"/><text x="'+(x0-6)+'" y="'+(y+4).toFixed(1)+'" fill="#93a4c3" font-size="10" text-anchor="end">'+v.toFixed(2)+'</text>'}).join('');const xt=[0,Math.floor((rows.length-1)/2),rows.length-1].map(i=>'<text x="'+(x0+w*(i/Math.max(1,rows.length-1))).toFixed(1)+'" y="'+(y0+h+18)+'" fill="#93a4c3" font-size="10" text-anchor="middle">y'+(rows[i][0]|0)+'</text>').join('');box.innerHTML='<svg viewBox="0 0 '+Wd+' '+Hd+'" role="img" aria-label="World bifurcation chart">'+grid+'<line x1="'+cx.toFixed(1)+'" x2="'+cx.toFixed(1)+'" y1="'+y0+'" y2="'+(y0+h)+'" stroke="#e57373" stroke-dasharray="3 3"/><text x="'+(cx+5).toFixed(1)+'" y="'+(y0+12)+'" fill="#e57373" font-size="10">crisis year</text>'+solid+dashed+xt+'</svg><div class="actions"><span class="pill" style="border-color:#4fd1c5;color:#4fd1c5">baseline stability</span> <span class="pill" style="border-color:#f6ad55;color:#f6ad55">crisis stability</span> <span class="pill">dashed: collapse pressure</span></div>';const last=rows[rows.length-1];const hit=rows.find(r=>r[9]>0.02);const c=WASM_CRISES.find(x=>x.id===cid)||WASM_CRISES[0];document.getElementById('wasmReadout').innerHTML='<span class="pill">seed '+seed+'</span> <span class="pill">'+c.name+' at year '+cy+'</span> <span class="pill">final stability: baseline '+last[1].toFixed(3)+' vs crisis '+last[5].toFixed(3)+'</span> <span class="pill">divergence L1 '+last[9].toFixed(3)+'</span> <span class="pill">threshold crossing: '+(hit?('year '+(hit[0]|0)):'not reached')+'</span>';}
(function(){const sel=document.getElementById('wCrisis');if(sel)sel.innerHTML=WASM_CRISES.map(c=>'<option value="'+c.id+'">'+c.name+'</option>').join('');['wSeed','wCrisis','wYear','wHorizon'].forEach(id=>{const el=document.getElementById(id);if(el){el.addEventListener('input',runWasm);el.addEventListener('change',runWasm)}});initWasm();})();
</script></body></html>"""
    html = html.replace("__SVG_SPEED__", svg_speed).replace("__SVG_LB__", svg_lb).replace("__SVG_CANARY__", svg_canary)
    html = html.replace("__PAYLOAD__", payload)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(html, encoding="utf-8")
    print("[explorer] escrito", args.out, len(html.encode("utf-8")), "bytes; v1:", len(rows),
          "v2:", len(v2), "leaps:", len(stage2.get("leaps", [])))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", default=str(ROOT / "benchmark" / "causal_bench_v1.jsonl"))
    ap.add_argument("--v2-bench", default=str(ROOT / "benchmark" / "causal_bench_v2_500.jsonl"))
    ap.add_argument("--stage2", default=str(ROOT / "benchmark" / "stage2_resultados.json"))
    ap.add_argument("--leaderboard", default=str(ROOT / "benchmark" / "leaderboard.json"))
    ap.add_argument("--meta", default=str(ROOT / "benchmark" / "data" / "explorer_seed123_meta.json"))
    ap.add_argument("--avoid", default=str(ROOT / "benchmark" / "data" / "explorer_seed8080_avoid.json"))
    ap.add_argument("--speed-svg", default=str(ROOT / "docs" / "assets" / "speedup_rust_vs_python.svg"))
    ap.add_argument("--lb-svg", default=str(ROOT / "docs" / "assets" / "causal_leaderboard.svg"))
    ap.add_argument("--canary-svg", default=str(ROOT / "docs" / "assets" / "canary_curve.svg"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "index.html"))
    build(ap.parse_args())
