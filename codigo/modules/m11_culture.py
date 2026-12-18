"""
Modulo 11: Lengua, culto y estetica.

Estrato 2 de "Modo Genesis". El vocabulario de un idioma es otro vector
de 256 bits: deriva con el tiempo (core/genome.py:mutate, reusado tal
cual) y converge por contacto sostenido (core/culture.py:borrow_vocabulary)
usando la MISMA distancia de Hamming que ya mide especiacion en
modules/m4_evolution.py -- no una metrica nueva por fenomeno.

El cisma religioso es explicitamente "ambas cosas" (probabilidad continua
que escala con tension, nunca un corte binario): ver
core/culture.py:schism_probability. La salida cultural (arte/moda/
deporte/ocio) alimenta civ.culture_value con una fuente real detras, en
vez de un float base fijo -- kardashev_culture (modules/m6_figures.py) ya
lee culture_value, asi que esto no duplica ese calculo.
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType, Belief
from core.genome import hamming_distance_bits
from core.contact import civs_in_contact
from core.culture import (
    generate_vocabulary, drift_vocabulary, borrow_vocabulary, schism_probability,
    compute_cultural_output, ART_MOVEMENT_KINDS, BELIEF_KINDS,
    LANGUAGE_DIVERGENCE_THRESHOLD, LANGUAGE_CONVERGENCE_THRESHOLD,
)
from core.belief_engine import (
    BeliefArchive, apply_diffusion, apply_secularization, apply_fundamentalism,
    syncretism_candidates, form_syncretism, civil_religion_detected,
    fundamentalism_pressure, new_movement_pressure, form_new_movement,
)
from core.memory_engine import grievance_from_memory
from core.emergence_readers import (
    shared_worlds_borrow_multiplier, play_culture_output_weights,
)
from core.networks import (
    network_topology_targets, update_network_topology, network_borrow_multiplier,
)
from core.experience import experience_culture_multiplier
from core.cultural_fields import (
    aesthetic_modifier, architectural_modifier, fashion_modifier, sport_modifier,
)
from modules.base import Module

VOCAB_DRIFT_CHECK_YEARS = 20_000
CONTACT_CHECK_YEARS = 20_000
SCHISM_CHECK_YEARS = 20_000
CULTURAL_OUTPUT_CHECK_YEARS = 10_000
BELIEF_DYNAMICS_CHECK_YEARS = 20_000  # Estrato 21: mismo paso que el resto del estrato

CULTURAL_OUTPUT_BONUS_RATE = 0.002  # cuanto de culture_value viene de la salida cultural real

# Poder blando (cierra circulo: cultural_output se actualizaba y solo
# alimentaba su propio promedio -- ahora sesga convergencia linguistica y
# nudge de culture_value entre vecinos en contacto).
SOFT_POWER_BORROW_SCALE = 1.5
CULTURAL_CONVERSION_RATE = 0.001
CULTURAL_CONVERSION_MIN_GAP = 0.1


def _avg_cultural_output(civ) -> float:
    return sum(civ.cultural_output.values()) / len(civ.cultural_output) if civ.cultural_output else 0.0


class CultureModule(Module):
    def setup(self, state: SimState) -> None:
        self.language_drift_rate_pct = self.config.tuned.get("language_drift_rate_pct", 0.05)
        self.contact_borrow_rate_pct = self.config.tuned.get("contact_borrow_rate_pct", 2.0)
        self.art_movement_chance = self.config.tuned.get("art_movement_chance", 0.08)
        self._converged_pairs: set[tuple] = set()
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % VOCAB_DRIFT_CHECK_YEARS == 0:
            self._ensure_vocabulary(state)
            self._ensure_multilingual_dicts(state)
            self._drift_languages(state)

        if state.year > 0 and state.year % CONTACT_CHECK_YEARS == 0:
            self._contact_convergence(state)

        if state.year > 0 and state.year % SCHISM_CHECK_YEARS == 0:
            self._maybe_schism(state)
            self._maybe_art_movement(state)

        if state.year > 0 and state.year % BELIEF_DYNAMICS_CHECK_YEARS == 0:
            self._belief_dynamics(state)

        if state.year > 0 and state.year % CULTURAL_OUTPUT_CHECK_YEARS == 0:
            self._update_cultural_output(state)
            self._update_network_topology(state)

    # -- inicializacion perezosa (mismo patron que LawModule._ensure_legal_system) --

    def _ensure_vocabulary(self, state: SimState) -> None:
        for lang in state.languages.values():
            if not lang.vocabulary_core:
                vocab = generate_vocabulary(state.rng.fork(salt=f"lang_vocab:{lang.id}"))
                lang.vocabulary_core = vocab
                lang.origin_vocabulary = vocab

    def _ensure_multilingual_dicts(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if not civ.languages_spoken and civ.language_id is not None:
                civ.languages_spoken[civ.language_id] = 1.0
            if not civ.beliefs_held and civ.belief_id is not None:
                civ.beliefs_held[civ.belief_id] = 1.0

    # -- deriva y divergencia --------------------------------------------------

    def _drift_languages(self, state: SimState) -> None:
        for lang in state.languages.values():
            rng = state.rng.fork(salt=f"lang_drift:{lang.id}:{state.year}")
            lang.vocabulary_core = drift_vocabulary(lang.vocabulary_core, rng, self.language_drift_rate_pct)

            if lang.has_diverged or not lang.origin_vocabulary:
                continue
            distance = hamming_distance_bits(lang.vocabulary_core, lang.origin_vocabulary)
            if distance > LANGUAGE_DIVERGENCE_THRESHOLD:
                lang.has_diverged = True
                self.bus.emit(Event(
                    type=EventType.LANGUAGE_DIVERGED,
                    year=state.year,
                    description=f"Idioma-{lang.id} diverge de su forma original ({distance} bits)",
                    data={"language_id": lang.id, "hamming_distance": distance},
                ))

    # -- convergencia por contacto ----------------------------------------------

    def _contact_convergence(self, state: SimState) -> None:
        living = state.living_civilizations()
        for i, civ_a in enumerate(living):
            lang_a = state.languages.get(civ_a.language_id)
            if lang_a is None or not lang_a.vocabulary_core:
                continue
            for civ_b in living[i + 1:]:
                lang_b = state.languages.get(civ_b.language_id)
                if lang_b is None or not lang_b.vocabulary_core or lang_b.id == lang_a.id:
                    continue
                if not civs_in_contact(civ_a, civ_b):
                    continue

                # Poder blando: la civ con mas cultural_output empuja la
                # convergencia (la otra la imita mas de lo que la imitan
                # a ella) -- antes la tasa era plana en ambas direcciones.
                output_diff = _avg_cultural_output(civ_a) - _avg_cultural_output(civ_b)
                rate_a = self.contact_borrow_rate_pct * max(0.2, 1.0 - output_diff * SOFT_POWER_BORROW_SCALE)
                rate_b = self.contact_borrow_rate_pct * max(0.2, 1.0 + output_diff * SOFT_POWER_BORROW_SCALE)
                # shared_worlds (m21): un mundo cohesivo acelera el préstamo
                # de quien participa; uno fragmentado lo frena.
                rate_a *= shared_worlds_borrow_multiplier(
                    getattr(state, "shared_worlds", {}), civ_a.id)
                rate_b *= shared_worlds_borrow_multiplier(
                    getattr(state, "shared_worlds", {}), civ_b.id)
                # Cat. 80: la topología de cada red modula su propio préstamo.
                rate_a *= network_borrow_multiplier(civ_a.network_topology)
                rate_b *= network_borrow_multiplier(civ_b.network_topology)
                # T0.4: el ciclo de moda propio acelera o frena la adopción.
                rate_a *= fashion_modifier(getattr(civ_a, "fashion_cycles", {}))
                rate_b *= fashion_modifier(getattr(civ_b, "fashion_cycles", {}))

                rng = state.rng.fork(salt=f"lang_contact:{lang_a.id}:{lang_b.id}:{state.year}")
                lang_a.vocabulary_core = borrow_vocabulary(
                    lang_a.vocabulary_core, lang_b.vocabulary_core, rng, rate_a
                )
                lang_b.vocabulary_core = borrow_vocabulary(
                    lang_b.vocabulary_core, lang_a.vocabulary_core, rng, rate_b
                )

                if abs(output_diff) > CULTURAL_CONVERSION_MIN_GAP:
                    if output_diff > 0:
                        civ_b.culture_value += output_diff * CULTURAL_CONVERSION_RATE
                    else:
                        civ_a.culture_value += (-output_diff) * CULTURAL_CONVERSION_RATE

                pair_key = (min(lang_a.id, lang_b.id), max(lang_a.id, lang_b.id))
                if pair_key in self._converged_pairs:
                    continue
                distance = hamming_distance_bits(lang_a.vocabulary_core, lang_b.vocabulary_core)
                if distance < LANGUAGE_CONVERGENCE_THRESHOLD:
                    self._converged_pairs.add(pair_key)
                    self.bus.emit(Event(
                        type=EventType.LANGUAGE_CONVERGED,
                        year=state.year,
                        description=(
                            f"Idioma-{lang_a.id} e Idioma-{lang_b.id} convergen "
                            f"por contacto sostenido ({distance} bits)"
                        ),
                        data={"language_a": lang_a.id, "language_b": lang_b.id, "hamming_distance": distance},
                    ))

    # -- cisma religioso (probabilidad continua, ver core/culture.py) --------

    def _maybe_schism(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            parent_belief = state.beliefs.get(civ.belief_id)
            if parent_belief is None:
                continue
            p = schism_probability(civ.stability, civ.rights_index, civ.gini)
            # Estrato 11 (core/memory_engine.py): los MITOS de la civ —
            # traumas sacralizados por retransmision — son materia prima
            # de cisma: cada relato sagrado es una interpretacion posible
            # del mundo, y las interpretaciones compiten. La presion sube
            # con la cantidad de mitos y con lo sagrada que es la sociedad.
            from core.memory_engine import myth_count_pressure, sacredness
            archive = state.memory_archives.get(civ.id)
            myth_boost = 1.0 + (myth_count_pressure(archive) if archive else 0.0)
            sacred_amp = 0.8 + sacredness(civ, state.beliefs) * 0.4
            p *= myth_boost * sacred_amp
            if not state.rng.chance(min(0.5, p)):
                continue

            rng = state.rng.fork(salt=f"schism:{civ.id}:{state.year}")
            # La mayoria de los cismas son ramas/denominaciones del mismo
            # nucleo de creencia; una minoria son movimientos radicalmente
            # nuevos (kind distinto por completo).
            new_kind = parent_belief.kind if rng.chance(0.7) else rng.choice(BELIEF_KINDS)
            new_belief = Belief(
                id=state.next_id("belief"),
                kind=new_kind,
                deities=max(0, parent_belief.deities + rng.randint(-1, 1)),
                core_value=parent_belief.core_value,
                parent_id=parent_belief.id,
            )
            state.beliefs[new_belief.id] = new_belief

            split_fraction = rng.uniform(0.1, 0.35)
            existing = civ.beliefs_held.get(parent_belief.id, 1.0)
            civ.beliefs_held[parent_belief.id] = max(0.0, existing - split_fraction)
            civ.beliefs_held[new_belief.id] = split_fraction

            self.bus.emit(Event(
                type=EventType.SCHISM_RELIGIOUS,
                year=state.year,
                description=(
                    f"{civ.name}: cisma religioso -- nueva rama '{new_kind}' "
                    f"se separa de creencia-{parent_belief.id} ({split_fraction*100:.0f}% de la poblacion)"
                ),
                data={"civ_id": civ.id, "parent_belief_id": parent_belief.id,
                      "new_belief_id": new_belief.id, "fraction": split_fraction},
            ))

    # -- movimientos artisticos --------------------------------------------------

    def _maybe_art_movement(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if not state.rng.chance(self.art_movement_chance * max(0.2, civ.culture_value * 3.0)):
                continue
            mod = aesthetic_modifier(getattr(civ, "aesthetic_judgments", {}))
            r = state.rng.fork(salt=f"artkind:{civ.id}:{state.year}")
            kind = r.weighted_choice(
                ART_MOVEMENT_KINDS,
                [mod if k == "vanguardismo" else 1.0 for k in ART_MOVEMENT_KINDS])
            self.bus.emit(Event(
                type=EventType.ART_MOVEMENT_EMERGED,
                year=state.year,
                description=f"{civ.name}: movimiento artistico '{kind}' emerge",
                data={"civ_id": civ.id, "kind": kind},
            ))

    # -- salida cultural real -----------------------------------------------------

    def _update_cultural_output(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            civ.cultural_output = compute_cultural_output(civ)
            weighted = play_culture_output_weights(
                civ.cultural_output,
                getattr(civ, "play_practices", {}) or {},
            )
            weighted["arte"] *= architectural_modifier(
                getattr(civ, "architectural_styles", {}))
            weighted["deporte"] *= sport_modifier(
                getattr(civ, "sport_practices", {}))
            avg_output = sum(weighted.values()) / len(weighted)
            civ.culture_value += (avg_output * CULTURAL_OUTPUT_BONUS_RATE
                                  * experience_culture_multiplier(
                                      getattr(civ, "experience_economy", {})))

    # -- topologia de red (cat. 80) -----------------------------------------------

    def _update_network_topology(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            agentes = [a for a in state.agents.values()
                       if a.alive and a.species_id == civ.species_id]
            targets = network_topology_targets(agentes, state.year)
            civ.network_topology = update_network_topology(
                civ.network_topology, targets)

    # -- Estrato 21: ecologia de creencias (core/belief_engine.py) -----------------

    def _barchive(self, state: SimState, civ_id: int) -> BeliefArchive:
        arch = state.belief_archives.get(civ_id)
        if arch is None:
            arch = BeliefArchive(civ_id=civ_id)
            state.belief_archives[civ_id] = arch
        else:
            for f_name, f_def in BeliefArchive.__dataclass_fields__.items():
                if not hasattr(arch, f_name):
                    setattr(arch, f_name, f_def.default)
        return arch

    def _belief_dynamics(self, state: SimState) -> None:
        """Cinco procesos continuos por ciclo, todo derivado del contexto:
        difusion por contacto, secularizacion, fundamentalismo, sincretismo
        y deteccion de religion civil. El sorteo decide en cada paso — la
        presion nunca es un interruptor."""
        living = state.living_civilizations()

        # 1) difusion: las creencias viajan por contacto sostenido, en
        # ambas direcciones; el odio cierra la puerta (grievance)
        for i, civ_a in enumerate(living):
            for civ_b in living[i + 1:]:
                if not civs_in_contact(civ_a, civ_b):
                    continue
                for emisor, receptor in ((civ_a, civ_b), (civ_b, civ_a)):
                    griev = grievance_from_memory(receptor, emisor.id, state.year)
                    # Tradición/institución (semiosis V2): un patrón persistente
                    # resiste el cambio y aumenta el agravio al emisor.
                    if getattr(receptor, "_tradicion", False):
                        griev = min(1.0, griev + 0.05)
                    if getattr(receptor, "_institucionalizado", False):
                        griev = min(1.0, griev + 0.03)
                    rng = state.rng.fork(salt=f"diffuse:{emisor.id}:{receptor.id}:{state.year}")
                    # Semiosis V2: la copia imperfecta del patrón cultural
                    # reduce el agravio y por eso abre la difusión.
                    from core.semiosis import pattern, transmit, innovation
                    _pat = pattern({"griev": griev}, "contacto")
                    _copia, _rep = transmit(_pat, rng,
                                           salt=f"copy:{emisor.id}:{receptor.id}:{state.year}")
                    if _rep["cambios"]:
                        griev = max(0.0, griev - 0.05)
                    if innovation(_copia, _pat)["emerged"]:
                        _arch = self._barchive(state, receptor.id)
                        _arch.innovaciones = getattr(_arch, "innovaciones", 0) + 1
                    transfers = apply_diffusion(emisor, receptor, state.beliefs,
                                                state.year, griev, rng)
                    if transfers:
                        arch_r = self._barchive(state, receptor.id)
                        arch_e = self._barchive(state, emisor.id)
                        arch_r.conversions_in += len(transfers)
                        arch_e.conversions_out += len(transfers)
                        self.bus.emit(Event(
                            type=EventType.BELIEF_DIFFUSED, year=state.year,
                            description=(
                                f"{receptor.name}: la fe de {emisor.name} entra "
                                f"({len(transfers)} creencia(s))"
                            ),
                            data={"from_civ": emisor.id, "to_civ": receptor.id,
                                  "beliefs": [b for b, _ in transfers]},
                        ))

        # 2-5) procesos internos por civ
        for civ in living:
            archive = state.memory_archives.get(civ.id)
            barch = self._barchive(state, civ.id)
            # Semiosis V2: tradición e institución se estabilizan por qsd.
            from core.semiosis import pattern, persistence, institution
            _pat = pattern({"copias": barch.conversions_in}, "creencia")
            civ._tradicion = persistence(_pat, max(1, state.year // 1_000_000))["emerged"]
            civ._institucionalizado = institution(
                _pat, getattr(civ, "cohesion", 0.5))["emerged"]

            # secularizacion: la fe sin mitos vivos se diluye
            lost = apply_secularization(civ, archive, state.beliefs)
            if lost:
                barch.secularization_events += 1
                barch.beliefs_lost += len(lost)
                self.bus.emit(Event(
                    type=EventType.SECULARIZATION_ADVANCED, year=state.year,
                    description=(
                        f"{civ.name}: la fe se diluye ({len(lost)} creencia(s) "
                        f"extinguida(s) localmente)"
                    ),
                    data={"civ_id": civ.id, "lost": lost},
                ))

            # fundamentalismo: presion continua; el sorteo entra, la calma sale
            p = fundamentalism_pressure(civ, state.beliefs, archive)
            barch.fundamentalism_peak = max(barch.fundamentalism_peak, p)
            rng = state.rng.fork(salt=f"fundam:{civ.id}:{state.year}")
            if p >= 0.5 and rng.chance(p):
                entered = not barch.fundamentalist_now
                barch.fundamentalist_now = True
                apply_fundamentalism(civ, state.beliefs, archive, rng)
                if entered:
                    self.bus.emit(Event(
                        type=EventType.FUNDAMENTALISM_ROSE, year=state.year,
                        description=(
                            f"{civ.name}: la fe se CONCENTRA en la creencia "
                            f"dominante (presion={p:.2f}) — régimen fundamentalista"
                        ),
                        data={"civ_id": civ.id, "pressure": round(p, 3)},
                    ))
            elif p < 0.3:
                if barch.fundamentalist_now:
                    self.bus.emit(Event(
                        type=EventType.FUNDAMENTALISM_ROSE, year=state.year,
                        description=f"{civ.name}: el régimen fundamentalista cede",
                        data={"civ_id": civ.id, "pressure": round(p, 3), "ended": True},
                    ))
                barch.fundamentalist_now = False

            # sincretismo: mitos ajenos adoptados que circularon se funden
            for memory in syncretism_candidates(civ, archive):
                pressure = min(0.8, memory.metadata.get("retellings", 0) * 0.03)
                rng = state.rng.fork(salt=f"syncret:{civ.id}:{memory.year}:{state.year}")
                if not rng.chance(pressure):
                    continue
                new_belief = form_syncretism(civ, memory, state.beliefs, state)
                if new_belief is None:
                    continue
                barch.syncretisms += 1
                self.bus.emit(Event(
                    type=EventType.SYNCRETISM_FORMED, year=state.year,
                    description=(
                        f"{civ.name}: el relato heredado de la civ muerta "
                        f"{memory.metadata.get('inherited_from')} se funde con la "
                        f"creencia dominante -> '{new_belief.kind}'"
                    ),
                    data={"civ_id": civ.id, "new_belief_id": new_belief.id,
                          "source_civ": memory.metadata.get("inherited_from")},
                ))
                break  # una fusion por ciclo: el sincretismo es lento

            # nuevos movimientos: del vacío religioso y el estrés social
            # nace la predicación — el ciclo que el brazo C mostró abierto
            nm = new_movement_pressure(civ, state.beliefs)
            rng = state.rng.fork(salt=f"newrel:{civ.id}:{state.year}")
            if nm > 0.15 and rng.chance(nm):
                belief = form_new_movement(civ, state.beliefs, state, BELIEF_KINDS)
                self.bus.emit(Event(
                    type=EventType.NEW_RELIGION_EMERGED, year=state.year,
                    description=(
                        f"{civ.name}: del vacío religioso nace un movimiento "
                        f"nuevo — '{belief.kind}' (sin padre, predicación desde cero)"
                    ),
                    data={"civ_id": civ.id, "belief_id": belief.id,
                          "kind": belief.kind, "pressure": round(nm, 3)},
                ))

            # religion civil: deteccion del culto sin dios
            if barch.civil_religion_year is None and civil_religion_detected(
                    civ, state.beliefs, archive):
                barch.civil_religion_year = state.year
                self.bus.emit(Event(
                    type=EventType.CIVIL_RELIGION, year=state.year,
                    description=(
                        f"{civ.name}: la creencia agoto sus deidades pero la "
                        f"sociedad sigue sagrada — RELIGION CIVIL (culto sin dios)"
                    ),
                    data={"civ_id": civ.id, "belief_id": civ.belief_id},
                ))
