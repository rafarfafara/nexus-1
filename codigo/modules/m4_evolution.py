"""
Modulo 4: Evolucion.

Antes: especiacion y extincion eran un sorteo plano, sin relacion con
genoma, ambiente ni energia real de ningun agente.

Ahora, por cada agente vivo, en cada paso de evolucion:
  1. Se decodifica su fenotipo del genoma (core/genome.py): temperatura
     optima, tolerancia, eficiencia metabolica, umbral de reproduccion,
     dispersion.
  2. Fitness = que tan cerca esta la temperatura LOCAL de su celda (mapa
     real del Modulo 2) de su optimo termico, dentro de su tolerancia.
  3. Energia sube con fitness*eficiencia, baja por costo metabolico base.
  4. Energia agotada -> muere. Energia sobre el umbral -> se reproduce:
     el hijo hereda el genoma con mutacion (config.evolution) y se ubica
     cerca del padre (dispersion, no salto al azar por el planeta).
  5. Especiacion real: si la distancia de Hamming entre el genoma del hijo
     y el genoma representativo de su especie supera el umbral
     configurado, el hijo funda una especie nueva.
  6. Extincion masiva: catastrofe global que mata una fraccion de agentes
     al azar (no especies "abstractas" sin agentes detras).

Las poblaciones de Species se recalculan contando agentes vivos reales,
no se declaran a mano.
"""

from __future__ import annotations

from core.state import SimState
from core.types import (
    Agent, Species, Event, EventType, Family, LearningState,
    MemoryType, RelationshipType,
)
from core.genome import decode_traits, mutate, hamming_distance_bits
from core.life_math import sample_near, depth_for_cell
from core.climate_math import ELEV_SCALE_M
from core.grid import latlon_to_cell
from core.social import (
    SocialSystem, life_stage_for_age, derive_morphology,
    determine_orientation_affinity, maybe_assign_disability,
    HUNGER_ENERGY_FLOOR,
)
from modules.base import Module

# Cada paso de evolucion abstrae muchas generaciones reales de organismos
# unicelulares (dias/horas) comprimidas en años simulados — coherente con
# el tema central del proyecto (tiempo comprimido). No se evoluciona cada
# tick del motor (cada 100 años) para acotar el costo; alcanza con esto.
#
# TODO(perf): con agentes individuales en Python puro, el costo es
# O(pasos * poblacion). A esta escala de esqueleto (miles de agentes,
# millones de años) ya es notorio: una primera version con
# MAX_LIVING_AGENTS=20_000 y paso cada 1_000 años tardaba varios minutos
# (~100M iteraciones). Se bajo a estos valores para que el esqueleto siga
# siendo una demostracion rapida; la escala real (100M agentes) necesita
# vectorizar con numpy o modelar densidad de poblacion por celda en vez de
# un objeto Agent por individuo (mismo dilema que Modulo 1).
EVOLUTION_STEP_YEARS = 5_000

ENERGY_GAIN_RATE = 0.35
BASE_METABOLIC_COST = 0.12
REPRO_ENERGY_COST = 0.9
OFFSPRING_START_ENERGY = 0.5
ENERGY_CAP = 5.0

# Mortalidad de fondo (envejecimiento/depredacion/accidente), independiente
# del balance energetico. Sin esto: un agente bien adaptado (fitness~1)
# jamas muere por hambre, y en cuanto la poblacion toca el limite de
# reproduccion (MAX_LIVING_AGENTS) deja de haber nacimientos Y muertes —
# la poblacion se congela para siempre, sin recambio generacional y por lo
# tanto sin mutacion nueva ni especiacion posible. Bug real detectado: con
# founder bien adaptado, la poblacion doblo una vez (2000->4000), toco el
# tope, y ahi se planto durante los 5M años restantes de la corrida.
NATURAL_DEATH_PROB = 0.02

# Limite global de poblacion viva: sin esto, con energia neta positiva la
# poblacion crece sin limite. Es un sustituto simplificado de "capacidad de
# carga por bioma" real (TODO(real): esa depende de humedad/nutrientes del
# Modulo 2, no esta wireada a nivel de agente todavia).
MAX_LIVING_AGENTS = 4_000

# Vida social: cada agente intenta UNA interaccion social por paso con un
# vecino elegido al azar de la poblacion viva (no todos contra todos —
# séria O(n^2) e inviable a escala; O(n) con muestreo es el mismo efecto
# estadistico sin el costo). La probabilidad de que la interaccion sea
# conflicto vs vinculo depende de sociability/aggression aprendidos.
SOCIAL_INTERACTION_PROB = 0.15
MATE_BOND_MIN_AGE = 2  # pasos de evolucion antes de poder aparearse

# Reencuentro con alguien ya conocido en vez de un desconocido uniforme --
# sin esto, profundizar FRIEND->ALLY (maybe_deepen_friendship) requeria
# elegir al MISMO agente al azar entre miles de vivos, estadisticamente
# nulo (verificado en corrida de 15M años: 0 ALLY pese a >60.000 FRIEND).
REENCOUNTER_EXISTING_RELATIONSHIP_CHANCE = 0.35

# Estrato 1 (core/social.py): cuerpo y curso de vida. Salud separada de
# energia (metabolismo vs enfermedad); contagio muestreado O(1) por
# agente (mismo patron de SOCIAL_INTERACTION_PROB, nunca O(n^2)).
HEALTH_RECOVERY_RATE = 0.05
HEALTH_INFECTED_DECAY = 0.10
HEALTH_DEATH_PENALTY = 0.05  # multiplicador de death_prob cuando health=0
ELDER_NOTABLE_NETWORK_SIZE = 15  # solo agentes con esta red social son candidatos a "notables" al llegar a vejez
ELDER_NOTABLE_CHANCE = 0.02  # y aun asi, solo una fraccion pequeña genera el evento (rareza real, no exhaustivo)
DISEASE_OUTBREAK_COOLDOWN_YEARS = 500_000  # minimo entre eventos DISEASE_OUTBREAK_LOCAL para la MISMA especie


class EvolutionModule(Module):
    def setup(self, state: SimState) -> None:
        self._last_extinction_year = 0
        self._radiative_end_notified = True
        self.mutation_rate = self.config.tuned.get("mutation_rate_pct", self.config.evolution.mutation_rate_pct)
        self.speciation_threshold = self.config.tuned.get("speciation_threshold", self.config.evolution.speciation_threshold)
        self.extinction_every_my = self.config.tuned.get("extinction_every_my", self.config.evolution.extinction_every_my)
        self.extinction_severity_pct = self.config.tuned.get("extinction_severity_pct", self.config.evolution.extinction_severity_pct)
        self.disease_spontaneous_chance = self.config.tuned.get("disease_spontaneous_chance", 0.001)
        self.disease_contagion_chance = self.config.tuned.get("disease_contagion_chance", 0.05)
        self._last_outbreak_year: dict[int, int] = {}
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if (state.radiative_adaptation_until > 0
                and not self._radiative_end_notified
                and state.year >= state.radiative_adaptation_until):
            self._radiative_end_notified = True
            self.bus.emit(Event(
                type=EventType.RADIATIVE_ADAPTATION_END,
                year=state.year,
                description="Radiacion adaptativa terminada: mutacion vuelve a la tasa base",
                data={},
            ))

        if state.year > 0 and state.year % EVOLUTION_STEP_YEARS == 0:
            self._apply_fenotype_selection(state)
            self._evolve_step(state)

        every = self.extinction_every_my * 1_000_000
        if every > 0 and state.year - self._last_extinction_year >= every:
            mass_extinction_chance = self.config.tuned.get("mass_extinction_chance", 0.3)
            if state.rng.chance(mass_extinction_chance):
                self._mass_extinction(state)
                self._trigger_radiative_adaptation(state)
            self._last_extinction_year = state.year

        if state.year % EVOLUTION_STEP_YEARS == 0:
            self._recount_species(state)

    def _apply_fenotype_selection(self, state: SimState) -> None:
        """Presión ecológica direccional sobre el fenotipo de cada especie."""
        from core.fenotipo_bridge import niche_from_state
        from core.niche import selection_pressure, apply_selection
        niche = niche_from_state(state, None)
        for sp in state.living_species():
            ph = getattr(sp, "phenotype", None)
            if not ph:
                continue
            rep = selection_pressure(niche, ph)
            sp.phenotype = apply_selection(ph, rep)

    # -- paso principal: fitness, energia, reproduccion ---------------------

    def _evolve_step(self, state: SimState) -> None:
        world, climate = state.world, state.climate
        gw, gh = world.grid_w, world.grid_h
        mutation_rate = self.mutation_rate
        if state.year < state.radiative_adaptation_until:
            mutation_rate *= state.radiative_adaptation_mutation_mult
        speciation_threshold = self.speciation_threshold
        max_living_agents = self.config.tuned.get("max_living_agents", MAX_LIVING_AGENTS)

        # Snapshot: los descendientes nacidos en este paso no reproducen ni
        # mueren en el mismo paso (evita cascadas dentro de un solo tick).
        living_ids = [aid for aid, a in state.agents.items() if a.alive]
        n_living = len(living_ids)

        for aid in living_ids:
            agent = state.agents.get(aid)
            if agent is None or not agent.alive:
                continue

            # Cacheado en Agent.traits al nacer (Modulo 3 / _reproduce
            # aca abajo): el genoma no cambia en la vida de un agente, asi
            # que decodificarlo cada tick era trabajo redundante. Fallback
            # a decode_traits() solo por robustez si faltara el cache.
            traits = agent.traits or decode_traits(agent.genome)
            col, row = latlon_to_cell(agent.lat, agent.lon, gw, gh)
            local_temp = climate.temperature_map[row * gw + col]

            deviation = abs(local_temp - traits["thermal_optimum_c"])
            fitness = max(0.0, 1.0 - deviation / traits["thermal_tolerance_c"])

            # Estado psicologico (memoria, animo, red social) modula fitness
            # efectivo: agentes con red social fuerte y buen animo son mas
            # resilientes; el miedo acumulado por trauma penaliza.
            behavior = SocialSystem.get_behavioral_modifiers(agent, state.year)
            fitness = max(0.0, fitness + behavior["mood_modifier"] + behavior["network_bonus"] * 0.1)
            fitness = min(1.0, fitness - behavior["fear"] * 0.1)
            # Estrato 1: trade-off real de discapacidad/neurodivergencia
            # (aplicado una vez por agente, cacheado al nacer — ver
            # _reproduce/modules/m3_life.py), no una penalizacion gratis.
            fitness *= agent.disability_fitness_mult

            agent.energy += fitness * traits["metabolic_efficiency"] * ENERGY_GAIN_RATE
            agent.energy -= BASE_METABOLIC_COST
            agent.energy = min(agent.energy, ENERGY_CAP)
            agent.age += 1

            # MemoryType.HUNGER (definido desde el inicio, jamas
            # instanciado): recuerdo real de pasar hambre, no cada tick
            # (saturaria la memoria acotada del agente) sino con un
            # sorteo barato mientras la energia sigue baja.
            if agent.energy < HUNGER_ENERGY_FLOOR and state.rng.chance(0.1):
                SocialSystem.record_hunger(agent, state.year)

            new_stage = life_stage_for_age(agent.age)
            if new_stage != agent.life_stage:
                # Fenotipo V2: cada etapa tiene forma distinta y eso cambia
                # el presupuesto energético del agente.
                _sp = state.species.get(agent.species_id)
                if _sp is not None:
                    _stages = (getattr(_sp, "phenotype", {}) or {}).get("stages", {})
                    _adult = max(1, _stages.get("adultez", {}).get("nodos", 1))
                    _factor = _stages.get(new_stage, {}).get("nodos", _adult) / _adult
                    agent.energy = max(0.0, agent.energy * _factor)
                agent.life_stage = new_stage
                # 'Notable' de verdad (mismo espiritu que Figuras
                # historicas: rareza, no un log exhaustivo de miles de
                # agentes) -- bug real detectado probando 15M años: con
                # solo el filtro de red social, disparaba 184.462 eventos
                # (la mayoria de los agentes llega a vejez con algo de red
                # social gracias a SOCIAL_INTERACTION_PROB acumulado).
                # Umbral mas alto + sorteo adicional lo acota a un puñado
                # de menciones genuinamente raras.
                if (new_stage == "vejez" and agent.social_network_size > ELDER_NOTABLE_NETWORK_SIZE
                        and state.rng.chance(ELDER_NOTABLE_CHANCE)):
                    self.bus.emit(Event(
                        type=EventType.AGENT_LIFE_STAGE_CHANGED,
                        year=state.year,
                        description=f"Agente {agent.id} (red social amplia) alcanza la vejez",
                        data={"agent_id": agent.id, "social_network_size": agent.social_network_size},
                    ))

            # Salud separada de energia: enfermedad, no metabolismo.
            # Contagio muestreado O(1) (mismo patron que la interaccion
            # social de abajo), nunca proximidad par-a-par O(n^2).
            if agent.infected:
                agent.health = max(0.0, agent.health - HEALTH_INFECTED_DECAY)
                if state.rng.chance(self.disease_contagion_chance):
                    target = state.agents.get(state.rng.choice(living_ids))
                    if target is not None and not target.infected and target.health > 0.3:
                        target.infected = True
            else:
                agent.health = min(1.0, agent.health + HEALTH_RECOVERY_RATE)
                # Fenotipo V2: el microbioma modula la susceptibilidad.
                from core.fenotipo_bridge import modifiers_from_species
                _sp = state.species.get(agent.species_id)
                _res = modifiers_from_species(_sp).get("disease_resistance", 0.0) if _sp else 0.0
                if state.rng.chance(self.disease_spontaneous_chance * (1.0 - _res)):
                    agent.infected = True
                    # Un evento por especie por VENTANA de tiempo, no por
                    # brote activo/inactivo -- bug real detectado probando
                    # 15M años: rastrear "especie con brote activo" con un
                    # set que se limpiaba cuando UN agente cualquiera
                    # llegaba a salud 0 (por cualquier causa, no solo esta
                    # enfermedad) lo reseteaba constantemente y disparaba
                    # 30.960 eventos. Un cooldown por año es simple y
                    # siempre correcto: no necesita "cerrarse".
                    last_outbreak = self._last_outbreak_year.get(agent.species_id, -DISEASE_OUTBREAK_COOLDOWN_YEARS)
                    if state.year - last_outbreak >= DISEASE_OUTBREAK_COOLDOWN_YEARS:
                        self._last_outbreak_year[agent.species_id] = state.year
                        self.bus.emit(Event(
                            type=EventType.DISEASE_OUTBREAK_LOCAL,
                            year=state.year,
                            description=f"Brote de enfermedad en especie-{agent.species_id}",
                            data={"species_id": agent.species_id, "agent_id": agent.id},
                        ))

            death_prob = NATURAL_DEATH_PROB + behavior["fear"] * 0.01 + (1.0 - agent.health) * HEALTH_DEATH_PENALTY
            if agent.energy <= 0.0 or state.rng.chance(death_prob):
                agent.alive = False
                self._on_agent_death(state, agent)
                del state.agents[aid]
                continue

            # Aprendizaje por experiencia: la curiosidad (rasgo aprendido,
            # modulado por memoria) determina que tan seguido el agente
            # extrae una habilidad util de su situacion actual. Gate barato
            # con state.rng.chance() (sin fork — SplitMix64 puro); nada mas
            # costoso se paga salvo que la habilidad realmente se aprenda.
            if state.rng.chance(behavior["curiosity"] * 0.05):
                self._learn_from_environment(state, agent, traits, fitness, behavior)

            # Interaccion social: un vecino al azar de la poblacion viva
            # (muestreo O(1), no O(n) por agente — ver comentario en
            # SOCIAL_INTERACTION_PROB).
            if n_living > 1 and state.rng.chance(SOCIAL_INTERACTION_PROB):
                self._social_interaction(state, agent, living_ids, behavior)

            can_reproduce = (
                agent.energy >= traits["repro_threshold"]
                and len(state.agents) < max_living_agents
            )
            if can_reproduce:
                self._reproduce(state, agent, traits, mutation_rate, speciation_threshold)

    def _learn_from_environment(self, state: SimState, agent, traits: dict,
                                fitness: float, behavior: dict) -> None:
        """El agente extrae una habilidad de su situacion actual: que
        aprende depende de que necesidad domina (temperatura, energia,
        vida social) — no es azar puro, es la experiencia real del agente
        en este paso. El evento AGENT_LEARNED solo OBSERVA ese aprendizaje
        (tasa rara, fork propio): no crea un segundo mecanismo de aprendizaje
        ni consume el stream global de RNG."""
        if fitness < 0.4:
            skill, prof = "termorregulacion", 0.15
        elif agent.energy < 1.0:
            skill, prof = "forrajeo", 0.15
        elif behavior["fear"] > 0.3:
            skill, prof = "evasion_peligro", 0.15
        elif agent.social_network_size > 3:
            skill, prof = "cooperacion", 0.15
        else:
            skill, prof = "exploracion", 0.1

        before = agent.learning.learned_skills.get(skill, 0.0)
        SocialSystem.learn_skill(agent, skill, proficiency=prof)
        after = agent.learning.learned_skills.get(skill, 0.0)

        # Ancla: ELDER_NOTABLE_CHANCE (0.02) -- hito raro de agente.
        r = state.rng.fork(salt=f"skill:{agent.id}:{skill}:{state.year}:observed")
        if r.chance(0.02):
            self.bus.emit(Event(
                type=EventType.AGENT_LEARNED,
                year=state.year,
                description=f"Agente {agent.id} aprendio {skill}",
                data={
                    "agent_id": agent.id,
                    "skill": skill,
                    "kind": "novedad" if before == 0.0 else "mejora",
                    "before": round(before, 4),
                    "after": round(after, 4),
                },
            ))

    def _on_agent_death(self, state: SimState, agent) -> None:
        """Registra la muerte en la memoria de familiares y pareja cercanos."""
        for rel_id, rel in agent.relationships.items():
            other = state.agents.get(rel_id)
            if other is not None and other.alive and rel.bond_strength > 0.4:
                rel.is_alive = False
                intensity = min(1.0, rel.bond_strength)
                SocialSystem.record_trauma(
                    other,
                    f"Perdida de {rel.relation_type.value} (agente {agent.id})",
                    intensity=intensity,
                    current_year=state.year,
                )

    def _social_interaction(self, state: SimState, agent, living_ids: list, behavior: dict) -> None:
        """Un encuentro con otro agente vivo: vinculo, apareamiento o conflicto,
        segun sociability/aggression aprendidos y aleatoriedad."""
        rng = state.rng.fork(salt=f"social:{agent.id}:{state.year}")

        # Reencontrar a alguien ya conocido en vez de un desconocido: la
        # gente real reencuentra mas a quien ya conoce que a un extrano al
        # azar entre miles.
        other = None
        living_relations = [
            rid for rid, rel in agent.relationships.items()
            if rel.is_alive
        ]
        if living_relations and rng.chance(REENCOUNTER_EXISTING_RELATIONSHIP_CHANCE):
            candidate = state.agents.get(rng.choice(living_relations))
            if candidate is not None and candidate.alive:
                other = candidate

        if other is None:
            other_id = rng.choice(living_ids)
            if other_id == agent.id:
                return
            other = state.agents.get(other_id)
            if other is None or not other.alive:
                return

        aggression_roll = (behavior["aggression"] + other.learning.aggression) / 2.0
        if rng.chance(aggression_roll * 0.3):
            # Conflicto
            SocialSystem.conflict_resolution(agent, other, rng)
            agent.energy -= 0.1
            other.energy -= 0.1
            return

        # Vinculo: pareja si son de la misma especie y edad suficiente,
        # si no simple amistad. agent.age cuenta PASOS de evolucion (uno
        # cada EVOLUTION_STEP_YEARS años), no años directamente.
        if (agent.species_id == other.species_id
                and agent.family.mate_id is None and other.family.mate_id is None
                and agent.age > MATE_BOND_MIN_AGE
                and other.age > MATE_BOND_MIN_AGE):
            if SocialSystem.form_mate_bond(agent, other, rng):
                SocialSystem.record_triumph(
                    agent, f"Formo pareja con agente {other.id}", intensity=0.6,
                    current_year=state.year,
                )
                return

        # No pisar un vinculo ya mas profundo que un simple encuentro
        # social (form_bond resetearia el tipo a FRIEND siempre).
        existing = agent.relationships.get(other.id)
        if existing is not None and existing.relation_type == RelationshipType.FRIEND:
            SocialSystem.maybe_deepen_friendship(agent, other)
            return
        if existing is not None and existing.relation_type != RelationshipType.ENEMY:
            return

        # Ensenanza intergeneracional (cierra MENTOR/STUDENT): antes de
        # caer a amistad generica, ver si uno de los dos tiene algo que
        # ensenarle al otro.
        if SocialSystem.maybe_mentor(agent, other, rng) or SocialSystem.maybe_mentor(other, agent, rng):
            return

        SocialSystem.form_bond(agent, other, RelationshipType.FRIEND, bond_strength=0.3)

    def _reproduce(self, state: SimState, parent, traits: dict,
                    mutation_rate: float, speciation_threshold: int) -> None:
        world = state.world
        # Cada reproduccion es una rama genuinamente independiente del
        # arbol de aleatoriedad (fork por padre+año), no un paso mas de la
        # secuencia global unica: esto es lo que hace que el espacio de
        # historias posibles crezca de verdad con poblacion x generaciones,
        # en vez de quedar acotado al ancho de un unico stream secuencial
        # (que es el mismo techo sin importar si el generador de base es
        # MT19937 o algo mas rapido).
        rng = state.rng.fork(salt=f"repro:{parent.id}:{state.year}")

        parent.energy -= REPRO_ENERGY_COST
        child_genome = mutate(parent.genome, rng, mutation_rate)

        # Fenotipo V2: mutación TLV + apareamiento por señales.
        from core.fenotipo_bridge import (
            mutate_for_birth, modifiers_from_species, mate_choice, recombine_genomes)
        _psp = state.species.get(parent.species_id)
        if _psp is not None:
            _cands = [state.agents[i] for i in range(parent.id + 1, parent.id + 5)
                      if i in state.agents and state.agents[i].alive
                      and state.agents[i].species_id == parent.species_id]
            _mate = mate_choice(parent, _cands, getattr(_psp, "phenotype", {}) or {}, rng)
            if _mate is not None:
                child_genome = recombine_genomes(child_genome, _mate.genome, rng)
        child_tlv = None
        if _psp is not None and getattr(_psp, "genome_tlv", None):
            child_tlv, _mut = mutate_for_birth(_psp.genome_tlv, state.rng, parent.id, state.year)
            # Muestreo determinista de hitos: la mutación ocurre siempre, pero
            # no se registra un evento por nacimiento (eso era ruido, no historia).
            if _mut.get("hamming", 0) >= 8 and parent.id % 101 == 0:
                self.bus.emit(Event(
                    type=EventType.GENOME_MUTATION, year=state.year,
                    description=("Mutación %s en %s (hamming=%d)" %
                                 (_mut["op"], _psp.name, _mut["hamming"])),
                    data={"species_id": _psp.id, "op": _mut["op"],
                          "hamming": _mut["hamming"], "salt": _mut["salt"]},
                ))

        # Fenotipo V2: la locomoción real de la especie modifica la dispersión.
        _disp_mult = modifiers_from_species(_psp).get("dispersal_mult", 1.0) if _psp else 1.0
        lat, lon, idx = sample_near(
            rng, parent.lat, parent.lon, traits["dispersal_deg"] * _disp_mult,
            world.heightmap, world.grid_w, world.grid_h,
        )
        depth = depth_for_cell(world.heightmap, idx, ELEV_SCALE_M, rng)

        # Aprendizaje heredado: el hijo parte de una version ligeramente
        # mutada del temperamento del padre (plasticidad con componente
        # heredable), no de valores neutros fijos — un padre miedoso o
        # sociable tiende a criar hijos con la misma tendencia inicial.
        child_learning = LearningState(
            fear_level=max(0.0, min(1.0, parent.learning.fear_level * 0.5 + rng.uniform(-0.1, 0.1))),
            curiosity=max(0.0, min(1.0, parent.learning.curiosity + rng.uniform(-0.15, 0.15))),
            sociability=max(0.0, min(1.0, parent.learning.sociability + rng.uniform(-0.15, 0.15))),
            aggression=max(0.0, min(1.0, parent.learning.aggression + rng.uniform(-0.1, 0.1))),
            trust_in_species=max(0.0, min(1.0, parent.learning.trust_in_species * 0.7 + 0.3)),
        )

        child_traits = decode_traits(child_genome)
        # Estrato 1: fenotipo visible + afinidad ('ambas' fuentes: genoma
        # + termino aprendido) + disability (trade-off real) -- todo
        # cacheado UNA VEZ al nacer, mismo patron que traits/learning de
        # arriba (nunca recomputado por tick).
        disability_kind, disability_fitness_mult, disability_learning_mult = maybe_assign_disability(rng)

        child = Agent(
            id=state.next_id("agent"),
            genome=child_genome,
            lat=lat,
            lon=lon,
            depth_m=depth,
            energy=OFFSPRING_START_ENERGY,
            traits=child_traits,
            species_id=parent.species_id,
            family=Family(birth_year=state.year, lineage_depth=parent.family.lineage_depth + 1),
            learning=child_learning,
            morphology=derive_morphology(child_traits),
            orientation_affinity=determine_orientation_affinity(
                child_traits["orientation_genetic"], rng.uniform(0.0, 1.0)
            ),
            disability=disability_kind,
            disability_fitness_mult=disability_fitness_mult,
            disability_learning_mult=disability_learning_mult,
        )
        state.agents[child.id] = child
        if disability_kind:
            self.bus.emit(Event(
                type=EventType.DISABILITY_EMERGED,
                year=state.year,
                description=f"Agente {child.id} nace con variante '{disability_kind}'",
                data={"agent_id": child.id, "disability": disability_kind},
            ))

        # Familia: registra padre-hijo (asimetrico: PARENT/CHILD) y
        # conecta hermanos vivos entre si (SIBLING) -- y si el padre
        # tiene pareja, la marca como segundo progenitor (co-crianza).
        siblings = [state.agents[sid] for sid in parent.family.children_ids
                    if sid in state.agents and state.agents[sid].alive]
        SocialSystem.set_family_bond(parent, child, siblings=siblings)
        if parent.family.mate_id is not None:
            mate = state.agents.get(parent.family.mate_id)
            if mate is not None and mate.alive:
                child.family.parent2_id = mate.id
                if child.id not in mate.family.children_ids:
                    mate.family.children_ids.append(child.id)
                mate.births_count += 1
        SocialSystem.record_triumph(
            parent, f"Nacimiento de agente {child.id}", intensity=0.4, current_year=state.year,
        )

        parent_species = state.species.get(parent.species_id)
        if parent_species is not None and parent_species.representative_genome is not None:
            distance = hamming_distance_bits(child_genome, parent_species.representative_genome)
            # Un hijo NUNCA es otra especie por si mismo: hace falta distancia
            # genetica alta Y un cambio cualitativo del plan corporal (otro animal).
            from core.genome_tlv import hamming_bits, decode_genome
            body_change = 0
            if child_tlv and getattr(parent_species, "genome_tlv", None):
                body_a = decode_genome(child_tlv).get(1, b"")
                body_b = decode_genome(parent_species.genome_tlv).get(1, b"")
                body_change = hamming_bits(body_a, body_b)
            if distance > speciation_threshold and body_change >= 24:
                new_species = Species(
                    id=state.next_id("species"),
                    name=f"sp-{state.next_id('species_name')}",
                    parent_id=parent_species.id,
                    born_year=state.year,
                    representative_genome=child_genome,
                    traits=dict(parent_species.traits),
                )
                state.species[new_species.id] = new_species
                state.alive_species_ids.add(new_species.id)
                state.total_species += 1
                new_species.genome_tlv = child_tlv or getattr(parent_species, "genome_tlv", None)
                from core.fenotipo_bridge import attach_from_species
                attach_from_species(state, new_species)  # herencia + presión qsd
                child.species_id = new_species.id
                self.bus.emit(Event(
                    type=EventType.SPECIES_EMERGED,
                    year=state.year,
                    description=(
                        f"Nueva especie {new_species.name} (de {parent_species.name}, "
                        f"distancia genetica {distance} bits)"
                    ),
                    data={
                        "species_id": new_species.id,
                        "parent_id": parent_species.id,
                        "hamming_distance": distance,
                    },
                ))

    # -- extincion masiva -----------------------------------------------------

    def _mass_extinction(self, state: SimState) -> None:
        severity = self.extinction_severity_pct / 100.0
        living_ids = [aid for aid, a in state.agents.items() if a.alive]
        killed = 0
        for aid in living_ids:
            if state.rng.chance(severity):
                del state.agents[aid]
                killed += 1

        self.bus.emit(Event(
            type=EventType.MASS_EXTINCTION,
            year=state.year,
            description=(
                f"Extincion masiva: {killed} de {len(living_ids)} agentes "
                f"eliminados ({self.extinction_severity_pct:.0f}%)"
            ),
            data={"killed_agents": killed, "severity_pct": self.extinction_severity_pct},
        ))

    def _trigger_radiative_adaptation(self, state: SimState) -> None:
        """Tras una extincion masiva, los sobrevivientes irradian hacia
        nichos vacios: mutacion elevada por 5-10M años (config.tuned
        radiative_mutation_boost define el multiplicador)."""
        boost = self.config.tuned.get("radiative_mutation_boost", 10.0)
        duration = state.rng.randint(5_000_000, 10_000_000)
        end_year = state.year + duration
        state.radiative_adaptation_until = end_year
        state.radiative_adaptation_mutation_mult = boost
        self._radiative_end_notified = False
        self.bus.emit(Event(
            type=EventType.RADIATIVE_ADAPTATION_START,
            year=state.year,
            description=(
                f"Radiacion adaptativa iniciada: mutacion x{boost:.1f} "
                f"hasta el año {end_year:,}"
            ),
            data={"end_year": end_year, "mutation_boost": boost},
        ))

    # -- recuento de poblacion por especie -------------------------------------

    def _recount_species(self, state: SimState) -> None:
        counts: dict[int, int] = {}
        for agent in state.agents.values():
            if agent.alive and agent.species_id is not None:
                counts[agent.species_id] = counts.get(agent.species_id, 0) + 1

        # Iterar sobre el indice de VIVAS (copia, porque el loop modifica
        # el set), no sobre state.species.values() completo — recorrer el
        # historial entero cada vez era O(total jamas creado), el bug real
        # que hacia mas lenta la simulacion cuanto mas duraba.
        for species_id in list(state.alive_species_ids):
            sp = state.species[species_id]
            sp.population = counts.get(sp.id, 0)
            if sp.population == 0:
                sp.extinct_year = state.year
                state.alive_species_ids.discard(sp.id)
                state.total_extinctions += 1
                self.bus.emit(Event(
                    type=EventType.SPECIES_EXTINCT,
                    year=state.year,
                    description=f"Especie {sp.name} extinta (0 agentes vivos)",
                    data={"species_id": sp.id},
                ))
