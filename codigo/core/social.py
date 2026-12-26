"""
NEXUS 0: Sistema de Interacciones Sociales.

Gestiona memoria, relaciones, aprendizaje, familia y comportamiento social
de los agentes. Este módulo convierte a los agentes de simples consumidores
de energía en entidades sociales con experiencia vivida.

Core features:
  1. Memoria episódica: recordar eventos traumáticos, triunfos, encuentros
  2. Relaciones: formar vínculos con otros agentes (familia, amigos, enemigos)
  3. Aprendizaje: plasticidad fenotípica basada en experiencia
  4. Familia: rastreo genealógico real
  5. Comportamiento: decisiones guiadas por estado social, no solo energía
"""

from __future__ import annotations
import os
from typing import Optional, TYPE_CHECKING

from core.types import (
    Agent, Memory, Relationship, Family, LearningState,
    MemoryType, RelationshipType, Event, EventType,
)
from core.emergence_readers import disability_learning_modifier

if TYPE_CHECKING:
    from core.state import SimState
    from core.rng import Rng

# Feature flag: NEXUS_AGENT_MEMORY=1. Los agentes se actualizan una vez cada
# EVOLUTION_STEP_YEARS (5.000 años), pero un recuerdo se borra en 80 años y un
# vinculo pierde 1% por año: ambos llegan muertos al paso siguiente, asi que
# miedo, trauma y memoria social nunca influyen. Con el flag, el tiempo de los
# agentes se mide en pasos, como Agent.age. Apagado, los hashes no cambian.
AGENT_MEMORY = os.environ.get("NEXUS_AGENT_MEMORY") == "1"
AGENT_TIME_UNIT = 5_000 if AGENT_MEMORY else 1

# ==================== ESTRATO 1: CUERPO Y CURSO DE VIDA ====================
# Agent.age cuenta PASOS de evolucion (modules/m4_evolution.py,
# EVOLUTION_STEP_YEARS cada uno), no años directamente, los umbrales de
# abajo estan en esa misma unidad.
LIFE_STAGE_THRESHOLDS = (
    (5, "infancia"),
    (15, "adolescencia"),
    (60, "adultez"),
)
LIFE_STAGE_ELDER = "vejez"

DISABILITY_KINDS = ("motora", "sensorial", "cognitiva", "cronica")
DISABILITY_CHANCE = 0.01  # baja probabilidad por nacimiento, tipo mutacion

HUNGER_ENERGY_FLOOR = 0.3  # bajo esto, el hambre deja memoria real
ALLY_UPGRADE_SHARED_MEMORIES = 3  # reencuentros como FRIEND antes de profundizar a ALLY
RIVAL_DAMAGE_THRESHOLD = 0.15  # bajo esto, roce menor (RIVAL); por encima, conflicto serio (ENEMY)
MENTOR_MIN_SKILLS = 2  # el mentor necesita al menos esto para tener algo que enseñar
STUDENT_MAX_SKILLS = 1  # el estudiante busca mentor solo si sabe poco todavia


def life_stage_for_age(age: int) -> str:
    for threshold, stage in LIFE_STAGE_THRESHOLDS:
        if age < threshold:
            return stage
    return LIFE_STAGE_ELDER


def derive_morphology(traits: dict) -> dict:
    """Fenotipo visible derivado del genoma, correlacionado con rasgos
    ya existentes (no independiente): un cuerpo mas eficiente tiende a
    cierta talla, un optimo termico extremo se asocia a mas pigmentacion,
    igual que en biologia real (proxy simplificado, no un sistema
    dermatologico)."""
    bias = traits["morphology_bias"]
    return {
        "height_percentile": bias,
        "build": "robusto" if traits["metabolic_efficiency"] > 1.0 else "esbelto",
        "coloration_bias": min(1.0, abs(traits["thermal_optimum_c"]) / 35.0),
    }


def determine_orientation_affinity(orientation_genetic: float, learned_bias: float) -> float:
    """Afinidad continua (0 a 1), NUNCA una etiqueta discreta cerrada,
    pedido explicito del operador: 'ambas' fuentes, genoma + aprendido,
    ponderadas. 0.5 = sin sesgo hacia ningun polo."""
    return max(0.0, min(1.0, orientation_genetic * 0.6 + learned_bias * 0.4))


def maybe_assign_disability(rng) -> tuple[str, float, float]:
    """Con baja probabilidad, el agente nace con una variante que trae
    trade offs reales, ni puramente positiva ni negativa: penaliza
    fitness levemente pero compensa con un aprendizaje mas rapido
    (percepcion distinta del entorno), coherente con la pregunta del
    documento sobre ventaja de nicho en discapacidad/neurodivergencia."""
    if not rng.chance(DISABILITY_CHANCE):
        return "", 1.0, 1.0
    kind = rng.choice(DISABILITY_KINDS)
    fitness_mult = rng.uniform(0.85, 0.97)
    learning_mult = rng.uniform(1.05, 1.25)
    return kind, fitness_mult, learning_mult


class SocialSystem:
    """Gestor de interacciones sociales del simulador."""

    @staticmethod
    def add_memory(agent: Agent, memory: Memory) -> None:
        """Registra un recuerdo en el agente. Olvida recuerdos viejos si excede límite."""
        agent.memories.append(memory)
        if len(agent.memories) > agent.max_memories:
            # Olvida el recuerdo más desvaneído
            agent.memories.sort(key=lambda m: m.decay, reverse=True)
            agent.memories = agent.memories[:agent.max_memories]

    @staticmethod
    def add_relationship(agent: Agent, target_id: int, rel_type: RelationshipType,
                        bond_strength: float = 0.5) -> Relationship:
        """Crea o actualiza una relación entre dos agentes."""
        if target_id in agent.relationships:
            rel = agent.relationships[target_id]
            rel.relation_type = rel_type
            rel.bond_strength = bond_strength
        else:
            rel = Relationship(
                agent_id=agent.id,
                target_id=target_id,
                relation_type=rel_type,
                bond_strength=bond_strength,
            )
            agent.relationships[target_id] = rel
            agent.social_network_size += 1
        return rel

    @staticmethod
    def form_bond(agent1: Agent, agent2: Agent, rel_type: RelationshipType,
                 bond_strength: float = 0.5) -> tuple[Relationship, Relationship]:
        """Forma una relación bidireccional entre dos agentes."""
        rel1 = SocialSystem.add_relationship(agent1, agent2.id, rel_type, bond_strength)
        rel2 = SocialSystem.add_relationship(agent2, agent1.id, rel_type, bond_strength)
        return rel1, rel2

    @staticmethod
    def record_trauma(agent: Agent, description: str, intensity: float = 0.8,
                     current_year: int = 0, location: tuple = None) -> None:
        """Registra un evento traumático que afecta comportamiento."""
        memory = Memory(
            type=MemoryType.TRAUMA,
            year=current_year,
            description=description,
            intensity=intensity,
            location=location or (agent.lat, agent.lon),
        )
        SocialSystem.add_memory(agent, memory)
        agent.learning.trauma_count += 1
        agent.learning.fear_level = min(1.0, agent.learning.fear_level + intensity * 0.1)
        agent.mood = max(0.0, agent.mood - intensity * 0.2)

    @staticmethod
    def record_triumph(agent: Agent, description: str, intensity: float = 0.7,
                      current_year: int = 0) -> None:
        """Registra un logro que aumenta confianza."""
        memory = Memory(
            type=MemoryType.TRIUMPH,
            year=current_year,
            description=description,
            intensity=intensity,
            location=(agent.lat, agent.lon),
        )
        SocialSystem.add_memory(agent, memory)
        agent.learning.triumph_count += 1
        agent.learning.trust_in_species = min(1.0, agent.learning.trust_in_species + intensity * 0.1)
        agent.mood = min(1.0, agent.mood + intensity * 0.15)

    @staticmethod
    def learn_skill(agent: Agent, skill: str, proficiency: float = 0.1,
                    current_year: Optional[int] = None) -> None:
        """El agente aprende una habilidad.

        La variante neurodivergente acelera la ganancia: `maybe_assign_disability`
        ya calculó el trade off y guardó el multiplicador en el agente, pero
        hasta ahora nadie lo aplicaba (categoría 38 · Tipos).
        """
        gain = proficiency * disability_learning_modifier(
            getattr(agent, "disability_learning_mult", 1.0))
        is_new = skill not in agent.learning.learned_skills
        if is_new:
            agent.learning.learned_skills[skill] = gain
            agent.knowledge_gained += 1
        else:
            # Mejora la habilidad
            agent.learning.learned_skills[skill] = min(
                1.0, agent.learning.learned_skills[skill] + gain * 0.1
            )
        # MemoryType.SKILL (definido desde el inicio, jamas instanciado):
        # aprender deja memoria propia, get_memory_influence la lee
        # para dar un pequeño bonus de curiosidad (aprender genera mas
        # curiosidad por aprender).
        SocialSystem.add_memory(agent, Memory(
            type=MemoryType.SKILL,
            # Agent.age esta en pasos, no en años: solo se conserva con el flag apagado.
            year=current_year if AGENT_MEMORY and current_year is not None else agent.age,
            description=f"Aprendio '{skill}'",
            intensity=0.3 if is_new else 0.15,
        ))

    @staticmethod
    def get_memory_influence(agent: Agent, current_year: int) -> dict:
        """Retorna cómo la memoria influye en el comportamiento actual."""
        influence = {
            "fear": 0.0,
            "curiosity": agent.learning.curiosity,
            "sociability": agent.learning.sociability,
            "aggression": agent.learning.aggression,
        }

        # Las memorias frescas influyen fuertemente
        for memory in agent.memories:
            # Memory.is_fresh() escrito en linea (una llamada por recuerdo y por paso).
            decay = (current_year - memory.year) // AGENT_TIME_UNIT * 0.01
            memory.decay = decay = decay if decay < 1.0 else 1.0
            if decay < 0.8:
                strength = memory.recall_strength()
                if memory.type == MemoryType.TRAUMA:
                    influence["fear"] += strength * 0.3
                    influence["sociability"] -= strength * 0.1
                elif memory.type == MemoryType.DANGER:
                    influence["fear"] += strength * 0.2
                elif memory.type == MemoryType.SOCIAL and memory.agent_involved:
                    influence["sociability"] += strength * 0.2
                elif memory.type == MemoryType.TRIUMPH:
                    influence["aggression"] += strength * 0.15
                elif memory.type == MemoryType.HUNGER:
                    influence["fear"] += strength * 0.15
                    influence["aggression"] += strength * 0.10
                elif memory.type == MemoryType.SKILL:
                    influence["curiosity"] += strength * 0.10

        return influence

    @staticmethod
    def set_family_bond(parent: Agent, child: Agent, siblings: Optional[list] = None) -> None:
        """Registra la relación padre hijo, ASIMETRICA de verdad: el
        padre ve PARENT, el hijo ve CHILD (antes ambos veian el mismo
        tipo via form_bond simetrico, dejando CHILD sin usar jamas).
        Si se pasan hermanos vivos (otros hijos del mismo padre), se
        conectan entre si como SIBLING."""
        child.family.parent1_id = parent.id
        child.family.birth_year = parent.age  # Año de nacimiento = edad del padre
        child.family.lineage_depth = parent.family.lineage_depth + 1

        parent.births_count += 1
        if child.id not in parent.family.children_ids:
            parent.family.children_ids.append(child.id)

        SocialSystem.add_relationship(parent, child.id, RelationshipType.PARENT, bond_strength=0.9)
        SocialSystem.add_relationship(child, parent.id, RelationshipType.CHILD, bond_strength=0.9)

        for sibling in (siblings or []):
            if sibling.id == child.id:
                continue
            SocialSystem.add_relationship(child, sibling.id, RelationshipType.SIBLING, bond_strength=0.6)
            SocialSystem.add_relationship(sibling, child.id, RelationshipType.SIBLING, bond_strength=0.6)
            child.family.siblings_ids.append(sibling.id)
            sibling.family.siblings_ids.append(child.id)

    @staticmethod
    def form_mate_bond(agent1: Agent, agent2: Agent, rng: Rng) -> bool:
        """Intenta formar pareja. Retorna True si éxito."""
        # Ambos deben tener sociability suficiente
        if agent1.learning.sociability < 0.3 or agent2.learning.sociability < 0.3:
            return False

        # Probabilidad basada en compatibilidad genética y temperamento
        compatibility = (1.0 - abs(agent1.learning.aggression - agent2.learning.aggression) / 2.0)
        compatibility *= (agent1.learning.sociability * agent2.learning.sociability) ** 0.5

        # Estrato 1: morfologia y afinidad ("ambas" fuentes, pedido
        # explicito del operador) al final influyen en algo, antes se
        # calculaban al nacer y nadie los leia jamas. Proxy de assortative
        # mating (similitud de talla) + cercania de afinidad.
        if agent1.morphology and agent2.morphology:
            height_similarity = 1.0 - abs(
                agent1.morphology.get("height_percentile", 0.5) - agent2.morphology.get("height_percentile", 0.5)
            )
            compatibility *= (0.7 + 0.3 * height_similarity)
        affinity_closeness = 1.0 - abs(agent1.orientation_affinity - agent2.orientation_affinity)
        compatibility *= (0.6 + 0.4 * affinity_closeness)

        if rng.chance(compatibility * 0.7):
            SocialSystem.form_bond(agent1, agent2, RelationshipType.MATE, bond_strength=0.8)
            agent1.family.mate_id = agent2.id
            agent2.family.mate_id = agent1.id
            return True

        return False

    @staticmethod
    def conflict_resolution(agent1: Agent, agent2: Agent, rng: Rng) -> tuple[float, float]:
        """Simula un conflicto entre dos agentes. Retorna (damage1, damage2)."""
        # Agresión base del genoma + modificador de aprendizaje
        agg1 = agent1.traits.get("aggression", 0.3) * (1.0 + agent1.learning.aggression)
        agg2 = agent2.traits.get("aggression", 0.3) * (1.0 + agent2.learning.aggression)

        # Historia de conflictos pasados influye
        past_conflicts = sum(
            1 for m in agent1.memories
            if m.type == MemoryType.DANGER and m.agent_involved == agent2.id
        )
        agg1 *= (1.0 + past_conflicts * 0.1)

        # Quien es más agresivo gana, pero ambos se lastiman
        total_agg = agg1 + agg2
        if total_agg == 0:
            return 0.0, 0.0

        p1_wins = agg1 / total_agg
        base_damage = 0.3 * rng.uniform(0.5, 1.5)

        damage1 = base_damage * (1.0 - p1_wins)
        damage2 = base_damage * p1_wins

        # Registrar trauma
        if damage1 > 0:
            SocialSystem.record_trauma(
                agent2,
                f"Conflicto con agente {agent1.id}",
                intensity=min(1.0, damage1),
                current_year=agent1.age,
                location=(agent1.lat, agent1.lon),
            )
            agent1.deaths_caused += 1

        if damage2 > 0:
            SocialSystem.record_trauma(
                agent1,
                f"Conflicto con agente {agent2.id}",
                intensity=min(1.0, damage2),
                current_year=agent2.age,
                location=(agent2.lat, agent2.lon),
            )
            agent2.deaths_caused += 1

        # RIVAL (roce menor) vs ENEMY (conflicto serio), antes todo
        # conflicto marcaba ENEMY sin importar la severidad, dejando
        # RIVAL definido pero nunca asignado.
        existing = agent1.relationships.get(agent2.id)
        if existing is None or existing.relation_type not in (RelationshipType.ENEMY, RelationshipType.RIVAL):
            severity = max(damage1, damage2)
            rel_type = RelationshipType.ENEMY if severity > RIVAL_DAMAGE_THRESHOLD else RelationshipType.RIVAL
            SocialSystem.add_relationship(agent1, agent2.id, rel_type, 0.1)

        return damage1, damage2

    @staticmethod
    def maybe_deepen_friendship(agent1: Agent, agent2: Agent) -> None:
        """Un FRIEND que se reencuentra varias veces profundiza a ALLY,
        historia compartida real (Relationship.shared_memories, ya
        existente pero nunca incrementado), no un evento puntual."""
        rel1 = agent1.relationships.get(agent2.id)
        rel2 = agent2.relationships.get(agent1.id)
        if rel1 is None or rel2 is None or rel1.relation_type != RelationshipType.FRIEND:
            return
        rel1.shared_memories += 1
        rel2.shared_memories += 1
        if rel1.shared_memories >= ALLY_UPGRADE_SHARED_MEMORIES:
            rel1.relation_type = RelationshipType.ALLY
            rel2.relation_type = RelationshipType.ALLY
            rel1.bond_strength = min(1.0, rel1.bond_strength + 0.2)
            rel2.bond_strength = min(1.0, rel2.bond_strength + 0.2)

    @staticmethod
    def record_hunger(agent: Agent, current_year: int) -> None:
        """MemoryType.HUNGER (definido desde el inicio, jamas
        instanciado): el agente recuerda haber pasado hambre real, pesa
        en get_memory_influence igual que TRAUMA pero con peso propio."""
        memory = Memory(
            type=MemoryType.HUNGER,
            year=current_year,
            description=f"Agente {agent.id} paso hambre severa",
            intensity=0.5,
            location=(agent.lat, agent.lon),
        )
        SocialSystem.add_memory(agent, memory)

    @staticmethod
    def maybe_mentor(student: Agent, mentor: Agent, rng: Rng,
                     current_year: Optional[int] = None) -> bool:
        """Ensenanza intergeneracional real (cierra MENTOR/STUDENT,
        definidos desde el inicio, jamas asignados): un agente joven con
        pocas skills puede aprender una de un agente con mas experiencia
        cercano, antes el aprendizaje era 100% individual."""
        if len(student.learning.learned_skills) > STUDENT_MAX_SKILLS:
            return False
        if len(mentor.learning.learned_skills) < MENTOR_MIN_SKILLS:
            return False
        if student.id == mentor.id:
            return False

        SocialSystem.add_relationship(student, mentor.id, RelationshipType.STUDENT, 0.4)
        SocialSystem.add_relationship(mentor, student.id, RelationshipType.MENTOR, 0.4)

        skill = rng.choice(list(mentor.learning.learned_skills.keys()))
        proficiency = mentor.learning.learned_skills[skill] * 0.5
        SocialSystem.learn_skill(student, skill, proficiency, current_year)
        return True

    @staticmethod
    def decay_memories(agent: Agent, current_year: int) -> None:
        """Actualiza el desvanecimiento de memorias."""
        for memory in agent.memories:
            memory.is_fresh(current_year)  # Actualiza decay

    @staticmethod
    def age_relationships(agent: Agent, current_year: int) -> None:
        """Decae fuerza de relaciones por tiempo."""
        for rel in agent.relationships.values():
            if not rel.is_alive:
                rel.bond_strength *= 0.95  # Las relaciones con muertos decaen
            else:
                years_since = (current_year - rel.last_interaction_year) // AGENT_TIME_UNIT
                if years_since > 10:
                    rel.bond_strength *= (0.99 ** years_since)  # Decae por inactividad

    @staticmethod
    def update_consciousness(agent: Agent) -> None:
        """Calcula nivel de conciencia basado en edad y aprendizaje."""
        # Crece con edad, aprendizaje, relaciones
        age_factor = min(agent.age / 1000.0, 1.0)
        learning_factor = len(agent.learning.learned_skills) / 10.0
        social_factor = min(agent.social_network_size / 50.0, 1.0)

        agent.consciousness_level = (age_factor * 0.4 + learning_factor * 0.3 + social_factor * 0.3)

    @staticmethod
    def get_behavioral_modifiers(agent: Agent, current_year: int) -> dict:
        """Retorna modificadores de comportamiento basados en estado psicológico."""
        # get_memory_influence() refresca el decay de cada recuerdo al leerlo.
        SocialSystem.age_relationships(agent, current_year)
        SocialSystem.update_consciousness(agent)

        memory_influence = SocialSystem.get_memory_influence(agent, current_year)

        return {
            "fear": min(1.0, memory_influence["fear"]),
            "curiosity": min(1.0, max(0.0, memory_influence["curiosity"])),
            "sociability": min(1.0, max(0.0, memory_influence["sociability"])),
            "aggression": min(1.0, max(0.0, memory_influence["aggression"])),
            "mood_modifier": (agent.mood - 0.5) * 0.2,  # -0.1 a 0.1
            "consciousness": agent.consciousness_level,
            "network_bonus": min(agent.social_network_size / 100.0, 0.5),
        }
