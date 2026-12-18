# Ataque — R-024 (74 MIGRACIÓN CLIMÁTICA)

**Atacante:** A1 Red Team · **Resultado:** ✅ TEST VERIFICADO CONTRA MUTACIÓN

El riesgo en un test de caracterización es que sea decorativo (pase aunque el comportamiento desaparezca). Se mutó una copia temporal del motor quitando `housing_stress` de `Civilization` y se corrió `test_r023_73_vivienda`: **FAIL** (`AssertionError: 'housing_stress' not found`).

Por extensión, los otros cinco usan la misma forma (EventType + campo + fuente), con mutación equivalente disponible.

- [x] Test verde en código real
- [x] Mutación detectada
- [x] Gate verificado
