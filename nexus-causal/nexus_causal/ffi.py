"""Bindings Python (ctypes) sobre la C ABI de nexus-core.

PENDIENTE DE ENLACE: requiere un .dll/.so compilado (bloqueado por falta de linker MSVC).
La API ya está definida; cuando se compile, esto misma código la consume sin cambios.
"""
from __future__ import annotations

import ctypes
import os
from typing import Sequence

_DLL = os.environ.get("NEXUS_CORE_DLL")


class NexusCoreFFI:
    def __init__(self, path: str | None = None):
        p = path or _DLL
        if not p or not os.path.exists(p):
            raise FileNotFoundError(
                "Falta la librería de nexus-core (NEXUS_CORE_DLL). "
                "Compilar con `cargo build --release` tras instalar el linker MSVC."
            )
        self.lib = ctypes.CDLL(p)
        self.lib.nexus_rng_new.argtypes = [ctypes.c_uint64]
        self.lib.nexus_rng_new.restype = ctypes.c_void_p
        self.lib.nexus_rng_next_f01.argtypes = [ctypes.c_void_p]
        self.lib.nexus_rng_next_f01.restype = ctypes.c_double
        self.lib.nexus_rng_free.argtypes = [ctypes.c_void_p]
        self.lib.nexus_qsd_and.argtypes = [ctypes.c_double, ctypes.POINTER(ctypes.c_double), ctypes.c_uint]
        self.lib.nexus_qsd_and.restype = ctypes.c_double
        self.lib.nexus_bench_rng.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        self.lib.nexus_bench_rng.restype = ctypes.c_double

    def draw(self, seed: int, n: int) -> list[float]:
        r = self.lib.nexus_rng_new(seed)
        try:
            return [self.lib.nexus_rng_next_f01(r) for _ in range(n)]
        finally:
            self.lib.nexus_rng_free(r)

    def qsd_and(self, a_emp: float, factors: Sequence[float]) -> float:
        arr = (ctypes.c_double * len(factors))(*factors)
        return self.lib.nexus_qsd_and(a_emp, arr, len(factors))

    def bench_rng(self, seed: int, n: int) -> float:
        """Segundos que tarda el núcleo Rust en dibujar `n` uniformes (bucle interno)."""
        return float(self.lib.nexus_bench_rng(seed, n))


def demo(seed: int = 999) -> None:
    ffi = NexusCoreFFI()
    print("draws:", ffi.draw(seed, 4))
    print("qsd:", ffi.qsd_and(0.8, [0.9, 0.7, 1.0]))
