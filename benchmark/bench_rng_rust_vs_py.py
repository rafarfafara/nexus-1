"""Hito 10, comparación medida de la primitiva RNG: Rust (DLL, bucle interno) vs Python.

NO es el benchmark del motor completo (el núcleo Rust todavía no implementa toda la
simulación): mide sólo SplitMix64 + fork inicial, que es la primitiva compartida por
ambos y la base de la paridad diferencial. Se reportan cifras medidas, no estimadas.
"""
import os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = {"win32": "nexus_core.dll", "darwin": "libnexus_core.dylib"}.get(sys.platform, "libnexus_core.so")
DLL = os.path.join(ROOT, "nexus-core", "target", "release", LIB)
sys.path.insert(0, os.path.join(ROOT, "nexus-causal"))
sys.path.insert(0, os.path.join(ROOT, "codigo"))
from nexus_causal.ffi import NexusCoreFFI
from core.rng import Rng

N = 2_000_000
SEED = 999

ffi = NexusCoreFFI(DLL)
# paridad del primer valor antes de medir
r_py = Rng(SEED)
first_py = r_py._next_float01()
first_rs = ffi.draw(SEED, 1)[0]
parity = abs(first_py - first_rs) == 0.0

# Python: dibuja N valores con el mismo método que usa el motor
r = Rng(SEED)
t0 = time.perf_counter()
acc = 0.0
for _ in range(N):
    acc += r._next_float01()
t_py = time.perf_counter() - t0

# Rust: bucle dentro de la DLL (sin overhead de llamada por número)
t_rs = ffi.bench_rng(SEED, N)

print(f"N={N} seed={SEED}")
print(f"primer valor Python={first_py!r} Rust={first_rs!r} paridad_exacta={parity}")
print(f"Python: {N / t_py:,.0f} draws/s ({t_py:.4f} s)")
print(f"Rust  : {N / t_rs:,.0f} draws/s ({t_rs:.4f} s)")
print(f"razón Rust/Python: {(N / t_rs) / (N / t_py):.2f}x")
ok = parity and t_rs > 0 and t_py > 0
print("BENCH_RNG:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 9)
