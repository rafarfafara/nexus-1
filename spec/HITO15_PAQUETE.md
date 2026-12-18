# Hito 15 — `pip install nexus-causal`

**Modelo responsable:** `architect` (GLM-5.3) · **Estado:** prototipo ejecutable local, **no publicado** en PyPI.

## API verificada

```python
from nexus_causal import make
env = make("counterfactual-8m", seed=999)
obs = env.reset()
obs, events, dag = env.step({"co2_ppm": 800})
print(env.ground_truth()[-1])
```

Salida real (extracto): `{'year': 100, 'species': 1, 'agents': 2000, 'civilizations': 0,
'events': 3}` y un nodo DAG con `event_id`, `parent_event_ids`, `equation`, `weights`,
`rng_branch`, `factors`, `emerged`. Exit 0.

## Archivos

- `nexus-causal/pyproject.toml` — metadatos, licencia Apache 2.0, Python ≥3.11, numpy.
- `nexus-causal/nexus_causal/__init__.py` — `make()`, `Env.reset()`, `Env.step()`, `Env.ground_truth()`.
- `nexus-causal/EJEMPLO_5_LINEAS.py` — ejemplo ejecutado.

## Límites honestos

- El paquete **no está en PyPI**; publicar requiere aprobación y vendorizar `codigo/`.
- La intervención demostrada es mínima (asigna atributos del estado); no es un lenguaje de
  intervenciones causal completo tipo `do(X=x)` de Pearl.
- `ground_truth()` devuelve campos DAG solo si `NEXUS_CAUSAL_DAG=1` (flag del hito 11).
- Se corrigió un bug real durante la verificación: `ground_truth` iteraba objetos `Event`
  como diccionarios; ahora convierte con `to_dict()`.

## Compuerta

| Criterio | Estado |
|---|---|
| Ejemplo en 5 líneas ejecutado | ✅ |
| Forma Gymnasium-like (`make/reset/step`) | ✅ |
| Publicación PyPI | ❌ pendiente de aprobación |
| Hito | **PARCIAL (local verificado)** |
