# Hallazgo R-022 — Invariante de fingerprint (preexistente)

**Origen:** suite del motor, `tests/test_memory_integration.py::test_invariantes_en_estado_real:75`.
**Fallo:** `AssertionError: unexpectedly None` — una memoria colectiva tiene `metadata["fingerprint"] = None`.

## Diagnóstico

- Se ejecutó el mismo test contra `nexus0_baseline`, copia del motor con **todos los cambios de Fase 2 revertidos** (campos, eventos, módulos nuevos, export y cableado de `AGENT_LEARNED`): **falla exactamente igual**.
- Por lo tanto **no es regresión de Fase 2**. Estaba latente: el golden congelado (`37f08851…`) y el informe de 45 tests OK no cubrían esta aserción con la configuración actual.
- El productor de huellas es `modules/m20_memory.py:104` (`ensure_fingerprint` con `rng.fork(salt=f"mem_fp:...")`); el test exige 32 bytes en **todas** las memorias de `civ.collective_memory`, incluidas las que llegan por otras vías.

## Estado

- Documentado. **Fuera del alcance del lote Fase 2** (no lo causamos).
- Requiere decisión: arreglar el productor (asegurar huella en toda memoria colectiva) o relajar el invariante a "toda memoria con `origin_fingerprint`". No se hace sin OK del operador.

- [x] Reproducido
- [x] Confirmado preexistente contra baseline revertido
- [ ] Decisión de fix pendiente
