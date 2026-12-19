"""Prueba end-to-end del servidor MCP stdlib por stdin/stdout (JSON-RPC 2.0)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "mcp" / "nexus_mcp_server.py"
assert SERVER.exists()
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
]
payload = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in msgs)
out, err = p.communicate(payload, timeout=120)
assert p.returncode == 0, (p.returncode, err[:1000])
lines = [l for l in out.splitlines() if l.strip()]
assert len(lines) >= 6, (len(lines), out, err)
resps = [json.loads(l) for l in lines]
by_id = {}
for r in resps:
    assert r.get("jsonrpc") == "2.0"
    if "id" in r:
        by_id[r["id"]] = r
assert by_id[1]["result"]["serverInfo"]["name"] == "nexus-causal-mcp"
assert by_id[1]["result"]["capabilities"]["tools"] == {}
tools = by_id[2]["result"]["tools"]
names = {t["name"] for t in tools}
assert names == {"nexus_batch_simulate", "nexus_validate_causal_dag",
                 "nexus_mutate_social_law", "nexus_query_realworld"}, names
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
print("MCP PASS", {"tools": sorted(names), "batch_first": batch["results"][0]["final_hash"],
                   "dag_max_c": dag["max_centrality"], "mut_equation": mut["equation"],
                   "realworld_obs": rw["total_observaciones"]})
