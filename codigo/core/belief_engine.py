"""
NEXUS-0: Motor de creencias (categoría 21 del documento de preguntas).

La categoría RELIGIÓN tenía un solo fenómeno vivo: el cisma (m11). Este
motor le da a la fe la MISMA dignidad dinámica que la memoria (Estrato 11):
cinco procesos continuos, todos derivados del contexto de cada civ (qsd,
nada fijado):

  DIFUSIÓN       (Creencia/Práctica): las creencias viajan por contacto
                 sostenido, como el vocabulario — pero el odio cierra
                 puertas y el poder blando las abre.
  SECULARIZACIÓN (Secularización): la fe sin práctica se diluye con
                 alfabetización/tecnología; los mitos vivos la sostienen.
  FUNDAMENTALISMO(Fundamentalismo): sacredness alta + inestabilidad +
                 mitos densos concentran la fe y la vuelven agresiva.
  SINCRETISMO    (Nuevos movimientos): los mitos AJENOS adoptados por
                 arqueología se funden con la creencia dominante cuando
                 circularon lo suficiente.
  RELIGIÓN CIVIL (Religión civil): detección — deidades que se agotan,
                 mitos de fundación dominantes: el Estado sagrado sin dios.

Mismo estilo que core/memory_engine.py: funciones libres puras sobre
SimState/civ, rng SOLO por fork() (ramas independientes por SHA-256, no
consumen el stream global — cambiar frecuencias no altera la historia
física), presiones continuas en [0,1] con sorteos, "ambas cosas" siempre.
"""

from __future__ import annotations
from dataclasses import dataclass, field

from core.memory_engine import sacredness, myth_count_pressure


@dataclass
class BeliefArchive:
    """Métricas acumuladas de la ecología de creencias de UNA civ
    (paralelo a MemoryArchive): cuánto recibió/dio, cómo secularizó,
    cuándo se radicalizó, qué fundió."""
    civ_id: int
    conversions_in: int = 0             # creencias ajenas adoptadas
    conversions_out: int = 0            # veces que su fe contagió a otra
    secularization_events: int = 0      # ciclos donde la fe se diluyó
    beliefs_lost: int = 0               # creencias extintas localmente
    fundamentalism_peak: float = 0.0    # máxima presión fundamentalista vista
    fundamentalist_now: bool = False    # régimen actual
    syncretisms: int = 0                # fusiones con mitos ajenos
    civil_religion_year: int | None = None  # año en que se detectó culto cívico


# ==================== DIFUSIÓN POR CONTACTO ====================

def diffusion_rate(civ_from, civ_to, beliefs: dict, grievance: float) -> float:
    """Fracción que se mueve por ciclo de contacto sostenido. Derivada de:
    sacredness del emisor (la fe intensa contagia mas), poder blando
    relativo (cultural_output: la cultura atractiva arrastra), y el odio
    (grievance del receptor contra el emisor: nadie se convierte al que
    odia — la puerta se cierra). [0,1]."""
    from core.culture import compute_cultural_output
    sac = sacredness(civ_from, beliefs)
    out_from = sum(compute_cultural_output(civ_from).values())
    out_to = sum(compute_cultural_output(civ_to).values())
    soft = max(0.0, min(1.0, 0.5 + (out_from - out_to) * 2.0))
    gate = max(0.0, 1.0 - grievance * 1.5)  # el odio cierra la puerta
    return max(0.0, min(1.0, 0.02 + sac * soft * 0.15 * gate))


def apply_diffusion(civ_from, civ_to, beliefs: dict, year: int,
                    grievance: float, rng) -> list[tuple[int, float]]:
    """Mueve cada creencia del emisor al receptor. La fe no se agota por
    contagiar: el emisor conserva, el receptor suma (creencias coexistentes
    = pluralismo). Devuelve las transferencias hechas (belief_id, fraccion).
    La fraccion transferida deriva de la fuerza de la creencia en el emisor
    y de la receptividad (cuanto mas vacio esta el receptor, mas entra)."""
    rate = diffusion_rate(civ_from, civ_to, beliefs, grievance)
    if rate <= 0.0:
        return []
    held_to = sum(civ_to.beliefs_held.values())
    receptivity = max(0.2, 1.0 - held_to * 0.5)  # receptor lleno = menos entrada
    transfers = []
    for bid, frac in list(civ_from.beliefs_held.items()):
        if bid not in beliefs or frac <= 0.01:
            continue
        move = min(0.25, frac * rate * receptivity)
        if move < 0.001:
            continue
        civ_to.beliefs_held[bid] = civ_to.beliefs_held.get(bid, 0.0) + move
        transfers.append((bid, move))
    return transfers


# ==================== SECULARIZACIÓN ====================

def secularization_pressure(civ, archive, beliefs: dict) -> float:
    """Fracción de fe que se diluye por ciclo. La empujan: alfabetización
    (la explicación desplaza al milagro), tecnología (control del mundo),
    cultura científica. La frenan: los mitos vivos (los relatos sagrados
    que la gente sigue contando) y la inestabilidad (el miedo vuelve a
    Dios). [0,1]."""
    literacy = sum(civ.literacy.values()) / max(1, len(civ.literacy))
    myth_anchor = myth_count_pressure(archive) if archive else 0.0
    fear = 1.0 - civ.stability  # la inestabilidad frena la secularizacion
    pressure = (literacy * 0.10 + civ.tech_level * 0.004) \
        * (1.0 - min(1.0, myth_anchor)) * (1.0 - fear * 0.5)
    return max(0.0, min(1.0, pressure))


def apply_secularization(civ, archive, beliefs: dict) -> list[int]:
    """Diluye cada creencia de la civ. Las que caen bajo el umbral de
    practica (0.05) se extinguen localmente: la gente deja de practicar.
    Devuelve las creencias perdidas."""
    p = secularization_pressure(civ, archive, beliefs)
    if p <= 0.0:
        return []
    lost = []
    for bid in list(civ.beliefs_held):
        civ.beliefs_held[bid] *= (1.0 - p)
        if civ.beliefs_held[bid] < 0.05:
            del civ.beliefs_held[bid]
            if civ.belief_id == bid:
                # la creencia dominante murio: la mas fuerte restante toma el lugar
                civ.belief_id = max(civ.beliefs_held, key=civ.beliefs_held.get,
                                    default=None)
            lost.append(bid)
    return lost


# ==================== FUNDAMENTALISMO ====================

def fundamentalism_pressure(civ, beliefs: dict, archive) -> float:
    """La fe se CONCENTRA y se vuelve agresiva cuando: la sociedad es muy
    sagrada, la estructura social tiembla (inestabilidad, desigualdad), y
    hay mitos densos que dan combustible. [0,1]."""
    sac = sacredness(civ, beliefs)
    social_stress = (1.0 - civ.stability) * 0.5 + civ.gini * 0.5
    myth_fuel = myth_count_pressure(archive) if archive else 0.0
    return max(0.0, min(1.0, sac * social_stress * (0.5 + myth_fuel)))


def apply_fundamentalism(civ, beliefs: dict, archive, rng) -> bool:
    """Si la presión dispara: la creencia dominante absorbe las demás
    (concentracion) y la civ entra en régimen fundamentalista hasta que
    la presión baje. Devuelve True si entro al régimen en este ciclo."""
    p = fundamentalism_pressure(civ, beliefs, archive)
    if p < 0.5:
        return False
    dom = civ.belief_id
    if dom is None:
        return False
    pull = 0.15 * p
    for bid in list(civ.beliefs_held):
        if bid == dom:
            continue
        move = civ.beliefs_held[bid] * pull
        civ.beliefs_held[bid] -= move
        civ.beliefs_held[dom] = civ.beliefs_held.get(dom, 0.0) + move
        if civ.beliefs_held[bid] < 0.05:
            del civ.beliefs_held[bid]
    return True


def holy_war_pressure(attacker, defender, beliefs: dict, archive_attacker) -> float:
    """Aporte de la fe a la decision de guerra (consume m8): el
    fundamentalismo del atacante multiplicado por lo SAGRADO del blanco —
    destruir una sociedad piadosa es la profanacion maxima. Devuelve [0,1]."""
    from core.memory_engine import grievance_from_memory
    f = fundamentalism_pressure(attacker, beliefs, archive_attacker)
    target_sacred = sacredness(defender, beliefs)
    return max(0.0, min(1.0, f * target_sacred))


# ==================== SINCRETISMO ====================

def syncretism_candidates(civ, archive) -> list:
    """Los mitos AJENOS adoptados por arqueología que ya circularon lo
    suficiente (retellings heredados altos) son candidatos a fundirse con
    la creencia dominante: el pasado ajeno se vuelve teología propia."""
    if archive is None or not civ.beliefs_held:
        return []
    dom = civ.beliefs_held.get(civ.belief_id, 0.0)
    if dom < 0.3:
        return []
    return [m for m in civ.collective_memory
            if m.metadata.get("excavation_kind") == "myth_adopted"
            and m.metadata.get("retellings", 0) >= 10
            and not m.metadata.get("syncretized")]


def form_syncretism(civ, memory, beliefs: dict, state) -> object:
    """Funde el mito ajeno con la creencia dominante: nace una Belief hija
    cuyo kind compone ambos orígenes y cuya genealogía (parent_id) marca
    la fusión. La fracción que migra deriva de la fuerza del relato."""
    from core.types import Belief
    dom = beliefs.get(civ.belief_id)
    if dom is None:
        return None
    rng = state.rng.fork(salt=f"syncret:{civ.id}:{memory.metadata.get('inherited_from')}:{state.year}")
    new_belief = Belief(
        id=state.next_id("belief"),
        kind=f"{dom.kind}-{memory.description.split(':')[0][:20]}",
        deities=dom.deities,
        core_value=dom.core_value,
        parent_id=dom.id,
    )
    new_belief.syncretic_source = memory.metadata.get("inherited_from")  # genealogia viva
    beliefs[new_belief.id] = new_belief
    move = min(0.4, 0.1 + memory.metadata.get("retellings", 0) * 0.01)
    civ.beliefs_held[dom.id] = max(0.0, civ.beliefs_held.get(dom.id, 1.0) - move)
    civ.beliefs_held[new_belief.id] = move
    memory.metadata["syncretized"] = state.year
    return new_belief


# ==================== NUEVOS MOVIMIENTOS (del vacío) ====================

def new_movement_pressure(civ, beliefs: dict) -> float:
    """Del vacío religioso nacen movimientos nuevos. El brazo C (3.5M
    años) mostró el ciclo sin cierre: la secularización extinguió toda fe
    y nadie volvió a predicar — un atracción falsa. En la realidad las
    sociedades secularizadas ESTRESADAS producen nuevas religiones (el
    vacío + el dolor = el sermón). Presión = vacío (poco held) × estrés
    (inestabilidad, desigualdad). [0,1]."""
    held = sum(civ.beliefs_held.values())
    emptiness = max(0.0, 1.0 - held)
    stress = (1.0 - civ.stability) * 0.6 + civ.gini * 0.4
    return max(0.0, min(1.0, emptiness * stress))


def form_new_movement(civ, beliefs: dict, state, kinds: tuple) -> object:
    """Nace una creencia NUEVA sin padre (parent_id=None): no es cisma,
    es fundación. El kind lo sortea la simulación del vocabulario abierto;
    la fracción inicial es pequeña (una secta, no una conversión masiva).
    Los mitos vivos de la civ pueden entrar en su teología desde el inicio
    (la nueva fe se cuenta con los relatos que la gente ya tiene)."""
    from core.types import Belief
    rng = state.rng.fork(salt=f"newrel:{civ.id}:{state.year}")
    belief = Belief(
        id=state.next_id("belief"),
        kind=rng.choice(kinds),
        deities=rng.randint(0, 4),
        core_value="",
        parent_id=None,
    )
    beliefs[belief.id] = belief
    civ.beliefs_held[belief.id] = rng.uniform(0.05, 0.2)
    if civ.belief_id is None:
        civ.belief_id = belief.id
    return belief


# ==================== RELIGIÓN CIVIL ====================

def civil_religion_detected(civ, beliefs: dict, archive) -> bool:
    """Deteccion (no imposicion): la creencia dominante agoto sus deidades
    (el politeismo se desinfla a cero), la sociedad sigue muy sagrada, y
    los mitos dominantes son de fundacion/triunfo — no de trauma. El culto
    al Estado/fundador: sagrado sin dios."""
    belief = beliefs.get(civ.belief_id)
    if belief is None or belief.deities > 0:
        return False
    if sacredness(civ, beliefs) < 0.4:
        return False
    if archive is None:
        return False
    myths = archive.myths
    if not myths:
        return False
    from core.types import MemoryType
    triumph_or_social = sum(1 for m in myths if m.type != MemoryType.TRAUMA)
    return triumph_or_social >= len(myths) * 0.6
