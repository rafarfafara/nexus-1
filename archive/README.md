# Hito 4 — archivo de datos con DOI (PREPARADO, NO PUBLICADO)

**Estado:** preparado localmente. **No se subió nada a servicios externos.**
La publicación requiere aprobación explícita del usuario en el mismo turno.

## Artefactos
- `MANIFEST_SHA256.csv`: 71 archivos de `barrido_8m_v3_full/` y `morfologia_real/` con hash.
- `ZENODO_METADATA.json`: metadatos, licencia Apache 2.0, DOI pendiente.
- `PUBLISH.sh`: comando de subida con token de entorno (NO ejecutado).

## Paso manual pendiente
1. Crear depósito en Zenodo (borrador).
2. Comprimir `documentacion/barrido_8m_v3_full/` y `morfologia_real/`.
3. Ejecutar `PUBLISH.sh` con `ZENODO_TOKEN` tras aprobación.
4. Copiar el DOI resultante al preprint (`related_identifiers`).
