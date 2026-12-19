# Resultado medido, Tarea 1 de NEXUS CausalBench

**Fecha:** 18/12/2026 · **Estado:** primeras preguntas reales generadas; **no publicado**.

## Cómo se obtuvo el ground truth

Los JSON archivados de NEXUS 0 no contienen coeficientes `qsd` legibles por máquina, así que
el ground truth se capturó **en el tick** con el flag `NEXUS_CAUSAL_DAG=1`:

1. `core/qsd_pressure.py`: `pressure()` guarda `report_dict()` real (sin el objeto de estado) y
   `take_reports()` lo entrega una sola vez. Corregí un bug de contador: antes `_SEQ` se usaba
   para emitir y consumir a la vez, por lo que `take_reports()` siempre devolvía `[]`.
2. `core/causal_dag.py`: `enrich()` adjunta `data.qsd_reports`, usa el reporte con más factores
   como `qsd` del evento si el evento no trae uno y etiqueta `weights.source = "tick_capture"`.
3. `modules/m5_civilization.py`: en el colapso (`NEXUS_CAUSAL_DAG=1`) calcula
   `report_dict(pressure(0.8, factores_del_SimState, composition="or", mode="instant"))` con
   estabilidad, sector primario, alfabetización, guerras y corrupción reales de la civilización.

Con el flag apagado, `tests/verificar_dag_v2.py` confirma que el hash de `events.json` sigue
siendo `88a6519a2c657099bed8d13016c2b089e1ce4d0ac38f5bb057906cee982a7197` (baseline intacto).

## Corridas

| Semilla | Horizonte | Eventos | Eventos con `qsd`/`qsd_reports` | Validador v2 |
|---:|---:|---:|---:|---|
| 7 | 3.000.000 años | 5.845 | 1 (colapso en 2.652.000) | 0 errores |
| 123 | 700.000 años | 1.753 | 161 | 0 errores |

Configs: `codigo/tests/config_sweep_v3_7.toml` y `config_sweep_v3_123.toml`, con `save_dir`
redirigido a `%TEMP%\opencode\bench_collapse` y `bench_123` por `benchmark/preparar_cfg_dag.py`.

## Resultado del generador

`benchmark/generar_tarea1.py` (acepta varios `events.json`, deduplica por `event_id`):

```
preguntas: 137 de 7573 eventos
procedencia de ground truth: {'tick_capture': 137}
ids únicos: 137
```

Desglose honesto:

- **3 preguntas** (colapsos) tienen los **5 factores semánticos**; respuesta: `alfabetizacion`.
  Ejemplo: año 2.652.000, `a=0,8`, `p=0,7956`, factores `alfabetizacion=0,9705`,
  `anomalia_termica=0,6266`, `deficit_alimentario=0,2648`, `corrupcion=0,2424`,
  `guerra_externa=0,1`, `event_id=d16ea1ef0db43fe6`, 3 `parent_event_ids`.
- **134 preguntas** provienen de eventos con sólo **2 factores semánticos** (`escasez`/`competencia`
  → `deficit_alimentario` y `desajuste_termico` → `anomalia_termica`), y todas responden
  `deficit_alimentario`. Son válidas matemáticamente, pero la respuesta está desbalanceada.

La causa del sesgo es que `m3`/`m4` calculan presiones en línea con otras claves (`escasez`,
`competencia`, `depredacion`, `enforcement`, `persistencia`) que el mapeo semántico colapsa en
las cinco variables de la Tarea 1. **No se ocultó ni se rebalanceó artificialmente.**

## Próximos pasos para un split público (250 preguntas)

1. Correr más semillas con colapsos tempranos (v3: `123` en 619 k/671 k, `31415` en 1,09 M/1,11 M,
   `11` en 1,61 M/1,62 M, `2718` en 1,60 M, `13` en 2,10 M/2,13 M) y acumular colapsos.
2. Añadir captura explícita en los sitios de `disease_outbreak`, `genome_mutation`, etc. con
   factores nombrados en las cinco variables de la Tarea 1.
3. Filtrar por `len(factores_semanticos) >= 3` para reducir el sesgo de respuesta.
4. Publicar en HF sólo con aprobación explícita del usuario (hito 17).

---

## Split balanceado v2, 4 semillas, filtro ≥3 factores (18/12/2026)

**Archivo:** `benchmark/tarea1_balanceado.jsonl` (242 preguntas, 77 eventos únicos).
**Validación:** `tests/verificar_split_tarea1.py` → **PASS**.

### Corridas con `NEXUS_CAUSAL_DAG=1` (configs v3)

| Semilla | Horizonte | Eventos | `tick_capture` | Colapsos | Preguntas en split |
|---:|---:|---:|---:|---:|---:|
| 7 | 3.000.000 | 5.845 | 1 | 1 (2.652.000) | 16 |
| 123 | 700.000 | 1.753 | 161 | 2 (619.000, 671.000) | 134 |
| 31415 | 1.150.000 | 2.462 | 254 | 2 (1.090.000, 1.113.000) | 80 |
| 11 | 1.650.000 | 3.159 | 350 | 2 (1.613.000, 1.623.000) | 12 |

Las semillas 123/31415/11 se detuvieron justo después de su último colapso v3
conocido para mantenerse dentro del presupuesto (~30 min en total). La semilla 7
tenía captura de presiones de especie con el bug de contador corregido después,
pero su colapso sí quedó capturado directamente en `m5`.

### Filtro y construcción

`benchmark/generar_tarea1.py --variants subsets --max-per-answer 50 --limit 250`:

- `weights.source == "tick_capture"` obligatorio (0 reconstruidos, 0 inventados).
- Cada evento debe tener ≥3 factores crudos y ≥3 factores semánticos.
- **Variante subset choice (`subset_max`):** cada pregunta muestra 3 a 5 factores
  reales del reporte de ese tick; el ground truth es el máximo **único** dentro
  del subconjunto mostrado. Los factores completos del reporte van en
  `ground_truth.factors`; el subconjunto mostrado en `ground_truth.subset_factors`.
- Límite de 50 preguntas por respuesta (balanceo determinista por orden de evento).

### Distribución final

```
filas: 242 | ids únicos: 242 | eventos únicos: 77
respuestas: alfabetizacion 50, competencia 50, escasez 50, desajuste_termico 50,
            anomalia_termica 28, deficit_alimentario 7, estres 7
clase mayor: 50 (20,7 %); escasez+deficit_alimentario: 57 (23,6 %)
choices: 3 → 203, 4 → 35, 5 → 4
factors: 4 → 157, 5 → 85   (semantic: 3 → 157, 5 → 85)
semillas: 7 → 16, 123 → 134, 31415 → 80, 11 → 12
```

### Límites honestos

- Sólo hubo **7 colapsos** en las 4 semillas; las 85 preguntas de colapso salen
  de subconjuntos reales de esos 7 reportes. El resto (157) proviene de perfiles
  de presión ecológica `selection_pressure` capturados por `pressure()`; dentro
  de una misma semilla el perfil se repite entre años, así que varias preguntas
  comparten perfil (y hasta evento, con distinto subconjunto). No son mundos
  independientes.
- El balanceo es por respuesta y por subconjunto; no se rebalanceó ningún factor
  ni se fabricaron coeficientes. `deficit_alimentario` baja de 134/137 (97,8 %)
  del piloto anterior a 7/242 (2,9 %); sumando la variable cruda `escasez` queda
  57/242 (23,6 %), por debajo del tope de 30 % verificado.
- Sigue siendo `split=public` local; no se publicó en HF ni se evaluó con modelos
  frontera.
