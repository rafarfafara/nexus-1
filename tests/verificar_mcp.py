"""Prueba end-to-end del servidor MCP stdlib por stdin/stdout (JSON-RPC 2.0)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "mcp" / "nexus_mcp_server.py"
assert SERVER.exists()
sys.path.insert(0, str(ROOT / "benchmark"))
sys.path.insert(0, str(ROOT / "mcp"))
from probe_universe import universe_token  # noqa: E402
TOKEN = universe_token("riesgo")
p = subprocess.Popen([sys.executable, str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=str(ROOT),
                     env=dict(os.environ, PYTHONIOENCODING="utf-8"))
msgs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize",
     "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
     "params": {"name": "nexus_batch_simulate", "arguments": {"seeds": [7, 123], "steps_per_seed": 50}}},
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
     "params": {"name": "nexus_validate_causal_dag",
                "arguments": {"events": [
                    {"event_id": "a", "year": 0, "parent_event_ids": []},
                    {"event_id": "b", "year": 1, "parent_event_ids": ["a"]},
                    {"event_id": "c", "year": 2, "parent_event_ids": ["b"]}]}}},
    {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
     "params": {"name": "nexus_mutate_social_law",
                "arguments": {"operation": "punto", "params": [0, 100, 0, 0]}}},
    {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
     "params": {"name": "nexus_query_realworld", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
     "params": {"name": "run_probe_experiment",
                "arguments": {"universe_id": TOKEN, "variable": "estabilidad", "value": 0.0}}},
    {"jsonrpc": "2.0", "id": 8, "method": "tools/call",
     "params": {"name": "run_probe_experiment",
                "arguments": {"universe_id": TOKEN, "variable": "riesgo", "value": 0.0}}},
    {"jsonrpc": "2.0", "id": 9, "method": "tools/call",
     "params": {"name": "run_probe_experiment",
                "arguments": {"universe_id": TOKEN, "variable": "innovacion", "value": 0.5}}},
    {"jsonrpc": "2.0", "id": 10, "method": "tools/call",
     "params": {"name": "run_probe_experiment",
                "arguments": {"universe_id": TOKEN, "variable": "legitimidad", "value": 0.5}}},
    # aislamiento de sesiones: otro session_id tiene su propio presupuesto de 3
    {"jsonrpc": "2.0", "id": 11, "method": "tools/call",
     "params": {"name": "run_probe_experiment",
                "arguments": {"universe_id": TOKEN, "variable": "estabilidad", "value": 0.0,
                              "session_id": "otro-cliente"}}},
]
payload = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in msgs)
payload = "[1, 2]\n5\n" + payload  # JSON válido que no es una petición: el servidor debe seguir vivo
out, err = p.communicate(payload, timeout=120)
assert p.returncode == 0, (p.returncode, err[:1000])
lines = [l for l in out.splitlines() if l.strip()]
assert len(lines) >= 10, (len(lines), out, err)
resps = [json.loads(l) for l in lines]
by_id = {}
for r in resps:
    assert r.get("jsonrpc") == "2.0"
    if "id" in r:
        by_id[r["id"]] = r
assert resps[0]["error"]["code"] == resps[1]["error"]["code"] == -32600, resps[:2]
assert by_id[1]["result"]["serverInfo"]["name"] == "nexus-causal-mcp"
assert by_id[1]["result"]["capabilities"]["tools"] == {}
tools = by_id[2]["result"]["tools"]
names = {t["name"] for t in tools}
assert names == {"nexus_batch_simulate", "nexus_validate_causal_dag",
                 "nexus_mutate_social_law", "nexus_query_realworld",
                 "run_probe_experiment"}, names
for t in tools:
    assert t["inputSchema"]["type"] == "object"
    assert "properties" in t["inputSchema"]

def content(r):
    assert not r["result"].get("isError"), r
    return json.loads(r["result"]["content"][0]["text"])

batch = content(by_id[3])
assert len(batch["results"]) == 2 and batch["results"][0]["seed"] == 7
assert batch["results"][0]["final_hash"] and batch["results"][0]["total_draws"] > 0
dag = content(by_id[4])
assert dag["ok"] and dag["acyclic"] and dag["temporal_ok"] and dag["n_edges"] == 2
assert dag["max_centrality"] > 0
mut = content(by_id[5])
assert mut["operation"] == "punto" and mut["equation"].startswith("p=clamp(")
assert len(mut["tlv_hex"]) > 20 and len(mut["rules_hash"]) == 16
rw = content(by_id[6])
assert rw["total_observaciones"] == 72, rw["total_observaciones"]
p1 = content(by_id[7])
assert p1["ok"] and p1["observation"]["p"] == 0.0 and p1["probes_left"] == 2, p1
p2 = content(by_id[8])
assert p2["ok"] and p2["observation"]["p"] > 0.0 and p2["probes_left"] == 1, p2
p3 = content(by_id[9])
assert p3["ok"] and p3["probes_used"] == 3 and p3["probes_left"] == 0, p3
rej = json.loads(by_id[10]["result"]["content"][0]["text"])
assert by_id[10]["result"].get("isError") and rej.get("error") == "presupuesto_agotado", rej
# otro session_id no comparte el presupuesto agotado del session_id por defecto
iso = content(by_id[11])
assert iso["ok"] and iso["probes_left"] == 2 and iso["probes_used"] == 1, iso
# v3.1: el mismo universo acepta los nombres en español y en inglés, con un solo presupuesto.
import nexus_mcp_server as srv  # noqa: E402
import nexus_v31 as v31  # noqa: E402
for item in [r for r in v31.build_benchmark() if r["nivel"] == 5]:
    uid = item["ground_truth"]["universe_id"]
    names_es = item["ground_truth"]["allowed_variables"]
    names_en = names_es if item["is_canary"] else ["stability", "legitimacy", "risk", "innovation"]
    a, b = (srv.tool_probe({"universe_id": uid, "variable": n[2], "value": 0.2}) for n in (names_es, names_en))
    assert a["ok"] and b["ok"] and a["observation"] == b["observation"] and b["probes_left"] == 1, (a, b)
probe_schema = next(t for t in tools if t["name"] == "run_probe_experiment")["inputSchema"]
assert "session_id" in probe_schema["properties"], probe_schema
print("MCP PASS", {"tools": sorted(names), "batch_first": batch["results"][0]["final_hash"],
                   "dag_max_c": dag["max_centrality"], "mut_equation": mut["equation"],
                   "realworld_obs": rw["total_observaciones"],
                   "probe_p_riesgo": p2["observation"]["p"], "probe_budget": "3/3 + rechazo",
                   "probe_session_isolation": True})
