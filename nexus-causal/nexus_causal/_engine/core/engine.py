"""
NEXUS 0: Motor de simulacion.

Ensambla el estado, corre setup de cada modulo en orden, y avanza el loop
principal en pasos de `year_step`. Los modulos se ejecutan siempre en el
mismo orden fisico: planeta -> clima -> vida -> evolucion -> civ -> figuras.
"""

from __future__ import annotations
import json
import os
import time

from core.config import Config
from core.difficulty import resolve_difficulty_params
from core.events import EventBus
from core.rng import Rng
from core.reflex_engine import (
    apply_proposal, contact_record, REFLEX_XI, REFLEX_XII,
)
from core.state import SimState
from core.types import Event, EventType
from modules.m1_planet import PlanetModule
from modules.m2_climate import ClimateModule
from modules.m3_life import LifeModule
from modules.m4_evolution import EvolutionModule
from modules.m5_civilization import CivilizationModule
from modules.m6_figures import FiguresModule
from modules.m7_economy import EconomyModule
from modules.m8_diplomacy import DiplomacyModule
from modules.m9_politics import PoliticsModule
from modules.m10_climate_feedback import ClimateFeedbackModule
from modules.m11_culture import CultureModule
from modules.m12_society import SocietyModule
from modules.m13_law import LawModule
from modules.m14_knowledge import KnowledgeModule
from modules.m15_economy2 import Economy2Module
from modules.m16_technosociety import TechnosocietyModule
from modules.m17_history import HistoryModule
from modules.m18_planet_ecology import PlanetEcologyModule
from modules.m19_security import SecurityModule
from modules.m20_memory import MemoryModule
from modules.m21_emergence import EmergenceModule
from modules.m22_reflex import ReflexModule
from modules.m23_institutions import MetaInstitutionsModule, module_enabled as _meta_inst_enabled


def _json_safe(o):
    """JSON default: numpy scalars -> python nativos (float32/int64 etc. en
    data de eventos o mapas del mundo); cualquier otra cosa -> str."""
    try:
        import numpy as np
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    return str(o)


class Engine:
    def __init__(self, config: Config):
        self.config = config
        self.bus = EventBus(verbose=config.verbose)
        self.state = SimState(rng=Rng(config.world.seed))
        # Orden fisico: planeta -> clima -> vida -> evolucion -> civilizacion
        # (poblacion/investigacion/recursos) -> economia (moneda/comercio) ->
        # diplomacia (territorio/guerra/espionaje) -> politica (dinastias/
        # facciones) -> sociedad (Estrato 3: gini/movimientos/identidad,
        # necesita gobierno+guerra+tech ya actualizados este año) -> ley
        # (Estrato 4: sistema legal/crimen/corrupcion, necesita el gini de
        # Sociedad) -> saber (Estrato 5: alfabetizacion/instituciones/PI,
        # necesita legal_system de Ley y gini/rights_index de Sociedad) ->
        # economia profunda (Estrato 6: sectores/empleo/
        # vivienda/economia circular, necesita gini+rights_index de
        # Sociedad) -> tecnica/IA/medios (Estrato 8: IA como actor propio,
        # automatizacion, propaganda; necesita sectors de Economia
        # profunda y justice_effectiveness de Ley) -> ciberguerra/paz/
        # desarme (Estrato 7: necesita tech_level+media_reach ya
        # actualizados; peace_culture se actualiza reactivamente via
        # EventBus, no por orden de modulos) -> cultura (Estrato 2:
        # idiomas/creencias/cisma/arte,
        # necesita gini+rights_index+employment_rate ya actualizados) ->
        # retroalimentacion climatica (emisiones, necesita emissions_rate
        # ya ajustado si hubo adopcion de economia circular este año) ->
        # planeta y recursos (Estrato 9: transicion energetica, comida/
        # agua, terraformacion, migracion climatica; necesita
        # global_temperature_anomaly ya actualizado este año) -> historia
        # y reflexividad (Estrato 10, ultimo antes de figuras: memoria
        # colectiva reactiva via EventBus, antifragilidad, hipotesis de
        # simulacion, clasificacion de era, necesita TODO lo anterior ya
        # actualizado este año) -> figuras
        # (Kardashev multidimensional, ultimo: necesita el resto ya
        # actualizado este año para medir composite bien).
        self.modules = [
            PlanetModule(config, self.bus),
            ClimateModule(config, self.bus),
            LifeModule(config, self.bus),
            EvolutionModule(config, self.bus),
            CivilizationModule(config, self.bus),
            EconomyModule(config, self.bus),
            DiplomacyModule(config, self.bus),
            PoliticsModule(config, self.bus),
            MemoryModule(config, self.bus),  # Estrato 11: memoria popular/oficial/mito
            EmergenceModule(config, self.bus),  # campos emergentes (Nivel 3)
            SocietyModule(config, self.bus),
            LawModule(config, self.bus),
            KnowledgeModule(config, self.bus),
            Economy2Module(config, self.bus),
            TechnosocietyModule(config, self.bus),
            SecurityModule(config, self.bus),
            CultureModule(config, self.bus),
            ClimateFeedbackModule(config, self.bus),
            PlanetEcologyModule(config, self.bus),
            HistoryModule(config, self.bus),
            ReflexModule(config, self.bus),  # Fase B: escala reflexiva
            FiguresModule(config, self.bus),
        ]
        # NEXUS 1: primitivas de poder + meta QSD (sólo con flags ON).
        # Con flags OFF la lista y el consumo de RNG quedan idénticos a v3.
        if _meta_inst_enabled():
            self.modules.append(MetaInstitutionsModule(config, self.bus))
        self._t0 = 0.0
        self._t1 = 0.0
        # Serie de tiempo para graficos: una entrada por snapshot (cada
        # snapshot_every años), ademas del log de eventos discretos que ya
        # trackea EventBus. Sin esto no hay forma de graficar "especies
        # vivas en el tiempo", solo se sabe el conteo FINAL.
        self.history: list[dict] = []

        # Fase 8: Modo Observador, intervenciones pre programadas
        # (config.observer_interventions, [[observer.intervention]] en el
        # TOML) ordenadas por año, consumidas a medida que el loop las
        # alcanza; el archivo de comandos en vivo se chequea aparte en
        # cada tick de _check_observer (ver run()).
        self._pending_interventions = sorted(
            list(config.observer_interventions), key=lambda c: c.get("year", 0)
        )

    def setup(self) -> None:
        _rule("NEXUS-0 · SETUP")
        self.config.tuned = resolve_difficulty_params(self.config.difficulty, self.state.rng)
        print(f"  dificultad: {self.config.difficulty}")
        if self.config.verbose:
            for k, v in self.config.tuned.items():
                print(f"    {k}: {v}")
        for m in self.modules:
            m.setup(self.state)
            print(f"  ✓ {m.name}")
        print(f"\n  estado inicial: {len(self.state.living_species())} especie(s), "
              f"{len(self.state.agents)} agentes")

    def run(self) -> None:
        _rule("NEXUS-0 · RUN")
        cfg = self.config
        stop = cfg.stop_at if cfg.stop_at > 0 else cfg.max_years
        self._t0 = time.time()

        # Module timing for optimization
        module_times = {m.__class__.__name__: 0.0 for m in self.modules}

        while self.state.year < stop:
            for m in self.modules:
                t_start = time.time()
                m.tick(self.state, cfg.year_step)
                module_times[m.__class__.__name__] += time.time() - t_start
            self.state.year += cfg.year_step
            if self.state.year % cfg.snapshot_every == 0:
                self._snapshot()
            if self.state.year % cfg.observer.check_every_years == 0:
                self._check_observer()

        self._t1 = time.time()

        # Report slowest modules (if verbose)
        if cfg.verbose and self.state.year > 5_000_000:
            slowest = sorted(module_times.items(), key=lambda x: -x[1])[:5]
            print(f"\n[PROFILE] Slowest modules: {slowest[:3]}")

    # Modo Observador (Fase 8),

    def inject(self, command: dict) -> None:
        """Aplica UNA intervencion del Observador, invocable entre ticks
        del loop principal (desde _check_observer, o directamente si algo
        mas tiene una referencia al Engine). Queda registrada en la
        historia como EventType.OBSERVER_INTERVENTION, un evento mas del
        bus, no un hack invisible. Esquema de `command` (dict libre,
        mismo espiritu "que se defina" que el resto del motor):

          {"type": "narrative", "description": "..."}
          {"type": "civ_param", "civ_id": 3, "field": "stability", "value": 0.9, "description": "..."}
          {"type": "global_param", "key": "mutation_rate_pct", "value": 5.0, "description": "..."}
        """
        kind = command.get("type", "narrative")
        description = command.get("description", "")
        # Fase D: todo acto del Observador deja rastro; la via A al XI lo
        # usa como prueba de que alguien mueve los hilos.
        self.state.intervention_log.append({
            "year": self.state.year,
            "kind": kind,
            "civ_id": command.get("civ_id"),
            "field": command.get("field"),
            "key": command.get("key"),
        })
        if len(self.state.intervention_log) > 2000:
            self.state.intervention_log = self.state.intervention_log[-2000:]

        # Intervención contrafactual do(target += delta), p.ej. {"target": "literacy", "delta": 0.25}
        target = command.get("target")
        delta = command.get("delta")
        if target is not None and delta is not None:
            kind = command.get("type") or "intervention"
            self.state.intervention_log[-1].update({"kind": kind, "target": target, "delta": delta})
            if command.get("civ_id") is not None:
                ids = [command.get("civ_id")]
            else:
                ids = [c.id for c in self.state.living_civilizations()]
            for cid in ids:
                civ = self.state.civilizations.get(cid)
                if civ is None:
                    continue
                old = None
                new = None
                if target == "literacy" and isinstance(getattr(civ, "literacy", None), dict):
                    old = dict(civ.literacy)
                    civ.literacy = {k: max(0.0, min(1.0, float(v) + float(delta)))
                                    for k, v in old.items()}
                    new = dict(civ.literacy)
                elif target in ("emissions", "emissions_rate"):
                    old = float(getattr(civ, "emissions_rate", 0.0))
                    if target == "emissions":
                        new = max(0.0, old * (1.0 + float(delta)))
                    else:
                        new = max(0.0, old + float(delta))
                    civ.emissions_rate = new
                elif hasattr(civ, target):
                    old = getattr(civ, target)
                    if isinstance(old, (int, float)) and not isinstance(old, bool):
                        if target == "population":
                            new = max(1, int(old + float(delta)))
                        else:
                            new = max(0.0, min(1.0, float(old) + float(delta)))
                        setattr(civ, target, new)
                self.bus.emit(Event(
                    type=EventType.OBSERVER_INTERVENTION,
                    year=self.state.year,
                    description=description or f"Intervención do({target} += {delta}) sobre {civ.name}",
                    data={"kind": kind, "civ_id": cid, "target": target, "delta": delta,
                          "field": target, "from": old, "to": new},
                ))
            return

        if kind == "civ_param":
            civ_id = command.get("civ_id")
            field_name = command.get("field")
            civ = self.state.civilizations.get(civ_id)
            if civ is None or field_name is None or not hasattr(civ, field_name):
                return
            # Filosofia de no forzamiento: los campos EMERGENTES no son
            # escribibles desde fuera. El Observador puede observar y
            # co crear reglas, no escribir estados afectivos/posturas.
            # Ver DECISION_EMOCION.md y attack-R-009.md.
            EMERGING_FIELDS_VETO = {
                "worldview", "ethos", "future_imaginaries", "play_practices",
                "citizen_science", "commons_practices", "ledger_mode",
                "sustainability_posture", "behavioral_bias", "aesthetic_judgments",
                "architectural_styles", "fashion_cycles", "sport_practices",
                "leisure_patterns", "consumption_profile", "complexity_readings",
            }
            if field_name in EMERGING_FIELDS_VETO or field_name.startswith("emotion"):
                return
            old_value = getattr(civ, field_name)
            value = command.get("value")
            setattr(civ, field_name, value)
            self.bus.emit(Event(
                type=EventType.OBSERVER_INTERVENTION,
                year=self.state.year,
                description=description or f"El Observador fuerza {field_name} de {civ.name}: {old_value} -> {value}",
                data={"kind": kind, "civ_id": civ_id, "field": field_name, "from": old_value, "to": value},
            ))

        elif kind == "global_param":
            key = command.get("key")
            if key is None:
                return
            old_value = self.config.tuned.get(key)
            value = command.get("value")
            self.config.tuned[key] = value
            self.bus.emit(Event(
                type=EventType.OBSERVER_INTERVENTION,
                year=self.state.year,
                description=description or f"El Observador fuerza el parametro global '{key}': {old_value} -> {value}",
                data={"kind": kind, "key": key, "from": old_value, "to": value},
            ))

        elif kind == "acknowledge":
            # Fase D: el Observador reconoce a la civ que detecto la
            # simulacion. Sin este acto, el XII no existe.
            civ_id = command.get("civ_id")
            civ = self.state.civilizations.get(civ_id)
            if civ is None:
                return
            rec = contact_record(self.state, civ_id)
            rec["acknowledged_year"] = self.state.year
            rec["status"] = "acknowledged"
            self.bus.emit(Event(
                type=EventType.NEXUS_CONTACT_ESTABLISHED,
                year=self.state.year,
                description=description or f"El Observador reconoce a {civ.name}",
                data={"kind": kind, "civ_id": civ_id,
                      "mode": getattr(civ, "revelation_mode", "")},
            ))

        elif kind in ("accept_proposal", "reject_proposal"):
            civ_id = command.get("civ_id")
            civ = self.state.civilizations.get(civ_id)
            if civ is None:
                return
            rec = contact_record(self.state, civ_id)
            if not rec["proposals"]:
                return
            proposal = rec["proposals"].pop(0)
            accepted = kind == "accept_proposal"
            effect = None
            if accepted:
                effect = apply_proposal(civ, proposal)
                rec["accepted"] += 1
                rec["status"] = "co_creating"
            else:
                rec["rejected"] += 1
            self.bus.emit(Event(
                type=EventType.NEXUS_PROPOSAL_RESOLVED,
                year=self.state.year,
                description=(f"{civ.name}: propuesta '{proposal['kind']}' "
                             f"{'aceptada' if accepted else 'rechazada'}"),
                data={"kind": kind, "civ_id": civ_id, "proposal": proposal,
                      "effect": effect},
            ))

        else:  # "narrative": sin efecto mecanico, solo queda en la historia
            self.bus.emit(Event(
                type=EventType.OBSERVER_INTERVENTION,
                year=self.state.year,
                description=description or "El Observador interviene.",
                data={"kind": "narrative"},
            ))

    def _check_observer(self) -> None:
        """Dos fuentes de intervenciones, ninguna bloquea a la otra: las
        pre programadas por config (year <= año actual, se consumen una
        vez) y el archivo de comandos en vivo (mismo esquema que inject(),
        pensado para una corrida larga desatendida en background, se
        escribe el archivo mientras corre, se recoge en el proximo
        chequeo, y se vacia para no reaplicar)."""
        while self._pending_interventions and self._pending_interventions[0].get("year", 0) <= self.state.year:
            self.inject(self._pending_interventions.pop(0))

        path = self.config.observer.commands_file
        if not path or not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if not raw:
                return
            commands = json.loads(raw)
        except (OSError, json.JSONDecodeError):
            return
        if not commands:
            return

        for command in commands:
            self.inject(command)
        with open(path, "w", encoding="utf-8") as f:
            json.dump([], f)

    def _snapshot(self) -> None:
        el = time.time() - self._t0
        living_species = len(self.state.living_species())
        living_civs = self.state.living_civilizations()
        total_pop = sum(c.population for c in living_civs)
        total_agents = len(self.state.agents)
        active_wars = len(self.state.active_conflict_ids)
        avg_stability = (sum(c.stability for c in living_civs) / len(living_civs)) if living_civs else 0.0
        max_composite = max((c.kardashev_composite for c in living_civs), default=0.0)
        max_energy = max((c.kardashev_energy for c in living_civs), default=0.0)
        max_reflexive = max((c.kardashev_reflexive for c in living_civs), default=0.0)
        planets_reached = len(self.state.planets)

        self.history.append({
            "year": self.state.year,
            "elapsed_s": round(el, 2),
            "species_living": living_species,
            "species_total": self.state.total_species,
            "civilizations_living": len(living_civs),
            "civilizations_total": self.state.total_civilizations,
            "civilization_population_total": total_pop,
            "agents_living": total_agents,
            "kardashev": round(self.state.kardashev, 4),
            "kardashev_composite_max": round(max_composite, 4),
            "kardashev_energy": round(max_energy, 4),
            "kardashev_reflexive": round(max_reflexive, 4),
            "indice_desarrollo": round(max_composite, 4),
            "eternal_archives": len(getattr(self.state, "eternal_archives", {}) or {}),
            "intervention_log": len(getattr(self.state, "intervention_log", ()) or ()),
            "nexus_contact": {str(k): v for k, v in
                              (getattr(self.state, "nexus_contact", {}) or {}).items()},
            "active_wars": active_wars,
            "avg_stability": round(avg_stability, 3),
            "planets_reached": planets_reached,
            "co2_ppm": round(self.state.co2_ppm, 1),
            "temperature_anomaly_c": round(self.state.global_temperature_anomaly, 3),
            "currencies_active": sum(1 for c in self.state.currencies.values() if c.collapse_year is None),
            "events_total": len(self.bus.log),
        })

        print(f"  [{self.state.year:>15,} años | {el:6.1f}s] "
              f"especies={living_species:>3} "
              f"civs={len(living_civs):>2} "
              f"guerras={active_wars:>2} "
              f"planetas={planets_reached:>2} "
              f"eventos={len(self.bus.log):>6}")

    def report(self) -> dict:
        elapsed = (self._t1 - self._t0) if self._t1 else 0.0
        _rule("NEXUS-0 · RESUMEN")
        print(f"  tiempo real:        {elapsed:.2f} s")
        print(f"  años simulados:     {self.state.year:,}")
        print(f"  especies (total):   {self.state.total_species}")
        print(f"  especies vivas:     {len(self.state.living_species())}")
        print(f"  extinciones:        {self.state.total_extinctions}")
        print(f"  civilizaciones:     {self.state.total_civilizations} "
              f"(vivas: {len(self.state.living_civilizations())})")
        print(f"  K_energía (Físico 0–IV.4): {self.state.kardashev_energy:.2f}")
        print(f"  K_reflexivo (0–XII.4):     {self.state.kardashev_reflexive:.2f}"
              "  [Fase B: capacidades + novelty]")
        print(f"  Índice desarrollo (ex compuesto, NO Kardashev): {self.state.kardashev:.4f}")
        if REFLEX_XI <= self.state.kardashev_reflexive < REFLEX_XII:
            reconocido = any(
                r.get("acknowledged_year") is not None
                for r in (getattr(self.state, "nexus_contact", {}) or {}).values()
            )
            if reconocido:
                print("  XII no emergente: el observador ya reconocio; "
                      "esperando consolidacion de la senal")
            else:
                print("  XII no emergente: requiere reconocimiento del observador "
                      "(inject acknowledge)")
        print(f"  guerras activas:    {len(self.state.active_conflict_ids)}")
        print(f"  monedas creadas:    {len(self.state.currencies)}")
        print(f"  gobernantes:        {len(self.state.rulers)}")
        print(f"  planetas alcanzados:{len(self.state.planets)}")
        print(f"  CO2 (ppm):          {self.state.co2_ppm:.1f}")
        living_civs_report = self.state.living_civilizations()
        avg_gini = (sum(c.gini for c in living_civs_report) / len(living_civs_report)) if living_civs_report else 0.0
        avg_corruption = (sum(c.corruption for c in living_civs_report) / len(living_civs_report)) if living_civs_report else 0.0
        total_movements = sum(len(c.social_movements) for c in self.state.civilizations.values())
        print(f"  gini promedio:      {avg_gini:.3f}")
        print(f"  corrupcion promedio:{avg_corruption:.3f}")
        print(f"  movimientos sociales:{total_movements}")
        print(f"  eventos totales:    {len(self.bus.log)}")
        print("\n  eventos por tipo:")
        for k, v in sorted(self.bus.summary().items(), key=lambda x: -x[1]):
            print(f"    {k:<24} {v}")
        _rule("")
        return {
            "elapsed_s": elapsed,
            "years": self.state.year,
            "species_total": self.state.total_species,
            "species_living": len(self.state.living_species()),
            "civilizations_total": self.state.total_civilizations,
            "kardashev": self.state.kardashev,
            "kardashev_energy": self.state.kardashev_energy,
            "kardashev_reflexive": self.state.kardashev_reflexive,
            "indice_desarrollo": self.state.kardashev,
            "events": len(self.bus.log),
        }

    def export(self, out_dir: str) -> None:
        """Vuelca history (serie de tiempo), events (log completo), y un
        resumen final a JSON, para post procesar en graficos sin tener que
        volver a correr la simulacion."""
        import json
        import os
        os.makedirs(out_dir, exist_ok=True)

        with open(os.path.join(out_dir, "history.json"), "w", encoding="utf-8") as f:
            json.dump(self.history, f, default=_json_safe)
        with open(os.path.join(out_dir, "events.json"), "w", encoding="utf-8") as f:
            json.dump([e.to_dict() for e in self.bus.log], f, default=_json_safe)

        civs = [
            {
                "id": c.id, "name": c.name, "born_year": c.born_year,
                "extinct_year": c.extinct_year, "collapse_reason": c.collapse_reason,
                "population": c.population, "planet": c.planet,
                "government": c.government, "tech_level": round(c.tech_level, 2),
                "political_institutions": c.political_institutions,
                "wars": c.wars, "allies": list(c.allies),
                "belief": (self.state.beliefs[c.belief_id].kind
                           if c.belief_id in self.state.beliefs else None),
                "stability": round(c.stability, 3),
                "gdp": round(c.gdp, 2),
                "military_strength": round(c.military_strength, 3),
                "kardashev_energy": round(c.kardashev_energy, 4),
                "kardashev_military": round(c.kardashev_military, 4),
                "kardashev_science": round(c.kardashev_science, 4),
                "kardashev_culture": round(c.kardashev_culture, 4),
                "kardashev_economic": round(c.kardashev_economic, 4),
                "kardashev_composite": round(c.kardashev_composite, 4),
                "kardashev_reflexive": round(c.kardashev_reflexive, 4),
                "reflex_capacities": {k: round(v, 4) for k, v in
                                      (c.reflex_capacities or {}).items()},
                "lineage_archives": sorted((c.lineage_archives or {}).keys()),
                "information_persistence": c.information_persistence,
                "revelation_mode": c.revelation_mode,
                "known_tech_count": len(c.known_tech_keys),
                "unlocked_planets": sorted(c.unlocked_planets),
                "dynasty_name": c.dynasty_name,
                "total_rulers_in_dynasty": c.total_rulers_in_dynasty,
                "currency_id": c.currency_id,
                "gini": round(c.gini, 3),
                "rights_index": round(c.rights_index, 3),
                "rights_registry": c.rights_registry,
                "legal_system": c.legal_system,
                "justice_effectiveness": round(c.justice_effectiveness, 3),
                "crime_rate": round(c.crime_rate, 3),
                "justice_apparatus": c.justice_apparatus,
                "corruption": round(c.corruption, 3),
                "sectors": {k: round(v, 3) for k, v in c.sectors.items()},
                "employment_rate": round(c.employment_rate, 3),
                "labor_conditions": c.labor_conditions,
                "network_topology": c.network_topology,
                "attention_economy": c.attention_economy,
                "trade_network": c.trade_network,
                "information_regime": c.information_regime,
                "experience_economy": c.experience_economy,
                "gender_norms": c.gender_norms,
                "housing_stress": round(c.housing_stress, 3),
                "housing_market": c.housing_market,
                "circular_economy": c.circular_economy,
                "languages_spoken": {str(k): round(v, 3) for k, v in c.languages_spoken.items()},
                "beliefs_held": {str(k): round(v, 3) for k, v in c.beliefs_held.items()},
                "cultural_output": {k: round(v, 3) for k, v in c.cultural_output.items()},
                "literacy": {k: round(v, 3) for k, v in c.literacy.items()},
                "education_system": c.education_system,
                "class_shares": {k: round(v, 3) for k, v in c.class_shares.items()},
                "institutions": list(c.institutions),
                "ip_regime": c.ip_regime,
                "ai_level": round(c.ai_level, 3),
                "media_reach": round(c.media_reach, 3),
                "automation_rate": round(c.automation_rate, 3),
                "energy_mix": {k: round(v, 3) for k, v in c.energy_mix.items()},
                "food_security": round(c.food_security, 3),
                "water_stress": round(c.water_stress, 3),
                "peace_culture": round(c.peace_culture, 3),
                "antifragility": round(c.antifragility, 3),
                "resilience_profile": c.resilience_profile,
                "simulation_awareness": round(c.simulation_awareness, 3),
                "collective_memory_count": len(c.collective_memory),
                # Campos emergentes (Modulo 21), observabilidad = Nivel 3.
                "worldview": c.worldview,
                "future_imaginaries": c.future_imaginaries,
                "ethos": c.ethos,
                "play_practices": c.play_practices,
                "citizen_science": c.citizen_science,
                "commons_practices": c.commons_practices,
                "ledger_mode": c.ledger_mode,
                "sustainability_posture": c.sustainability_posture,
                "behavioral_bias": c.behavioral_bias,
                "aesthetic_judgments": c.aesthetic_judgments,
                "architectural_styles": c.architectural_styles,
                "fashion_cycles": c.fashion_cycles,
                "sport_practices": c.sport_practices,
                "leisure_patterns": c.leisure_patterns,
                "consumption_profile": c.consumption_profile,
                "complexity_readings": c.complexity_readings,
                # e0 derivada de la mortalidad REAL del motor (m5:599 a 603):
                # death_rate = deaths_per_year/poblacion*1000 -> e0 = 1000/death_rate.
                # Referencia externa WHO 2023 = 73.3 anios, solo comparacion.
                "deaths_per_1000": round(
                    c.deaths_per_year / max(1, c.population) * 1000.0, 2
                ),
                "life_expectancy_years": round(
                    min(120.0, max(1.0, c.population / max(0.001, c.deaths_per_year))), 1
                ),
            }
            for c in self.state.civilizations.values()
        ]
        # NEXUS 1: archivos estructurales y meta QSD (sólo con flags ON).
        from core import power_vector as _pv, meta_qsd as _mq
        if _pv.enabled() or _mq.enabled():
            for c in civs:
                inst = (self.state.institutional_archives or {}).get(c["id"])
                if inst:
                    c["power_vector"] = {
                        "vector": inst["vector"], "graph": inst["graph"],
                        "hash": inst["hash"], "tlv_hex": inst["tlv_hex"],
                        "novel_count": inst.get("novel_count", 0),
                    }
                mq = (self.state.meta_qsd_archives or {}).get(c["id"])
                if mq:
                    c["meta_qsd"] = {
                        "hash": mq["hash"], "rules": mq["rules"],
                        "equation": _mq.equation_string(mq["rules"]),
                        "tlv_hex": mq["tlv_hex"], "last_report": mq.get("last_report"),
                    }
            with open(os.path.join(out_dir, "institutions.json"), "w", encoding="utf-8") as f:
                json.dump({
                    "power_enabled": _pv.enabled(), "meta_qsd_enabled": _mq.enabled(),
                    "registry": self.state.institutional_registry,
                    "institutions": self.state.institutional_archives,
                    "meta_qsd": self.state.meta_qsd_archives,
                }, f, ensure_ascii=False, default=_json_safe, indent=1)

        figures = [
            {
                "id": f.id, "name": f.name, "civ_id": f.civ_id,
                "born_year": f.born_year, "archetype": f.archetype,
                "impact": f.impact, "context": f.context,
            }
            for f in self.state.figures.values()
        ]
        conflicts = [
            {
                "id": c.id, "year_started": c.year_started, "end_year": c.end_year,
                "attacker": c.attacker, "defender": c.defender, "reason": c.reason,
                "attacker_casualties": c.attacker_casualties, "defender_casualties": c.defender_casualties,
                "battles": c.battles, "phase": c.phase,
            }
            for c in self.state.conflicts.values()
        ]
        relationships = [
            {
                "civ_a": rel.civ_a, "civ_b": rel.civ_b, "status": rel.status,
                "since_year": rel.since_year, "trust": round(rel.trust, 3),
                "war_count": rel.war_count, "debt": round(rel.debt, 2),
            }
            for rel in self.state.relationships.values()
        ]
        currencies = [
            {
                "id": cur.id, "civ_id": cur.civ_id, "name": cur.name,
                "year_created": cur.year_created, "backing_type": cur.backing_type,
                "collapse_year": cur.collapse_year, "collapse_reason": cur.collapse_reason,
                "accepted_by": list(cur.accepted_by),
            }
            for cur in self.state.currencies.values()
        ]
        dynasties = [
            {
                "id": r.id, "civ_id": r.civ_id, "name": r.name,
                "birth_year": r.birth_year, "death_year": r.death_year,
                "dynasty_name": r.dynasty_name, "parent_id": r.parent_id,
                "children_ids": r.children_ids,
            }
            for r in self.state.rulers.values()
        ]
        planets = [
            {
                "key": p.key, "discovered_year": p.discovered_year,
                "colonizers": list(p.colonizers), "habitability": round(p.habitability, 3),
                "avg_temp_c": round(p.climate.avg_temp_c, 2) if p.climate else None,
                "avg_precip_mm": round(p.climate.avg_precip_mm, 1) if p.climate else None,
                "ice_fraction": round(p.climate.ice_fraction, 3) if p.climate else None,
            }
            for p in self.state.planets.values()
        ]
        social_movements = [
            {
                "id": m.id, "civ_id": m.civ_id, "kind": m.kind, "born_year": m.born_year,
                "demand": round(m.demand, 3), "strength": round(m.strength, 3),
                "resolved_year": m.resolved_year, "outcome": m.outcome,
                "origin_class": m.origin_class,
            }
            for c in self.state.civilizations.values()
            for m in c.social_movements
        ]
        identity_groups = [
            {
                "id": g.id, "civ_id": g.civ_id, "origin": g.origin, "formed_year": g.formed_year,
                "population_fraction": round(g.population_fraction, 3),
                "genetic_distance": g.genetic_distance, "tension": round(g.tension, 3),
                "source_civ_id": g.source_civ_id,
            }
            for c in self.state.civilizations.values()
            for g in c.identity_groups
        ]

        # Fenotipo V2: export de especies con genoma TLV y fenotipo estructurado.
        # Es pasivo: no cambia decisiones ni el log de eventos.
        species_export = []
        for sp in self.state.species.values():
            ph = getattr(sp, "phenotype", None) or {}
            species_export.append({
                "id": sp.id,
                "name": sp.name,
                "parent_id": sp.parent_id,
                "born_year": sp.born_year,
                "extinct_year": sp.extinct_year,
                "population": sp.population,
                "representative_genome": (sp.representative_genome or b"").hex(),
                "genome_tlv": (getattr(sp, "genome_tlv", b"") or b"").hex(),
                "traits": dict(sp.traits or {}),
                "phenotype": ph,
                "genome_hash": ph.get("genome_hash"),
                "form_hash": (ph.get("forma") or {}).get("hash_forma"),
            })
        with open(os.path.join(out_dir, "species.json"), "w", encoding="utf-8") as f:
            json.dump(species_export, f, default=_json_safe)
        with open(os.path.join(out_dir, "civilizations.json"), "w", encoding="utf-8") as f:
            json.dump(civs, f, default=_json_safe)
        with open(os.path.join(out_dir, "figures.json"), "w", encoding="utf-8") as f:
            json.dump(figures, f, default=_json_safe)
        with open(os.path.join(out_dir, "conflicts.json"), "w", encoding="utf-8") as f:
            json.dump(conflicts, f, default=_json_safe)
        with open(os.path.join(out_dir, "relationships.json"), "w", encoding="utf-8") as f:
            json.dump(relationships, f, default=_json_safe)
        with open(os.path.join(out_dir, "currencies.json"), "w", encoding="utf-8") as f:
            json.dump(currencies, f, default=_json_safe)
        with open(os.path.join(out_dir, "dynasties.json"), "w", encoding="utf-8") as f:
            json.dump(dynasties, f, default=_json_safe)
        with open(os.path.join(out_dir, "planets.json"), "w", encoding="utf-8") as f:
            json.dump(planets, f, default=_json_safe)
        with open(os.path.join(out_dir, "society.json"), "w", encoding="utf-8") as f:
            json.dump({"social_movements": social_movements, "identity_groups": identity_groups}, f, default=_json_safe)

        ai_entities = [
            {
                "id": a.id, "parent_civ_id": a.parent_civ_id, "born_year": a.born_year,
                "autonomy": round(a.autonomy, 3), "alignment": round(a.alignment, 3),
                "status": a.status, "status_changed_year": a.status_changed_year,
            }
            for a in self.state.ai_entities.values()
        ]
        with open(os.path.join(out_dir, "ai_entities.json"), "w", encoding="utf-8") as f:
            json.dump(ai_entities, f, default=_json_safe)
        with open(os.path.join(out_dir, "eras.json"), "w", encoding="utf-8") as f:
            json.dump(self.state.era_log, f, default=_json_safe)

        # Estrato 11: las tres capas de memoria + métricas de emergencia
        # por civ, para el laboratorio de análisis (scripts/memory_lab.py).
        memory_export = []
        for arch in self.state.memory_archives.values():
            civ = self.state.civilizations.get(arch.civ_id)
            memory_export.append({
                "civ_id": arch.civ_id,
                "civ_name": civ.name if civ else None,
                "official_count": len(arch.official),
                "myth_count": len(arch.myths),
                "monuments": [
                    {"kind": m.kind, "founded_year": m.founded_year,
                     "salience": round(m.salience_at_foundation, 3)}
                    for m in arch.monuments
                ],
                "total_retellings": arch.total_retellings,
                "distortion_events": arch.distortion_events,
                "recovered_count": arch.recovered_count,
                "myths_formed": arch.myths_formed,
                "institutionalized_count": arch.institutionalized_count,
                "digitalized_year": arch.digitalized_year,
                "divergence_peak": round(arch.divergence_peak, 4),
                "popular_memory_count": len(civ.collective_memory) if civ else 0,
            })
        with open(os.path.join(out_dir, "memory.json"), "w", encoding="utf-8") as f:
            json.dump(memory_export, f, indent=2, ensure_ascii=False, default=_json_safe)

        # Estrato 21: la ecologia de creencias de cada civ (core/belief_engine.py)
        belief_export = []
        for barch in self.state.belief_archives.values():
            civ = self.state.civilizations.get(barch.civ_id)
            held = civ.beliefs_held if civ else {}
            belief_export.append({
                "civ_id": barch.civ_id,
                "civ_name": civ.name if civ else None,
                "beliefs_held": {str(k): round(v, 4) for k, v in held.items()},
                "dominant_belief": civ.belief_id if civ else None,
                "conversions_in": barch.conversions_in,
                "conversions_out": barch.conversions_out,
                "secularization_events": barch.secularization_events,
                "beliefs_lost": barch.beliefs_lost,
                "fundamentalism_peak": round(barch.fundamentalism_peak, 4),
                "fundamentalist_now": barch.fundamentalist_now,
                "syncretisms": barch.syncretisms,
                "civil_religion_year": barch.civil_religion_year,
            })
        with open(os.path.join(out_dir, "beliefs.json"), "w", encoding="utf-8") as f:
            json.dump(belief_export, f, indent=2, ensure_ascii=False, default=_json_safe)

        world = self.state.world
        with open(os.path.join(out_dir, "world.json"), "w", encoding="utf-8") as f:
            json.dump({
                "grid_w": world.grid_w, "grid_h": world.grid_h,
                "heightmap": world.heightmap, "plate_ids": world.plate_ids,
                "biome_map": self.state.climate.biome_map,
                "ocean_fraction": world.ocean_fraction,
            }, f, default=_json_safe)

        print(f"\nExportado a {out_dir}/: history.json, events.json, civilizations.json, "
              f"figures.json, conflicts.json, relationships.json, currencies.json, "
              f"dynasties.json, planets.json, society.json, ai_entities.json, eras.json, world.json")


def _rule(title: str) -> None:
    print("\n" + "=" * 64)
    if title:
        print(title)
        print("=" * 64)
