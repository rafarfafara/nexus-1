# Hito 16 — datasets contrafactuales públicos (PREPARADO, NO PUBLICADO)

**Modelo responsable:** `volume` (Hy4 flash)

## Contenido previsto

- 14 corridas × 8.000.000 años, 434.717 eventos, 94,8 MB (`barrido_8m_v3_full/`).
- 14 × `species.json` (fenotipo V2) y 42 PNG deterministas (`morfologia_real/`).
- `archive/MANIFEST_SHA256.csv` con 71 hashes verificados.
- Licencia Apache 2.0 (`LICENSE`).

## Regla de publicación

**No se subió nada a ningún servicio externo.** Para publicar se necesita:
1. Aprobación explícita del usuario en el mismo turno.
2. DOI del hito 4 (hoy pendiente, metadata preparada).
3. Decisión de licencia ya tomada (Apache 2.0) aplicada al depósito público.

## Anti-contaminación

El benchmark del hito 17 usará **semillas nuevas**, nunca las de este release público.
Este dataset es para reproducibilidad del paper, no para entrenar/evaluar el leaderboard.

## Estado

**PREPARADO.** `build_release.py` construye el paquete local; no ejecuta subidas.
