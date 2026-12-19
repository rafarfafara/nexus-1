# ¿Sirven nuestros datos para otros modelos, pruebas hechas

> **Documento histórico (dataset v1).** Las cifras de abajo se generaron antes del fix
> de determinismo y quedaron invalidadas. Vigentes sobre v2 (`PAPER_NEXUS0.md` §3.5):
> variedad vs volumen **−1,4 puntos** con igual datos (A 0,6315 / B 0,6179 / C 0,6317),
> cobertura de rarezas 0 a 2 tipos ausentes (suma 7→3), transferencia a `K_reflexivo`
> RMSE 2,544→1,857 (**−27,0 %**, 5 splits).

Pregunta: ¿cómo demostramos que los contrafactuales ayudan a **otros modelos en otras
tareas**, No basta con que nuestro propio modelo ande bien. Esto es lo que probé,
con números reales y 6 semillas.

## Prueba 1, Volumen vs variedad (FALLÓ)

Mismo presupuesto de datos: 40.000 eventos de **un solo mundo** contra 40.000 eventos
de **cinco mundos**. Tarea: predecir el siguiente evento. Train en 5, test en el
mundo que quedó afuera.

| condición | accuracy media |
|---|---:|
| A: 1 mundo, todos sus eventos | 62,9 % |
| B: 5 mundos, mismo total de eventos | 61,4 % |
| C: 5 mundos completos (más volumen) | 63,2 % |

**Resultado: la variedad no ayuda para esta tarea.** Con igual cantidad de datos,
cinco mundos rinden 1,5 puntos *peor* que uno. Casi toda la ganancia de C es volumen.

Conclusión: no podemos claim que "múltiples contrafactuales mejoran la predicción de
eventos". No es cierto en nuestros datos.

## Prueba 2, Cobertura de eventos raros (débil pero real)

¿Cuántos tipos de evento del mundo test aparecen en el entrenamiento,

| mundo test | tipos | faltan con 1 mundo | faltan con 5 mundos |
|---:|---:|---:|---:|
| 123 | 75 | 1 | 0 |
| 2026 | 76 | 3 | 1 |
| 31415 | 76 | 3 | 0 |
| 999 | 60 | 2 | 1 |

Cinco mundos cubren mejor los tipos raros (0 a 1 ausentes contra 0 a 3). Es una ventaja
pequeña pero es real: un modelo entrenado con un solo mundo **nunca vio** algunos
eventos que sí aparecen en otro.

## Prueba 3, Transferencia a OTRA tarea (funcionó)

Acá está la prueba más fuerte. Usé la misma representación (frecuencias log de 60
tipos de evento, ventanas de 2.000) para una tarea **distinta**: predecir el nivel
`K_reflexivo` alcanzado en esa ventana, en semillas nunca vistas.

|    | RMSE (5 splits) |
|---|---:|
| baseline (predecir la media) | 2,387 |
| modelo entrenado en otros mundos | **2,018** |
| mejora | **15,5 %** |

Un modelo que nunca vio la semilla test reduce su error un 15,5 % solo con haber
entrenado en los otros mundos. Esto sí es evidencia de que los datos transfieren a
otra cosa, no solo a reproducirse a sí mismos.

## Lo que NO está probado (y es lo que importa de verdad)

- **No probamos con modelos de otra gente.** La prueba de oro es pasarle los datos a
  un equipo que entrene su propio modelo en su propia tarea y medir. Eso no se puede
  hacer adentro del repo.
- **No probamos con datos reales externos.** Nuestro "mundo de test" es otro
  contrafactual, no una empresa, un logs real ni un benchmark público.
- **6 semillas es poco.** 114 ventanas, 5 splits: indicativo, no robusto.

## Cómo cerrar la brecha

Armar un **challenge** de 3 archivos: `events.json` de 3 semillas para entrenar,
una semilla oculta para testear, y una tarea ajena (por ejemplo: predecir colapso de
civilización o detectar anomalías). Mandárselo a alguien que entrene modelos y que
mida con y sin nuestros datos. Sin eso, todas estas pruebas son internas.

Resultados reproducibles: `valor_datos.py`, `valor_datos3.py`, `modelo_final.py` en
`%TEMP%/opencode/`. Datos: `barrido_8m/`.
