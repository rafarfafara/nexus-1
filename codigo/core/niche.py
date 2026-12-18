"""
Nicho, selección y construcción de nicho — Fenotipo V2.

El ambiente empuja el fenotipo en una dirección; la mutación no es ciega y la
adaptación no está garantizada. El organismo, a su vez, modifica el nicho.
Todo con presión qsd y coeficientes reportados.

Archivo NUEVO: no modifica el motor en marcha.
"""
from __future__ import annotations
from core.qsd_pressure import pressure, report_dict, clamp


def niche_vector(
    temperature_c: float = 15.0,
    humidity: float = 0.5,
    biome: str = "estepa_templada",
    resources: float = 0.5,
    competitors: float = 0.0,
    predators: float = 0.0,
) -> dict:
    """Vector de nicho a partir de estado real del mundo."""
    # Piso de presión: al nacer una especie el clima y las civilizaciones
    # todavía no existen, y un nicho con ceros apagaba todos los módulos.
    return {
        "temperatura_c": float(temperature_c),
        "humedad": clamp(humidity),
        "bioma": str(biome),
        "recursos": clamp(resources),
        "competencia": max(0.2, clamp(competitors)),
        "depredacion": clamp(predators),
        "estres": max(0.4, clamp(abs(temperature_c - 15.0) / 40.0
                                 + (1.0 - clamp(resources)) * 0.5)),
        "escasez": max(0.4, clamp(1.0 - resources)),
    }


def selection_pressure(niche: dict, phenotype: dict, a_sel: float = 0.65) -> dict:
    """Presión de que el fenotipo cambie en dirección al nicho."""
    mods = phenotype.get("modulos", {})
    thermo = mods.get("thermoregulation", {})
    digestivo = mods.get("digestivo", {})
    sensory = mods.get("sensory", {})
    loco = mods.get("locomotion", {})
    factors = {
        "desajuste_termico": clamp(niche.get("estres", 0.5) *
                                   (1.0 - thermo.get("aislamiento", 0.0))),
        "escasez": clamp(niche.get("escasez", 0.5) *
                         (1.0 - digestivo.get("eficiencia", 0.5))),
        "competencia": clamp(niche.get("competencia", 0.5) *
                             (1.0 - len(sensory.get("modalidades", {})) / 8.0)),
        "depredacion": clamp(niche.get("depredacion", 0.0) *
                             (1.0 - loco.get("resistencia", 0.0))),
    }
    return pressure(a_sel, factors, composition="or", mode="history", alpha=0.6)


def apply_selection(phenotype: dict, report: dict) -> dict:
    """Aplica el cambio direccional. Determinista, sin RNG."""
    out = dict(phenotype)
    out["modulos"] = {k: dict(v) for k, v in phenotype.get("modulos", {}).items()}
    f = report["factors"]
    if not report["emerged"]:
        out["seleccion"] = {"aplicada": False, "coeffs": report_dict(report)}
        return out
    if "thermoregulation" in out["modulos"]:
        out["modulos"]["thermoregulation"]["aislamiento"] = clamp(
            out["modulos"]["thermoregulation"].get("aislamiento", 0.0) + f["desajuste_termico"] * 0.1)
    if "digestivo" in out["modulos"]:
        out["modulos"]["digestivo"]["eficiencia"] = clamp(
            out["modulos"]["digestivo"].get("eficiencia", 0.5) + f["escasez"] * 0.1)
    if "locomotion" in out["modulos"]:
        out["modulos"]["locomotion"]["resistencia"] = clamp(
            out["modulos"]["locomotion"].get("resistencia", 0.0) + f["depredacion"] * 0.1)
    out["seleccion"] = {"aplicada": True, "coeffs": report_dict(report)}
    return out


def construct_niche(niche: dict, phenotype: dict, culture: dict | None = None) -> tuple[dict, dict]:
    """El organismo y su cultura modifican el ambiente (feedback real)."""
    culture = culture or {}
    out = dict(niche)
    mods = phenotype.get("modulos", {})
    report = {"constructores": []}
    if "thermoregulation" in mods and mods["thermoregulation"].get("aislamiento", 0) > 0.5:
        out["temperatura_c"] = niche.get("temperatura_c", 15.0) + 1.5
        report["constructores"].append("aislamiento")
    if "senalizacion" in mods:
        out["competencia"] = clamp(niche.get("competencia", 0.0) - 0.1)
        report["constructores"].append("senalizacion")
    if culture.get("arrecifes") or culture.get("monticulos"):
        out["bioma"] = "nicho_construido"
        out["recursos"] = clamp(niche.get("recursos", 0.5) + 0.15)
        report["constructores"].append("arquitectura_cultural")
    if culture.get("canales"):
        out["humedad"] = clamp(niche.get("humedad", 0.5) + 0.2)
        report["constructores"].append("canales")
    return out, report
