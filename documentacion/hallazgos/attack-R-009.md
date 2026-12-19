# Ataque, R 009 (sostenibilidad)

**Atacante:** A1 Red Team · **Objetivo:** romper el fix de `R-009` · **Resultado:** ✅ EXPLOIT ENCONTRADO

## Exploit

`core/engine.py::Engine.inject` (líneas ~167 a 198) aplica cualquier `civ_param` con:

```python
if civ is None or field_name is None or not hasattr(civ, field_name):
    return
setattr(civ, field_name, value)
```

Como `sustainability_posture` ahora existe en `Civilization`, el Observador puede hacer:

```json
{"type": "civ_param", "civ_id": 1, "field": "sustainability_posture", "value": "mitigacion"}
```

y **fuerza una postura emergente**. Eso viola la regla de oro: la postura debe resolverla cada civ por `rng.fork(salt=...)` sobre tensiones reales, no ser escrita desde fuera. Es el mismo vector que `DECISION_EMOCION.md` veta para `emotion*`, pero no estaba cubierto para `*_posture`.

## Consecuencia

El fix es incompleto: agregó el campo pero no lo protegió. Vuelve a Fixer.

## Regresión generada

`herramientas/test_attack_r009.py` verifica que `inject()` rechace explícitamente los campos emergentes vetados.

## Cierre

- [x] Exploit documentado
- [x] Fixer aplica veto `EMERGING_FIELDS_VETO` en `core/engine.py::inject`
- [x] Gate verifica: `test_attack_r009.py` → OK; RED runner 21 → 20 fallos
- [x] Cerrado (lote 1)
