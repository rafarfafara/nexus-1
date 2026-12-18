"""
NEXUS-0: Entidades de la simulacion.

Filosofia: se definen las REGLAS y las estructuras minimas. El resto
(civilizaciones, religiones, arquetipos) EMERGE. Por eso muchos campos
son abiertos (str libre, dict) en vez de enums cerrados: no queremos
predefinir que puede surgir.

Los campos sin default van siempre antes que los que tienen default (orden
estandar de dataclass, sin kw_only): se evito ese flag a proposito para que
el codigo siga siendo compatible con interpretes que aun no lo soportan
(PyPy 3.9, usado para acelerar corridas largas — ver core/rng.py y el
README de rendimiento). Todas las instanciaciones en el codigo ya usan
keyword args de todas formas, asi que quitar kw_only no cambio ningun
comportamiento, solo relajo una restriccion que no hacia falta.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import numpy as np


# ==================== ENUMS (solo lo estructural, no lo emergente) ====================

class EventType(Enum):
    """Hitos que el motor registra. Lo que PASA, no lo que ES."""
    WORLD_GENERATED = "world_generated"
    CLIMATE_SETTLED = "climate_settled"
    LIFE_SEEDED = "life_seeded"
    SPECIES_EMERGED = "species_emerged"
    GENOME_MUTATION = "genome_mutation"
    SPECIES_EXTINCT = "species_extinct"
    MASS_EXTINCTION = "mass_extinction"
    RADIATIVE_ADAPTATION_START = "radiative_adaptation_start"
    RADIATIVE_ADAPTATION_END = "radiative_adaptation_end"
    INTELLIGENCE_EMERGED = "intelligence_emerged"
    CIVILIZATION_BORN = "civilization_born"
    CIVILIZATION_COLLAPSED = "civilization_collapsed"
    GOVERNMENT_CHANGED = "government_changed"
    TECH_DISCOVERED = "tech_discovered"
    TECHNOLOGY_TRANSFER = "technology_transfer"
    ESPIONAGE_SUCCESS = "espionage_success"
    ESPIONAGE_CAUGHT = "espionage_caught"
    CONFLICT = "conflict"
    WAR_DECLARED = "war_declared"
    BATTLE = "battle"
    PEACE_TREATY = "peace_treaty"
    ALLIANCE_FORMED = "alliance_formed"
    ALLIANCE_BROKEN = "alliance_broken"
    FIGURE_EMERGED = "figure_emerged"
    KARDASHEV_ADVANCED = "kardashev_advanced"
    KARDASHEV_MILESTONE = "kardashev_milestone"
    # Fase B: escala reflexiva (capacidades epistemicas, no potencia).
    REFLEX_LEVEL_ADVANCED = "reflex_level_advanced"
    # Fase C: efectos mecanicos de VII-X.
    REFLEX_SEEDING = "reflex_seeding"
    REFLEX_ETERNITY = "reflex_eternity"
    REFLEX_PERSISTENCE = "reflex_persistence"
    # Fase D: dos vias al XI y contacto bilateral XII.
    REFLEX_REVELATION = "reflex_revelation"
    NEXUS_SIGNAL = "nexus_signal"
    NEXUS_CONTACT_ESTABLISHED = "nexus_contact_established"
    NEXUS_PROPOSAL = "nexus_proposal"
    NEXUS_PROPOSAL_RESOLVED = "nexus_proposal_resolved"
    FAMINE = "famine"
    EPIDEMIC = "epidemic"
    ECONOMIC_CRISIS = "economic_crisis"
    CURRENCY_CREATED = "currency_created"
    CURRENCY_COLLAPSED = "currency_collapsed"
    TRADE_AGREEMENT_SIGNED = "trade_agreement_signed"
    TRADE_AGREEMENT_BROKEN = "trade_agreement_broken"
    TERRITORY_CLAIMED = "territory_claimed"
    TERRITORY_CONQUERED = "territory_conquered"
    RULER_DIED = "ruler_died"
    SUCCESSION_CRISIS = "succession_crisis"
    REVOLUTION = "revolution"
    CIVIL_WAR = "civil_war"
    RELIGIOUS_CONVERSION = "religious_conversion"
    NATURAL_DISASTER = "natural_disaster"
    CLIMATE_SHIFT = "climate_shift"
    PLANET_COLONIZED = "planet_colonized"
    FIRST_CONTACT_NATIVE = "first_contact_native"
    OBSERVER_INTERVENTION = "observer_intervention"
    AGENT_MEMORY = "agent_memory"
    AGENT_RELATIONSHIP = "agent_relationship"
    AGENT_LEARNED = "agent_learned"
    MEMORY_DIVERGENCE = "memory_divergence"  # Estrato 11 (m20): historia oficial vs popular

    # -- Estrato 1: Cuerpo y curso de vida (core/social.py) --
    AGENT_LIFE_STAGE_CHANGED = "agent_life_stage_changed"
    DISABILITY_EMERGED = "disability_emerged"
    DISEASE_OUTBREAK_LOCAL = "disease_outbreak_local"

    # -- Estrato 10: Historia y reflexividad (core/history.py) --
    ERA_CLASSIFIED = "era_classified"
    ANTIFRAGILITY_GAIN = "antifragility_gain"
    SIMULATION_HYPOTHESIS_DISCOVERED = "simulation_hypothesis_discovered"

    # -- Estrato 2: Lengua, culto y estetica (core/culture.py) --
    LANGUAGE_DIVERGED = "language_diverged"
    LANGUAGE_CONVERGED = "language_converged"
    SCHISM_RELIGIOUS = "schism_religious"
    ART_MOVEMENT_EMERGED = "art_movement_emerged"
    # Estrato 21 (core/belief_engine.py, dia 2): la ecologia de creencias —
    # difusion por contacto, secularizacion, fundamentalismo, sincretismo,
    # religion civil. Mismas reglas qsd: presion continua, nada binario.
    BELIEF_DIFFUSED = "belief_diffused"
    SECULARIZATION_ADVANCED = "secularization_advanced"
    FUNDAMENTALISM_ROSE = "fundamentalism_rose"
    SYNCRETISM_FORMED = "syncretism_formed"
    CIVIL_RELIGION = "civil_religion"
    NEW_RELIGION_EMERGED = "new_religion_emerged"  # del vacío religioso nacen movimientos

    # -- Hitos de campos emergentes (MECANISMOS_NIVEL1.md) --
    # Solo LO QUE PASA; el vocabulario de cada variante viaja en Event.data
    # como str libre. Ninguno de estos eventos se emite todavia: son el
    # contrato que los mecanismos disabled cumpliran al cablearse.
    WORLDVIEW_ARTICULATED = "worldview_articulated"
    FUTURE_IMAGINARY_FORMED = "future_imaginary_formed"
    ETHOS_CODIFIED = "ethos_codified"
    GAME_PRACTICE_EMERGED = "game_practice_emerged"
    CITIZEN_SCIENCE_EMERGED = "citizen_science_emerged"
    OPEN_COMMONS_FORMED = "open_commons_formed"
    BEHAVIORAL_BIAS_ACTED = "behavioral_bias_acted"
    AESTHETIC_JUDGEMENT_FORMED = "aesthetic_judgement_formed"
    ARCHITECTURE_STYLE_EMERGED = "architecture_style_emerged"
    FASHION_CYCLE_SHIFTED = "fashion_cycle_shifted"
    SPORT_PRACTICE_EMERGED = "sport_practice_emerged"
    TOURISM_FLOW_FORMED = "tourism_flow_formed"

    # -- Estrato 3: Sociedad (core/society.py) --
    SOCIAL_MOVEMENT_EMERGED = "social_movement_emerged"
    SOCIAL_MOVEMENT_RESOLVED = "social_movement_resolved"
    IDENTITY_TENSION = "identity_tension"
    RIGHTS_EXPANDED = "rights_expanded"
    RIGHTS_RESTRICTED = "rights_restricted"

    # -- Estrato 4: Ley, crimen y corrupcion (core/law.py) --
    LEGAL_SYSTEM_ESTABLISHED = "legal_system_established"
    CRIME_WAVE = "crime_wave"
    CORRUPTION_SCANDAL = "corruption_scandal"
    ANTICORRUPTION_REFORM = "anticorruption_reform"
    WAR_CRIME_TRIBUNAL = "war_crime_tribunal"

    # -- Estrato 6: Economia profunda (core/economy.py) --
    SECTOR_SHIFT = "sector_shift"
    HOUSING_CRISIS = "housing_crisis"
    CIRCULAR_ECONOMY_ADOPTED = "circular_economy_adopted"

    # -- Estrato 5: Saber e instruccion (core/knowledge.py) --
    INSTITUTION_FOUNDED = "institution_founded"
    LITERACY_MILESTONE = "literacy_milestone"
    IP_REGIME_CHANGED = "ip_regime_changed"
    INFORMATION_REGIME_FORMED = "information_regime_formed"
    EXPERIENCE_ECONOMY_FORMED = "experience_economy_formed"
    GENDER_NORMS_FORMED = "gender_norms_formed"
    CULTURAL_FIELD_FORMED = "cultural_field_formed"
    JUSTICE_APPARATUS_FORMED = "justice_apparatus_formed"
    POLITICAL_INSTITUTIONS_FORMED = "political_institutions_formed"
    EDUCATION_SYSTEM_FORMED = "education_system_formed"

    # -- Estrato 8: Tecnica, IA y medios (core/ai_entity.py, core/media.py) --
    AI_CONSCIOUSNESS_EMERGED = "ai_consciousness_emerged"
    AI_ALIGNMENT_SHIFT = "ai_alignment_shift"
    AI_ROGUE = "ai_rogue"
    PROPAGANDA_CAMPAIGN = "propaganda_campaign"
    AUTOMATION_UNREST = "automation_unrest"

    # -- Estrato 9: Planeta y recursos (core/planet_ecology.py) --
    PLANET_TERRAFORMED = "planet_terraformed"
    CLIMATE_MIGRATION = "climate_migration"
    FOOD_SECURITY_CRISIS = "food_security_crisis"
    WATER_CRISIS = "water_crisis"

    # -- Estrato 7: Guerra, paz y seguridad (core/security.py) --
    CYBER_ATTACK = "cyber_attack"
    PEACE_CULTURE_MILESTONE = "peace_culture_milestone"
    DISARMAMENT = "disarmament"

    # -- NEXUS-1: primitivas de poder (A) y meta-QSD (B) --
    INSTITUTIONAL_VECTOR_MUTATED = "institutional_vector_mutated"
    INSTITUTIONAL_NOVELTY_EMERGED = "institutional_novelty_emerged"
    META_QSD_MUTATED = "meta_qsd_mutated"


class RelationshipType(Enum):
    """Tipos de relación entre agentes."""
    PARENT = "parent"
    CHILD = "child"
    SIBLING = "sibling"
    MATE = "mate"
    ALLY = "ally"
    ENEMY = "enemy"
    FRIEND = "friend"
    RIVAL = "rival"
    MENTOR = "mentor"
    STUDENT = "student"


class MemoryType(Enum):
    """Categorías de memoria del agente."""
    HUNGER = "hunger"
    DANGER = "danger"
    RESOURCE = "resource"
    SOCIAL = "social"
    TRIUMPH = "triumph"
    TRAUMA = "trauma"
    LOCATION = "location"
    SKILL = "skill"


# ==================== MUNDO FISICO ====================

@dataclass
class Plate:
    """Placa tectonica individual."""
    id: int
    lat: float
    lon: float
    is_continental: bool
    velocity_cm_yr: float
    direction_deg: float  # rumbo del movimiento, 0-360
    area_cells: int = 0


@dataclass
class World:
    """El planeta como cuerpo fisico."""
    seed: int
    radius_km: float = 6371.0
    num_plates: int = 14
    ocean_fraction: float = 0.70
    star_age_ga: float = 5.0

    # Mapas: arrays numpy planos (grid_w*grid_h).
    # heightmap: elevacion relativa en [-1, 1] (float32). plate_ids: id de placa por celda (int32).
    heightmap: Optional[np.ndarray] = None
    plate_ids: Optional[np.ndarray] = None
    plates: list = field(default_factory=list)
    grid_w: int = 512
    grid_h: int = 256

    def elevation_at(self, col: int, row: int) -> float:
        if self.heightmap is None:
            return 0.0
        return self.heightmap[row * self.grid_w + col]

    def plate_id_at(self, col: int, row: int) -> int:
        if self.plate_ids is None:
            return -1
        return self.plate_ids[row * self.grid_w + col]

    def is_ocean(self, col: int, row: int) -> bool:
        return self.elevation_at(col, row) < 0.0


@dataclass
class Atmosphere:
    """Composicion atmosferica. Regula clima y quimica de la vida."""
    n2_pct: float = 78.0
    o2_pct: float = 21.0
    co2_ppm: float = 400.0
    ch4_ppm: float = 1.8
    pressure_kpa: float = 101.3

    @property
    def breathable(self) -> bool:
        return 15.0 <= self.o2_pct <= 35.0


@dataclass
class Climate:
    """Estado climatico global."""
    avg_temp_c: float = 15.0
    avg_precip_mm: float = 1000.0
    ice_fraction: float = 0.10
    temperature_map: Optional[np.ndarray] = None   # °C por celda (float32)
    precipitation_map: Optional[np.ndarray] = None  # mm/año por celda (float32)
    humidity_map: Optional[np.ndarray] = None       # indice 0-100 por celda (float32)
    biome_map: Optional[list] = None          # str por celda (texto libre, ver classify_biome) — sigue siendo list de str

    def biome_at(self, col: int, row: int, grid_w: int) -> Optional[str]:
        if self.biome_map is None:
            return None
        return self.biome_map[row * grid_w + col]


# ==================== VIDA · MEMORIA Y RELACIONES ====================

@dataclass
class Memory:
    """Recuerdo de un evento vivido por el agente."""
    type: MemoryType
    year: int
    description: str
    intensity: float = 0.5  # 0.0 (débil) a 1.0 (traumático)
    location: tuple = field(default_factory=tuple)  # (lat, lon)
    agent_involved: Optional[int] = None  # ID de otro agente involucrado
    metadata: dict = field(default_factory=dict)
    decay: float = 0.0  # Cuánto se desvanece (0=fresco, 1=olvidado)

    def is_fresh(self, current_year: int, decay_rate: float = 0.01) -> bool:
        years_ago = current_year - self.year
        self.decay = min(1.0, years_ago * decay_rate)
        return self.decay < 0.8

    def recall_strength(self) -> float:
        return (1.0 - self.decay) * self.intensity


@dataclass
class Relationship:
    """Conexión social entre dos agentes."""
    agent_id: int
    target_id: int
    relation_type: RelationshipType
    bond_strength: float = 0.5  # 0.0 (neutro) a 1.0 (muy fuerte)
    shared_memories: int = 0  # Cuántas experiencias compartidas
    last_interaction_year: int = 0
    is_alive: bool = True  # Si el otro agente sigue vivo
    metadata: dict = field(default_factory=dict)  # Eventos, acuerdos, etc.


@dataclass
class LearningState:
    """Lo que el agente aprendió por experiencia (plasticidad fenotípica)."""
    fear_level: float = 0.0  # 0.0-1.0, afecta dispersal y reproducción
    curiosity: float = 0.5  # 0.0-1.0, afecta exploración
    sociability: float = 0.5  # 0.0-1.0, tendencia a buscar relaciones
    aggression: float = 0.3  # 0.0-1.0, probabilidad de conflicto
    trust_in_species: float = 0.5  # 0.0-1.0, confianza en otros de su especie
    learned_skills: dict = field(default_factory=dict)  # skill -> proficiency
    preferred_locations: dict = field(default_factory=dict)  # loc_hash -> count
    trauma_count: int = 0
    triumph_count: int = 0


@dataclass
class Family:
    """Árbol genealógico del agente."""
    parent1_id: Optional[int] = None
    parent2_id: Optional[int] = None
    mate_id: Optional[int] = None
    children_ids: list = field(default_factory=list)
    siblings_ids: list = field(default_factory=list)
    birth_year: int = 0
    lineage_depth: int = 0  # Cuántas generaciones atrás


# ==================== VIDA ====================

@dataclass
class Agent:
    """Organismo individual con vida social, memoria y aprendizaje."""
    id: int
    genome: bytes
    lat: float
    lon: float
    depth_m: float = 0.0
    energy: float = 1.0
    age: int = 0
    species_id: Optional[int] = None
    alive: bool = True
    # Fenotipo decodificado del genoma (core/genome.py:decode_traits),
    # cacheado UNA VEZ al crear el agente. El genoma no cambia en la vida
    # de un agente — recomputarlo cada tick de evolucion era trabajo
    # perfectamente redundante. Bug de rendimiento real detectado
    # perfilando: decode_traits se llamaba 780.708 veces en una corrida de
    # 1M años (una por agente por tick), cuando con cache alcanza con una
    # vez por agente creado (~20.000 veces) — ~35x menos trabajo.
    traits: dict = field(default_factory=dict)

    # ===== MEMORIA Y EXPERIENCIA =====
    memories: list = field(default_factory=list)  # [Memory]
    max_memories: int = 100  # Límite de recuerdos (olvida lo viejo)

    # ===== RELACIONES SOCIALES =====
    relationships: dict = field(default_factory=dict)  # agent_id -> Relationship
    social_network_size: int = 0  # Cuántos agentes conoce
    reputation: float = 0.0  # -1.0 (odiado) a 1.0 (admirado)

    # ===== FAMILIA =====
    family: Family = field(default_factory=Family)

    # ===== APRENDIZAJE Y PLASTICIDAD =====
    learning: LearningState = field(default_factory=LearningState)

    # ===== COMPORTAMIENTO Y PSICOLOGÍA =====
    personality: dict = field(default_factory=dict)  # traits psicológicos emergentes
    current_goal: str = "survive"  # survive, explore, reproduce, socialize, learn
    mood: float = 0.5  # 0.0 (deprimido) a 1.0 (eufórico), afecta decisiones
    consciousness_level: float = 0.0  # 0.0 (instinto) a 1.0 (metacognición)

    # ===== ESTADÍSTICAS DE VIDA =====
    births_count: int = 0  # Cuántos hijos tuvo
    deaths_caused: int = 0  # Cuántos agentes mató en conflictos
    relationships_formed: int = 0  # Relaciones sociales creadas
    knowledge_gained: int = 0  # Skills o habilidades aprendidas

    # ===== ESTRATO 1: CUERPO Y CURSO DE VIDA (core/social.py) =====
    life_stage: str = "infancia"
    morphology: dict = field(default_factory=dict)  # cacheado al nacer, como traits
    health: float = 1.0  # separado de energy: enfermedad, no metabolismo
    infected: bool = False
    orientation_affinity: float = 0.5  # continua, NUNCA una etiqueta cerrada (ver core/social.py)
    disability: str = ""  # texto libre, "" = ninguna
    disability_fitness_mult: float = 1.0
    disability_learning_mult: float = 1.0


@dataclass
class Species:
    """Grupo de agentes con genoma similar. Emerge por divergencia."""
    id: int
    name: str
    parent_id: Optional[int]
    born_year: int
    population: int = 0
    extinct_year: Optional[int] = None
    # Genoma del fundador: referencia contra la que se mide divergencia
    # (distancia de Hamming) para decidir si un descendiente ya es otra
    # especie. None solo para especies creadas antes de tener esta nocion.
    representative_genome: Optional[bytes] = None
    # Rasgos derivados del genoma representativo. Abiertos: emergen.
    traits: dict = field(default_factory=dict)

    @property
    def extinct(self) -> bool:
        return self.extinct_year is not None or self.population <= 0


# ==================== CULTURA (todo emergente, campos abiertos) ====================

@dataclass
class Language:
    id: int
    num_phonemes: int = 40
    vocabulary: int = 300
    has_writing: bool = False
    grammar_complexity: float = 0.1
    # Estrato 2 (core/culture.py): el vocabulario tratado como otro genoma
    # de 256 bits -- diverge/converge con el mismo Hamming que especies.
    # origin_vocabulary queda FIJO al crear el idioma (referencia para
    # medir divergencia acumulada); vocabulary_core es el que deriva.
    vocabulary_core: bytes = b""
    origin_vocabulary: bytes = b""
    parent_id: Optional[int] = None
    has_diverged: bool = False


@dataclass
class Belief:
    """Sistema de creencias. 'kind' es texto libre: monoteismo, animismo,
    ateismo, o lo que el sistema invente. No lo encerramos en un enum."""
    id: int
    kind: str = "undefined"
    deities: int = 0
    core_value: str = ""
    # Estrato 2: cisma real -- parent_id de que creencia se separo.
    parent_id: Optional[int] = None


@dataclass
class Technology:
    id: int
    name: str
    year: int
    tier: int = 0
    power_watts: float = 0.0
    requires: list = field(default_factory=list)


@dataclass
class Civilization:
    """Grupo inteligente organizado. Nace de una especie que cruza umbral."""
    id: int
    name: str
    species_id: int
    born_year: int
    lat: float
    lon: float
    planet: str = "earth"
    population: int = 1000
    extinct_year: Optional[int] = None
    collapse_reason: Optional[str] = None
    # Cultura asociada (ids). Gobierno es texto libre: emerge.
    language_id: Optional[int] = None
    belief_id: Optional[int] = None
    government: str = "tribal"
    government_changed_year: Optional[int] = None
    tech_ids: list = field(default_factory=list)
    tech_level: float = 0.0
    wars: int = 0
    allies: list = field(default_factory=list)

    # -- Demografia --
    stability: float = 0.7
    births_per_year: float = 0.0
    deaths_per_year: float = 0.0

    # -- Economia --
    treasury: dict = field(default_factory=lambda: {"food": 100.0, "energy": 10.0, "minerals": 10.0, "luxury": 1.0})
    food_flow_ratio: float = 1.0  # produccion/consumo de ESTE tick (ver modules/m5_civilization.py)
    gdp: float = 0.0
    gdp_history: list = field(default_factory=list)
    currency_id: Optional[int] = None
    trade_agreement_ids: list = field(default_factory=list)

    # -- Tecnologia / investigacion --
    known_tech_keys: set = field(default_factory=set)
    researching_tech_key: Optional[str] = None
    research_progress_years: float = 0.0
    research_focus: str = "balanced"  # agriculture|energy|military|transport|medicine|communication|materials|balanced
    research_allocation: dict = field(default_factory=dict)  # category -> peso 0-100
    espionage_level: float = 0.1
    counterintelligence_level: float = 0.1
    # Efectos acumulados de todas las tecnologias conocidas (ver
    # core/tech_tree.py): claves "*_mult" se combinan multiplicando,
    # el resto sumando. Evita decenas de campos individuales por efecto.
    tech_effects_accum: dict = field(default_factory=dict)
    emissions_rate: float = 0.0

    # -- Militar --
    military_strength: float = 1.0
    active_conflict_ids: list = field(default_factory=list)

    # -- Estrato 7: Guerra, paz y seguridad (core/security.py, modules/m19_security.py) --
    peace_culture: float = 0.0

    # -- Politica / dinastia --
    ruler_id: Optional[int] = None
    faction_ids: list = field(default_factory=list)
    political_institutions: dict = field(default_factory=dict)  # poderes/sufragio/burocracia/representacion, abierto
    dynasty_name: str = "sin-dinastia"
    total_rulers_in_dynasty: int = 1

    # -- Territorio (planetas alcanzados / desbloqueados) --
    unlocked_planets: set = field(default_factory=lambda: {"earth"})

    # -- Fase 7 ("Modo Genesis" post-mortem): poblacion/tesoro REALES por
    # planeta colonizado, no un unico population/treasury globales que
    # ignoran donde vive la gente. civ.population/civ.treasury siguen
    # siendo el agregado (todo el resto del motor los sigue leyendo
    # igual); estos dos son el desglose real que modules/m5_civilization.py
    # mantiene sincronizado. Vacios por defecto = se inicializan al nacer
    # la civilizacion (planet="earth" como unica entrada).
    population_by_planet: dict = field(default_factory=dict)
    treasury_by_planet: dict = field(default_factory=dict)

    # -- Cultura --
    culture_value: float = 0.1

    # -- Estrato 2: Lengua, culto y estetica (core/culture.py, modules/m11_culture.py) --
    languages_spoken: dict = field(default_factory=dict)   # lang_id -> fraccion de poblacion
    beliefs_held: dict = field(default_factory=dict)       # belief_id -> fraccion de poblacion
    cultural_output: dict = field(default_factory=dict)    # arte/moda/deporte/ocio

    # -- Campos emergentes (MECANISMOS_NIVEL1.md) --
    # Abiertos por diseno: str/dict, nunca Enum. Se resuelven por contexto
    # de la civilizacion con rng.fork(salt=...); ausencia = resultado valido.
    worldview: dict = field(default_factory=dict)            # eje -> {kind,weight,year,source}
    future_imaginaries: dict = field(default_factory=dict)   # clave libre -> {valence,horizon,salience}
    ethos: dict = field(default_factory=dict)                 # dominio libre -> {rule,weight,year}
    play_practices: dict = field(default_factory=dict)        # forma libre -> {year,scope}
    citizen_science: dict = field(default_factory=dict)       # participation/domains/governance
    commons_practices: dict = field(default_factory=dict)     # governance/contributors/forks
    ledger_mode: str = ""                                    # modo de registro, str libre
    behavioral_bias: dict = field(default_factory=dict)      # sesgo -> {intensidad,ancla,año}
    aesthetic_judgments: dict = field(default_factory=dict)   # eje -> {criterion,weight,year}
    architectural_styles: dict = field(default_factory=dict)  # estilo -> {material,form,prestige}
    fashion_cycles: dict = field(default_factory=dict)        # linea -> {phase,velocity,adoption}
    sport_practices: dict = field(default_factory=dict)       # practica -> {year,scope}
    leisure_patterns: dict = field(default_factory=dict)      # destino -> {flows,year}
    consumption_profile: dict = field(default_factory=dict)   # libre -> lectura de oferta/demanda
    complexity_readings: dict = field(default_factory=dict)   # lectura -> {value,components,year}

    # -- Estrato 3: Sociedad (core/society.py, modules/m12_society.py) --
    gini: float = 0.35
    rights_index: float = 0.3
    rights_registry: dict = field(default_factory=dict)  # universalidad/protección/violaciones/defensores, abierto
    social_movements: list = field(default_factory=list)   # [SocialMovement]
    identity_groups: list = field(default_factory=list)     # [IdentityGroup]

    # -- Estrato 4: Ley, crimen y corrupcion (core/law.py, modules/m13_law.py) --
    legal_system: str = ""
    justice_effectiveness: float = 0.4
    crime_rate: float = 0.1
    justice_apparatus: dict = field(default_factory=dict)  # cobertura/encarcelamiento/penas/organizado, abierto
    corruption: float = 0.2

    # -- Estrato 6: Economia profunda (core/economy.py, modules/m15_economy2.py) --
    sectors: dict = field(default_factory=lambda: {
        "primario": 0.70, "secundario": 0.20, "terciario": 0.08, "cuaternario": 0.02,
    })
    employment_rate: float = 0.85
    labor_conditions: dict = field(default_factory=dict)  # salario/seguridad/contrato, abierto
    network_topology: dict = field(default_factory=dict)  # grado/clustering/densidad, abierto
    attention_economy: dict = field(default_factory=dict)  # captura/saturación/resistencia, abierto
    trade_network: dict = field(default_factory=dict)  # socios/diversificación/dependencia, abierto
    information_regime: dict = field(default_factory=dict)  # privacidad/soberanía/flujo, abierto
    experience_economy: dict = field(default_factory=dict)  # peso/diversidad/acceso, abierto
    gender_norms: dict = field(default_factory=dict)  # participación/división/representación, abierto
    housing_stress: float = 0.10
    housing_market: dict = field(default_factory=dict)  # demanda/oferta/accesibilidad/tenencia, abierto
    circular_economy: bool = False

    # -- Estrato 5: Saber e instruccion (core/knowledge.py, modules/m14_knowledge.py) --
    literacy: dict = field(default_factory=lambda: {"elite": 0.3, "media": 0.1, "masa": 0.02})
    education_system: dict = field(default_factory=dict)  # cobertura/curriculo/metodo/evaluacion, abierto
    institutions: set = field(default_factory=set)
    ip_regime: str = ""

    # -- Clases sociales como entidades (core/society.py:target_class_shares) --
    # Fraccion de poblacion por clase, no solo alfabetizacion (Estrato 5) --
    # se mueve con gini/movilidad, mismo patron de inercia que sectors.
    class_shares: dict = field(default_factory=lambda: {"elite": 0.03, "media": 0.20, "masa": 0.77})

    # -- Estrato 8: Tecnica, IA y medios (core/ai_entity.py, core/media.py, modules/m16_technosociety.py) --
    ai_level: float = 0.0
    media_reach: float = 0.0
    automation_rate: float = 0.0

    # -- Estrato 9: Planeta y recursos (core/planet_ecology.py, modules/m18_planet_ecology.py) --
    energy_mix: dict = field(default_factory=lambda: {
        "fosil": 0.90, "nuclear": 0.0, "renovable": 0.05, "fusion": 0.0,
    })
    food_security: float = 0.6
    water_stress: float = 0.2

    # -- Sostenibilidad (MECANISMOS_NIVEL1.md §9) --
    # str libre: la postura es emergente, nunca un enum. El archivo por civ
    # guarda lecturas explicitas de pilares, no un indice sintetico.
    sustainability_posture: str = ""

    # -- Estrato 10: Historia y reflexividad (core/history.py, modules/m17_history.py) --
    collective_memory: list = field(default_factory=list)  # [Memory], reusa la dataclass de Estrato 1
    antifragility: float = 0.0
    resilience_profile: dict = field(default_factory=dict)  # absorción/adaptación/transformación, abierto
    simulation_awareness: float = 0.0

    # -- Kardashev multidimensional (cacheado, recalculado en Modulo 6) --
    kardashev_energy: float = 0.0
    kardashev_military: float = 0.0
    kardashev_science: float = 0.0
    kardashev_culture: float = 0.0
    kardashev_economic: float = 0.0
    # Fase A: indice de desarrollo (ex "compuesto"), no es Kardashev.
    kardashev_composite: float = 0.0
    # Escala reflexiva (0..XII.4), Fases B-D.
    kardashev_reflexive: float = 0.0
    # Fase B: capacidades con inercia + modificador novelty. Campos abiertos.
    reflex_capacities: dict = field(default_factory=dict)
    # Fase C: herencia de colonias (VIII) y persistencia informativa (X).
    lineage_archives: dict = field(default_factory=dict)
    information_persistence: bool = False
    # Fase D: que via gano la revelacion ("intervention" | "theory" | "both").
    revelation_mode: str = ""

    @property
    def collapsed(self) -> bool:
        return self.extinct_year is not None or self.population <= 0


@dataclass
class Figure:
    """Figura historica. 'archetype' es texto libre: el sistema detecta la
    funcion social, no elegimos de una lista fija."""
    id: int
    name: str
    civ_id: int
    born_year: int
    died_year: Optional[int] = None
    archetype: str = "undefined"
    impact: float = 0.0
    context: dict = field(default_factory=dict)


# ==================== EVENTO ====================

@dataclass(slots=True)
class Event:
    """Un hito en la historia emergente. slots=True en Python 3.10+"""
    type: EventType
    year: int
    description: str
    data: dict = field(default_factory=dict)
    # Causal DAG v1: vacíos por defecto; el flag NEXUS_CAUSAL_DAG los rellena.
    event_id: str = ""
    parent_event_ids: list = field(default_factory=list)
    equation: str = ""
    weights: dict = field(default_factory=dict)
    rng_branch: str = ""
    factors: dict = field(default_factory=dict)
    emerged: bool = False

    def to_dict(self) -> dict:
        base = {
            "type": self.type.value,
            "year": self.year,
            "description": self.description,
            "data": self.data,
        }
        # Con el flag apagado el JSON es byte-idéntico al de NEXUS-0 v3.
        if self.event_id:
            base.update({
                "event_id": self.event_id,
                "parent_event_ids": self.parent_event_ids,
                "equation": self.equation,
                "weights": self.weights,
                "rng_branch": self.rng_branch,
                "factors": self.factors,
                "emerged": self.emerged,
            })
        return base
