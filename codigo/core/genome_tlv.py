"""
Genoma TLV abierto con prefijo legado — Fenotipo V2.

Formato:
    HEADER  = MAGIC(1) | VERSION(1) | n_bloques(1) | CHECKSUM(1)
    BLOQUE  = tag(1) | longitud(1) | payload(longitud)

El bloque 0 es `core_v1`: los 256 bits (32 bytes) del genoma actual, sin
cambiar de sitio. Los bloques posteriores son módulos opcionales. Un tag
desconocido se conserva pero no se interpreta: no emerger es válido.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib

MAGIC = 0x4E
VERSION = 2
LEGACY_BYTES = 32  # 256 bits del genoma actual


def _checksum(header3: bytes, body: bytes) -> int:
    x = 0
    for b in header3 + body:
        x ^= b
    return x & 0xFF


def encode_genome(blocks: dict[int, bytes]) -> bytes:
    """Codifica dict tag→payload en bytes TLV."""
    body = bytearray()
    for tag in sorted(blocks):
        payload = bytes(blocks[tag])
        if len(payload) > 255:
            raise ValueError("bloque demasiado largo: tag %s" % tag)
        body.append(tag & 0xFF)
        body.append(len(payload))
        body.extend(payload)
    n = len(blocks) & 0xFF
    header3 = bytes((MAGIC, VERSION, n))
    return header3 + bytes((_checksum(header3, bytes(body)),)) + bytes(body)


def decode_genome(data: bytes) -> dict[int, bytes]:
    """Decodifica verificando checksum. Levanta ValueError si está corrupto."""
    raw = bytes(data)
    if len(raw) < 4:
        raise ValueError("genoma demasiado corto")
    if raw[0] != MAGIC or raw[1] != VERSION:
        raise ValueError("genoma con magic/version desconocidos")
    n = raw[2]
    body = raw[4:]
    if raw[3] != _checksum(raw[:3], body):
        raise ValueError("checksum de genoma inválido")

    out: dict[int, bytes] = {}
    pos = 0
    for _ in range(n):
        if pos + 2 > len(body):
            raise ValueError("bloque truncado")
        tag = body[pos]
        length = body[pos + 1]
        pos += 2
        if pos + length > len(body):
            raise ValueError("payload truncado")
        out[tag] = bytes(body[pos:pos + length])
        pos += length
    if pos != len(body):
        raise ValueError("bytes sobrantes tras los bloques declarados")
    return out


def legacy_prefix(blocks: dict[int, bytes]) -> bytes:
    """Devuelve los 256 bits del bloque 0 (o ceros si no existe)."""
    b = blocks.get(0, b"")
    return (b + b"\x00" * LEGACY_BYTES)[:LEGACY_BYTES]


def hamming_bits(a: bytes, b: bytes) -> int:
    """Bits distintos entre dos genomas (stdlib puro, nativo en C)."""
    xa = int.from_bytes(a, "big")
    xb = int.from_bytes(b, "big")
    return (xa ^ xb).bit_count()


def _pick_int(rng, low: int, high: int) -> int:
    if hasattr(rng, "randint"):
        return rng.randint(low, high)
    raise TypeError("se necesita un rng con randint(low, high)")


def mutate(
    genome: bytes,
    op: str,
    rng,
    *,
    salt: str = "",
    tag: int | None = None,
) -> tuple[bytes, dict]:
    """Aplica un operador de mutación con un rng ya forkeado.

    `rng` debe provenir de `state.rng.fork(salt=...)`. Nunca se usa el RNG global.
    Devuelve (genoma_nuevo, evento_report).
    """
    blocks = decode_genome(genome)
    available = sorted(blocks)
    candidates = [t for t in available if t != 0] if op == "delecion" else available
    if not candidates:
        candidates = available
    if tag == 0:
        target = 0  # pedido explícito de borrar el legado: no-op
    elif tag in candidates:
        target = tag
    else:
        target = candidates[_pick_int(rng, 0, len(candidates) - 1)] if candidates else 0
    report = {"op": op, "salt": salt, "tag": target, "before": len(blocks)}

    if op == "punto":
        payload = bytearray(blocks.get(target, b"\x00"))
        if payload:
            i = _pick_int(rng, 0, len(payload) - 1)
            payload[i] ^= 1 << _pick_int(rng, 0, 7)
        blocks[target] = bytes(payload)

    elif op == "duplicacion":
        if len(blocks) >= 12:
            # Tope estructural: el genoma no crece sin limite. Si ya esta lleno,
            # la duplicacion degrada a mutacion de punto.
            payload = bytearray(blocks.get(target, b"\x00"))
            if payload:
                i = _pick_int(rng, 0, len(payload) - 1)
                payload[i] ^= 1 << _pick_int(rng, 0, 7)
            blocks[target] = bytes(payload)
            report["limitado"] = True
        else:
            payload = bytes(blocks.get(target, b""))
            new_tag = max(available, default=0) + 1
            while new_tag in blocks:
                new_tag += 1
            blocks[new_tag] = payload
            report["new_tag"] = new_tag

    elif op == "delecion":
        if target != 0 and target in blocks:
            del blocks[target]
            report["removed"] = True
        else:
            report["removed"] = False  # el bloque legado nunca se borra

    elif op == "recombinacion":
        other = _pick_int(rng, 0, 255)
        payload = bytearray(blocks.get(target, b""))
        if payload:
            cut = _pick_int(rng, 0, len(payload))
            for i in range(cut, len(payload)):
                payload[i] ^= (other >> (i % 8)) & 1
        blocks[target] = bytes(payload)

    else:
        raise ValueError("operador desconocido: %s" % op)

    new = encode_genome(blocks)
    report["after"] = len(blocks)
    report["hamming"] = hamming_bits(genome, new)
    return new, report
