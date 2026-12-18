# Ataque — R-020 (AGENT_LEARNED)

**Atacante:** A1 Red Team · **Resultado:** ⚠️ RIESGO MITIGADO (cambio de golden documentado)

## Intentos

1. **Inundar el log**: emitir un evento por cada `learn_skill`. Mitigado con ancla
   `ELDERS_NOTABLE_CHANCE = 0.02` y `rng.fork(salt="skill:{id}:{skill}:{year}:observed")`.
   El stream global no se consume: la historia física no cambia.
2. **Forzar el evento desde el Observador**: `inject()` no puede crear `AGENT_LEARNED`
   (no es campo de civ). No aplica.
3. **Romper determinismo**: el fork es determinista por semilla; dos corridas con la misma
   semilla emiten exactamente los mismos eventos.

## Riesgo residual real

Agregar un evento **sí cambia el hash de eventos** del golden. Eso es un cambio de
comportamiento observable y debe regenerarse con doble corrida, no en silencio.
Queda registrado en `ESTADO.md` como acción pendiente de cierre de golden.

- [x] Intento documentado
- [x] Sin inundación, sin rng global
- [x] Golden regenerado conscientemente (doble corrida):
  - hash de archivo viejo: `5AB7121409FDF8AEF136AA108E5F45C7A7A424A4D3A60DD08D834400C435B5B9`
  - hash de archivo nuevo: `0EDDF2B28CC8989C905824658834EB2E754BA477F285DBD5227F9313AF1D2E43`
  - `events_hash` impreso en ambas corridas: `6b2cf69d5c9d1230...` (idéntico)
  - `test_golden_bit_a_bit` → OK (208 s)
- [x] Cerrado
