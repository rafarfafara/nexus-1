"""Servidor MCP NEXUS-1 en stdlib puro (JSON-RPC 2.0 por stdin/stdout).

Tools:
  - nexus_batch_simulate: corre N semillas en paralelo vía nexus_core.dll
  - nexus_validate_causal_dag: valida aciclicidad/anterioridad y centralidad
  - nexus_mutate_social_law: mutación Meta-QSD sobre genoma TLV
  - nexus_query_realworld: consulta las 72 observaciones reales verificadas
  - run_probe_experiment: sonda experimental del Nivel 5 (presupuesto de 3)
"""
from __future__ import annotations

import ctypes
import csv
import hashlib
import json
import os
import sys
import threading
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = {"win32": "nexus_core.dll", "darwin": "libnexus_core.dylib"}.get(sys.platform, "libnexus_core.so")
DLL = os.environ.get("NEXUS_CORE_DLL", str(ROOT / "nexus-core" / "target" / "release" / LIB))


class BatchSeedResult(ctypes.Structure):
    _fields_ = [("seed", ctypes.c_uint64), ("final_hash", ctypes.c_uint64),
                ("max_p", ctypes.c_double), ("total_emerged", ctypes.c_uint32),
                ("total_draws", ctypes.c_uint64)]


class _Dll:
    def __init__(self):
        self.lib = ctypes.CDLL(DLL)
        L = self.lib
        L.nexus_batch_run.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_size_t,
                                      ctypes.c_uint64, ctypes.POINTER(BatchSeedResult)]
        L.nexus_batch_run.restype = ctypes.c_int
        L.nexus_dag_analyze.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_int64),
                                        ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t),
                                        ctypes.c_size_t, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_size_t)]
        L.nexus_dag_analyze.restype = ctypes.c_int
        L.nexus_metaqsd_default_tlv.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32,
                                                ctypes.POINTER(ctypes.c_uint32)]
        L.nexus_metaqsd_default_tlv.restype = ctypes.c_int
        L.nexus_metaqsd_mutate.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32, ctypes.c_uint32,
                                           ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
                                           ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32,
                                           ctypes.POINTER(ctypes.c_uint32)]
        L.nexus_metaqsd_mutate.restype = ctypes.c_int
        L.nexus_metaqsd_equation.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32,
                                            ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32,
                                            ctypes.POINTER(ctypes.c_uint32)]
        L.nexus_metaqsd_equation.restype = ctypes.c_int
        L.nexus_metaqsd_rules_hash.argtypes = L.nexus_metaqsd_equation.argtypes
        L.nexus_metaqsd_rules_hash.restype = ctypes.c_int

    @staticmethod
    def _buf(n=4096):
        return (ctypes.c_uint8 * n)()


_DLL = None


def dll():
    global _DLL
    if _DLL is None:
        _DLL = _Dll()
    return _DLL


def tool_batch(args):
    seeds = [int(s) for s in args.get("seeds", [])]
    steps = int(args.get("steps_per_seed", 1000))
    if not seeds:
        return {"error": "seeds vacío"}
    arr = (ctypes.c_uint64 * len(seeds))(*seeds)
    out = (BatchSeedResult * len(seeds))()
    rc = dll().lib.nexus_batch_run(arr, len(seeds), steps, out)
    if rc != 0:
        return {"error": "nexus_batch_run rc=%d" % rc}
    return {"results": [{"seed": r.seed, "final_hash": "%016x" % r.final_hash,
                         "final_hash_u64": int(r.final_hash), "max_p": r.max_p,
                         "total_emerged": int(r.total_emerged),
                         "total_draws": int(r.total_draws)} for r in out]}


def tool_dag(args):
    events = args.get("events")
    if events is None:
        return {"error": "faltan events"}
    n = len(events)
    keys = [str(e.get("event_id", i)) for i, e in enumerate(events)]
    if len(set(keys)) != n:
        return {"ok": False, "error": "event_id repetido: %s" % next(k for k in keys if keys.count(k) > 1)}
    ids = (ctypes.c_uint64 * n)()
    years = (ctypes.c_int64 * n)()
    idx = {}
    for i, e in enumerate(events):
        eid = e.get("event_id", str(i))
        try:
            v = int(eid, 16) if isinstance(eid, str) else int(eid)
        except ValueError:  # hash() cambia en cada proceso; SHA-256 no
            v = int(hashlib.sha256(eid.encode("utf-8")).hexdigest()[:16], 16)
        ids[i] = v & ((1 << 64) - 1)
        years[i] = int(e.get("year", 0))
        idx[keys[i]] = i
    ef, et, missing = [], [], set()
    for i, e in enumerate(events):
        for p in e.get("parent_event_ids", []) or []:
            if str(p) in idx:
                ef.append(idx[str(p)]); et.append(i)
            else:
                missing.add(str(p))
    m = len(ef)
    pf = (ctypes.c_size_t * m)(*ef) if m else None
    pt = (ctypes.c_size_t * m)(*et) if m else None
    outc = (ctypes.c_double * n)()
    err = ctypes.c_size_t(0)
    rc = dll().lib.nexus_dag_analyze(ids, years, pf, pt, n, m, outc, ctypes.byref(err))
    if rc != 0:
        return {"ok": False, "rc": rc, "error_node": int(err.value), "acyclic": rc != -1,
                "temporal_ok": rc != -2}
    scores = list(outc)
    top = sorted(range(n), key=lambda i: (-scores[i], i))[:5]
    return {"ok": True, "rc": 0, "acyclic": True, "temporal_ok": True,
            "n_nodes": n, "n_edges": m, "missing_parents": sorted(missing)[:20],
            "n_missing_parents": len(missing),
            "max_centrality": max(scores) if scores else 0.0,
            "top_centrality": [{"index": i, "score": scores[i]} for i in top]}


def tool_mutate(args):
    rules_hex = args.get("rules_tlv_hex")
    if rules_hex:
        tlv = bytes.fromhex(rules_hex)
    else:
        out = dll()._buf(); n = ctypes.c_uint32(0)
        rc = dll().lib.nexus_metaqsd_default_tlv(out, len(out), ctypes.byref(n))
        if rc != 0:
            return {"error": "default tlv rc=%d" % rc}
        tlv = bytes(out[:n.value])
    op_map = {"punto": 0, "duplicacion": 1, "delecion": 2, "recombinacion": 3}
    op_name = args.get("operation") or args.get("op") or "punto"
    op = op_map.get(op_name)
    if op is None:
        return {"error": "operation inválida"}
    params = args.get("params") or [0, 50, 0, 0]
    p = [int(params[i]) if i < len(params) else 0 for i in range(4)]
    inp = (ctypes.c_uint8 * len(tlv))(*tlv)
    out = dll()._buf(); n = ctypes.c_uint32(0)
    rc = dll().lib.nexus_metaqsd_mutate(inp, len(tlv), op, p[0], p[1], p[2], p[3],
                                        out, len(out), ctypes.byref(n))
    if rc != 0:
        return {"error": "mutate rc=%d" % rc}
    new_tlv = bytes(out[:n.value])
    eq_buf = dll()._buf(); eq_n = ctypes.c_uint32(0)
    dll().lib.nexus_metaqsd_equation((ctypes.c_uint8 * len(new_tlv))(*new_tlv), len(new_tlv),
                                     eq_buf, len(eq_buf), ctypes.byref(eq_n))
    hs_buf = dll()._buf(); hs_n = ctypes.c_uint32(0)
    dll().lib.nexus_metaqsd_rules_hash((ctypes.c_uint8 * len(new_tlv))(*new_tlv), len(new_tlv),
                                       hs_buf, len(hs_buf), ctypes.byref(hs_n))
    return {"operation": op_name, "tlv_hex": new_tlv.hex(),
            "equation": bytes(eq_buf[:eq_n.value]).decode("utf-8"),
            "rules_hash": bytes(hs_buf[:hs_n.value]).decode("ascii")}


COL_MAP = {
    "owid_inflation.csv": (("Code", "ARG", "Year"), {"inflacion_anual_pct": ("Inflation, consumer prices (annual %)", "% anual")}),
    "owid_co2.csv": (("Code", "ARG", "Year"), {"co2_per_capita": ("CO₂ emissions per capita", "toneladas por persona")}),
    "owid_co2_data_argentina.csv": (("iso_code", "ARG", "year"), {
        "gdp_usd": ("gdp", "USD corrientes"), "poblacion": ("population", "personas"),
        "co2_mt": ("co2", "millones de toneladas"), "metano_mt": ("methane", "millones de toneladas CO₂eq"),
        "oxido_nitroso_mt": ("nitrous_oxide", "millones de toneladas CO₂eq"),
        "energia_per_capita_kwh": ("energy_per_capita", "kWh por persona"),
        "trade_co2_share_pct": ("trade_co2_share", "% del CO₂"),
        "temperatura_cambio_por_co2": ("temperature_change_from_co2", "°C")}),
    "owid_undernourishment_argentina.csv": (("Entity", "Argentina", "Year"),
        {"prevalencia_desnutricion_pct": ("Prevalence of undernourishment (World Bank 2017 & UN FAO SOFI (2018))", "% población")}),
}


YEAR_WINDOWS = {
    "owid_inflation.csv": (2018, 2024),
    "owid_co2.csv": (2018, 2024),
    "owid_co2_data_argentina.csv": (2018, 2024),
    "owid_undernourishment_argentina.csv": (2012, 2015),
}


def tool_realworld(args):
    data_dir = ROOT / "realworld" / "data"
    proc = json.loads((data_dir / "procedencia.json").read_text(encoding="utf-8"))
    var_filter = args.get("variable")
    year_from = args.get("year_from")
    year_to = args.get("year_to")
    obs = []
    for f in proc.get("fuentes", []):
        name = f.get("archivo")
        if name not in COL_MAP:
            continue
        (cpais, vpais, cyanio), cols = COL_MAP[name]
        with open(data_dir / name, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get(cpais) != vpais:
                    continue
                try:
                    year = int(row[cyanio])
                except Exception:
                    continue
                wy0, wy1 = YEAR_WINDOWS.get(name, (0, 9999))
                if not (wy0 <= year <= wy1):
                    continue
                if year_from is not None and year < int(year_from):
                    continue
                if year_to is not None and year > int(year_to):
                    continue
                for var, (col, unit) in cols.items():
                    if var_filter and var != var_filter:
                        continue
                    raw = row.get(col)
                    if raw in (None, ""):
                        continue
                    try:
                        val = float(raw)
                    except Exception:
                        continue
                    obs.append({"variable": var, "valor": val, "unidad": unit,
                                "fecha": date(year, 12, 31).isoformat(),
                                "fuente": f.get("url"), "licencia": f.get("licencia", proc.get("licencia"))})
    return {"pais": proc.get("pais"), "licencia": proc.get("licencia"),
            "total_observaciones": len(obs), "observaciones": obs,
            "procedencia": proc.get("fuentes")}


# Sesiones de sondeo aisladas por (session_id, universe_id). Un servidor
# compartido ya no comparte presupuesto entre clientes que usen distinto
# session_id; el acceso al registro está protegido con un lock.
_PROBE_SESSIONS = {}
_PROBE_LOCK = threading.Lock()
_MAX_PROBE_SESSIONS = 4096


_PROBE_ITEMS = None


def _probe_items():
    """universe_id -> ítem de Nivel 5 de los benchmarks vigentes (v2.2 en adelante).

    NEXUS_PROBE_BENCH agrega el JSONL con respuestas de un examen privado.
    """
    global _PROBE_ITEMS
    if _PROBE_ITEMS is None:
        bench = ROOT / "benchmark"
        paths = [bench / ("causal_bench_%s_500.jsonl" % v) for v in ("v2_2", "v3", "v3_1_en", "v3_1")]
        if os.environ.get("NEXUS_PROBE_BENCH"):
            paths.append(Path(os.environ["NEXUS_PROBE_BENCH"]))
        items = {}
        for path in paths:
            if not path.exists():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                gt = (json.loads(line).get("ground_truth") or {}) if line.strip() else {}
                if gt.get("probe_law") and gt.get("universe_id"):
                    # v3.1 comparte universos entre idiomas: vale el nombre de cualquiera.
                    prev = items.get(gt["universe_id"], {}).get("shown_names", {})
                    canonical = gt.get("canary_alias") or {b: b for b in gt.get("allowed_variables") or ()}
                    items[gt["universe_id"]] = dict(
                        gt, shown_names={**prev, **{shown: c for c, shown in canonical.items()}})
        _PROBE_ITEMS = items
    return _PROBE_ITEMS


def _new_probe_session(uid, pu):
    gt = _probe_items().get(uid)
    if gt is None:
        return pu.ProbeSession(uid, max_probes=pu.MAX_PROBES)
    alias = gt["shown_names"]
    limit = int(gt.get("max_probes", pu.MAX_PROBES))
    if gt.get("probe_version") == "v3":
        import nexus_v3
        return nexus_v3.ProbeSessionV3(uid, law=gt["probe_law"], max_probes=limit, alias=alias,
                                       allowed_pairs=gt.get("allowed_pairs_canonical"))
    return pu.ProbeSessionV22(uid, law=gt["probe_law"], max_probes=limit, alias=alias)


def tool_probe(args):
    """Sonda del universo oculto del Nivel 5 con presupuesto estricto de 3 llamadas."""
    bench_dir = str(ROOT / "benchmark")
    if bench_dir not in sys.path:
        sys.path.insert(0, bench_dir)
    import probe_universe as pu
    uid = str(args.get("universe_id", ""))
    current = uid in _probe_items()
    if not current and pu.resolve_token(uid) is None:
        return {"ok": False, "error": "universe_id invalido"}
    # El modelo elige session_id: si contara, cambiarlo le daría sondas ilimitadas. En los
    # benchmarks vigentes el presupuesto es por universo y por proceso (un cliente stdio).
    sid = "default" if current else str(args.get("session_id") or "default")
    if "variable" not in args or "value" not in args:
        return {"ok": False, "error": "faltan variable/value"}
    key = (sid, uid)
    with _PROBE_LOCK:
        sess = _PROBE_SESSIONS.get(key)
        if sess is None:
            if len(_PROBE_SESSIONS) >= _MAX_PROBE_SESSIONS:
                _PROBE_SESSIONS.pop(next(iter(_PROBE_SESSIONS)), None)
            sess = _new_probe_session(uid, pu)
            _PROBE_SESSIONS[key] = sess
        return sess.run(args.get("variable"), args.get("value"))


TOOLS = [
    {"name": "nexus_batch_simulate",
     "description": "Simula N semillas en paralelo con el motor Rust (nexus_batch_run).",
     "inputSchema": {"type": "object", "properties": {
         "seeds": {"type": "array", "items": {"type": "integer", "minimum": 0}},
         "steps_per_seed": {"type": "integer", "minimum": 1, "default": 1000}},
         "required": ["seeds"], "additionalProperties": False}},
    {"name": "nexus_validate_causal_dag",
     "description": "Valida aciclicidad y anterioridad temporal de un CausalDAG y devuelve la centralidad causal.",
     "inputSchema": {"type": "object", "properties": {
         "events": {"type": "array", "items": {"type": "object", "properties": {
             "event_id": {"type": ["string", "integer"]}, "year": {"type": "integer"},
             "parent_event_ids": {"type": "array", "items": {"type": ["string", "integer"]}}},
             "required": ["event_id", "year"]}}},
         "required": ["events"], "additionalProperties": False}},
    {"name": "nexus_mutate_social_law",
     "description": "Aplica una mutación Meta-QSD sobre una ley social TLV y devuelve la ecuación resultante.",
     "inputSchema": {"type": "object", "properties": {
         "rules_tlv_hex": {"type": "string"},
         "operation": {"type": "string", "enum": ["punto", "duplicacion", "delecion", "recombinacion"]},
         "params": {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4}},
         "required": ["operation"], "additionalProperties": False}},
    {"name": "nexus_query_realworld",
     "description": "Consulta las 72 observaciones verificadas con SHA-256 del Modo Mundo Real.",
     "inputSchema": {"type": "object", "properties": {
         "variable": {"type": "string"}, "year_from": {"type": "integer"}, "year_to": {"type": "integer"}},
         "required": [], "additionalProperties": False}},
    {"name": "run_probe_experiment",
     "description": "Nivel 5: sonda un universo oculto (hasta 3 llamadas por universe_id) y devuelve p. Sirve para v2.2 y v3; en los universos legados v2.0/v2.1, session_id aísla el presupuesto entre clientes.",
     "inputSchema": {"type": "object", "properties": {
         "universe_id": {"type": "string"},
         "variable": {"type": "string"},
         "value": {"type": "number", "minimum": 0.0, "maximum": 1.0},
         "session_id": {"type": "string", "description": "solo universos legados v2.0/v2.1: el presupuesto de 3 sondas es independiente por sesión"}},
         "required": ["universe_id", "variable", "value"], "additionalProperties": False}},
]
HANDLERS = {"nexus_batch_simulate": tool_batch, "nexus_validate_causal_dag": tool_dag,
            "nexus_mutate_social_law": tool_mutate, "nexus_query_realworld": tool_realworld,
            "run_probe_experiment": tool_probe}


def handle(msg):
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "nexus-causal-mcp", "version": "1.0.0"}}}
    if method in ("notifications/initialized", "notifications/cancelled") or (mid is None and method):
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        if name not in HANDLERS:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "tool desconocida: %s" % name}}
        try:
            result = HANDLERS[name](params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                "isError": bool(isinstance(result, dict) and result.get("error"))}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if mid is not None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "método no encontrado"}}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception as e:
            print(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}), flush=True)
            continue
        if not isinstance(msg, dict):
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "se espera un objeto JSON-RPC"}}
        else:
            resp = handle(msg)
        if resp is not None:
            print(json.dumps(resp, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
