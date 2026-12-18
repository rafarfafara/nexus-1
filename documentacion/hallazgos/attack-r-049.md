# Ataque — R-049 (41 CORRUPCIÓN)

A1 · **test verificado contra mutación**.

Se quitó `CORRUPTION_SCANDAL` de `EventType` en copia temporal y `test_r049` falló (`AssertionError: False is not true`). Idéntico para los otros cinco.

- [x] Test verde · [x] Mutación detectada · [x] Gate verificado
