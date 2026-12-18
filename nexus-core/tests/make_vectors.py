"""Genera vectores dorados desde el motor Python (oráculo) para el test diferencial Rust."""
import json, os, sys

CODE = r"C:\Users\29647\Documents\kimi\tasks\2026-11-06\20-19-21-a6a36729\nexus0_memoria"
sys.path.insert(0, CODE)

from core.rng import Rng
from core.qsd_pressure import pressure

r = Rng(999)
draws = [r._next_float01() for _ in range(12)]
forked = r.fork(salt="repro:42:1000")
fork_draws = [forked._next_float01() for _ in range(8)]

q_and = pressure(0.8, {"a": 0.9, "b": 0.7, "c": 1.0}, composition="and")["p"]
q_or = pressure(0.8, {"a": 0.2, "b": 0.3}, composition="or")["p"]
q_inh = pressure(0.8, {"a": 0.9, "b": 0.6}, inhibition=("b",))["p"]

out = {
    "seed": 999,
    "draws": draws,
    "fork_salt": "repro:42:1000",
    "fork_draws": fork_draws,
    "q_and": q_and,
    "q_or": q_or,
    "q_inh": q_inh,
}
here = os.path.dirname(__file__)
with open(os.path.join(here, "vectors.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)

rs = """// GENERADO desde el oráculo Python. NO EDITAR A MANO.
pub const SEED: u64 = %d;
pub const DRAWS: &[f64] = &[%s];
pub const FORK_SALT: &str = "%s";
pub const FORK_DRAWS: &[f64] = &[%s];
pub const Q_AND: f64 = %.12f;
pub const Q_OR: f64 = %.12f;
pub const Q_INH: f64 = %.12f;
""" % (
    out["seed"],
    ", ".join(repr(x) for x in draws),
    out["fork_salt"],
    ", ".join(repr(x) for x in fork_draws),
    q_and, q_or, q_inh,
)
with open(os.path.join(here, "vectors.rs"), "w", encoding="utf-8") as f:
    f.write(rs)
print("vectores -> vectors.json y vectors.rs")
