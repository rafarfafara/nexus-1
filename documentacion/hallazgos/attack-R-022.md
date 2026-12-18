# Ataque — R-022 (fingerprint en memoria colectiva)

**Atacante:** A1 Red Team · **Resultado:** ❌ NO EXPLOITABLE tras el fix

## Intentos

1. **Segunda vía sin huella**: `m17::_add_memory` era el único productor que no pasaba por
   `ensure_fingerprint`; `m20:104` sí lo hacía y `m20:407` hereda la huella del archivo
   excavado. Quedó cerrado con el mismo `salt="mem_fp:{civ}:{year}:{desc[:40]}"`.
2. **Consumir el stream global**: se usa `self._state.rng.fork(...)`, que deriva por
   SHA-256 del path sin avanzar `_state`. La historia física no cambia.
3. **Colisión de salt**: dos memorias de la misma civ, año y descripción comparten salt
   (y por tanto huella), pero son el mismo contenido; es determinismo, no bug.

## Riesgo residual

La huella nueva entra en `snapshot["archives"]`: **cambia el golden**. Se regenera con
doble corrida y se registra, igual que en R-020.

- [x] Intento documentado
- [x] Productor cerrado, sin rng global
- [x] Golden regenerado: doble corrida con hashes de archivo idénticos `98AEDF0F…E7F4F8`
  (la primera corrida del par se bloqueó por el encadenamiento de dos python en un mismo
  comando de PowerShell; al correrla sola terminó normal. No fue fallo del motor).
  `events_hash 6b2cf69d5c9d1230...` idéntico en ambas.
- [x] Verificación final: `test_golden_bit_a_bit` → ok, `test_invariantes_en_estado_real` → ok
  (`Ran 2 tests in 1208.256s`, OK). Cerrado.
