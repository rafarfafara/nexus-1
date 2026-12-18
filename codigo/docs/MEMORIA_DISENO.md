# MEMORIA — Diseño de la noche (categoría 31)

## Hallazgo de auditoría (Hora 1)

11 puntos de contacto con "memoria" en el código, todos write-only o ciegos:

| # | Archivo | Qué hay | Qué falta |
|---|---------|---------|-----------|
| 1 | `core/types.py:241` | `Memory` con decay lineal, `recall_strength()` | sin saliencia compuesta, sin distorsión |
| 2 | `core/types.py:150` | `MemoryType` (8 tipos) | LOCATION/RESOURCE nunca instanciados |
| 3 | `core/social.py` | memoria episódica de agentes, poda por decay | sin transmisión a otros, sin retransmisión |
| 4 | `core/diplomacy.py:53` | `CivMemory` (inteligencia, no memoria cultural) | sin memoria de agravios vivida |
| 5 | `modules/m17_history.py` | memorias colectivas CRUDAS via EventBus | nadie las retransmite, distorsiona ni institucionaliza |
| 6 | `modules/m12_society.py:40` | `_collective_trauma_pressure` (única lectura) | solo trauma, sin oficial/popular |
| 7 | `core/state.py:52` | `civ_memories` | solo CivMemory de espionaje |
| 8 | `core/history.py` | `COLLECTIVE_MEMORY_MAX=30` | tope duro sin distinción de saliencia |
| 9 | `modules/m8_diplomacy.py:61` | `revenge_term` desde `rel.war_count` crudo | sin memoria distorsionada |
| 10 | `core/types.py:73` | `AGENT_MEMORY/RELATIONSHIP/LEARNED` en enum | **jamás emitidos por nadie** |
| 11 | `modules/m11_culture.py` | sacredness implícito en beliefs | sin mitos (trauma×retransmisión×sacralidad) |

## Modelo formal (todo qsd — pesos derivados del contexto de cada civ)

```
saliencia(m, civ, year) = intensity × (1 − decay_nl) × carga_emocional × refuerzo_social

decay_nl(m, year): no lineal — lento al inicio, aceleración media, cola larga.
  Las memorias TRAUMA/Triumph decaen más lento (intensidad emocional).
  Las institucionalizadas congelan decay.

carga_emocional: deriva del tipo (TRAUMA alto) × estabilidad de la civ
  (civs inestables amplifican: recuerdan con más carga).

refuerzo_social: f(retransmisiones acumuladas, culture_value, population):
  más gente que la cuenta = más refuerzo = decae más lento.
```

**Distorsión por retransmisión** — hermana de `drift_vocabulary`
(core/culture.py): la huella de una memoria es un vector de bytes
(`metadata["fingerprint"]`, mismo patrón que `vocabulary_core` de
Language). Cada retransmisión aplica drift Bernoulli-por-byte reutilizando
`core/genome.py:mutate`; la divergencia vs. la huella original se mide con
la MISMA `hamming_distance_bits` que mide especiación e idiomas. Una
métrica, tres fenómenos — la regla de la casa.

**Tres capas por civ** (respeta `civ.collective_memory` existente como
memoria POPULAR; `m17` sigue creando memorias crudas reactivas y este
módulo las dinamiza):

1. **Popular** (`civ.collective_memory`): viva, se retransmite, se
   distorsiona, decae. Es "lo que la gente recuerda".
2. **Oficial** (`MemoryArchive.official`): memorias de alta saliencia +
   infraestructura (institutions/escritura/archivo). Decay congelado,
   distorsión casi nula. Es "lo que el Estado recuerda".
3. **Mito** (`MemoryArchive.myths`): trauma colectivo × retransmisiones ×
   sacredness (belief kind ≠ ateismo) que cruza umbral. Se sacraliza,
   alimenta cismas (m11) y grievances (m8).

**Transmisión generacional**: memorias populares no institucionalizadas que
superan una generación (longitud derivada de la esperanza de vida de la
civ) pierden intensidad (factor de pérdida derivado de literacy: más
alfabetización = menos pérdida). Las de altísima retransmisión degeneran
en mito o se extinguen — sin hardcodear cuál.

**Digital** (subcategoría del doc): civ con `ai_level`/`media_reach` alto
preserva memorias recientes en digital: fingerprint estable (distorsión→0)
para memorias nacidas después del umbral. Antes del umbral, el archivo
físico: literacy alta permite "recuperar" memorias olvidadas
(decay parcialmente reversible al consultar el archivo).

**Cableado**:
- `m8`: `revenge_term` suma agravio desde memorias TRAUMA populares contra
  esa civ (distorsionadas: la venganza es por lo que se RECUERDA, no por
  lo que pasó).
- `m12`: tensión de identity_groups + presión de movimientos usa la
  divergencia oficial↔popular (dos registros que pelean = sociedad
  dividida sobre su propio pasado).
- `m17`: cada chequeo compara official vs popular; si divergen más que un
  umbral (derivado), emite evento propio de "historia reescrita" — el
  registro histórico queda bifurcado.
- `m11`: mitos de la civ elevan la probabilidad de cisma religioso y
  nutren `core_value` de la belief dominante.

**EventBus revive**: MemoryModule emite `AGENT_MEMORY` (memoria colectiva
formada), `AGENT_RELATIONSHIP` (mito compartido que une a la civ) y
`AGENT_LEARNED` (archivo/recuperación) — los tres eventos huérfanos del
enum pasan a tener emisor real.

## Métricas de emergencia (Hora 6)

- mitos emergidos por corrida y por civ
- half-life: años hasta recall_strength < 0.5 (popular vs oficial)
- tasa de distorsión: Hamming(fingerprint, original) / retransmisiones
- divergencia oficial↔popular en el tiempo
- correlación trauma→religión: ¿civs con más memoria traumática generan
  más mitos/sacralidad?
