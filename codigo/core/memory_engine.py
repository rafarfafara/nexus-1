"""
NEXUS-0: Motor de memoria (categoría 31 del documento de preguntas).

Tres capas de memoria por civilización, todo derivado del contexto (qsd,
nada fijado a mano):

  POPULAR  (civ.collective_memory, ya existente): viva, se retransmite,
           se distorsiona, decae. "Lo que la gente recuerda."
  OFICIAL  (MemoryArchive.official): memorias de alta saliencia + alguna
           infraestructura (instituciones/escritura/archivo). Decay
           congelado, distorsión mínima. "Lo que el Estado recuerda."
  MITO     (MemoryArchive.myths): trauma colectivo × retransmisiones ×
           sacredness que cruza umbral. Se sacraliza y alimenta cultura
           (cismas en m11) y diplomacia (agravios en m8).

Distorsión por retransmisión — hermana de core/culture.py:drift_vocabulary:
la huella de una memoria es un vector de bytes (metadata["fingerprint"]),
cada recuento aplica la MISMA mutación Bernoulli-por-byte de
core/genome.py:mutate, y la divergencia se mide con la MISMA
hamming_distance_bits que mide especiación e idiomas. Una métrica, tres
fenómenos.

Decaimiento NO lineal (types.py:Memory.is_fresh era lineal): curva
x^2/(1+x^2) — casi nada los primeros años, aceleración media, cola larga.
Las de carga emocional (TRAUMA/TRIUMPH) tienen vida media mayor; la vida
media en sí deriva de literacy + culture_value + population de la civ.

Lo individual (agentes de m4/m6) queda fuera de este archivo: la memoria
episódica por agente ya vive en core/social.py. Este motor opera la
escala colectiva, que es donde el sistema no tenía NADA.
"""

from __future__ import annotations
from dataclasses import dataclass, field

from core.types import Memory, MemoryType
from core.genome import hamming_distance_bits, mutate

MEMORY_FINGERPRINT_BYTES = 32  # misma escala que el vocabulario de un idioma

# Tipos con carga emocional: decaen más lento (vida media mayor).
EMOTIONAL_TYPES = (MemoryType.TRAUMA, MemoryType.TRIUMPH)

# Vocabulario abierto de lo que puede materializar una institución —
# el kind concreto lo elige la simulación, no el operador.
MONUMENT_KINDS = (
    "monumento", "templo", "escuela", "archivo", "santuario",
    "mausoleo", "biblioteca", "estela", "oraculo", "fortaleza_memorial",
)

# Retellings normalizados a este valor para el umbral de mito: con sacredness
# alta (~0.8), ~25 retransmisiones de un trauma intenso alcanzan el mito.
MYTH_RETELL_NORM = 25.0


@dataclass
class Monument:
    """Infraestructura material que fija una memoria en el espacio."""
    kind: str
    founded_year: int
    civ_id: int
    memory_description: str
    salience_at_foundation: float


@dataclass
class MemoryArchive:
    """Registro de las tres capas de memoria de UNA civilización + métricas
    acumuladas para el análisis de emergencia (hora 6)."""
    civ_id: int
    official: list = field(default_factory=list)     # [Memory] institucionalizadas
    myths: list = field(default_factory=list)          # [Memory] sacralizadas
    monuments: list = field(default_factory=list)      # [Monument]
    total_retellings: int = 0
    distortion_events: int = 0          # recuentos que movieron la huella
    recovered_count: int = 0            # memorias rescatadas del olvido por el archivo
    myths_formed: int = 0
    institutionalized_count: int = 0
    divergence_peak: float = 0.0           # máxima divergencia oficial/popular vista
    digitalized_year: int | None = None   # año en que la civ digitalizó su memoria
    divergence_flagged: bool = False       # divergencia oficial/popular abierta
    excavated_count: int = 0               # memorias de civs MUERTAS excavadas
    adopted_myths: int = 0                 # de las excavadas, mitos ajenos adoptados
    destroyed_count: int = 0               # monumentos destruidos en guerra


# ==================== DECAIMIENTO NO LINEAL ====================

def nonlinear_decay(age_years: float, halflife_years: float) -> float:
    """Curva x^2/(1+x^2), x = edad / vida media. Lento al inicio, aceleración
    media, cola larga. Siempre en [0, 1)."""
    if age_years <= 0 or halflife_years <= 0:
        return 0.0
    x = age_years / halflife_years
    return (x * x) / (1.0 + x * x)


def popular_halflife(civ, memory: Memory) -> float:
    """Vida media de una memoria POPULAR en años — TODO derivado del
    contexto de la civ: literacy (archivos vivos alargan), culture_value
    (arte/rito refuerzan), population (más gente contando = más refuerzo)."""
    base = 20_000.0
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    reinforcement = 1.0 + literacy * 3.0 + civ.culture_value * 2.0 \
        + min(1.0, civ.population / 1_000_000.0)
    if memory.type in EMOTIONAL_TYPES:
        reinforcement *= 1.8
    return base * reinforcement


# ==================== SALIENCIA ====================

def salience(memory: Memory, civ, current_year: int) -> float:
    """saliencia = intensidad × recencia × carga_emocional × refuerzo_social.
    Recencia y refuerzo social NO son fijos: la primera sale de la curva
    de decaimiento no lineal con vida media contextual; el segundo crece
    con cada retransmisión acumulada. Devuelve [0,1] y deja memory.decay
    actualizado (misma convención que Memory.is_fresh)."""
    age = max(0, current_year - memory.year)
    d = nonlinear_decay(age, popular_halflife(civ, memory))
    if memory.metadata.get("institutionalized"):
        d = min(d, 0.05)  # congelada: recuerdo ceremonial, no vivencia
    memory.decay = max(0.0, min(1.0, d))

    recency = 1.0 - memory.decay
    emotional_charge = 0.5 + 0.5 * memory.intensity
    instability_amp = 0.8 + (1.0 - civ.stability) * 0.4  # civs inestables amplifican
    reinforcement = min(2.0, 1.0 + memory.metadata.get("retellings", 0) * 0.05)

    s = memory.intensity * recency * emotional_charge * instability_amp * reinforcement
    return max(0.0, min(1.0, s))


# ==================== DISTORSIÓN POR RETRANSMISIÓN ====================

def ensure_fingerprint(memory: Memory, rng) -> None:
    """Toda memoria que va a circular necesita huella de contenido. La
    original se guarda como referencia para medir divergencia acumulada."""
    if "fingerprint" not in memory.metadata:
        fp = rng.genome(MEMORY_FINGERPRINT_BYTES)
        memory.metadata["fingerprint"] = fp
        memory.metadata["origin_fingerprint"] = fp


def retell(memory: Memory, rng, drift_rate_pct: float) -> int:
    """Un recuento más. La huella deriva (mutación Bernoulli-por-byte,
    MISMO mecanismo que drift_vocabulary de los idiomas) salvo que la
    memoria esté preservada en digital (huella estable: copiar no altera
    bits). Devuelve bits distorsionados respecto de la huella original."""
    md = memory.metadata
    md["retellings"] = md.get("retellings", 0) + 1
    if md.get("digital_preserved"):
        origin = md.get("origin_fingerprint", md.get("fingerprint", b""))
        return hamming_distance_bits(md.get("fingerprint", origin), origin) if origin else 0
    if "fingerprint" not in md:
        return 0
    md["fingerprint"] = mutate(md["fingerprint"], rng, drift_rate_pct)
    origin = md.get("origin_fingerprint", md["fingerprint"])
    dist = hamming_distance_bits(md["fingerprint"], origin)
    md["distortion_bits"] = dist
    return dist


def distortion_rate(memory: Memory) -> float:
    """Distorsión acumulada normalizada [0,1]: bits distintos / bits totales."""
    md = memory.metadata
    if "fingerprint" not in md or "origin_fingerprint" not in md:
        return 0.0
    return hamming_distance_bits(md["fingerprint"], md["origin_fingerprint"]) / (
        8.0 * MEMORY_FINGERPRINT_BYTES)


# ==================== SACRALIDAD Y MITO ====================

def sacredness(civ, beliefs: dict) -> float:
    """0.0 si no hay creencia o es ateísmo; sube con el tipo de creencia y
    el número de deidades (más cosas sagradas = más terreno para mitos).
    Nada hardcodeado por civ: todo sale de belief + beliefs_held."""
    if not civ.beliefs_held:
        return 0.0
    belief = beliefs.get(civ.belief_id)
    if belief is None:
        return 0.0
    kind_base = {"ateismo": 0.0}.get(belief.kind, 0.6)
    held = sum(civ.beliefs_held.values())
    return max(0.0, min(1.0, kind_base * held + belief.deities * 0.05))


def myth_pressure(memory: Memory, civ, beliefs: dict) -> float:
    """mito = trauma × retransmisiones × sacredness. Solo las memorias
    traumáticas pueden mitificarse; el umbral NO es binario: la presión
    es continua y el módulo decide por probabilidad (mismo espíritu
    'ambas cosas' que core/culture.py:schism_probability)."""
    if memory.type != MemoryType.TRAUMA:
        return 0.0
    retellings = memory.metadata.get("retellings", 0)
    return memory.intensity * min(1.0, retellings / MYTH_RETELL_NORM) * sacredness(civ, beliefs)


def sacralize(memory: Memory, civ, beliefs: dict, year: int) -> str:
    """La memoria se vuelve mito: se sacraliza y su descripción se recubre
    con el lenguaje de la creencia dominante (emergente: si no hay creencia,
    queda como leyenda civil)."""
    kind = "leyenda"
    belief = beliefs.get(civ.belief_id)
    if belief is not None and belief.kind != "ateismo":
        kind = belief.kind
    memory.metadata["sacralized"] = True
    memory.metadata["myth_year"] = year
    memory.metadata["sacred_frame"] = kind
    return kind


# ==================== INSTITUCIONALIZACIÓN ====================

def institutional_threshold(civ) -> float:
    """Umbral de saliencia para institucionalizar — DERIVADO: sociedades
    más alfabetizadas y con más derechos documentan antes (más gente
    puede leer el registro); las autoritarias documentan para controlar
    (umbral más bajo también)."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    return max(0.35, min(0.75, 0.65 - literacy * 0.2 - max(0.0, 0.5 - civ.rights_index) * 0.1))


def infrastructure_present(civ) -> bool:
    """¿Hay dónde fijar la memoria? Instituciones fundadas (m14) o una
    elite que ya sabe leer (literacy elite alta)."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    return len(civ.institutions) > 0 or literacy > 0.25


def institutionalize(memory: Memory, civ, archive: MemoryArchive, year: int, rng) -> Monument:
    """Memoria popular -> memoria oficial + monumento que la materializa.
    La memoria sigue viva en lo popular (la gente no deja de contarla),
    pero ahora existe una versión congelada del lado del Estado."""
    sal_at_foundation = salience(memory, civ, year)  # medir ANTES de congelar
    memory.metadata["institutionalized"] = True
    memory.decay = 0.0
    archive.official.append(memory)
    archive.institutionalized_count += 1
    monument = Monument(
        kind=rng.choice(MONUMENT_KINDS),
        founded_year=year,
        civ_id=civ.id,
        memory_description=memory.description,
        salience_at_foundation=sal_at_foundation,
    )
    archive.monuments.append(monument)
    return monument


# ==================== TRANSMISIÓN GENERACIONAL ====================

def generation_length(civ) -> float:
    """Años por generación — deriva de tech (más tecnología, más vida)."""
    return 20.0 + civ.tech_level * 10.0


def generational_loss(memory: Memory, civ) -> float:
    """Fracción de intensidad que se pierde al pasar de generación en
    generación SIN institucionalizar. Literacy alta = mejor transmisión
    oral/escrita = menor pérdida. Piso del 5%: algo siempre se pierde."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    return max(0.05, 0.5 - literacy * 0.4)


def apply_generational_transfer(memory: Memory, civ, current_year: int) -> bool:
    """Una memoria popular que ya superó varias generaciones sin fijarse
    pierde intensidad por transmisión imperfecta. Devuelve True si el
    recuerdo sigue vivo después de la pérdida."""
    if memory.metadata.get("institutionalized") or memory.metadata.get("sacralized"):
        return True
    gens = (current_year - memory.year) / max(1.0, generation_length(civ))
    # La pérdida se aplica una vez por generación completa transcurrida
    # desde la última vez que se tocó (metadata marca el avance).
    applied = memory.metadata.get("gens_applied", 0)
    if int(gens) <= applied:
        return True
    loss = generational_loss(memory, civ)
    memory.intensity = max(0.0, memory.intensity - loss * (int(gens) - applied))
    memory.metadata["gens_applied"] = int(gens)
    return memory.intensity > 0.05


# ==================== DIGITAL (subcategoría del doc) ====================

def digital_preservation_factor(civ) -> float:
    """0..1: fracción del corpus popular preservada en digital — deriva de
    media_reach + ai_level + automation_rate de la civ (todo ya existe)."""
    return max(0.0, min(1.0, civ.media_reach * 0.6 + civ.ai_level * 0.6
                         + civ.automation_rate * 0.3))


def apply_digital_preservation(memory: Memory, civ) -> bool:
    """Las memorias NACIDAS después de que la civ digitaliza quedan con
    huella estable: copiar bits no distorsiona. Devuelve True si la
    preservación le alcanzó."""
    factor = digital_preservation_factor(civ)
    if factor <= 0.0:
        return False
    born_after_digital = memory.metadata.get("born_digital", False)
    if born_after_digital or factor > 0.5:
        memory.metadata["digital_preserved"] = True
        return True
    return False


# ==================== ARCHIVO VIVO (subcategoría del doc) ====================

def archive_recovery(civ, archive: MemoryArchive, current_year: int) -> int:
    """Un archivo (literacy alta + instituciones) no solo conserva: RECUPERA.
    Memorias populares olvidadas cuya huella coincide con alguna oficial
    resurgen con decay parcialmente revertido. Devuelve cuántas volvieron."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    if literacy < 0.3 or not archive.official:
        return 0
    recovered = 0
    for memory in civ.collective_memory:
        if memory.decay >= 0.8 and not memory.metadata.get("institutionalized"):
            # El archivo rescata el registro: la vivencia retorna, atenuada
            memory.decay = 0.6
            memory.intensity = min(1.0, memory.intensity * 0.7)
            memory.metadata["recovered"] = current_year
            recovered += 1
    if recovered:
        archive.recovered_count += recovered
    return recovered


def recall_half_life_years(memory: Memory, civ) -> float:
    """Años hasta que recall_strength (intensity × recencia) cae bajo 0.5.
    Resolución numérica sobre la curva de decaimiento contextual — depende
    de la vida media de la memoria en ESTA civ (literacy/cultura/población).
    Memorias institucionalizadas: infinita (el registro no se degrada)."""
    if memory.metadata.get("institutionalized"):
        return float("inf")
    hl = popular_halflife(civ, memory)
    intensity = max(1e-9, memory.intensity)

    def recall(age: float) -> float:
        return intensity * (1.0 - nonlinear_decay(age, hl))

    if recall(0.0) < 0.5:
        return 0.0
    lo, hi = 0.0, hl * 1e6
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if recall(mid) < 0.5:
            hi = mid
        else:
            lo = mid
    return hi


# ==================== CONSULTAS PARA OTROS MODULOS ====================

def grievance_from_memory(civ, target_civ_id: int, current_year: int) -> float:
    """Cuanto peso de venganza aporta la MEMORIA DISTORSIONADA contra una
    civ objetivo (la consume m8: evaluate_war_option): suma del recuerdo
    de memorias traumaticas marcadas contra ella. Se recuerda lo que se
    recuerda, no lo que paso — la distorsion (bits perdidos) agria el
    recuerdo: un agravio deformado pesa mas que uno exacto."""
    total = 0.0
    for memory in civ.collective_memory:
        if memory.type == MemoryType.TRAUMA and memory.metadata.get("against_civ") == target_civ_id:
            sal = salience(memory, civ, current_year)
            total += sal * (0.7 + distortion_rate(memory))
    return min(1.0, total)


def collective_identity_pressure(civ, current_year: int) -> float:
    """Identidad colectiva como SUPERPOSICION de memorias (la consume
    m12): no es una sola memoria, es la masa total de recuerdo coherente.
    Las mitificadas pesan doble: son el nucleo de 'quienes somos'."""
    if not civ.collective_memory:
        return 0.0
    total = 0.0
    for memory in civ.collective_memory:
        sal = salience(memory, civ, current_year)
        total += sal * (2.0 if memory.metadata.get("sacralized") else 1.0)
    return min(2.0, total / len(civ.collective_memory) * 2.0)


def myth_count_pressure(archive: MemoryArchive) -> float:
    """Boost de sacredness por cantidad de mitos vivos (lo consume m11:
    mas mitos = mas terreno para cismas). Acotado: los mitos estabilizan
    tanto como inquietan."""
    return min(1.0, len(archive.myths) * 0.1)


# ==================== DIVERGENCIA OFICIAL vs POPULAR ====================

def official_popular_divergence(archive: MemoryArchive, civ, current_year: int) -> float:
    """Cuánto difiere lo que el Estado recuerda de lo que la gente recuerda.
    Para las memorias con par oficial (misma descripción): distorsión media
    de la copia popular. Sin pares: 0 (nada que comparar). [0,1]."""
    official_descs = {m.description for m in archive.official}
    if not official_descs:
        return 0.0
    total = 0.0
    n = 0
    for memory in civ.collective_memory:
        if memory.description in official_descs:
            total += distortion_rate(memory)
            n += 1
    return total / n if n else 0.0


# ==================== ARQUEOLOGÍA (ruinas y mitos ajenos) ====================
# Una civ muerta no se lleva sus monumentos: quedan en el planeta. Una viva
# con capacidad (letrada, con instituciones, tecnificada) puede excavarlas y
# traducir el pasado ajeno a su propia memoria — con distorsión, como todo
# recuento. Si lo que encuentra era SAGRADO para la muerta y la viva es
# religiosa, el relato ajeno entra como mito adoptado. Nada de esto está
# fijado: la presión es continua y deriva del contexto de ambas civs.

# Vida media de la legibilidad de la evidencia material (inscripciones,
# estelas, cimientos). La saliencia con que se fundó el monumento resiste
# el tiempo: las ruinas importantees siguen hablando después.
RUIN_LEGIBILITY_HALFLIFE = 200_000.0

# Deriva de la traducción cultural: más alta que la oral (0.20 en m20) —
# excavar un relato ajeno e insertarlo en otra cultura distorsiona más que
# contar el propio. Mismo mecanismo Bernoulli-por-byte que todo el motor.
EXCAVATION_DRIFT_PCT = 0.35


def ruin_legibility(monument: Monument, current_year: int) -> float:
    """Qué tan legible queda una ruina: la saliencia que tenía la memoria
    cuando se materializó, desgastada por la misma curva de decaimiento
    no lineal (x^2/(1+x^2)). Una estela fundada con saliencia 0.9 tarda
    mucho en volverse piedra sin nombre."""
    age = max(0, current_year - monument.founded_year)
    return monument.salience_at_foundation * (1.0 - nonlinear_decay(age, RUIN_LEGIBILITY_HALFLIFE))


def excavation_capacity(civ) -> float:
    """0..1 — qué tan preparada está la civ viva para LEER el pasado:
    literacy media (descifrar inscripciones), tech_level (métodos de
    excavación/cronología), culture_value (interés por el pasado),
    instituciones (academias, museos, archivos públicos). Todo deriva del
    estado de la civ: una tribu sin escritura no excava, no por prohibición
    sino por imposibilidad material."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    inst = min(1.0, len(civ.institutions) * 0.2)
    return max(0.0, min(1.0,
                        literacy * 0.5 + civ.tech_level * 0.15
                        + civ.culture_value * 0.2 + inst * 0.25))


def excavation_pressure(civ, dead_archive: MemoryArchive, dead_civ, current_year: int,
                        beliefs: dict) -> float:
    """Probabilidad por ciclo de que la civ viva excave a la muerta.
    Capacidad × legibilidad de las ruinas × llamado de los mitos ajenos:
    si la muerta sacralizó algo y la viva es religiosa, el relato sagrado
    ajeno tira de ella (× 1 + sacredness/2). Sin monumentos no hay nada
    que leer: presión 0. Siempre en [0,1]."""
    cap = excavation_capacity(civ)
    if cap <= 0.0 or not dead_archive.monuments:
        return 0.0
    ruins = max(ruin_legibility(m, current_year) for m in dead_archive.monuments)
    pressure = cap * (0.3 + 0.7 * ruins)
    if dead_archive.myths:
        pressure *= 1.0 + sacredness(civ, beliefs) * 0.5
    return max(0.0, min(1.0, pressure))


def excavate(dead_memory: Memory, excavator, dead_civ, current_year: int, rng,
             beliefs: dict) -> Memory:
    """La memoria de la civ muerta resurge TRADUCIDA en la viva. La huella
    arranca de la huella actual del muerto (lo que la evidencia material
    registra) y sufre un paso de deriva cultural: teléfono robo a través
    del tiempo y de la frontera cultural. La intensidad llega atenuada
    (×0.6: la vivencia no fue de esta gente), pero conserva los retellings
    acumulados — un trauma que el muerto contó mil veces llega con toda la
    presión mitológica puesta. Si era sagrado para la muerta y la viva es
    religiosa, se adopta como mito ajeno (kind="myth_adopted"): la viva no
    mitifica todavía nada (eso decide el ciclo normal de mitos), pero el
    relato entra pisando fuerte."""
    adopted = bool(dead_memory.metadata.get("sacralized")) and sacredness(excavator, beliefs) > 0.4
    kind = "myth_adopted" if adopted else "ruins"
    src_fp = dead_memory.metadata.get("fingerprint") or rng.genome(MEMORY_FINGERPRINT_BYTES)
    desc = (f"Relato heredado de {dead_civ.name}: {dead_memory.description[:60]}"
            if adopted else
            f"Ruinas de {dead_civ.name}: {dead_memory.description[:60]}")
    memory = Memory(type=dead_memory.type, year=current_year, description=desc,
                    intensity=max(0.1, dead_memory.intensity * (0.8 if adopted else 0.6)))
    memory.metadata.update({
        "fingerprint": bytes(src_fp),
        "origin_fingerprint": bytes(src_fp),
        "inherited_from": dead_civ.id,
        "excavated": current_year,
        "original_year": dead_memory.year,
        "excavation_kind": kind,
        "retellings": dead_memory.metadata.get("retellings", 0),
        "distortion_bits": dead_memory.metadata.get("distortion_bits", 0),
    })
    # la traducción cultural: un paso de deriva sobre la huella heredada
    retell(memory, rng, EXCAVATION_DRIFT_PCT)
    return memory


# ==================== DESTRUCCIÓN (guerra contra la memoria) ====================
# Los monumentos hoy eran indestructibles: se podían excavar milenios
# después intactos. Pero la guerra tambien se hace contra la memoria del
# otro: el templo se quema porque duele. El contra-mecanismo cierra el
# circuito de la arqueologia: lo destruido no se excava. Nada fijo: la
# presion de destruir deriva del odio acumulado y de lo sagrado del blanco.

# Vocabulario abierto de monumentos religiosos: lo sagrado pesa mas como
# blanco (se ataca para herir) y como recuerdo (la profanacion es memorable).
SACRED_MONUMENT_KINDS = ("templo", "santuario", "oraculo", "mausoleo")


def monument_sacredness(monument: Monument) -> float:
    """Qué tan sagrado es el monumento — del vocabulario emergente del
    kind que eligio la simulacion al fundarlo."""
    return 1.0 if monument.kind in SACRED_MONUMENT_KINDS else 0.3


def destruction_pressure(attacker, defender_archive: MemoryArchive, beliefs: dict,
                         grievance: float) -> float:
    """Probabilidad por batalla de que el atacante destruya un monumento
    del defensor. Derivada del contexto: el odio acumulado (grievance
    desde memoria distorsionada, m8) y la sacredness del atacante (la
    gente muy religiosa entiende el valor de la profanacion — y la paga).
    Sin monumentos no hay que destruir: presion 0. [0,1]."""
    if not defender_archive.monuments:
        return 0.0
    sac = sacredness(attacker, beliefs)
    return max(0.0, min(1.0, grievance * (0.4 + 0.6 * sac)))


def destroy_monument(monument: Monument, archive: MemoryArchive, civ, year: int) -> bool:
    """El monumento cae: sale del registro material. La memoria oficial
    que sostenia pierde la congelacion — sin soporte material, la copia
    estatal vuelve a degradarse como cualquier recuerdo. EXCEPCION: si la
    memoria ya fue absorbida por el canon digital, nada cambia (los bits
    no arden). Los mitos sobreviven sin piedra: la fe no necesita templo,
    pero los futuros excavadores no encontraran la ruina. Devuelve True
    si la destruccion dejo memoria oficial desprotegida."""
    archive.monuments.remove(monument)
    archive.destroyed_count += 1
    for memory in archive.official:
        if memory.description == monument.memory_description:
            if memory.metadata.get("digital_preserved") or memory.metadata.get("born_digital"):
                return False  # el canon digital resiste al fuego
            archive.official.remove(memory)
            memory.metadata["institutionalized"] = False
            memory.metadata["deinstitutionalized"] = year
            return True
    return False
