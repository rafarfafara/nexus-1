"""
NEXUS-0: Escritor de PNG minimo, stdlib puro (sin Pillow/numpy).

Solo lo necesario para volcar un buffer RGB a un archivo .png: un chunk
IHDR, un IDAT (filtro "none" por scanline + zlib) y el IEND. Suficiente
para visualizar mapas de debug (heightmap, placas, biomas).
"""

from __future__ import annotations
import struct
import zlib


def _chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def write_png(path: str, width: int, height: int, rgb: list[tuple[int, int, int]]) -> None:
    """Escribe un PNG RGB de 8 bits. `rgb` es una lista plana de (r,g,b),
    largo width*height, en orden fila por fila (arriba a abajo)."""
    raw = bytearray()
    for row in range(height):
        raw.append(0)  # sin filtro por scanline
        base = row * width
        for col in range(width):
            r, g, b = rgb[base + col]
            raw.extend((r, g, b))

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # colorType=2 RGB
    idat = zlib.compress(bytes(raw), level=6)

    with open(path, "wb") as f:
        f.write(sig)
        f.write(_chunk(b"IHDR", ihdr))
        f.write(_chunk(b"IDAT", idat))
        f.write(_chunk(b"IEND", b""))
