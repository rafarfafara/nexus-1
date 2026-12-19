# Hitos 13 a 14, Gramática abierta y métrica de novedad

**Modelo responsable:** `decision` (Gemini 4 Argon, decisión única) + `implementer` (DeepSeek V4.1 Flash).
**Estado:** prototipo con flag, verificado; **no** demuestra open endedness.

## Implementación

- `codigo/core/open_grammar.py`: 7 primitivas (`recognize`, `possess`, `exchange`, `sanction`,
  `delegate`, `accumulate`, `transmit`), composición `and|or|inhib`, presupuesto por tick
  (`budget`), derivación RNG por tick con `fork(salt="grammar:tick:N")`.
- Vocabularios legacy documentados: 5 creencias, 4 gobiernos, 7 tecnologías. El modo abierto
  es paralelo; **no** reemplaza todavía las listas del motor (flag `NEXUS_OPEN_GRAMMAR`).
- Novedad = hash de la **estructura** (reglas + relación), nunca del nombre legible.

## Evidencia

| Prueba | Resultado |
|---|---|
| Renombrar una ensambladura no cambia su hash | PASS |
| Mismo seed + salt → mismas ensambladuras | PASS |
| 4 ensambladuras únicas / 4 | 1,000 |
| 200 ticks × 3 = 600 ensambladuras → 232 únicas | **0,387 (tasa decreciente)** |
| Flag OFF conserva hash del smoke | PASS (`88a6519a…`) |

## Conclusión honesta

La métrica es operativa y detecta estructuras nuevas, pero la tasa **cae** a 0,387 cuando el
espacio de 7 primitivas se agota. Eso es exactamente lo contrario de lo que se necesita para
afirmar open endedness. Para el hito 14 no basta con la métrica: hay que ampliar el espacio
de reglas o introducir composición recursiva con nuevas primitivas derivadas, y volver a medir.
**No se reclama el santo grial de la vida artificial.** Queda como trabajo abierto.
