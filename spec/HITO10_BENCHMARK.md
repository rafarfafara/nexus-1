# Hito 10 — Benchmark de velocidad (medición real)

**Modelo responsable:** `volume` (Hy4 flash) · **Fecha:** 18/12/2026

## Medición

Script: `tests/medir_velocidad.py`. Config: `config_smoke_v3_999.toml` con `save_dir` redirigido.
Comando equivalente: ver el script. Resultado guardado en `%TEMP%\opencode\bench10\resultado.json`.

| Magnitud | Valor medido |
|---|---:|
| Horizonte | 100.000 años |
| Tiempo wall-clock | 39,65 s |
| **Años/s** | **2.522,1** |
| Eventos emitidos | 165 |
| Exit code | 0 |

## Interpretación honesta

- El README/paper citan ~5.000 años/s en condiciones normales; **esta medición local da 2.522 años/s**
  porque incluye `setup()` de los 22 módulos, generación del planeta y export de 16 JSON.
- No es una medición de régimen estacionario: en corridas largas el paper reporta ~1.190 años/s
  con 130 civilizaciones.
- **No se alcanzó el objetivo ×100.** El número 500.000 años/s sigue siendo un objetivo de diseño,
  no un resultado. Con esta base, ×100 sería ~252.000 años/s.
- El port Rust (hito 7) está escrito pero **no enlazado**, así que no hay medición Rust que comparar.
  La compuerta «mismo total de eventos que Python» queda pendiente hasta resolver el linker MSVC.

## Compuerta del hito

| Criterio | Estado |
|---|---|
| Velocidad medida, no estimada | ✅ 2.522,1 años/s |
| Mismo seed y configuración que Python | ✅ seed 999, config smoke v3 |
| Comparación con Rust | ❌ bloqueada por linker |
| Cierre del hito | **PARCIAL** |
