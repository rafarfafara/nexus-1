# Ataque — R-002

**Atacante:** A1 Red Team · **Vector:** `Engine.inject()` con `civ_param` (o `state` directo para `shared_worlds`) · **Resultado:** ❌ NO EXPLOITABLE

Intento write: `future_imaginaries` = valor arbitrario desde el Observador.

El veto `EMERGING_FIELDS_VETO` agregado en el lote 1 cubre este campo. `inject()` hace `return` antes de `setattr`, por lo que la postura debe resolverla la civilización por su contexto. No se encontró otra vía de escritura en el código actual.

- [x] Intento documentado
- [x] Bloqueado por veto existente
- [x] Gate verificado
