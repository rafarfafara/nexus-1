"""Integración real Engine -> tick -> export -> traductor externo (flags ON)."""
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
sys.path.insert(0, os.path.join(ROOT, "codigo"))
sys.path.insert(0, ROOT)
os.environ["NEXUS_POWER_VECTOR"] = "1"
os.environ["NEXUS_META_QSD"] = "1"

from core.config import Config
from core.engine import Engine
from core.types import Civilization, EventType
from core.ai_entity import AIEntity
from modules.m23_institutions import MetaInstitutionsModule
from narrative import translator

cfg = Config.load(os.path.join(ROOT, "codigo", "tests", "config_smoke_v3_999.toml"))
cfg.verbose = False
out = os.path.join(tempfile.gettempdir(), "opencode", "integration_poder_meta")
if os.path.isdir(out):
    shutil.rmtree(out)
cfg.save_dir = out
eng = Engine(cfg)
eng.setup()
mods = [m for m in eng.modules if isinstance(m, MetaInstitutionsModule)]
assert len(mods) == 1, "el módulo debe instanciarse con flags ON"
mod = mods[0]

civ = Civilization(id=1, name="civ-integracion", species_id=1, born_year=0, lat=0.0, lon=0.0)
civ.kardashev_reflexive = 9.0
civ.information_persistence = True
civ.ai_level = 0.9
civ.automation_rate = 0.7
civ.media_reach = 0.8
civ.tech_level = 0.9
civ.literacy = {"elite": 0.9, "media": 0.8, "masa": 0.7}
civ.collective_memory = [object()] * 5
civ.stability = 0.4
eng.state.civilizations[1] = civ
eng.state.alive_civilization_ids.add(1)
eng.state.ai_entities[1] = AIEntity(id=1, parent_civ_id=1, born_year=0,
                                    autonomy=1.0, alignment=0.9)

eng.state.year = 20_000
mod.tick(eng.state, cfg.year_step)  # crea archivo + meta-QSD muta (K>=8)
eng.state.year = 40_000
mod.tick(eng.state, cfg.year_step)  # salto arquitectónico + otra mutación meta
eng.state.year = 40_100
eng.export(out)

types = [e.type.value for e in eng.bus.log]
assert EventType.META_QSD_MUTATED.value in types, types
assert EventType.INSTITUTIONAL_NOVELTY_EMERGED.value in types, types
inst_path = os.path.join(out, "institutions.json")
assert os.path.exists(inst_path), "export debe escribir institutions.json"
data = json.load(open(inst_path, encoding="utf-8"))
inst = data["institutions"]["1"]
assert inst["hash"] and inst["tlv_hex"] and len(inst["vector"]) == 3
assert any(h.get("leap") and h.get("novel") for h in inst["history"])
assert "graph" in inst and ["decision:archivo", "decision:consenso"] in inst["graph"]
mq = data["meta_qsd"]["1"]
assert mq["history"] and mq["tlv_hex"] and mq["rules"]["terms"]

# El traductor externo lee el archivo exportado por el motor.
rec = translator.extract_civ(data, 1)
txt = translator.template_translate(rec)
brief = translator.build_brief(rec)
assert inst["hash"] in txt and "simulación, no pronóstico" in txt
assert brief["hash_estructural"] == inst["hash"]
assert any("decision:archivo -> decision:consenso" == e for e in brief["grafo_aristas"])
rust_info = None
if os.environ.get("NEXUS_POWER_RUST") == "1":
    from core import power_vector as _pv
    bridge = _pv._rust_bridge()
    assert bridge is not None and _pv._RUST[1] is True
    leap_events = [e for e in eng.bus.log
                   if e.type == EventType.INSTITUTIONAL_NOVELTY_EMERGED]
    assert leap_events, "evento de novedad debe salir por el camino Rust"
    le = leap_events[0].data
    pol, econ, ia = _pv._vec_arrays(le["vector"])
    h_rs = bridge.power_structural_hash(pol, econ, ia, _pv.graph_to_bytes(le["graph"]))
    assert h_rs == le["after_hash"] == "457b166bd9916566"
    assert bridge.calls["leap"] >= 1 and bridge.calls["hash"] >= 1 and bridge.calls["tlv"] >= 1
    rust_info = dict(bridge.calls)

print("INTEGRACION ENGINE->EXPORT->TRADUCTOR: PASS", {
    "institutions_bytes": os.path.getsize(inst_path),
    "events": {t: types.count(t) for t in sorted(set(types)) if "institutional" in t or "meta_qsd" in t},
    "hash": inst["hash"], "history": len(inst["history"]), "meta_history": len(mq["history"]),
    "rust_calls": rust_info,
})
