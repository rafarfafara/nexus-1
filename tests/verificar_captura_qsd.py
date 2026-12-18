"""Verifica la captura de coeficientes qsd en el tick y el etiquetado 'tick_capture'."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "codigo"))
os.environ["NEXUS_CAUSAL_DAG"] = "1"

from core.qsd_pressure import pressure, report_dict, take_reports
from core.causal_dag import enrich
from core.types import Event, EventType

# 1) pressure() con el flag encendido queda capturado para el tick.
rep = pressure(0.8, {"anomalia_termica": 0.2, "deficit_alimentario": 0.9,
                     "alfabetizacion": 0.7, "guerra_externa": 0.1, "corrupcion": 0.2},
               composition="or", mode="instant")
reports = take_reports()
assert len(reports) == 1, reports
assert reports[0]["factors"]["deficit_alimentario"] == 0.9
assert take_reports() == []

# 2) Evento de colapso con qsd inyectado desde el SimState (forma de m5_civilization).
q = report_dict(rep)
q["source"] = "tick_capture"
ev = Event(type=EventType.CIVILIZATION_COLLAPSED, year=2652000, description="test",
           data={"civ_id": 1, "reason": "test", "qsd": q})
padre = Event(type=EventType.CIVILIZATION_BORN, year=1000, description="civ", data={"civ_id": 1})
enrich(padre, [], 0)
hist = [padre]
enrich(ev, hist, 0)
assert ev.weights["source"] == "tick_capture", ev.weights
assert ev.factors["deficit_alimentario"] == 0.9
assert ev.event_id and ev.parent_event_ids == [padre.event_id], (ev.event_id, ev.parent_event_ids)
assert "qsd_reports" not in ev.data or ev.data["qsd_reports"] == []
print("captura qsd: PASS", {k: ev.weights[k] for k in ("source", "a_emp")},
      "factores:", ev.factors)
