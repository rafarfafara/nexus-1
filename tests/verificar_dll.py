"""Verifica la C ABI de nexus core cargando nexus_core.dll con ctypes (sin ejecutar.exe)."""
import json, os, sys

ROOT = r"."
LIB = {"win32": "nexus_core.dll", "darwin": "libnexus_core.dylib"}.get(sys.platform, "libnexus_core.so")
DLL = os.path.join(ROOT, "nexus-core", "target", "release", LIB)
sys.path.insert(0, os.path.join(ROOT, "nexus-causal"))
os.environ["NEXUS_CORE_DLL"] = DLL

from nexus_causal.ffi import NexusCoreFFI

vectors = json.load(open(os.path.join(ROOT, "nexus-core", "tests", "vectors.json"), encoding="utf-8"))
ffi = NexusCoreFFI(DLL)
draws = ffi.draw(vectors["seed"], len(vectors["draws"]))
err = max(abs(a - b) for a, b in zip(draws, vectors["draws"]))
qsd = ffi.qsd_and(0.8, [0.9, 0.7, 1.0])
qerr = abs(qsd - vectors["q_and"])
print("DLL:", DLL, os.path.getsize(DLL), "bytes")
print("draws[0]:", draws[0], "esperado:", vectors["draws"][0])
print("max error draws:", err)
print("qsd_and:", qsd, "esperado:", vectors["q_and"], "error:", qerr)
ok = err < 1e-15 and qerr < 1e-12
print("DIFERENCIAL RUST-PYTHON:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 9)
