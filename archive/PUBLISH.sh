#!/bin/sh
# NO EJECUTAR sin aprobación explícita. Token por entorno, nunca en el repo.
set -eu
: "${ZENODO_TOKEN:?falta ZENODO_TOKEN}"
echo "Subida pendiente de aprobación. Revisar MANIFEST_SHA256.csv antes de continuar."
