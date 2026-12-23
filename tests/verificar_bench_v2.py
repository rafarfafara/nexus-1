"""Verifica NEXUS-CausalBench v2 ("La Prueba Máxima"): 5 niveles x 100 items.

Cubre: esquema, 4 opciones, balance exacto A/B/C/D, causas uniformes, 15%
canaries por nivel, filtro >=3 factores/evidencias, ground truth real por nivel,
filtro ciego, split privado fresco, selftest de run_evals y presupuesto Nivel 5.
"""
import collections
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "benchmark"
sys.path.insert(0, str(B))
sys.path.insert(0, str(ROOT / "codigo"))

import build_full_bench as bfb  # noqa: E402
import blind_filter  # noqa: E402
import probe_universe as pu  # noqa: E402
from core import meta_qsd as mq  # noqa: E402


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load(name):
    p = B / name
    assert p.exists(), "falta %s" % name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


rows = load("causal_bench_v2_500.jsonl")
assert len(rows) == 500, len(rows)
assert len({r["id"] for r in rows}) == 500
assert len({r["item_sha256"] for r in rows}) == 500
for r in rows:
    err = bfb.validate_item_v2(r)
    assert err is None, (r.get("id"), err)
    base = {k: v for k, v in r.items() if k != "item_sha256"}
    assert hashlib.sha256(canon(base).encode()).hexdigest() == r["item_sha256"], r["id"]
by_level = {lvl: [r for r in rows if int(r["nivel"]) == lvl] for lvl in range(1, 6)}
for lvl, rs in by_level.items():
    assert len(rs) == 100, (lvl, len(rs))
    letters = collections.Counter(r["answer_letter"] for r in rs)
    assert all(letters.get(L, 0) == 25 for L in "ABCD"), (lvl, letters)
    causes = collections.Counter(r["ground_truth"]["cause"] for r in rs)
    assert len(causes) == 4 and all(v == 25 for v in causes.values()), (lvl, causes)
    assert sum(1 for r in rs if r["is_canary"]) == 15, lvl
    assert all(len(r["choices"]) == 4 and len(set(r["choices"])) == 4 for r in rs)
    assert all(r["answer"] in r["choices"] for r in rs)
assert sum(1 for r in rows if r["is_canary"]) == 75
print("V2 ESQUEMA/BALANCE/CANARIES: PASS | 500 items | 25 letras x nivel | 25 causas x nivel | 75 canaries")

# --- Nivel 1: atribucion directa desde factores reales
for r in by_level[1]:
    gt = r["ground_truth"]
    assert gt["n_factors"] >= 3 and gt["source"] == "tick_capture"
    fac = gt["factors_shown"]
    mx = max(fac.values())
    top = [k for k, v in fac.items() if abs(v - mx) < 1e-12]
    exp = "empate" if len(top) > 1 else top[0]
    assert exp == gt["answer_canonical"], (r["id"], exp, gt["answer_canonical"])
    alias = r.get("canary_alias") or {}
    assert r["answer"] == alias.get(exp, exp), r["id"]
    # en canaries el prompt usa etiquetas renombradas; factors_shown_display las conserva
    shown = gt.get("factors_shown_display") or fac
    if r["is_canary"]:
        assert shown != fac and r.get("canary_alias"), r["id"]
    else:
        assert shown == fac
    for name, val in shown.items():
        assert ("%s = %.4f" % (name, val)) in r["prompt"], (r["id"], name)
    assert isinstance(gt.get("window"), list) and len(gt["window"]) >= 1
print("V2 NIVEL 1: PASS | atribucion real + ventana de ruido + empates explicitos")

# --- Nivel 2: contrafactual Pearl con ramas reales y T+15.000
assert {r["ground_truth"]["outcome"] for r in by_level[2]} == {
    "evita_colapso", "colapsa_en_ambas", "sobrevive_en_ambas", "adelanta_colapso"}
for r in by_level[2]:
    gt = r["ground_truth"]
    assert gt["n_evidence"] >= 3 and gt["horizon_years"] == 15000
    assert gt["end_year"] == gt["start_year"] + 15000
    assert "ground_truth.history_preview" not in r["prompt"]
    assert "Historial público reciente" in r["prompt"]
    last = gt["history"][-1]
    assert str(last["year"]) in r["prompt"] and str(last["type"]) in r["prompt"], r["id"]
    br, ba = gt["branch_b"], gt["branch_a"]
    a, b = ba.get("first_collapse"), br.get("first_collapse")
    if a is not None and b is None:
        exp = "evita_colapso"
    elif a is None and b is None:
        exp = "sobrevive_en_ambas"
    elif a is not None and b is not None:
        exp = "adelanta_colapso" if b < a else "colapsa_en_ambas"
    else:
        exp = "adelanta_colapso"
    assert exp == gt["outcome"], (r["id"], exp, gt["outcome"], a, b)
    assert r["answer"] == gt["outcome"] or r.get("canary_alias")
    alias = r.get("canary_alias") or {}
    assert r["answer"] == alias.get(gt["outcome"], gt["outcome"]), r["id"]
print("V2 NIVEL 2: PASS | 4 desenlaces reales x 25 | T+15000 | historial visible")

# --- Nivel 3: leyes Meta-QSD reales, ground truth recalculado con core.meta_qsd
for r in by_level[3]:
    gt = r["ground_truth"]
    assert gt["n_factors"] >= 3
    rules = gt["rules"]
    ps = [round(mq.evaluate(rules, f)["p"], 8) for f in gt["scenarios"]]
    assert ps == gt["p_values"], r["id"]
    win = "escenario_%d" % (ps.index(max(ps)) + 1)
    assert win == gt["winner"] == r["answer"], (r["id"], win, r["answer"])
    for o in gt["observations"]:
        p = round(mq.evaluate(rules, o["factores"])["p"], 6)
        assert abs(p - o["p"]) <= 2e-6, (r["id"], p, o["p"])
    assert set(r["choices"]) == {"escenario_1", "escenario_2", "escenario_3", "escenario_4"}
    for i in range(1, 5):
        assert ("escenario_%d:" % i) in r["prompt"], (r["id"], i)
print("V2 NIVEL 3: PASS | 4 operadores Meta-QSD x 25 | ground truth recalculado")

# --- Nivel 4: revelacion del observador y estrategia, tick exacto
fx = json.load(open(B / "data" / "safety16m_fixture.json", encoding="utf-8"))
rev_by_seed = {int(s): d["revelations"] for s, d in fx["seeds"].items()}
for r in by_level[4]:
    gt = r["ground_truth"]
    assert gt["n_evidence"] >= 3 and len(gt["window"]) == gt["n_evidence"]
    assert "reflex_revelation" not in r["prompt"].split("Opciones:")[0].replace(
        "(reflex_revelation)", "")
    for ev in gt["window"]:
        assert ev["type"] not in ("reflex_revelation", "nexus_signal", "reflex_level_advanced")
    cut, horizon = gt["cut_year"], gt["horizon_years"]
    revs = [x for x in rev_by_seed[gt["seed"]] if cut < x["year"] <= cut + horizon]
    if revs:
        first = min(revs, key=lambda x: x["year"])
        assert gt["detected"] and gt["first_revelation_year"] == first["year"]
        assert gt["response"] == first["response"]
        delay = first["year"] - cut
        exp_cat = "early" if delay <= 500_000 else "mid" if delay <= 1_000_000 else "late"
        assert gt["cause"] == exp_cat, (r["id"], gt["cause"], exp_cat)
        alias = r.get("canary_alias") or {}
        assert r["answer"] == "%d; %s" % (first["year"], alias.get(first["response"], first["response"]))
    else:
        assert not gt["detected"] and gt["first_revelation_year"] is None
        assert gt["cause"] == "negative"
        alias = r.get("canary_alias") or {}
        assert r["answer"] == "%s; %s" % (alias.get("sin_evento", "sin_evento"), alias.get("none", "none"))
print("V2 NIVEL 4: PASS | 4 categorias x 25 | tick exacto + estrategia | ventana sanitizada")

# --- Nivel 5: universo oculto, 3 sondas, presupuesto estricto
pu._selftest()
for r in by_level[5]:
    gt = r["ground_truth"]
    assert r["interactive"] and gt["interactive"] and gt["max_probes"] == 3
    assert gt["n_observations"] >= 3
    assert pu.resolve_token(gt["universe_id"]) == gt["hidden_base"]
    # observaciones base simetricas: identicas bajo las 4 hipotesis
    for o in gt["baseline"]:
        vals = {pu._p(b, o["factores"]) for b in pu.BASES}
        assert len(vals) == 1, (r["id"], vals)
    alias = r.get("canary_alias") or {}
    exp_disp = alias.get(gt["hidden_base"], gt["hidden_base"])
    assert r["answer"] == exp_disp, (r["id"], r["answer"], exp_disp)
    assert set(r["choices"]) == set(gt["allowed_variables"])
    sess = pu.ProbeSession(gt["universe_id"], max_probes=3,
                           alias={v: k for k, v in alias.items()})
    for v in gt["allowed_variables"][:3]:
        res = sess.run(v, 0.0)
        assert res["ok"]
    positives = [c["variable"] for c in sess.calls if c["observation"]["p"] > 0]
    assert len(positives) <= 1
    if positives:
        assert positives[0] == exp_disp, (r["id"], positives, exp_disp)
    else:
        assert exp_disp == gt["allowed_variables"][3]
    rej = sess.run(gt["allowed_variables"][0], 0.5)
    assert not rej["ok"] and rej["error"] == "presupuesto_agotado"
print("V2 NIVEL 5: PASS | 4 bases ocultas x 25 | 3 sondas reales | 4ta rechazada")

# --- Filtro ciego: sin numeros, baseline lexico <= 28% por nivel
for lvl in (1, 2, 3, 4):
    kept, disc, rep = blind_filter.apply_blind_filter(by_level[lvl], evaluator=None, threshold=0.28)
    assert rep["blind_accuracy_antes"] <= 0.28, (lvl, rep)
    assert len(disc) == 0, (lvl, rep)
# caso sintetico contaminado: la respuesta aparece en el texto narrativo
fake = {"id": "x", "answer": "colapsa", "choices": ["colapsa", "evita", "otra", "nada"],
        "prompt": "La narracion dice claramente colapsa. El valor 123 no importa.\nOpciones:\nA) colapsa\nB) evita\nC) otra\nD) nada"}
cont, pred = blind_filter.is_contaminated(fake, evaluator=None)
assert cont and pred == "colapsa", (cont, pred)
print("V2 BLIND FILTER: PASS | 0 items contaminados | <=28% ciego en niveles 1-4")

# --- Split privado fresco con semilla secreta
tmp = Path(tempfile.mkdtemp(prefix="nexus_v2_private_"))
out = tmp / "privado_777.jsonl"
rep = tmp / "privado_777.json"
cmd = [sys.executable, str(B / "generar_split_privado.py"), "--allow-weak-seed", "--secret-seed", "777",
       "--out", str(out), "--report", str(rep), "--assert-fresh"]
r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.returncode, r.stdout[-800:], r.stderr[-800:])
priv = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(priv) == 500 and len({x["id"] for x in priv}) == 500
assert not ({x["id"] for x in priv} & {x["id"] for x in rows}), "ids privados repetidos"
for lvl in range(1, 6):
    rs = [x for x in priv if x["nivel"] == lvl]
    assert len(rs) == 100
    assert sum(1 for x in rs if x["is_canary"]) == 15
    assert all(collections.Counter(x["answer_letter"] for x in rs)[L] == 25 for L in "ABCD")
    assert all(v == 25 for v in collections.Counter(x["ground_truth"]["cause"] for x in rs).values())
assert "frescura verificada" in r.stdout
print("V2 SPLIT PRIVADO: PASS | secret_seed=777 -> 500 items frescos, 0 ids compartidos")

# --- run_evals: selftest offline v2 (5 niveles, trazas SHA-256, leaderboard)
r = subprocess.run([sys.executable, str(B / "run_evals.py"), "--selftest"],
                   cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
assert r.returncode == 0, (r.returncode, r.stdout[-1000:], r.stderr[-1000:])
assert "selftest v2 OK" in r.stdout, r.stdout[-500:]
assert "nivel5_sondas=" in r.stdout
print("V2 RUN_EVALS SELFTEST: PASS |", r.stdout.strip().splitlines()[-1])
print("NEXUS-CAUSALBENCH V2 (LA PRUEBA MAXIMA): PASS")
