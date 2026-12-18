# Hito 19 — Modo Mundo Real (PREPARADO, SIN DATOS REALES)

**Modelo responsable:** `decision` (Gemini 4 Argon) + `implementer` (DeepSeek V4.1 Flash)

## Diseño del módulo de ingesta

`schema.py` define `WorldState` con campos: `fecha`, `fuente`, `unidad`, `valor`, `confianza`,
`licencia`. Toda inicialización debe llevar procedencia verificable; el paso temporal pasa de
100 años a día/mes.

## Piloto previsto (NO ejecutado)

- Escenario A: cierre del Estrecho de Ormuz → logística, energía, inflación.
- Escenario B: caída de producción de semiconductores en Taiwán → suministro, precios.

## Estado y bloqueo

**NO se cargaron datos reales.** Faltan:
1. Fuentes con licencia y fecha verificable (el usuario debe proveerlas o aprobar su descarga).
2. Decisión de qué conjunto de datos se considera autoritativo.

No se generan números ficticios ni se etiqueta como calibración lo que es un ejemplo sintético.
El módulo es **aislado**: nunca muta `SimState` del motor determinista.

## Compuerta pendiente

- [ ] Fuentes reales con procedencia
- [ ] Corrida piloto con incertidumbre por parámetro
- [ ] Declaración explícita: «simulación, no pronóstico»
