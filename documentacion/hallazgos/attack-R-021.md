# Ataque — R-021 (life_expectancy_years)

**Atacante:** A1 Red Team · **Resultado:** ❌ NO EXPLOITABLE

## Intentos

1. **e0 absurda por división por cero**: `deaths_per_year=0` en civs extintas → se acota
   con `max(0.001, deaths_per_year)` y `min(120.0, ...)`.
2. **e0 fake inyectada**: el valor se deriva de `deaths_per_year/population` que ya calcula
   `m5:599-603`. No hay campo escribible desde `inject()`.
3. **Confundir con la ancla WHO**: 73.3 años es solo referencia documental en el código,
   nunca un valor asignado al estado.

- [x] Intento documentado
- [x] Acotado, derivado de mortalidad real
- [x] Gate verificado
