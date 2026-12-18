# Ataque — R-016

**Atacante:** A1 Red Team · **Vector:** estado global / rng directo · **Resultado:** ❌ NO EXPLOITABLE

`core/transport_engine.py` contiene solo funciones puras: reciben valores, devuelven valores. No importan `SimState`, no tocan `state.rng` y no escriben disco. No hay superficie de escritura que atacar.

- [x] Intento documentado
- [x] Sin superficie de mutación
- [x] Gate verificado
