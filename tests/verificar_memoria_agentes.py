"""La memoria de los agentes es inerte por defecto y actúa con NEXUS_AGENT_MEMORY=1."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBE = """
import json, sys
from core.social import SocialSystem
from core.types import Agent, Memory, MemoryType, Relationship, RelationshipType
from modules.m4_evolution import EVOLUTION_STEP_YEARS as STEP
import core.social as so
import inspect
kw = {k: v for k, v in dict(id=1, species_id=1, genome=b"", lat=0.0, lon=0.0, energy=1.0, age=3,
      birth_year=0).items() if k in inspect.signature(Agent).parameters}
a = Agent(**kw)
SocialSystem.record_trauma(a, "perdida", intensity=1.0, current_year=100 * STEP)
a.relationships[2] = Relationship(1, 2, RelationshipType.FRIEND, bond_strength=0.5, last_interaction_year=100 * STEP)
SocialSystem.learn_skill(a, "forrajeo", current_year=100 * STEP)
now = SocialSystem.get_behavioral_modifiers(a, 100 * STEP)["fear"]
nxt = SocialSystem.get_behavioral_modifiers(a, 101 * STEP)["fear"]
print(json.dumps({"now": now, "next": nxt, "bond": a.relationships[2].bond_strength,
                  "unit": so.AGENT_TIME_UNIT, "step": STEP, "skill_year": a.memories[-1].year}))
"""


def probe(flag):
    env = dict(os.environ, NEXUS_AGENT_MEMORY=flag, PYTHONHASHSEED="0")
    r = subprocess.run([sys.executable, "-c", PROBE], cwd=str(ROOT / "codigo"), env=env,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


off, on = probe("0"), probe("1")
# Apagado: el comportamiento histórico, con recuerdos y vínculos muertos al paso siguiente.
assert off["now"] > 0 and off["next"] == 0 and off["bond"] < 1e-9 and off["skill_year"] == 3, off
# Encendido: un paso de evolución es un paso de memoria.
assert on["unit"] == on["step"] and on["skill_year"] == 100 * on["step"], on
assert 0.9 * on["now"] < on["next"] < on["now"] and on["bond"] == 0.5, on
print("MEMORIA DE AGENTES: PASS", {"miedo_paso_siguiente": {"off": off["next"], "on": round(on["next"], 4)}})
