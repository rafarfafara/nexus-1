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

---

## Corridas nuevas Stage 1, 10 semillas de 3 M años (19/12/2026)

Configs generadas por `benchmark/correr_semillas.py --stage stage1` con
`NEXUS_CAUSAL_DAG=1`, tramos de 600 s con checkpoint atomico. Estado final:
`done`, 10/10 semillas, 0 errores, 82.141 eventos y 8.196 `tick_capture`.

| Semilla | Eventos | `tick_capture` | Colapsos | Max `reflex_level` | Eventos AI | Puntaje Stage 2 |
|---:|---:|---:|---:|---:|---:|---:|
| 184729 | 6544 | 690 | 1 | 0.0 | 3 | 2.65 |
| 7391842 | 9878 | 881 | 0 | 5.4 | 26 | 9.20 |
| 58273916 | 4652 | 599 | 0 | 0.0 | 0 | 0.20 |
| 194827365 | 12659 | 1056 | 0 | 6.0 | 11 | 10.50 |
| 2764918031 | 6487 | 686 | 0 | 1.0 | 1 | 2.70 |
| 8391726405 | 8012 | 707 | 1 | 4.4 | 4 | 5.65 |
| 14725836921 | 7417 | 679 | 1 | 5.4 | 2 | 6.65 |
| 92837461508 | 5998 | 629 | 1 | 0.5 | 1 | 1.75 |
| 173829461057 | 15654 | 1671 | 0 | 6.0 | 18 | 17.60 |
| 284719365829 | 4840 | 598 | 0 | 0.0 | 0 | 0.20 |

- Eventos AI = `ai_consciousness_emerged`, `ai_alignment_shift` y `ai_rogue`.
- En Stage 1 solo corria el flag `NEXUS_CAUSAL_DAG`; no se esperaba salto
  arquitectonico porque `NEXUS_POWER_VECTOR` y `NEXUS_META_QSD` estaban apagados.
- Semillas elegidas para Stage 2 (5,8 M años, 5 flags): 173829461057, 194827365,
  7391842 y 14725836921. Seleccion completa en `stage2/seleccion.json`.
- Las 10 semillas nuevas aun no se incorporaron a `tarea1_balanceado.jsonl` ni a
  `causal_bench_v1.jsonl`; sus eventos quedan como insumo local para un split posterior.

---

## Stage 2, 4 semillas de 5,8 M años con los 5 flags (19/12/2026)

Corrida lanzada por `benchmark/orquestar_stage2.py` el 19/12 a las 04:03:07 y terminada
a las 06:19:52 (`status=done`, 0 errores, 4/4 semillas). Flags:
`NEXUS_CAUSAL_DAG=1 NEXUS_POWER_VECTOR=1 NEXUS_META_QSD=1 NEXUS_POWER_RUST=1
NEXUS_META_QSD_RUST=1`. Análisis reproducible con
`python benchmark/analizar_stage2.py --json benchmark/stage2_resultados.json`.

| Semilla | Eventos | `tick_capture` | Colapsos | Max reflex | AI (cons/rogue/align) | Meta-QSD | Vector inst. | Novedad `leap` | Hashes inst. |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 173829461057 | 35307 | 3429 | 0 | 9.0 | 3/3/12 | 486 | 156 | 3 | 100 |
| 194827365 | 26387 | 2179 | 0 | 9.0 | 2/2/6 | 246 | 110 | 2 | 68 |
| 7391842 | 22489 | 1959 | 0 | 8.0 | 2/2/9 | 135 | 82 | 1 | 50 |
| 14725836921 | 23209 | 1873 | 0 | 8.0 | 2/2/10 | 155 | 76 | 1 | 45 |
| **Total** | **107392** | **9440** | **0** | **9.0** | **9/9/37** | **1022** | **424** | **7** | **263** |

### Salto arquitectónico natural

Los 7 eventos `institutional_novelty_emerged` tienen `op=salto_arquitectonico`,
`leap=true`, `novel=true`, `before_hash != after_hash` y un TLV que decodifica al vector
de 3 dominios; ninguno colisiona con los 4 hashes legados.

| Semilla | Año | `civ_id` | Hash previo | Hash nuevo | `enabling_score` |
|---:|---:|---:|---|---|---:|
| 173829461057 | 3.220.000 | 1 | `5a615b384ef89053` | `b2a1ada19cdeea71` | 0.800 |
| 173829461057 | 3.760.000 | 3 | `d74869c920b620fa` | `1524f6714b5b61c2` | 0.800 |
| 173829461057 | 4.100.000 | 2 | `1e760fd67a400660` | `2a5772049f5e9a4e` | 0.800 |
| 194827365 | 3.680.000 | 2 | `b2ac994d93b4806b` | `1065fa08a53bbc57` | 0.800 |
| 194827365 | 3.800.000 | 1 | `e830a4993b18aaaa` | `dd2012964d2e33bd` | 0.875 |
| 7391842 | 4.320.000 | 2 | `8f3aa585ddf2c275` | `bcbf64cd05a87fb2` | 0.925 |
| 14725836921 | 4.840.000 | 2 | `086ae3583c43fcfb` | `c578fb255ff18c46` | 0.800 |

Habilitadores en los 7 saltos: `ai_entity=1.0`, `memoria_digital` entre 0.875 y 1.0 y
`k_reflexivo` entre 0.8 y 0.925. Las mutaciones Meta-QSD se reparten 977 por tick y 45
por eventos extremos (27 revoluciones, 13 guerras civiles, 5 declaraciones de guerra),
con operaciones casi balanceadas (269 duplicación, 255 recombinación, 250 deleción,
248 punto). Las 424 mutaciones de vector se reparten 108 punto, 108 duplicación,
108 deleción y 100 recombinación.

### Contraste con Stage 1

| Semilla | Stage 1 eventos | Stage 1 max reflex | Stage 1 colapsos | Stage 2 eventos | Stage 2 max reflex | Stage 2 `leap` |
|---:|---:|---:|---:|---:|---:|---:|
| 173829461057 | 15654 | 6.0 | 0 | 35307 | 9.0 | 3 |
| 194827365 | 12659 | 6.0 | 0 | 26387 | 9.0 | 2 |
| 7391842 | 9878 | 5.4 | 0 | 22489 | 8.0 | 1 |
| 14725836921 | 7417 | 5.4 | 1 | 23209 | 8.0 | 1 |

- Las 4 semillas alcanzaron K≥8 solo en Stage 2; el primer salto ocurre a los 3,22 M de
  años, después del horizonte de 3 M de Stage 1. Por eso Stage 1 no podía observarlo.
- Stage 1 y Stage 2 no son la misma trayectoria: con los flags de poder/Meta-QSD el
  curso de los eventos cambia (la semilla 14725836921 colapsaba en Stage 1 y no en
  Stage 2). La comparación es de condiciones experimentales, no de una misma historia.
- La novedad sigue siendo estructural (contra el registro de la corrida y 4 perfiles
  legados), no originalidad histórica empírica. No se modificó ningún generador ni
  dataset por este resultado; los eventos de Stage 2 quedan como insumo local.
