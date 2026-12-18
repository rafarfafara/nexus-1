# Hito 9 — Writer columnar (estado real)

**Modelo responsable:** `implementer` (DeepSeek V4.1 Flash) · **Fecha:** 18/12/2026

## Bloqueo verificado

- `pyarrow` no está disponible en ninguno de los intérpretes instalados (verificado con
  `importlib.util.find_spec`).
- El espacio libre en C: es ~0,3 GB; instalar `pyarrow` + dependencias no es seguro ahora.
- El toolchain Rust tampoco puede enlazar (falta `link.exe` de MSVC), así que el writer en Rust
  no puede compilarse a binario todavía.

## Lo que sí quedó definido

`CausalDAG_v1.md` fija el esquema que debe proyectarse a columnas:

| Columna | Tipo Parquet destino | Origen |
|---|---|---|
| `year` | int64 | Event.year |
| `type` | dictionary<string> | Event.type |
| `parent_event_ids` | list<string> | CausalDAG |
| `a_emp` / `p` | float64 | weights |
| `factors` | struct<float64> | factors |
| `rng_branch` | string | CausalDAG |
| `emerged` | bool | CausalDAG |
| `seed` | int32 | config |

Compatibilidad: modo `legacy` permite columnas nullable; modo `v2` las exige.

## Criterio de aceptación pendiente

1. Round-trip evento → Parquet → evento idéntico (JSON canónico).
2. Misma lectura desde `nexus-causal` y desde el validador DAG.
3. Tamaño menor que el JSON equivalente para el mismo dataset.

## Estado del hito

**PREPARADO, NO IMPLEMENTADO.** No se declara completo: faltan pyarrow y linker.
