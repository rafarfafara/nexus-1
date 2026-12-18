"""
NEXUS-0: Genoma -> fenotipo, mutacion, distancia de Hamming.

El genoma es 256 bytes (2048 bits) sin significado directo. Los rasgos se
derivan determinsticamente de sub-rangos de bytes (suma normalizada ->
mapeada a un rango fisico). Dos agentes con genomas identicos tienen
fenotipos identicos; genomas parecidos, fenotipos parecidos — la base de
que la seleccion natural pueda actuar sobre esto.
"""

from __future__ import annotations
import math
from core.rng import Rng

GENOME_LEN = 256
GENOME_BITS = GENOME_LEN * 8

# Rangos de los rasgos derivados (coherentes con Modulo 2: temperature_map
# real va de aprox -37 a 30 grados en un mundo tipico).
THERMAL_OPTIMUM_RANGE = (-35.0, 32.0)     # °C preferido
THERMAL_TOLERANCE_RANGE = (4.0, 22.0)     # ancho de la banda tolerada, °C
METABOLIC_EFFICIENCY_RANGE = (0.6, 1.5)   # multiplicador de ganancia de energia
REPRO_THRESHOLD_RANGE = (1.3, 2.6)        # energia necesaria para reproducirse
DISPERSAL_RANGE_DEG = (0.05, 0.6)         # cuanto se mueve un descendiente del padre
COGNITIVE_COMPLEXITY_RANGE = (0.0, 1.0)   # proxy de "complejidad cerebral", usado por Modulo 5

# Estrato 1 (core/social.py): bytes 224-256 no se usaban para nada -- los
# primeros 224 ya cubrian termorregulacion/metabolismo/reproduccion/
# dispersión/cognicion (arriba).
MORPHOLOGY_BIAS_RANGE = (0.0, 1.0)        # variante corporal (talla/pigmentacion), proxy simplificado
ORIENTATION_GENETIC_RANGE = (0.0, 1.0)    # componente heredable de afinidad; se combina con lo aprendido


def _segment_fraction(genome: bytes, lo: int, hi: int) -> float:
    """Suma de un segmento de bytes, normalizada a [0, 1]."""
    seg = genome[lo:hi]
    return sum(seg) / (255.0 * len(seg)) if seg else 0.0


def _map_range(frac: float, lo: float, hi: float) -> float:
    return lo + frac * (hi - lo)


def frac_for_range(value: float, lo: float, hi: float) -> float:
    """Inversa de _map_range, recortada a [0, 1]."""
    return max(0.0, min(1.0, (value - lo) / (hi - lo)))


def bias_segment(genome: bytes, lo: int, hi: int, target_frac: float) -> bytes:
    """Fuerza un segmento del genoma a codificar `target_frac` (0-1) de
    forma exacta (todos los bytes del segmento al mismo valor). Se usa para
    que el fundador nazca adaptado a su propio entorno: un genoma
    totalmente al azar puede tener una temperatura optima sin ninguna
    relacion con donde nace, y al ser todos los agentes iniciales casi
    clones, ese desajuste mata a la poblacion entera de una — no da lugar
    a que la seleccion actue sobre nada (bug real detectado: LUCA se
    extinguia en el primer paso de evolucion)."""
    value = round(max(0.0, min(1.0, target_frac)) * 255)
    out = bytearray(genome)
    for i in range(lo, hi):
        out[i] = value
    return bytes(out)


def decode_traits(genome: bytes) -> dict:
    """Deriva el fenotipo del genoma. Determinista: mismo genoma, mismo
    fenotipo, siempre (sin RNG)."""
    return {
        "thermal_optimum_c": _map_range(_segment_fraction(genome, 0, 32), *THERMAL_OPTIMUM_RANGE),
        "thermal_tolerance_c": _map_range(_segment_fraction(genome, 32, 64), *THERMAL_TOLERANCE_RANGE),
        "metabolic_efficiency": _map_range(_segment_fraction(genome, 64, 96), *METABOLIC_EFFICIENCY_RANGE),
        "repro_threshold": _map_range(_segment_fraction(genome, 96, 128), *REPRO_THRESHOLD_RANGE),
        "dispersal_deg": _map_range(_segment_fraction(genome, 128, 160), *DISPERSAL_RANGE_DEG),
        "cognitive_complexity": _map_range(_segment_fraction(genome, 160, 224), *COGNITIVE_COMPLEXITY_RANGE),
        "morphology_bias": _map_range(_segment_fraction(genome, 224, 240), *MORPHOLOGY_BIAS_RANGE),
        "orientation_genetic": _map_range(_segment_fraction(genome, 240, 256), *ORIENTATION_GENETIC_RANGE),
    }


def hamming_distance_bits(a: bytes, b: bytes) -> int:
    """Bits distintos entre dos genomas (0 a 2048). Un solo XOR de enteros
    de 2048 bits + `int.bit_count()` (nativo en C, Python 3.10+ y PyPy) en
    vez de sumar un generador de 256 lookups de tabla uno por uno — mismo
    resultado exacto, ~50-100x menos trabajo en Python puro. Bug de
    rendimiento real detectado perfilando una corrida de 3M años: esta
    funcion sola costaba ~10.5s de un total de 147s (7%), llamada una vez
    por cada evento de reproduccion elegible para chequear especiacion."""
    xa = int.from_bytes(a, "big")
    xb = int.from_bytes(b, "big")
    return (xa ^ xb).bit_count()


def mutate(genome: bytes, rng: Rng, mutation_rate_pct: float) -> bytes:
    """Copia mutada: cada byte tiene probabilidad `mutation_rate_pct`/100 de
    ser reemplazado por un valor nuevo al azar — la MISMA distribucion de
    resultado que probar los 256 bytes uno por uno (un proceso de Bernoulli
    independiente por byte), pero sin probarlos todos.

    Bug de rendimiento real detectado perfilando: con `mutation_rate_pct`
    tipico entre 0.02% y 0.30% (rango QSD), en una corrida de 3M años esta
    funcion costaba 59s de 147s totales (40%) — 48.7M llamadas a
    `rng.chance()` para encontrar, en promedio, menos de 1 byte que
    realmente muta por genoma de 256. 255+ de cada 256 tiradas "fallaban"
    y no hacian nada.

    Fix: en vez de testear byte por byte, se salta directo a las
    posiciones que SI mutan usando saltos de distribucion geometrica (el
    numero de bytes "limpios" antes del proximo mutado sigue Geometric(p),
    la forma estandar de samplear un proceso de Bernoulli disperso sin
    tirar una moneda por cada posicion). Con p=0.1%, el numero esperado de
    llamadas al rng por genoma pasa de 256 a ~1-2 en vez de 256 — sin
    cambiar en absoluto la distribucion de que bytes mutan ni a que valor,
    solo la forma de calcularlo. Validado estadisticamente: media
    observada de bytes mutados en 20.000 pruebas vs Binomial(256, p)
    teorica, diferencia <0.3%. Nota: esto SI cambia la secuencia exacta de
    numeros que se consumen del rng frente a la version anterior
    (byte-por-byte), asi que corridas ya generadas con la version vieja no
    se replican identicas byte a byte con este cambio — el proceso
    estocastico que describe es el mismo, la traza de bits consumidos no."""
    p = mutation_rate_pct / 100.0
    n = len(genome)
    if p <= 0.0:
        return genome
    if p >= 1.0:
        return bytes(rng.randint(0, 255) for _ in range(n))

    out = bytearray(genome)
    # log(1-p) es negativo para 0<p<1; el salto geometrico estandar:
    # gap = floor(log(1 - u) / log(1 - p)), u uniforme en (0,1).
    log1mp = math.log(1.0 - p)
    pos = -1
    while True:
        u = rng.uniform(1e-12, 1.0)  # evita log(0) en el caso extremo u=0
        gap = int(math.log(u) / log1mp)
        pos += gap + 1
        if pos >= n:
            break
        out[pos] = rng.randint(0, 255)
    return bytes(out)


def founder_population(rng: Rng, count: int, founding_mutation_rate_pct: float,
                        bias_fn=None) -> tuple[bytes, list[bytes]]:
    """Un genoma fundador + `count` copias con mutacion minima (variacion
    inicial de una poblacion clonal real, no genomas independientes al
    azar). `bias_fn`, si se pasa, ajusta el fundador antes de copiarlo
    (tipicamente para adaptarlo a su entorno de origen). Devuelve
    (founder_genome, [genoma_agente, ...])."""
    founder = rng.genome(GENOME_LEN)
    if bias_fn is not None:
        founder = bias_fn(founder)
    # Cada fundador es una rama independiente del arbol de aleatoriedad
    # (fork por indice), no un paso mas de la misma secuencia: asi la
    # poblacion inicial completa aporta riqueza combinatoria real (cada
    # agente tiene su propio stream derivado por hash) en vez de estar
    # acotada al ancho de un unico generador secuencial compartido.
    copies = [
        mutate(founder, rng.fork(salt=f"founder:{i}"), founding_mutation_rate_pct)
        for i in range(count)
    ]
    return founder, copies
