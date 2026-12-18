"""Puente ctypes al núcleo Rust (nexus-core) para A/B: power vector + Meta-QSD.

Sólo se usa si el usuario lo pide explícitamente con NEXUS_POWER_RUST=1 o desde
el script de paridad. El motor determinista de Python sigue siendo el oráculo.
No importa red ni dependencias externas.
"""
from __future__ import annotations

import ctypes
import os

GRAPH_BYTES = 32


def default_dll_path() -> str:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.environ.get(
        "NEXUS_CORE_DLL",
        os.path.join(root, "nexus-core", "target", "release", "nexus_core.dll"),
    )


_CACHE: dict = {}


def get_bridge() -> "RustBridge":
    """Instancia única por DLL (comparte contadores entre A y B)."""
    path = default_dll_path()
    if path not in _CACHE:
        _CACHE[path] = RustBridge(path)
    return _CACHE[path]


class RustBridge:
    def __init__(self, dll_path: str | None = None):
        self.path = dll_path or default_dll_path()
        if not os.path.exists(self.path):
            raise FileNotFoundError(
                f"Falta nexus_core.dll en {self.path}; compilar con "
                "`cargo build --release --lib` en nexus-core."
            )
        self.lib = ctypes.CDLL(self.path)
        self.calls = {"hash": 0, "tlv": 0, "leap": 0, "meta": 0}
        L = self.lib
        cu = ctypes.c_uint32
        ci = ctypes.c_int32
        cd = ctypes.c_double
        pcd = ctypes.POINTER(cd)
        pcu = ctypes.POINTER(ctypes.c_uint8)

        L.nexus_power_structural_hash.argtypes = [pcd, pcd, pcd, pcu, pcu, cu, ctypes.POINTER(cu)]
        L.nexus_power_structural_hash.restype = ci
        L.nexus_power_tlv_encode.argtypes = [pcd, pcd, pcd, pcu, pcu, cu, ctypes.POINTER(cu)]
        L.nexus_power_tlv_encode.restype = ci
        L.nexus_power_tlv_decode.argtypes = [pcu, cu, pcd, pcu]
        L.nexus_power_tlv_decode.restype = ci
        L.nexus_power_architectural_leap.argtypes = [pcd, pcd, pcd, pcu, cd, pcd, pcu]
        L.nexus_power_architectural_leap.restype = ci
        L.nexus_power_legacy_graph.argtypes = [pcu]
        L.nexus_power_legacy_graph.restype = ci
        L.nexus_metaqsd_default_tlv.argtypes = [pcu, cu, ctypes.POINTER(cu)]
        L.nexus_metaqsd_default_tlv.restype = ci
        L.nexus_metaqsd_mutate.argtypes = [pcu, cu, cu, ci, ci, ci, ci, pcu, cu, ctypes.POINTER(cu)]
        L.nexus_metaqsd_mutate.restype = ci
        L.nexus_metaqsd_evaluate.argtypes = [pcu, cu, pcd, ctypes.POINTER(cd)]
        L.nexus_metaqsd_evaluate.restype = ci
        L.nexus_metaqsd_equation.argtypes = [pcu, cu, pcu, cu, ctypes.POINTER(cu)]
        L.nexus_metaqsd_equation.restype = ci
        L.nexus_metaqsd_rules_hash.argtypes = [pcu, cu, pcu, cu, ctypes.POINTER(cu)]
        L.nexus_metaqsd_rules_hash.restype = ci

    @staticmethod
    def _arr5(vals) -> ctypes.Array:
        if len(vals) != 5:
            raise ValueError("se esperaban 5 valores")
        return (ctypes.c_double * 5)(*[float(v) for v in vals])

    @staticmethod
    def _buf(n: int = 4096) -> ctypes.Array:
        return (ctypes.c_uint8 * n)()

    # -- power vector -------------------------------------------------------

    def power_structural_hash(self, pol, econ, ia, graph_bits: bytes) -> str:
        g = (ctypes.c_uint8 * GRAPH_BYTES)(*graph_bits)
        out = self._buf(64)
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_power_structural_hash(
            self._arr5(pol), self._arr5(econ), self._arr5(ia), g,
            out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_power_structural_hash rc={rc}")
        self.calls["hash"] += 1
        return bytes(out[: n.value]).decode("ascii")

    def power_tlv_encode(self, pol, econ, ia, graph_bits: bytes) -> bytes:
        g = (ctypes.c_uint8 * GRAPH_BYTES)(*graph_bits)
        out = self._buf()
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_power_tlv_encode(
            self._arr5(pol), self._arr5(econ), self._arr5(ia), g,
            out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_power_tlv_encode rc={rc}")
        self.calls["tlv"] += 1
        return bytes(out[: n.value])

    def power_tlv_decode(self, data: bytes):
        inp = (ctypes.c_uint8 * len(data))(*data)
        vecs = (ctypes.c_double * 15)()
        g = (ctypes.c_uint8 * GRAPH_BYTES)()
        rc = self.lib.nexus_power_tlv_decode(inp, len(data), vecs, g)
        if rc != 0:
            raise RuntimeError(f"nexus_power_tlv_decode rc={rc}")
        return list(vecs), bytes(g)

    def power_architectural_leap(self, pol, econ, ia, graph_bits: bytes, concentracion: float):
        g = (ctypes.c_uint8 * GRAPH_BYTES)(*graph_bits)
        vecs = (ctypes.c_double * 15)()
        out_g = (ctypes.c_uint8 * GRAPH_BYTES)()
        rc = self.lib.nexus_power_architectural_leap(
            self._arr5(pol), self._arr5(econ), self._arr5(ia), g,
            float(concentracion), vecs, out_g)
        if rc != 0:
            raise RuntimeError(f"nexus_power_architectural_leap rc={rc}")
        self.calls["leap"] += 1
        return list(vecs), bytes(out_g)

    def power_legacy_graph(self) -> bytes:
        g = (ctypes.c_uint8 * GRAPH_BYTES)()
        rc = self.lib.nexus_power_legacy_graph(g)
        if rc != 0:
            raise RuntimeError(f"nexus_power_legacy_graph rc={rc}")
        return bytes(g)

    # -- meta-qsd -----------------------------------------------------------

    def meta_default_tlv(self) -> bytes:
        out = self._buf()
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_metaqsd_default_tlv(out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_metaqsd_default_tlv rc={rc}")
        return bytes(out[: n.value])

    def meta_mutate(self, tlv: bytes, op: int, p0: int, p1: int, p2: int = 0, p3: int = 0) -> bytes:
        inp = (ctypes.c_uint8 * len(tlv))(*tlv)
        out = self._buf()
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_metaqsd_mutate(
            inp, len(tlv), int(op), int(p0), int(p1), int(p2), int(p3),
            out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_metaqsd_mutate rc={rc}")
        self.calls["meta"] += 1
        return bytes(out[: n.value])

    def meta_evaluate(self, tlv: bytes, factors) -> float:
        if len(factors) != 8:
            raise ValueError("factors debe tener 8 valores en orden FACTOR_POOL")
        inp = (ctypes.c_uint8 * len(tlv))(*tlv)
        fac = (ctypes.c_double * 8)(*[float(x) for x in factors])
        p = ctypes.c_double(0.0)
        rc = self.lib.nexus_metaqsd_evaluate(inp, len(tlv), fac, ctypes.byref(p))
        if rc != 0:
            raise RuntimeError(f"nexus_metaqsd_evaluate rc={rc}")
        return float(p.value)

    def meta_equation(self, tlv: bytes) -> str:
        inp = (ctypes.c_uint8 * len(tlv))(*tlv)
        out = self._buf()
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_metaqsd_equation(inp, len(tlv), out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_metaqsd_equation rc={rc}")
        return bytes(out[: n.value]).decode("utf-8")

    def meta_rules_hash(self, tlv: bytes) -> str:
        inp = (ctypes.c_uint8 * len(tlv))(*tlv)
        out = self._buf(64)
        n = ctypes.c_uint32(0)
        rc = self.lib.nexus_metaqsd_rules_hash(inp, len(tlv), out, len(out), ctypes.byref(n))
        if rc != 0:
            raise RuntimeError(f"nexus_metaqsd_rules_hash rc={rc}")
        return bytes(out[: n.value]).decode("ascii")
