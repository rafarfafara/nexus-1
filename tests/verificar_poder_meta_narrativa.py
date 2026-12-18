"""Verificación de A (primitivas de poder), B (Meta-QSD) y C (traductor externo)."""
import copy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "codigo"))
sys.path.insert(0, ROOT)
os.environ["NEXUS_POWER_VECTOR"] = "1"
os.environ["NEXUS_META_QSD"] = "1"

from core.rng import Rng
from core.state import SimState
from core.types import Civilization, Event, EventType
from core.ai_entity import AIEntity
from core import power_vector as pv
from core import meta_qsd as mq
from core.events import EventBus
from modules.m23_institutions import MetaInstitutionsModule


class NeverChanceRng:
    def chance(self, p):
        return False


def fresh_state(seed=7, year=0):
    s = SimState(rng=Rng(seed))
    s.year = year
    return s


def high_civ(state, cid=1, autonomy=1.0):
    c = Civilization(id=cid, name=f"civ-{cid}", species_id=1, born_year=0, lat=0.0, lon=0.0)
    c.kardashev_reflexive = 9.0
    c.information_persistence = True
    c.ai_level = 0.9
    c.automation_rate = 0.7
    c.media_reach = 0.8
    c.tech_level = 0.9
    c.literacy = {"elite": 0.9, "media": 0.8, "masa": 0.7}
    c.political_institutions = {"sufragio": 0.2, "representacion": 0.2, "burocracia": 0.6}
    c.stability = 0.4
    c.corruption = 0.3
    c.food_security = 0.9
    c.collective_memory = [object()] * 5
    state.civilizations[cid] = c
    state.alive_civilization_ids.add(cid)
    state.ai_entities[cid] = AIEntity(id=cid, parent_civ_id=cid, born_year=0,
                                      autonomy=autonomy, alignment=0.9)
    return c


# ---------------- A: vectores y primitivas de poder ----------------
s = fresh_state()
civ = high_civ(s)
legacy = pv.legacy_baseline_hashes()
assert len(legacy) == 4, legacy
rec = pv.ensure_archive(civ, s)
for dom in pv.DOMAINS:
    assert tuple(rec["vector"][dom].keys()) == pv.PRIMITIVES[dom]
    for k, v in rec["vector"][dom].items():
        assert 0.0 <= v <= 1.0, (dom, k, v)
vec2, graph2 = pv.decode_power_tlv(bytes.fromhex(rec["tlv_hex"]))
assert vec2 == rec["vector"], "TLV round-trip vector"
assert pv.graph_edges(graph2) == rec["graph"], "TLV round-trip graph"

# Renombrar la civilización O el gobierno no cambia el hash estructural.
h_before = rec["hash"]
civ.name = "otro-nombre"
civ.government = "democracia"
assert pv.structural_hash(rec["vector"], rec["graph"]) == h_before
assert pv.derive_initial_vector(civ, s) == rec["vector"], "etiqueta no debe entrar al vector"
assert h_before not in legacy, "la config inicial no debe colisionar con el baseline legado"

score, comps = pv.enabling_components(civ, s)
assert score >= 0.999, (score, comps)

step = pv.evolution_step(civ, s)  # con score=1.0, chance(1.0) siempre dispara
assert step is not None and step["leap"] and step["op"] == "salto_arquitectonico", step
assert step["novel"] is True
assert step["after_hash"] != step["before_hash"]
assert step["after_hash"] not in legacy
edges_set = {tuple(e) for e in step["graph"]}
assert ("decision:archivo", "decision:consenso") in edges_set
assert ("decision:agente_autonomo", "decision:consenso") in edges_set
assert ("decision:consenso", "ejecucion:autonomo") in edges_set
assert ("decision:humano", "ejecucion:humano") not in edges_set
p = step["vector"]["politica"]
assert p["dependencia_algoritmica"] >= 0.89 and p["memoria_colectiva"] >= 0.94
assert p["concentracion_decision"] <= 0.40
v3, g3 = pv.decode_power_tlv(bytes.fromhex(step["tlv_hex"]))
assert v3 == step["vector"] and pv.graph_edges(g3) == step["graph"]

# Sin AIEntity/K/memoria no hay salto: el mismo mecanismo no fuerza lo nuevo.
s_low = fresh_state()
low = high_civ(s_low, cid=2, autonomy=0.0)
low.kardashev_reflexive = 0.2
low.information_persistence = False
low.collective_memory = []
s_low.ai_entities.clear()
low_score, low_comps = pv.enabling_components(low, s_low)
assert low_score < 0.1, low_comps
low_step = pv.evolution_step(low, s_low)
assert low_step is None or not low_step["leap"], low_step

# ---------------- B: Meta-QSD (reglas que reescriben reglas) ----------------
rules0 = mq.default_rules()
assert mq.decode_rules(mq.encode_rules(rules0))["terms"] == rules0["terms"]
h0 = mq.rules_hash(rules0)
eq0 = mq.equation_string(rules0)
p_pt, rep_pt = mq.mutate_rules(rules0, "punto", Rng(7))
assert mq.rules_hash(p_pt) != h0 and mq.equation_string(p_pt) != eq0
p_dup, rep_dup = mq.mutate_rules(rules0, "duplicacion", Rng(7))
assert len(p_dup["terms"]) == len(rules0["terms"]) + 1, rep_dup
assert mq.decode_rules(mq.encode_rules(p_dup)) == p_dup
p_del, rep_del = mq.mutate_rules(rules0, "delecion", Rng(7))
assert len(p_del["terms"]) == len(rules0["terms"]) - 1
p_rec, rep_rec = mq.mutate_rules(rules0, "recombinacion", Rng(7))
assert mq.rules_hash(p_rec) != h0
factors = {k: 0.8 for k in mq.FACTOR_POOL}
ev0 = mq.evaluate(rules0, factors)
assert ev0["equation"] == eq0 and 0.0 <= ev0["p"] <= 1.0
ev1 = mq.evaluate(p_pt, factors)
assert ev1["equation"] != ev0["equation"]

s2 = fresh_state(year=20_000)
civ_m = high_civ(s2, cid=3)
rec_mq = mq.ensure_rules(civ_m, s2)
before_h = rec_mq["hash"]
mut = mq.maybe_mutate(civ_m, s2)  # K_reflexivo=9 >= 8: determinista
assert mut is not None, "K_reflexivo alto debe mutar la ley social"
assert mut["op"] in ("punto", "duplicacion", "delecion", "recombinacion")
assert mut["after_hash"] != before_h
assert mut["equation_after"] != mut["equation_before"]
assert "p=clamp" in mut["evaluation"]["equation"]
assert mq.maybe_mutate(civ_m, s2) is None, "cooldown debe evitar mutación en el mismo año"
assert mq.decode_rules(bytes.fromhex(mut["tlv_hex"]))["terms"] == mut["terms"]

s3 = fresh_state(year=20_000)
civ_low = high_civ(s3, cid=4, autonomy=0.0)
civ_low.kardashev_reflexive = 0.5
civ_low.stability = 0.95
mq.ensure_rules(civ_low, s3)
assert mq.maybe_mutate(civ_low, s3, rng=NeverChanceRng()) is None

# Módulo real: tick emite META_QSD_MUTATED y el callback de evento extremo también.
s4 = fresh_state(year=20_000)
civ4 = high_civ(s4, cid=5)
bus = EventBus(verbose=False)
mod = MetaInstitutionsModule(None, bus)
mod.setup(s4)
assert mod.ready
mod.tick(s4, 1000)
meta_events = [e for e in bus.log if e.type == EventType.META_QSD_MUTATED]
assert meta_events, "tick debe emitir META_QSD_MUTATED con K alto"
assert meta_events[0].data["civ_id"] == 5
assert meta_events[0].data["equation_after"] != meta_events[0].data["equation_before"]
s4.year = 45_000
bus.emit(Event(type=EventType.CIVIL_WAR, year=s4.year, description="test",
               data={"civ_id": 5, "winner_ideology": "x"}))
meta_events = [e for e in bus.log if e.type == EventType.META_QSD_MUTATED]
assert any(e.data.get("trigger_event") == "civil_war" for e in meta_events), \
    [e.data.get("trigger_event") for e in meta_events]

# M9: con flag ON, una revoluci?n reconfigura el vector en vez de cambiar la etiqueta.
from core.config import Config
from modules.m9_politics import PoliticsModule

class _AlwaysRng:
    def __init__(self):
        self._r = Rng(11)
    def chance(self, p):
        return True
    def fork(self, salt=""):
        return self._r.fork(salt=salt)
    def __getattr__(self, name):
        return getattr(self._r, name)

s5 = fresh_state()
civ5 = high_civ(s5, cid=6)
civ5.stability = 0.1
civ5.wars = 1
s5.year = 10_000
s5.rng = _AlwaysRng()
bus5 = EventBus(verbose=False)
pol = PoliticsModule(Config(verbose=False), bus5)
pol.setup(s5)
gov_before = civ5.government
pol._maybe_revolution(s5)
revs = [e for e in bus5.log if e.type == EventType.REVOLUTION]
assert revs, "revoluci?n esperada"
d = revs[0].data
rec5 = pv.ensure_archive(civ5, s5)
assert d["from"] != d["to"] and "op" in d and "novel" in d, d
assert civ5.government == gov_before, "flag ON no debe elegir etiqueta nueva"
assert d["to"] == rec5["hash"] and d["from"] == rec5["history"][-1]["before_hash"]
assert len(rec5["history"]) >= 1

# ---------------- C: traductor narrativo externo (sin LLM en el motor) ----------------
from narrative import translator

record = {
    "civ_id": 1, "hash": step["after_hash"], "vector": step["vector"],
    "graph": step["graph"], "history": [step], "novel_count": 1,
    "meta_qsd": {"equation": mut["equation_after"], "last_report": mut["evaluation"]},
}
brief = translator.build_brief(record)
assert brief["hash_estructural"] == step["after_hash"]
assert any("decision:archivo -> decision:consenso" == e for e in brief["grafo_aristas"])
assert "no es un pronóstico" in brief["instrucciones"].lower()
txt = translator.template_translate(record)
assert step["after_hash"] in txt and "simulación, no pronóstico" in txt
assert "archivo" in txt and "agente aut" in txt
for banned in ("monarquía", "democracia", "república", "imperio"):
    assert banned not in txt.lower(), banned
try:
    translator.translate_with_llm(record, None)
    raise AssertionError("sin llm_call debe fallar")
except RuntimeError:
    pass
captured = {}
def stub_llm(prompt):
    captured["prompt"] = prompt
    return "Esta civilización desarrolló una estructura inédita."
out = translator.translate_with_llm(record, stub_llm)
assert out.startswith("Esta civilización") and step["after_hash"] in captured["prompt"]

# El motor no importa narrativa/LLM en ninguna parte.
for rel in ("codigo/core/engine.py", "codigo/core/power_vector.py",
            "codigo/core/meta_qsd.py", "codigo/modules/m23_institutions.py"):
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    assert "import narrative" not in src and "from narrative" not in src, rel
src_t = open(os.path.join(ROOT, "narrative", "translator.py"), encoding="utf-8").read()
for banned_mod in ("import requests", "import urllib", "import http", "import openai", "import anthropic"):
    assert banned_mod not in src_t, banned_mod

print("A POWER_VECTOR: PASS", {"legacy_hashes": len(legacy), "leap_hash": step["after_hash"],
                               "novel": step["novel"], "enabling": step["enabling"]})
print("B META_QSD: PASS", {"ops": [rep_pt["op"], rep_dup["op"], rep_del["op"], rep_rec["op"]],
                           "equation_after": mut["equation_after"]})
print("C TRADUCTOR: PASS", {"brief_keys": sorted(brief.keys()), "template_chars": len(txt),
                           "llm_callable": True, "engine_imports_narrative": False})
