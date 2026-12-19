# Hito 17, NEXUS Causal Reasoning Benchmark (protocolo, NO publicado)

**Modelo responsable:** `architect` (GLM 5.3) + `decision` (Gemini 4 Argon)

## Métrica primaria

Dado un mundo generado con semilla **secreta** y una intervención `do(X=x)`:
1. El modelo predice el tipo del siguiente evento y el valor de la variable intervenida.
2. Se compara contra `ground_truth()` del entorno (Causal DAG v1).
3. `accuracy = aciertos / intervenciones`, con intervalo de confianza por bootstrap.

## Baselines locales (del paper, NO del leaderboard)

| Modelo | Métrica | Valor |
|---|---|---:|
| marginal | accuracy top 1 | 0,3570 |
| Markov 1 | accuracy top 1 | 0,5821 |
| Markov 2 (λ=0,4) | accuracy top 1 | 0,6046 |
| random | clasificador de semillas | 0,1667 |

## Anti contaminación

- Las semillas del benchmark **nunca** se publican; se publica solo el generador.
- El release del hito 16 usa semillas distintas y públicas.
- Se registra hash del generador y versión del motor con cada envío.

## Estado

**PREPARADO, NO PUBLICADO.** Necesita aprobación para subir a Hugging Face y anunciar en X.
Sin credenciales HF no se crea el repo ni el leaderboard en vivo.
`leaderboard.json` es una plantilla local con los baselines, no resultados de modelos frontera.

## Live Seed v2

Para generar un examen privado fresco de 500 ítems (5 niveles) sin reutilizar los ids
del split público:

```bash
python benchmark/generar_split_privado.py --secret-seed <N> --assert-fresh
```

El archivo queda en `benchmark/private/` (ignorado por git). La especificación completa
de la versión de 5 niveles está en `benchmark/PRUEBA_MAXIMA_V2.md`.
