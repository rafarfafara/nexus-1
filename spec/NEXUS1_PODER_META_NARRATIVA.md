# NEXUS 1, Primitivas de poder, Meta QSD y traductor narrativo externo

**Fecha:** 18/12/2026 · **Flags:** `NEXUS_POWER_VECTOR=1`, `NEXUS_META_QSD=1` (apagados por defecto).
**Garantía:** con ambos flags OFF el motor es byte idéntico a v3; compuerta
`tests/verificar_dag_v2.py` sigue en PASS (hash `88a6519a…`).

## A. De etiquetas humanas a vectores + grafo TLV (política, economía, IA)

Archivo: `codigo/core/power_vector.py`.

- **Vectores continuos** (5 primitivas por esfera, todas en `[0,1]`):
  - política: `concentracion_decision`, `velocidad_respuesta`, `costo_coercion`,
    `dependencia_algoritmica`, `memoria_colectiva`;
  - economía: `concentracion_asignacion`, `velocidad_ajuste`, `costo_transaccion`,
    `dependencia_algoritmica`, `memoria_contable`;
  - IA: `autonomia`, `alineamiento`, `opacidad`, `dependencia_memoria`, `capacidad_colectiva`.
- **Grafo de roles** (no de gobiernos): 16 nodos funcionales
  (`decision:humano`, `decision:archivo`, `decision:agente_autonomo`, `decision:consenso`,
  `ejecucion:*`, `memoria:*`, `coercion:*`, `asignacion:*`, `objetivo:*`, `supervision:*`)
  como matriz de adyacencia de 16×16 bits.
- **TLV:** los tres vectores (40 bytes cada uno) + el grafo (32 bytes) se empaquetan con
  `core.genome_tlv.encode_genome` (bloques 10, 11, 12 y 13). Round trip verificado.
- **Hash estructural** `sha256` de vector cuantizado a 0,25 + aristas. **No incluye**
  nombres de civilización, `government` ni textos: renombrar no cambia el hash.
- **Novedad:** registro en `SimState.institutional_registry` pre cargado con 4 perfiles
  estructurales legados (sólo nodos `:humano`). Una configuración con hash no visto es
  `novel=True`.
- **Habilitación del salto arquitectónico:** `enabling_components()` exige las tres
  condiciones simultáneas: `AIEntity` con autonomía alta + `kardashev_reflexive >= 8/10`
  + memoria digital (`information_persistence` o `collective_memory >= 8`). El puntaje es
  el mínimo de los tres.
- **`salto_arquitectonico`:** reconfigura vector y grafo para decidir por
  `memoria:archivo → decision:archivo → decision:consenso ← decision:agente_autonomo`,
  con ejecución/asignación autónomas y sin monopolio del nodo `decision:humano`. No
  asigna ningún nombre de gobierno.
- **Mutaciones ordinarias:** `punto` (mueve una primitiva), `duplicacion` (duplica una
  arista hacia otra variante de rol), `delecion` (quita aristas periféricas, nunca las
  núcleo), `recombinacion` (mezcla con el vector de otra civilización).
- **Integración:** `MetaInstitutionsModule` (`modules/m23_institutions.py`) se añade a
  `Engine.modules` sólo si algún flag está ON; tick cada 20.000 años; emite
  `INSTITUTIONAL_VECTOR_MUTATED` / `INSTITUTIONAL_NOVELTY_EMERGED`.
- **Export:** `institutions.json` + campos `power_vector` en `civilizations.json` (sólo
  flags ON).
- **Reemplazo de etiquetas con flag ON:** en `m5_civilization._update_government` se
  omite el cambio de etiqueta por población; en `m9_politics._maybe_revolution` la
  revolución reconfigura el vector/grafo (`REVOLUTION.data.from/to` = hashes
  estructurales) en lugar de elegir otro gobierno de la lista fija. Con flag OFF ambas
  rutas conservan el código original (verificado por la compuerta de hash).

## B. Meta QSD: reglas que modifican reglas

Archivo: `codigo/core/meta_qsd.py`.

- Cada civilización tiene su **ley social** como genoma TLV: bloques 1..n = términos
  `{name, base, weight, op}` (`mul` o `inhib`) y bloque 250 = `{a, composition}`.
- Ecuación por civilización: `p = clamp(a × ∏(w_i·f_base) × ∏(1 − w_j·f_base), 0, 1)`.
- Operadores sobre la ley (mismos que el genoma biológico):
  - `punto`: cambia el peso de un término;
  - `duplicacion`: agrega un término nuevo con base tomada de `FACTOR_POOL` no usada;
  - `delecion`: quita un término (mínimo 1);
  - `recombinacion`: invierte `mul ↔ inhib`, cambia el peso.
- **Disparadores:** `kardashev_reflexive >= 8` (determinista, con cooldown de 20.000 años)
  o eventos extremos (`WAR_DECLARED`, `CIVIL_WAR`, `REVOLUTION`, `CIVILIZATION_COLLAPSED`,
  `MASS_EXTINCTION`, `FOOD_SECURITY_CRISIS`, `WATER_CRISIS`) vía callback del `EventBus`,
  con presión basada en inestabilidad/corrupción/memoria.
- Emite `META_QSD_MUTATED` con ecuación antes/después, términos, pesos, `evaluation`
  real y TLV. `ensure_rules` evalúa la ley con factores reales del `SimState`
  (`estabilidad`, `legitimidad`, `riesgo`, `innovacion`, `escasez`, `entropia`,
  `cohesion`, `memoria`).
- **Acoplamiento A↔B:** la evaluación `p` de la ley social mutada alimenta
  `power_vector.evolution_step(..., extra_p=p)`, de modo que una regla reescrita sesga
  el cambio estructural siguiente.

## C. LLM sólo como traductor narrativo externo

Archivo: `narrative/translator.py` (fuera de `codigo/`, nunca importado por el motor).

- `build_brief(record)` produce un prompt JSON determinista con vector, aristas, hash,
  historial y ecuación social; instruye a no inventar nombres de gobiernos y aclarar que
  es una simulación, no un pronóstico.
- `template_translate(record)` es un fallback local determinista sin red.
- `translate_with_llm(record, llm_call)` sólo usa un callable que provee el usuario;
  sin callable lanza error. No importa `requests`/`urllib`/SDKs de proveedores.
- CLI: `python narrative/translator.py <institutions.json> --civ-id N --mode template|brief`.

## Evidencia ejecutada

| Prueba | Resultado |
|---|---|
| `tests/verificar_poder_meta_narrativa.py` | **PASS** (A/B/C, 4 ops, salto `457b166bd9916566`, novedad=True, enabling 1/1/1; sin condiciones enabling no hay salto; revolución M9 con flag ON cambia hash y no cambia etiqueta; motor no importa narrativa) |
| `tests/verificar_integracion_poder_meta.py` | **PASS** Engine real → module tick → export `institutions.json` (8.686 B) → traductor; 1 `institutional_novelty_emerged`, 2 `meta_qsd_mutated` |
| `tests/verificar_dag_v2.py` | **PASS** flag OFF hash `88a6519a…` idéntico |
| CLI traductor `--mode template` y `--mode brief` | OK sobre `institutions.json` exportado |
| Smoke flags ON (100k años, `meta_smoke`) | `SIM_EXIT=0`; `institutions.json` escrito |
| Corrida real 700k años seed 123 con flags ON (`meta_123`) | `SIM_EXIT=0`; 1.758 eventos; **4 `meta_qsd_mutated`** (recombinación 500k, duplicación 540k que agrega `f_memoria`, punto por **`war_declared`** 600k, duplicación 620k que agrega `f_escasez`) y **1 `institutional_vector_mutated`** (580k, `punto`, novel=False); `institutions.json` 21.052 B con 3 civilizaciones; traductor leyó la ecuación real y devolvió texto |

## Port Rust en `nexus-core` (DLL) y paridad

Archivos nuevos: `nexus-core/src/tlv.rs`, `power.rs`, `meta.rs`; C ABI en `ffi.rs`;
puente Python `codigo/core/rust_bridge.py`.

- **Power vector:** `nexus_power_structural_hash`, `nexus_power_tlv_encode`,
  `nexus_power_tlv_decode`, `nexus_power_architectural_leap`, `nexus_power_legacy_graph`.
  Grafo 16×16 bits, TLV bloques 10 a 13, hash cuantizado con redondeo half even Python.
- **Meta QSD:** `nexus_metaqsd_default_tlv`, `nexus_metaqsd_mutate` (ops 0 punto,
  1 duplicación, 2 deleción, 3 recombinación con parámetros deterministas),
  `nexus_metaqsd_evaluate`, `nexus_metaqsd_equation`, `nexus_metaqsd_rules_hash`.
- **Backend opcional en el motor:** `NEXUS_POWER_RUST=1` (hash/TLV/salto vía DLL) y
  `NEXUS_META_QSD_RUST=1` (mutaciones de reglas vía DLL). Sin esos flags, todo sigue
  en Python y con flags base OFF el hash del baseline no cambia.
- **Paridad (`tests/verificar_rust_power_meta.py`): PASS**, 3 muestras de vector+grafo,
  `hash`, TLV y decodificación idénticos; salto `457b166bd9916566` idéntico; Meta QSD
  default TLV 310 B idéntico, ecuación/`p` idénticos en 3 juegos de factores y en las
  4 operaciones + cadena de 3 mutaciones (`hash_final=82954641f39087cb`).
- **Corrida del salto por camino Rust:** `NEXUS_POWER_VECTOR=1 NEXUS_META_QSD=1
  NEXUS_POWER_RUST=1 NEXUS_META_QSD_RUST=1 python tests/verificar_integracion_poder_meta.py`
  → **PASS**, evento `institutional_novelty_emerged` (hash `457b166bd9916566`),
  `rust_calls={'hash':7,'tlv':2,'leap':1,'meta':2}`; `institutions.json` 8.579 B.

## Límites honestos

- El salto arquitectónico se verificó primero de forma determinista con un estado de alta
  reflexividad/AI/memoria (test unitario + integración con Engine). En las corridas
  naturales iniciales (3M años seed 7, o Stage 1 con solo el flag DAG) no se observó
  `kardashev_reflexive >= 8`.
- **Actualización 19/12/2026 (Stage 2):** con los 5 flags y 5,8 M años, 4 de 4 semillas
  alcanzaron K=8 a 9 y produjeron 7 eventos `institutional_novelty_emerged` con
  `salto_arquitectonico`, `leap=true` y `novel=true`, entre los años 3,22 M y 4,84 M
  (detalle en `benchmark/stage2_resultados.json`). Sigue siendo novedad estructural
  contra el registro de la corrida y 4 perfiles legados, no originalidad histórica
  empírica.
- La novedad es estructural contra el registro de la corrida + 4 perfiles legados;
  no es una prueba de originalidad histórica empírica.
- El traductor LLM externo no se ejecutó contra ningún proveedor (sin gasto ni claves);
  sólo se probó con un callback simulado y con la plantilla local.
