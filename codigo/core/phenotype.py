"""
Fenotipo estructurado — Fenotipo V2.

Convierte un genoma TLV + rasgos del bloque legado + nicho en un fenotipo
abierto, con modulos presentes/ausentes, coeficientes qsd de cada decision y
una forma de grafo desarrollada una sola vez y cacheable.

No hay cuerpo humano por defecto: todos los campos son dict/str abiertos.
Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
import hashlib

from core.genome import decode_traits
from core.genome_tlv import decode_genome, legacy_prefix
from core.morphogenesis import develop
from core.qsd_pressure import pressure, report_dict

# tag → nombre abierto del módulo
MODULES = {
    1: "body_plan", 2: "locomotion", 3: "sensory", 4: "thermoregulation",
    5: "digestivo", 6: "reproduccion", 7: "senalizacion",
    8: "manipulacion", 9: "neurologia", 10: "simbiosis",
}
# ancla empírica por módulo (a_emp). Se calibra en difficulty.py al integrar.
# Anclas de emergencia por módulo. Se calibran en difficulty.py al integrar:
# con factors altos (nicho hostil) p cruza 0.5; con factors bajos no emerge.
A_EMPIRICO = {
    1: 0.65, 2: 0.70, 3: 0.68, 4: 0.72, 5: 0.66,
    6: 0.75, 7: 0.62, 8: 0.64, 9: 0.70, 10: 0.60,
}


def _unit(payload: bytes, index: int, default: float = 0.5) -> float:
    if not payload:
        return default
    return round(payload[index % len(payload)] / 255.0, 4)


def _str_from(payload: bytes, choices_key: str, index: int, fallback: str) -> str:
    """Texto abierto derivado del payload; no es un enum cerrado."""
    if not payload:
        return fallback
    raw = payload[index % len(payload):]
    token = hashlib.sha256((choices_key + raw.hex()).encode("utf-8")).hexdigest()[:8]
    return "%s_%s" % (fallback, token)


def _emergence(tag: int, traits: dict, niche: dict) -> dict:
    """Presión qsd de que el módulo exista."""
    a = A_EMPIRICO.get(tag, 0.05)
    stress = niche.get("estres", 0.5)
    scarcity = niche.get("escasez", 0.5)
    competition = niche.get("competencia", 0.5)
    factors = {
        "complejidad": traits.get("cognitive_complexity", 0.5),
        "estres": stress,
        "escasez": scarcity,
        "competencia": competition,
    }
    rep = pressure(a, factors, composition="or", mode="history", alpha=0.6)
    return report_dict(rep)


def build_phenotype(
    genome: bytes,
    *,
    niche: dict | None = None,
    energy_budget: float = 12.0,
) -> dict:
    """Construye el fenotipo. Determinista: mismo genoma+nicho → mismo objeto."""
    blocks = decode_genome(genome)
    traits = decode_traits(legacy_prefix(blocks))
    niche = niche or {}
    pheno: dict = {
        "traits_v1": traits,
        "modulos": {},
        "modulos_ausentes": [],
        "coeffs": {},
        "genome_hash": hashlib.sha256(genome).hexdigest(),
    }

    for tag, name in MODULES.items():
        payload = blocks.get(tag)
        rep = _emergence(tag, traits, niche)
        if payload is None or not rep["emerged"]:
            pheno["modulos_ausentes"].append(name)
            continue
        pheno["coeffs"][name] = rep
        if name == "body_plan":
            pheno["modulos"][name] = {
                "segmentos": 1 + int(_unit(payload, 0) * 8),
                "simetria": _str_from(payload, "sim", 1, "forma"),
                "tamano": round(0.2 + _unit(payload, 2) * 1.8, 4),
                "esqueleto": _str_from(payload, "skel", 3, "soporte"),
                "presencia": True,
            }
        elif name == "locomotion":
            pheno["modulos"][name] = {
                "modo": _str_from(payload, "loco", 0, "desplazamiento"),
                "pares_apendices": int(_unit(payload, 1) * 6),
                "superficie": _unit(payload, 2),
                "resistencia": _unit(payload, 3),
                "presencia": True,
            }
        elif name == "sensory":
            pheno["modulos"][name] = {
                "modalidades": {
                    _str_from(payload, "mod%d" % i, i, "canal"):
                        {"rango": _unit(payload, i + 1), "resolucion": _unit(payload, i + 5),
                         "fatiga": _unit(payload, i + 9)}
                    for i in range(4)
                },
                "presencia": True,
            }
        elif name == "thermoregulation":
            pheno["modulos"][name] = {
                "aislamiento": _unit(payload, 0),
                "calor_metabolico": _unit(payload, 1),
                "hibernacion": _unit(payload, 2),
                "presencia": True,
            }
        elif name == "digestivo":
            pheno["modulos"][name] = {
                "dieta": _str_from(payload, "diet", 0, "metabolismo"),
                "eficiencia": _unit(payload, 1),
                "agua_necesaria": _unit(payload, 2),
                "presencia": True,
            }
        elif name == "reproduccion":
            pheno["modulos"][name] = {
                "estrategia": _str_from(payload, "repro", 0, "continuidad"),
                "crias": 1 + int(_unit(payload, 1) * 12),
                "cuidado_parental": _unit(payload, 2),
                "presencia": True,
            }
        elif name == "senalizacion":
            pheno["modulos"][name] = {
                "bandas_pigmento": [
                    {"h": _unit(payload, i * 3), "s": _unit(payload, i * 3 + 1),
                     "v": _unit(payload, i * 3 + 2)} for i in range(4)
                ],
                "despliegue": _str_from(payload, "disp", 12, "senal"),
                "rango_vocal": _unit(payload, 13),
                "presencia": True,
            }
        elif name == "manipulacion":
            pheno["modulos"][name] = {
                "destreza": _unit(payload, 0),
                "herramienta": _unit(payload, 1),
                "presencia": True,
            }
        elif name == "neurologia":
            pheno["modulos"][name] = {
                "integracion": _unit(payload, 0),
                "memoria": _unit(payload, 1),
                "modelo": _unit(payload, 2),
                "novelty": _unit(payload, 3),
                "sustrato": _str_from(payload, "subs", 4, "procesamiento"),
                "presencia": True,
            }
        elif name == "simbiosis":
            pheno["modulos"][name] = {
                "microbioma": {"diversidad": _unit(payload, 0), "herencia": _unit(payload, 1)},
                "resistencia": _unit(payload, 2),
                "presencia": True,
            }

    pheno["forma"] = develop(
        blocks.get(1, b""), energy_budget * (1.0 + traits.get("metabolic_efficiency", 0.5)))
    n = max(1, len(pheno["forma"]["nodes"]))
    # Diferencias funcionales pequeñas: un juvenil es algo menor, pero crece;
    # no se le resta energia de forma permanente (eso deprimia la poblacion).
    pheno["stages"] = {
        "infancia": {"nodos": max(1, int(n * 0.95))},
        "adultez": {"nodos": n},
        "vejez": {"nodos": max(1, int(n * 0.9))},
    }
    return pheno
