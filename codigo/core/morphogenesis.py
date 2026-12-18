"""
Desarrollo embrionario sobre grafo — Fenotipo V2.

La forma NO es una cuadrícula de animal ni una tabla de rasgos: es un grafo
dirigido de nodos/aristas producido por un programa determinista. Cualquier
topología es válida: filamento, red, colonia, cristal, enjambre, simbiosis.

No hay RNG global ni fork dentro del desarrollo: la regla aplicable se elige
por hash de (nodo, regla, iteración). El estado inicial y las reglas vienen del
genoma. Mismo genoma → mismo grafo, siempre.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib
import math
from collections import Counter, deque

OPERATIONS = (
    "crecer", "ramificar", "fusionar", "brotar",
    "fragmentar", "diferenciar", "contraer", "cristalizar",
)

# Costo energético por operación (adimensional, calibrable en difficulty.py)
COST = {
    "crecer": 1.0, "ramificar": 1.2, "fusionar": 0.6, "brotar": 1.5,
    "fragmentar": 0.8, "diferenciar": 0.5, "contraer": -0.4, "cristalizar": 1.0,
}


def _choice(key: tuple, n: int) -> int:
    """Selección determinista sin RNG."""
    if n <= 0:
        return 0
    raw = ("%s|%s|%s|%s" % key).encode("utf-8")
    h = int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")
    return h % n


def _new_node(graph: dict, tipo: str, x: int, y: int, energia: float) -> int:
    nid = graph["next_id"]
    graph["next_id"] += 1
    graph["nodes"][nid] = {
        "id": nid, "tipo": tipo, "x": x, "y": y,
        "energia": round(float(energia), 6), "estado": {},
    }
    return nid


def _link(graph: dict, a: int, b: int, tipo: str = "union") -> None:
    if a == b or any(e["a"] == a and e["b"] == b for e in graph["edges"]):
        return
    graph["edges"].append({"a": a, "b": b, "tipo": tipo, "conductancia": 1.0})


def _operate(graph: dict, op: str, nid: int, it: int) -> bool:
    """Aplica una operación. Devuelve False si no fue aplicable."""
    node = graph["nodes"].get(nid)
    if node is None:
        return False
    x, y = node["x"], node["y"]
    if op == "crecer":
        c = _new_node(graph, node["tipo"], x + 1, y, node["energia"] * 0.8)
        _link(graph, nid, c, "crecimiento")
    elif op == "ramificar":
        c = _new_node(graph, node["tipo"], x, y + 1, node["energia"] * 0.7)
        _link(graph, nid, c, "rama")
    elif op == "fusionar":
        otros = [n for n in graph["nodes"] if n != nid]
        if not otros:
            return False
        idx = _choice((nid, it, "fusion", len(otros)), len(otros))
        _link(graph, nid, otros[idx], "fusion")
    elif op == "brotar":
        b = _new_node(graph, node["tipo"], x - 1, y, node["energia"] * 0.6)
        _link(graph, nid, b, "yema")
    elif op == "fragmentar":
        node["estado"]["fragmentado"] = True
        node["energia"] *= 0.5
    elif op == "diferenciar":
        node["tipo"] = "%s_dif" % node["tipo"]
    elif op == "contraer":
        if len(graph["nodes"]) <= 1:
            return False
        victim = _choice((nid, it, "contraer", len(graph["nodes"])), len(graph["nodes"]))
        vid = list(graph["nodes"])[victim]
        if vid != nid:
            graph["nodes"].pop(vid, None)
            graph["edges"] = [e for e in graph["edges"] if vid not in (e["a"], e["b"])]
    elif op == "cristalizar":
        node["estado"]["cristalizado"] = True
        node["energia"] *= 1.1
    else:
        return False
    return True


def develop(
    genome_block: bytes,
    energy_budget: float,
    *,
    max_iter: int = 12,
    initial_type: str = "semilla",
) -> dict:
    """Desarrolla un grafo desde un bloque de reglas del genoma.

    `energy_budget` acota el número de nodos: la escasez trunca el desarrollo,
    no produce una versión "fea" de una forma previa.
    """
    payload = bytes(genome_block) or b"\x00"
    ops = tuple(OPERATIONS[i % len(OPERATIONS)] for i in payload[:16]) or OPERATIONS
    n_iter = 2 + sum(b % 3 for b in payload[-4:]) if len(payload) > 4 else 4
    n_iter = max(2, min(max_iter, n_iter))
    max_nodes = max(1, int(max(1.0, float(energy_budget)) / 1.0))

    graph = {"nodes": {}, "edges": [], "next_id": 0}
    root = _new_node(graph, initial_type, 0, 0, float(energy_budget))
    spent = 0.0
    hitos = []
    for it in range(n_iter):
        ids = list(graph["nodes"])
        for nid in ids:
            if len(graph["nodes"]) >= max_nodes:
                break
            node = graph["nodes"].get(nid)
            if node is None:
                continue
            idx = _choice((nid, it, "rule", len(ops)), len(ops))
            op = ops[idx]
            cost = COST.get(op, 1.0)
            if spent + cost > max_nodes + 2.0:
                continue
            if _operate(graph, op, nid, it):
                spent += max(0.0, cost)
        if it in (n_iter // 2, n_iter - 1):
            hitos.append({"iter": it, "nodos": len(graph["nodes"]), "aristas": len(graph["edges"])})

    forma = {
        "nodes": [graph["nodes"][k] for k in sorted(graph["nodes"])],
        "edges": graph["edges"],
        "iteraciones": n_iter,
        "hitos": hitos,
        "energia_gastada": round(spent, 6),
        "truncado": len(graph["nodes"]) >= max_nodes,
    }
    forma["hash_forma"] = hashlib.sha256(
        repr((forma["nodes"], forma["edges"])).encode("utf-8")).hexdigest()
    forma["metrics"] = metrics(forma)
    return forma


def metrics(forma: dict) -> dict:
    """Métricas observables del grafo, sin juicio estético."""
    nodes = forma["nodes"]
    edges = forma["edges"]
    if not nodes:
        return {"nodos": 0, "aristas": 0}
    ids = [n["id"] for n in nodes]
    adj: dict[int, list[int]] = {i: [] for i in ids}
    for e in edges:
        adj.setdefault(e["a"], []).append(e["b"])
        adj.setdefault(e["b"], []).append(e["a"])
    degrees = [len(v) for v in adj.values()]
    # componentes y diámetro aproximado por BFS desde el primero
    seen = set(); comps = 0; diameters = []
    for start in ids:
        if start in seen:
            continue
        comps += 1
        q = deque([(start, 0)]); seen.add(start); far = 0
        while q:
            cur, d = q.popleft(); far = max(far, d)
            for nb in adj.get(cur, ()):
                if nb not in seen:
                    seen.add(nb); q.append((nb, d + 1))
        diameters.append(far)
    types = Counter(n["tipo"] for n in nodes)
    total = sum(types.values())
    entropy = -sum((c / total) * math.log(c / total) for c in types.values())
    return {
        "nodos": len(nodes),
        "aristas": len(edges),
        "componentes": comps,
        "grado_medio": round(sum(degrees) / len(degrees), 4),
        "diametro_max": max(diameters) if diameters else 0,
        "ciclos_aprox": max(0, len(edges) - len(nodes) + comps),
        "tipos": dict(types),
        "entropia_tipos": round(entropy, 4),
        "hash_forma": forma.get("hash_forma", ""),
    }
