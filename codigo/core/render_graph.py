"""
Render determinista del fenotipo — Fase 5 (fuera del motor).

Dibuja el grafo que el motor produjo. No elige forma: solo proyecta nodos y
aristas a píxeles. Cada color viene de un campo real del fenotipo. Sin PIL.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib
from core.png_writer import write_png

BIOME_BG = {
    "oceano": (12, 28, 55), "selva_tropical": (14, 42, 28),
    "desierto_tropical": (70, 58, 32), "tundra": (40, 48, 56),
    "estepa_templada": (28, 38, 30), "nicho_construido": (35, 30, 48),
}


def _hsv_rgb(h: float, s: float, v: float) -> tuple[int, int, int]:
    h = h % 1.0
    i = int(h * 6)
    f = h * 6 - i
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return (int(r * 255), int(g * 255), int(b * 255))


def _type_color(tipo: str) -> tuple[int, int, int]:
    d = hashlib.sha256(tipo.encode("utf-8")).digest()
    return (60 + d[0] % 140, 60 + d[1] % 140, 60 + d[2] % 140)


def render_phenotype(pheno: dict, path: str, *, scale: int = 8, padding: int = 2,
                     biome: str = "estepa_templada") -> dict:
    """Escribe un PNG con el grafo del fenotipo. Devuelve manifiesto."""
    forma = pheno.get("forma", {})
    nodes = forma.get("nodes", [])
    edges = forma.get("edges", [])
    xs = [n["x"] for n in nodes] or [0]
    ys = [n["y"] for n in nodes] or [0]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    # Los grafos compactos colapsan en pocas celdas: se distribuyen en una
    # cuadrícula determinista (orden de id), sin cambiar el grafo ni el motor.
    if nodes and (maxx - minx < 6 or maxy - miny < 6):
        import math
        cols = max(1, int(math.ceil(math.sqrt(len(nodes)))))
        for idx, n in enumerate(sorted(nodes, key=lambda z: z["id"])):
            n["x"] = idx % cols
            n["y"] = idx // cols
        xs = [n["x"] for n in nodes]; ys = [n["y"] for n in nodes]
        minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    scale = max(scale, 12)
    w = (maxx - minx + 1 + padding * 2) * scale
    h = (maxy - miny + 1 + padding * 2) * scale
    bg = BIOME_BG.get(biome, (18, 22, 32))
    rgb = [bg for _ in range(w * h)]

    def px(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            rgb[y * w + x] = c

    def to_px(n):
        return ((n["x"] - minx + padding) * scale + scale // 2,
                (n["y"] - miny + padding) * scale + scale // 2)

    by_id = {n["id"]: n for n in nodes}
    edge_color = (70, 90, 110)
    for e in edges:
        a, b = by_id.get(e["a"]), by_id.get(e["b"])
        if not a or not b:
            continue
        x0, y0 = to_px(a); x1, y1 = to_px(b)
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            px(x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps, edge_color)

    bands = pheno.get("modulos", {}).get("senalizacion", {}).get("bandas_pigmento", [])
    for n in nodes:
        cx, cy = to_px(n)
        if bands:
            band = bands[n["id"] % len(bands)]
            color = _hsv_rgb(band["h"], max(0.2, band["s"]), max(0.25, band["v"]))
        else:
            color = _type_color(n["tipo"])
        for dx in range(scale):
            for dy in range(scale):
                px(cx - scale // 2 + dx, cy - scale // 2 + dy, color)

    write_png(path, w, h, rgb)
    with open(path, "rb") as f:
        raw = hashlib.sha256(f.read()).hexdigest()
    return {
        "file": path, "width": w, "height": h, "sha256": raw,
        "genome_hash": pheno.get("genome_hash", ""),
        "form_hash": forma.get("hash_forma", ""),
        "nodes": len(nodes), "edges": len(edges),
        "modulos_presentes": list(pheno.get("modulos", {})),
        "modulos_ausentes": list(pheno.get("modulos_ausentes", [])),
    }
