# One-pager para la reunión (uso interno)

## Tesis en 30 segundos

> El problema no es falta de datos: es falta de **datos con causalidad**. Los modelos ya
> consumieron casi todo el texto público, y lo que hay no explica cómo evoluciona un
> sistema a lo largo de millones de pasos. Nosotros generamos contrafactuales
> reproducibles donde cada evento dice qué lo causó. Dos modelos lo demuestran: uno
> predice el evento siguiente con 63 % de acierto (baseline 40 %), otro reconoce en qué
> mundo ocurrió una ventana de 2.000 eventos con **62,7 % ± 9,2 %** en 10 splits
> (azar 17 %, modelo crudo 42,7 %). El clasificador corre en la demo.

## Qué mostrar (en este orden)

1. **Abrir `demo/index.html`** (doble clic, sin servidor ni internet).
2. **Explorá un mundo** (lo primero): cambiar de semilla y deslizar el tiempo. Que
   vean el feed de eventos con coeficientes reales — esto es lo que se entrega.
3. **Detector de mundos**: clic en "Analizar una ventana al azar". El clasificador
   adivina de qué semilla salieron 2.000 eventos. Corre en la página con pesos reales.
4. **Comparador (sección 4)**: pasar de seed 123 a 999. El KL salta de 0,0145 a 0,3012.
   Ese es el momento "ah, no son la misma historia". Las trayectorias refuerzan.
5. **Predicción en vivo** (sección 3): cambiar el evento o generar 18 eventos.
6. **Cerrar con los límites** (sección 5). No saltárselos: generan confianza.

## Qué NO decir

- No decir "IA generativa", "LLM" ni "dataset sintético de texto". El motor no usa LLM.
- No prometer 40 M años: la corrida murió a 19,6 M por disco y se degrada con 107 civs.
- No decir que valida demanda. No la valida.
- No esconder los D0: está documentado y genera más confianza que disfrazarlo.

## La pregunta concreta (la única que importa)

> ¿Si pudieras pedir este mismo contrafactual con otra semilla, horizonte o perturbación,
> lo usarías para entrenar o evaluar tus agentes? ¿Para qué decisión?

Si la respuesta es "sí, para X": ahí está el producto. Si es "lindo pero no": el frente
del juego (Humankind evolucionado) sube al primer lugar.

## Datos de respaldo (si preguntan)

- 512.791 eventos, 14 semillas, 8 M años cada una, 78 tipos de evento (modelo: 6 semillas / 231.762 eventos).
- Markov-1: 63,2 % top-1 (leave-one-out), 39,9 % baseline, entropía −49,1 %.
- El modelo reconstruyó `reflex_level_advanced → kardashev_advanced` (82,6 %) sin ver código.
- Golden byte-idéntico e independiente de `PYTHONHASHSEED` (8 M con 0 vs 16 M con 1).
- Paper: `PAPER_NEXUS0.md`. Datos: `barrido_8m_v2/`. Demo v4: `demo/index.html`.
