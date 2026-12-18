"""
NEXUS-0: Ruido de gradiente (Perlin clasico) en 3D, puro stdlib.

Se usa para generar el heightmap sobre una esfera: cada celda del grid se
proyecta a un punto 3D unitario (lat/lon -> xyz) y se evalua el ruido ahi.
Al evaluar en 3D (no en 2D lat/lon) el mapa no tiene costuras en los polos
ni en el meridiano 180/-180.

Implementacion classic Perlin (Ken Perlin 1985), sin numpy: suficiente para
un heightmap de unos cientos de miles de celdas en tiempo razonable.
"""

from __future__ import annotations
import math
from core.rng import Rng

# Los 12 vectores gradiente de Perlin clasico (aristas de un cubo).
_GRAD3 = [
    (1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0),
    (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1),
    (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1),
]


def _fade(t: float) -> float:
    return t * t * t * (t * (t * 6 - 15) + 10)


def _lerp(t: float, a: float, b: float) -> float:
    return a + t * (b - a)


class Perlin3D:
    """Ruido de gradiente 3D con tabla de permutacion seedeada."""

    def __init__(self, rng: Rng):
        perm = list(range(256))
        # Fisher-Yates determinista usando el rng del proyecto.
        for i in range(255, 0, -1):
            j = rng.randint(0, i)
            perm[i], perm[j] = perm[j], perm[i]
        self._perm = perm + perm  # duplicado para evitar overflow de indices

    def _grad(self, hash_val: int, x: float, y: float, z: float) -> float:
        gx, gy, gz = _GRAD3[hash_val % 12]
        return gx * x + gy * y + gz * z

    def noise(self, x: float, y: float, z: float) -> float:
        """Ruido en el punto (x, y, z). Rango aproximado [-1, 1]."""
        p = self._perm
        xi, yi, zi = int(math.floor(x)) & 255, int(math.floor(y)) & 255, int(math.floor(z)) & 255
        xf, yf, zf = x - math.floor(x), y - math.floor(y), z - math.floor(z)
        u, v, w = _fade(xf), _fade(yf), _fade(zf)

        a = p[xi] + yi
        aa, ab = p[a] + zi, p[a + 1] + zi
        b = p[xi + 1] + yi
        ba, bb = p[b] + zi, p[b + 1] + zi

        return _lerp(w,
            _lerp(v,
                _lerp(u, self._grad(p[aa], xf, yf, zf), self._grad(p[ba], xf - 1, yf, zf)),
                _lerp(u, self._grad(p[ab], xf, yf - 1, zf), self._grad(p[bb], xf - 1, yf - 1, zf)),
            ),
            _lerp(v,
                _lerp(u, self._grad(p[aa + 1], xf, yf, zf - 1), self._grad(p[ba + 1], xf - 1, yf, zf - 1)),
                _lerp(u, self._grad(p[ab + 1], xf, yf - 1, zf - 1), self._grad(p[bb + 1], xf - 1, yf - 1, zf - 1)),
            ),
        )

    def fractal(self, x: float, y: float, z: float, octaves: int = 6,
                persistence: float = 0.5, lacunarity: float = 2.0) -> float:
        """Suma fractal de octavas. Normalizado aproximadamente a [-1, 1]."""
        total = 0.0
        amplitude = 1.0
        frequency = 1.0
        max_amp = 0.0
        for _ in range(octaves):
            total += self.noise(x * frequency, y * frequency, z * frequency) * amplitude
            max_amp += amplitude
            amplitude *= persistence
            frequency *= lacunarity
        return total / max_amp if max_amp > 0 else 0.0


def latlon_to_xyz(lat_deg: float, lon_deg: float) -> tuple[float, float, float]:
    """Convierte lat/lon (grados) a un punto sobre la esfera unitaria."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    x = math.cos(lat) * math.cos(lon)
    y = math.cos(lat) * math.sin(lon)
    z = math.sin(lat)
    return (x, y, z)
