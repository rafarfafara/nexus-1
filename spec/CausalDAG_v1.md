# Causal DAG v1 — especificación formal

**Modelo responsable:** `architect` (GLM-5.3) · **Estado:** diseño validable, **no integrado** en el motor (feature flag OFF).

## 1. Objetivo

Convertir cada evento de NEXUS-0 en un nodo de un grafo acíclico dirigido donde la causa es
explícita y auditable. Hoy solo el 1,21 % de los eventos lleva coeficientes; este esquema define
cómo llegar al 100 % **sin reescribir los datasets históricos**.

## 2. Modelo de datos

Cada evento incorpora siete campos nuevos. Todos son **opcionales en legacy** y **obligatorios
en modo `v2`**:

| Campo | Tipo | Descripción |
|---|---|---|
| `event_id` | `string` | Identificador estable del evento (hash del prefijo + índice). |
| `parent_event_ids` | `array<string>` | Causas inmediatas. `[]` significa causa raíz (setup). |
| `equation` | `string` | Expresión canónica evaluada, p.ej. `p=clamp(a_emp*prod(f_i),0,1)`. |
| `weights` | `object` | `a_emp`, factores, inhibición, saturación, composición. |
| `rng_branch` | `string` | Cadena completa de `salt` usada en `rng.fork`. |
| `factors` | `object<string,number>` | Valores efectivos adimensionales en `[0,1]`. |
| `emerged` | `boolean` | `p >= 0.5` (o resultado del sorteo documentado). |

## 3. Reglas de integridad

1. **Aciclicidad:** siguiendo `parent_event_ids` desde cualquier nodo no se puede volver al nodo.
   El validador construye el grafo y corre DFS con colores blanco/gris/negro.
2. **Anterioridad temporal:** para cada `parent`, `parent.year <= event.year`. Un evento no puede
   ser causado por otro del futuro.
3. **Localidad:** un `parent` debe pertenecer al mismo contrafactual (`seed`, `save_dir`).
4. **Coeficientes completos:** si `equation` está presente, `weights` y `factors` deben estarlo.
5. **RNG explicado:** si el evento dice haber sorteado, `rng_branch` no puede estar vacío.
6. **Ausencia válida:** `emerged=false` con factores es un resultado legítimo, no un error.

## 4. Compatibilidad

- **Modo `legacy`:** los campos ausentes se ignoran; los 434.717 eventos archivados siguen siendo
  válidos y no se modifican.
- **Modo `v2`:** se exigen los siete campos. Es el modo por defecto de las corridas nuevas.
- Migración: no se reescriben los JSON antiguos. El writer Parquet (hito 9) proyecta ambos modos
  a un mismo esquema columnar con columnas nullable.

## 5. Conexiones con el resto de la hoja de ruta

| Hito | Relación |
|---|---|
| 3 (preprint) | El DAG es la evidencia de la tesis de trazabilidad causal. |
| 9 (Parquet) | `parent_event_ids` se guarda como columna lista; `weights` como struct. |
| 11/12 | Llevan el coeficiente al 100 % y conectan los padres. |
| 13 | Cada ensambladura de gramática abierta debe emitir un nodo con su causa. |
| 17 (benchmark) | `ground_truth()` del entorno devuelve exactamente este DAG. |
| 20 (Safety) | La decisión `avoid`/`acknowledge` queda como nodo con padres y pesos. |

## 6. Criterio de aceptación

- `validate_dag.py --mode legacy <events.json>` pasa sobre los 14 archivos del dataset final.
- `validate_dag.py --mode v2 <events.json>` falla con mensaje preciso si falta un campo.
- Cero ciclos y cero padres futuros en todos los archivos de prueba.
