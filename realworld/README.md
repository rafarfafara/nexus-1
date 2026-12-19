# Hito 19, Modo Mundo Real (PILOTO REAL CARGADO, SIN CALIBRAR)

**Modelo responsable:** `decision` (Gemini 4 Argon) + `implementer` (DeepSeek V4.1 Flash)

## Diseño del módulo de ingesta

`schema.py` define `WorldState` con campos: `fecha`, `fuente`, `unidad`, `valor`, `confianza`,
`licencia`. Toda inicialización debe llevar procedencia verificable; el paso temporal pasa de
100 años a día/mes.

## Escenarios objetivo del piloto (diseño, aún no simulados)

- Escenario A: cierre del Estrecho de Ormuz → logística, energía, inflación.
- Escenario B: caída de producción de semiconductores en Taiwán → suministro, precios.

## Estado (piloto cargado)

`cargar_piloto.py` construye un `WorldState` real con **72 observaciones** de **11 variables**
para Argentina, desde 4 fuentes con licencia **CC BY 4.0**:

- OWID Grapher: inflación anual (2018 a 2024) y CO₂ per cápita (2018 a 2024).
- Espejo GitHub `owid/co2-data` (15.242.657 B, filtrado a `ARG`): PIB, población, CO₂, metano,
  óxido nitroso, energía per cápita, cuota de CO₂ en comercio y cambio de temperatura por CO₂ (2018 a 2024).
- Espejo GitHub `owid/owid-datasets`: prevalencia de desnutrición (2012 a 2015, última ventana disponible).

Cada observación lleva fecha, fuente, licencia y el SHA 256 del archivo local; para los CSV
filtrados se guarda además el SHA 256 del CSV original en `data/procedencia.json`.
FRED siguió fallando con `curl (56) Connection reset` incluso con User Agent de navegador
y cabeceras `Accept`/`Referer`; se documenta como fuente no disponible, no se inventaron datos.

No se generan números ficticios ni se etiqueta como calibración lo que es un ejemplo sintético.
El módulo es **aislado**: nunca muta `SimState` del motor determinista.

## Compuerta pendiente

- [x] Fuentes reales con procedencia (OWID / espejos GitHub, CC BY 4.0, hash verificado)
- [ ] Corrida piloto con incertidumbre por parámetro
- [ ] Declaración explícita en cada salida: «simulación, no pronóstico»
