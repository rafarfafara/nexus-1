"""Paridad Rust (nexus_core.dll) ↔ Python para A (power vector TLV/grafo) y B (Meta-QSD)."""
import copy
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "codigo"))
from core.rust_bridge import RustBridge
from core import power_vector as pv
from core import meta_qsd as mq

bridge = RustBridge()
print("DLL:", bridge.path)

# ---------------- A: power vector ----------------
legacy_graph_py = pv.graph_edges(pv.LEGACY_EDGES)
legacy_bits_py = pv.graph_to_bytes(legacy_graph_py)
legacy_bits_rs = bridge.power_legacy_graph()
assert legacy_bits_py == legacy_bits_rs, "grafo legado bits distinto"
assert pv.graph_to_bytes(pv.bytes_to_graph(legacy_bits_rs)) == legacy_bits_rs
edges_rs = sorted(tuple(e) for e in pv.graph_edges(pv.bytes_to_graph(legacy_bits_rs)))
assert edges_rs == sorted(tuple(e) for e in legacy_graph_py)
assert {tuple(e) for e in pv.graph_edges(pv.bytes_to_graph(legacy_bits_rs))} == {tuple(e) for e in pv.graph_edges(pv.LEGACY_EDGES)}

def mkvec(seed_vals):
    # seed_vals: 15 valores en orden de PRIMITIVES (pol, econ, ia)
    return {
        "politica": dict(zip(pv.PRIMITIVES["politica"], seed_vals[:5])),
        "economia": dict(zip(pv.PRIMITIVES["economia"], seed_vals[5:10])),
        "ia": dict(zip(pv.PRIMITIVES["ia"], seed_vals[10:15])),
    }

samples = [
    mkvec([0.0, 0.1, 0.25, 0.333, 0.5, 0.75, 0.99, 1.0, 0.2, 0.4, 0.6, 0.8, 0.15, 0.45, 0.85]),
    mkvec([0.29, 0.85, 0.20, 0.90, 0.95, 0.35, 0.85, 0.20, 0.88, 0.92, 0.80, 0.85, 0.15, 0.90, 0.88]),
    pv.derive_initial_vector(type("C", (), {
        "id": 1, "political_institutions": {"sufragio": 0.3, "representacion": 0.4, "burocracia": 0.7},
        "literacy": {"elite": 0.8, "media": 0.6, "masa": 0.5}, "kardashev_reflexive": 3.0,
        "ai_level": 0.4, "automation_rate": 0.5, "media_reach": 0.6, "tech_level": 0.7,
        "trade_agreement_ids": [1, 2], "justice_effectiveness": 0.5, "corruption": 0.25,
        "information_persistence": False, "collective_memory": [1, 2, 3],
        "institutions": {"a", "b", "c"}, "simulation_awareness": 0.1,
    })(), type("S", (), {"ai_entities": {}})()),
]
for idx, vec in enumerate(samples):
    pol, econ, ia = pv._vec_arrays(vec)
    h_py = pv.structural_hash(vec, legacy_graph_py)
    # hash con grafo legado
    h_rs = bridge.power_structural_hash(pol, econ, ia, legacy_bits_rs)
    assert h_rs == h_py, (idx, h_rs, h_py)
    tlv_py = pv.encode_power_tlv(vec, legacy_graph_py)
    tlv_rs = bridge.power_tlv_encode(pol, econ, ia, legacy_bits_rs)
    assert tlv_rs == tlv_py, (idx, tlv_rs.hex(), tlv_py.hex())
    vals, bits = bridge.power_tlv_decode(tlv_py)
    assert bits == legacy_bits_rs
    decoded = mkvec(vals)
    assert decoded == pv.decode_power_tlv(tlv_py)[0], (idx, decoded, pv.decode_power_tlv(tlv_py)[0])

# fuera del grafo legado: un grafo con aristas autónomas
g2 = sorted({tuple(e) for e in legacy_graph_py} | {("memoria:archivo", "decision:archivo"),
                                     ("decision:archivo", "decision:consenso")})
bits2 = pv.graph_to_bytes(g2)
vec = samples[1]
pol, econ, ia = pv._vec_arrays(vec)
assert bridge.power_structural_hash(pol, econ, ia, bits2) == pv.structural_hash(vec, g2)
assert bridge.power_tlv_encode(pol, econ, ia, bits2) == pv.encode_power_tlv(vec, g2)

# salto arquitectónico
vec0 = mkvec([0.5] * 15)
lp, le, li = pv._vec_arrays(vec0)
lv_py, lg_py, rep_py = pv.architectural_leap(vec0, legacy_graph_py)
lv_rs, lb_rs = bridge.power_architectural_leap(lp, le, li, legacy_bits_rs, 0.30)
lv_rs_dict = mkvec(lv_rs)
assert lv_rs_dict == lv_py, (lv_rs_dict, lv_py)
lg_rs = pv.graph_edges(pv.bytes_to_graph(lb_rs))
assert sorted(map(tuple, lg_rs)) == sorted(map(tuple, lg_py))
h_leap_py = pv.structural_hash(lv_py, lg_py)
h_leap_rs = bridge.power_structural_hash(*pv._vec_arrays(lv_rs_dict), lb_rs)
assert h_leap_rs == h_leap_py == "457b166bd9916566", (h_leap_rs, h_leap_py)
assert h_leap_rs not in pv.legacy_baseline_hashes()
edges_set = {tuple(e) for e in lg_py}
assert ("decision:archivo", "decision:consenso") in edges_set
assert ("decision:agente_autonomo", "decision:consenso") in edges_set
assert ("decision:humano", "ejecucion:humano") not in edges_set
print("A POWER RUST↔PY: PASS", {"samples": len(samples), "leap_hash": h_leap_rs,
                                 "tlv_bytes": len(tlv_rs), "legacy_bits": len(legacy_bits_rs)})

# ---------------- B: Meta-QSD ----------------
rules0 = mq.default_rules()
tlv0_py = mq.encode_rules(rules0)
tlv0_rs = bridge.meta_default_tlv()
assert tlv0_rs == tlv0_py, (tlv0_rs.hex(), tlv0_py.hex())
assert bridge.meta_rules_hash(tlv0_rs) == mq.rules_hash(rules0)
assert bridge.meta_equation(tlv0_rs) == mq.equation_string(rules0)

factor_sets = [
    {k: 0.8 for k in mq.FACTOR_POOL},
    {k: (0.1 + 0.1 * i) for i, k in enumerate(mq.FACTOR_POOL)},
    {k: [0.93, 0.22, 0.67, 0.41, 0.05, 0.78, 0.34, 0.56][i] for i, k in enumerate(mq.FACTOR_POOL)},
]
for fs in factor_sets:
    p_py = mq.evaluate(rules0, fs)["p"]
    p_rs = bridge.meta_evaluate(tlv0_rs, [fs[k] for k in mq.FACTOR_POOL])
    assert abs(p_rs - p_py) < 1e-12, (p_rs, p_py)

class SeqRng:
    """RNG guionado para forzar los mismos randint en Python y en Rust."""
    def __init__(self, vals):
        self.vals = list(vals)
    def randint(self, low, high):
        v = self.vals.pop(0)
        assert low <= v <= high, (low, high, v)
        return v

ops_tests = [
    ("punto", 0, [1, 137], lambda: (0, 1, 137, 0, 0)),
    ("duplicacion", 1, [2, 1, 45, 0], lambda: (1, 2, 1, 45, 0)),
    ("duplicacion", 1, [0, 3, 100, 1], lambda: (1, 0, 3, 100, 1)),
    ("delecion", 2, [2], lambda: (2, 2, 0, 0, 0)),
    ("recombinacion", 3, [3, 42], lambda: (3, 3, 42, 0, 0)),
]
op_names = ("punto", "duplicacion", "delecion", "recombinacion")
for op_name, op_code, rng_vals, mkparams in ops_tests:
    r_py, rep = mq.mutate_rules(rules0, op_name, SeqRng(rng_vals))
    _, p0, p1, p2, p3 = mkparams()
    tlv_py = mq.encode_rules(r_py)
    tlv_rs = bridge.meta_mutate(tlv0_rs, op_code, p0, p1, p2, p3)
    assert tlv_rs == tlv_py, (op_name, rng_vals, tlv_rs.hex(), tlv_py.hex())
    assert bridge.meta_rules_hash(tlv_rs) == mq.rules_hash(r_py)
    assert bridge.meta_equation(tlv_rs) == mq.equation_string(r_py), (
        bridge.meta_equation(tlv_rs), mq.equation_string(r_py))
    for fs in factor_sets:
        p_py = mq.evaluate(r_py, fs)["p"]
        p_rs = bridge.meta_evaluate(tlv_rs, [fs[k] for k in mq.FACTOR_POOL])
        assert abs(p_rs - p_py) < 1e-12, (op_name, p_rs, p_py)

# cadena: mutar un TLV producido por Rust con otra mutación Rust y comparar con Python
r_chain = copy.deepcopy(rules0)
tlv_chain = tlv0_rs
chain = [("punto", 0, [0, 80], (0, 0, 80, 0, 0)),
         ("duplicacion", 1, [1, 0, 62, 1], (1, 1, 0, 62, 1)),
         ("recombinacion", 3, [4, 17], (3, 4, 17, 0, 0))]
for op_name, op_code, rng_vals, (opc, p0, p1, p2, p3) in chain:
    r_chain, _ = mq.mutate_rules(r_chain, op_name, SeqRng(rng_vals))
    tlv_chain = bridge.meta_mutate(tlv_chain, opc, p0, p1, p2, p3)
    assert tlv_chain == mq.encode_rules(r_chain)
assert bridge.meta_equation(tlv_chain) == mq.equation_string(r_chain)
print("B META-QSD RUST↔PY: PASS", {"ops_probadas": len(ops_tests),
                                    "cadena_tlv_bytes": len(tlv_chain),
                                    "hash_final": bridge.meta_rules_hash(tlv_chain),
                                    "ecuacion": mq.equation_string(r_chain)})
print("PARIDAD RUST-PYTHON A/B: PASS")
