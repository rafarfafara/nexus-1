# Ataque — R-035 (16 POLÍTICA)

A1 · **test verificado contra mutación**.

Se quitó `LEGAL_SYSTEM_ESTABLISHED` de `EventType` en copia temporal y `test_r036` falló (`AssertionError: False is not true`). Idéntico para los otros cinco.

- [x] Test verde · [x] Mutación detectada · [x] Gate verificado
