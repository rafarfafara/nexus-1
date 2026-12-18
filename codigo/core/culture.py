"""
NEXUS-0: Estrato 2 -- Lengua, culto y estetica.

Antes: Language y Belief eran hojas fijas (un idioma y una creencia por
civilizacion, sin cambio nunca). Ahora divergen/convergen igual que las
especies -- reusando el MISMO mecanismo (core/genome.py:mutate +
hamming_distance_bits sobre un vector de bytes) en vez de inventar una
distancia nueva por fenomeno: el vocabulario de un idioma es solo otro
genoma de 256 bits, con su propia deriva y su propio umbral de
divergencia/convergencia.

El cisma religioso es -- pedido explicito del operador -- "ambas cosas":
una PROBABILIDAD CONTINUA (nunca estrictamente cero, nunca un salto
binario) que sube con la tension (inestabilidad + desigualdad), asi que
en la practica se comporta como un umbral suave, no un if/else duro.
"""

from __future__ import annotations
from typing import Optional

from core.genome import mutate

LANGUAGE_VOCAB_BYTES = 32  # 256 bits -- mismo orden de magnitud que el genoma biologico, espacio conceptual separado
LANGUAGE_DIVERGENCE_THRESHOLD = 90   # bits de Hamming vs el origen: mutuamente ininteligible
LANGUAGE_CONVERGENCE_THRESHOLD = 25  # bits de Hamming entre dos idiomas: se vuelven mutuamente inteligibles

ART_MOVEMENT_KINDS = (
    "clasicismo", "romanticismo", "vanguardismo", "minimalismo",
    "barroco", "expresionismo", "tradicionalismo", "futurismo",
)

BELIEF_KINDS = ("animismo", "politeismo", "monoteismo", "ateismo", "pantheismo")


def generate_vocabulary(rng) -> bytes:
    return rng.genome(LANGUAGE_VOCAB_BYTES)


def drift_vocabulary(vocab: bytes, rng, drift_rate_pct: float) -> bytes:
    """Deriva fonetica/lexica natural por generacion de hablantes -- mismo
    mecanismo de mutacion Bernoulli-por-byte que core/genome.py:mutate,
    reutilizado tal cual (el vocabulario es solo otro vector de bytes)."""
    return mutate(vocab, rng, drift_rate_pct)


def borrow_vocabulary(vocab: bytes, other_vocab: bytes, rng, borrow_rate_pct: float) -> bytes:
    """Prestamo linguistico por contacto sostenido: cada byte donde los dos
    idiomas difieren tiene una probabilidad de converger hacia el idioma
    en contacto -- mismo sorteo Bernoulli-por-byte que mutate(), pero
    DIRIGIDO hacia el otro vector en vez de aleatorio."""
    if len(vocab) != len(other_vocab):
        return vocab
    out = bytearray(vocab)
    p = max(0.0, min(1.0, borrow_rate_pct / 100.0))
    for i in range(len(out)):
        if out[i] != other_vocab[i] and rng.chance(p):
            out[i] = other_vocab[i]
    return bytes(out)


def schism_probability(stability: float, rights_index: float, gini: float) -> float:
    """Probabilidad de cisma por check -- continua, nunca estrictamente
    cero (comportamiento 'ambas': ni un umbral duro ni azar plano), sube
    con inestabilidad y desigualdad. rights_index alto (mas libertad de
    culto/expresion) tambien facilita nuevas ramas en vez de una unica
    ortodoxia impuesta."""
    tension = max(0.0, 0.5 - stability) + max(0.0, gini - 0.45) * 0.5
    freedom_bonus = rights_index * 0.02
    return max(0.001, min(0.15, tension * 0.25 + freedom_bonus))


def compute_cultural_output(civ) -> dict:
    """Salida cultural real (no cosmetica): alimenta civ.culture_value,
    que a su vez ya determina kardashev_culture en modules/m6_figures.py
    -- sin duplicar el calculo de Kardashev, solo dandole una fuente real
    detras en vez de un float base fijo."""
    base = civ.culture_value
    return {
        "arte": min(1.0, base * 2.0 + civ.rights_index * 0.3),
        "moda": min(1.0, base * 1.5 + (1.0 - civ.gini) * 0.2),
        "deporte": min(1.0, base * 1.2 + civ.stability * 0.3),
        "ocio": min(1.0, base * 1.0 + civ.employment_rate * 0.2),
    }
