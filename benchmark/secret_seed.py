"""Secret-seed handling shared by every private exam generator.

The generators are public and every private exam contains at least one value that
is a hash of the seed (Level-5 `universe_id`, item ids). Whoever holds the exam can
therefore test candidate seeds offline, one hash per guess: a date or a 6-digit
number falls in well under a second and yields the full answer key. The only
defence is entropy, so seeds shorter than MIN_BITS are refused by default.
"""
from __future__ import annotations

import hashlib
import secrets
import sys

MIN_BITS = 128
SEED_HELP = ("semilla secreta (decimal o 0x...); si se omite se generan 256 bits aleatorios. "
             "Se rechazan semillas de menos de %d bits" % MIN_BITS)


def parse_seed(text) -> int:
    value = int(str(text), 0)
    if value < 0:
        raise ValueError("la semilla secreta debe ser >= 0")
    return value


def resolve_secret_seed(value: int | None, allow_weak: bool = False) -> int:
    """Return a usable seed: random when omitted, rejected when brute-forceable."""
    if value is None:
        # The top bit is forced so a random seed can never fail the length check.
        return secrets.randbits(256) | (1 << 255)
    if value.bit_length() < MIN_BITS:
        msg = ("semilla secreta de %d bits: se recupera por fuerza bruta desde el propio examen "
               "(minimo %d). Omiti --secret-seed para generar una segura" % (value.bit_length(), MIN_BITS))
        if not allow_weak:
            raise SystemExit("ERROR: " + msg)
        print("AVISO (--allow-weak-seed, solo tests): " + msg, file=sys.stderr)
    return value


def add_seed_arguments(parser) -> None:
    parser.add_argument("--secret-seed", type=parse_seed, default=None, help=SEED_HELP)
    parser.add_argument("--allow-weak-seed", action="store_true",
                        help="solo para tests: acepta semillas adivinables")


def seed_tag(seed: int) -> str:
    """Short file-name tag; unlike the seed itself it can appear in a path."""
    return hashlib.sha256(("nexus-seed-tag|%d" % seed).encode("utf-8")).hexdigest()[:12]
