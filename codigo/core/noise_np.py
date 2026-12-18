"""
NEXUS-0: Ruido de gradiente 3D vectorizado con numpy.

Contraparte OPCIONAL de core/noise.py (Perlin3D, stdlib puro). Este modulo
importa numpy sin guardas — a proposito: solo se importa desde
modules/m1_planet.py dentro de un `if numpy esta disponible`, asi que si
numpy no esta instalado, este archivo simplemente nunca se carga y el
resto del proyecto sigue corriendo con la ruta pura Python sin cambios.

Bug de rendimiento real detectado (no hipotetico): perfilando el setup
completo, el ruido de Perlin escalar (core/noise.py) explicaba 9.8 de 11.7
segundos totales (84%) generando un heightmap de 512x256 — el verdadero
cuello de botella del Modulo 1, no la busqueda de placa mas cercana como
se sospechaba originalmente en el TODO(perf).

Nota de reproducibilidad: esta ruta construye su PROPIA tabla de
permutacion (mismo algoritmo Fisher-Yates que Perlin3D, pero corriendo
sobre el Rng que se le pase). Con la MISMA semilla y el MISMO entorno
(numpy disponible o no), el resultado es reproducible. Entre entornos
distintos (uno con numpy, otro sin) el mundo generado para una misma
semilla puede diferir — es un compromiso aceptado, documentado, no un bug:
forzar bit-a-bit identidad entre ambas rutas anularia la ganancia de
usar numpy.
"""

from __future__ import annotations
import numpy as np

from core.rng import Rng

_GRAD3 = np.array([
    (1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0),
    (1, 0, 1), (-1, 0, 1), (1, 0, -1), (-1, 0, -1),
    (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1),
], dtype=np.float64)


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def _lerp(t, a, b):
    return a + t * (b - a)


class Perlin3DVectorized:
    """Mismo algoritmo que core.noise.Perlin3D (Perlin clasico), operando
    sobre arrays numpy en vez de floats sueltos."""

    def __init__(self, rng: Rng):
        perm = list(range(256))
        for i in range(255, 0, -1):
            j = rng.randint(0, i)
            perm[i], perm[j] = perm[j], perm[i]
        arr = np.array(perm, dtype=np.int64)
        self._perm = np.concatenate([arr, arr])  # 512, evita overflow de indices

    def _grad(self, hash_vals, x, y, z):
        g = _GRAD3[hash_vals % 12]
        return g[..., 0] * x + g[..., 1] * y + g[..., 2] * z

    def noise(self, x, y, z):
        p = self._perm
        xi = np.floor(x).astype(np.int64) & 255
        yi = np.floor(y).astype(np.int64) & 255
        zi = np.floor(z).astype(np.int64) & 255
        xf = x - np.floor(x)
        yf = y - np.floor(y)
        zf = z - np.floor(z)
        u, v, w = _fade(xf), _fade(yf), _fade(zf)

        a = p[xi] + yi
        aa, ab = p[a] + zi, p[a + 1] + zi
        b = p[xi + 1] + yi
        ba, bb = p[b] + zi, p[b + 1] + zi

        x1 = _lerp(u, self._grad(p[aa], xf, yf, zf), self._grad(p[ba], xf - 1, yf, zf))
        x2 = _lerp(u, self._grad(p[ab], xf, yf - 1, zf), self._grad(p[bb], xf - 1, yf - 1, zf))
        y1 = _lerp(v, x1, x2)

        x3 = _lerp(u, self._grad(p[aa + 1], xf, yf, zf - 1), self._grad(p[ba + 1], xf - 1, yf, zf - 1))
        x4 = _lerp(u, self._grad(p[ab + 1], xf, yf - 1, zf - 1), self._grad(p[bb + 1], xf - 1, yf - 1, zf - 1))
        y2 = _lerp(v, x3, x4)

        return _lerp(w, y1, y2)

    def fractal(self, x, y, z, octaves: int = 6, persistence: float = 0.5,
                lacunarity: float = 2.0):
        total = np.zeros_like(x, dtype=np.float64)
        amplitude, frequency, max_amp = 1.0, 1.0, 0.0
        for _ in range(octaves):
            total += self.noise(x * frequency, y * frequency, z * frequency) * amplitude
            max_amp += amplitude
            amplitude *= persistence
            frequency *= lacunarity
        return total / max_amp if max_amp > 0 else total
