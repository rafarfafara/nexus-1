"""Hito 18 — arnés de evaluación (NO EJECUTADO).

Requiere: (1) aprobación explícita para gastar créditos, (2) semillas secretas generadas,
(3) acceso a los modelos frontera. Sin eso, este archivo es solo la estructura del protocolo.
"""
import json, os, argparse

SEEDS_FILE = "semillas_secretas.json"   # NUNCA incluido en el repo público


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", nargs="+", required=True, help="IDs de modelo a evaluar")
    ap.add_argument("--intervenciones", type=int, default=100)
    ap.add_argument("--salida", default="resultados.json")
    a = ap.parse_args()

    if not os.path.exists(SEEDS_FILE):
        raise SystemExit("Faltan semillas secretas: no se puede evaluar sin anti-contaminación")

    # El llamado real a cada modelo se hace por la API aprobada; no se implementa
    # sin credenciales. Se registra el protocolo, no se simulan resultados.
    raise SystemExit(
        "BLOQUEADO: requiere aprobación de créditos y credenciales de modelos. "
        "No se inventan resultados de GPT/Claude/Gemini/Llama/DeepSeek."
    )


if __name__ == "__main__":
    main()
