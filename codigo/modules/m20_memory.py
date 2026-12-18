"""
Modulo 20: Memoria — popular, oficial, mito.

Categoria 31 del documento de preguntas. El EventBus hoy esta medio
muerto: AGENT_MEMORY / AGENT_RELATIONSHIP / AGENT_LEARNED estan en el
enum desde el inicio y NADIE los emitia. Este modulo es su emisor, y a
la vez el consumidor que convierte el flujo crudo de eventos en las tres
capas de memoria de cada civilizacion (ver core/memory_engine.py).

Formacion (reactiva, via EventBus.on — el mecanismo que m17 ya usaba
para crisis internas; aca se cubren las que faltaban): guerras, batallas,
hambrunas, epidemias, extinciones masivas, desastres, nacimiento y
colapso de civilizaciones, figuras historicas. m17 sigue creando las de
crisis internas (guerra civil, revolucion, crisis economica, hitos
Kardashev, paz); este modulo las ENRIQUECE (huella, retransmision,
distorsion) y agrega el resto. Sin duplicar: los tipos de evento que
atiende m17 no se repiten aca.

Dinamica (proactiva, por tick): retransmision oral con deriva de huella,
institucionalizacion (memoria oficial + monumento), mitificacion (trauma x
retransmisiones x sacredness), transferencia generacional con perdida,
preservacion digital, archivo vivo que recupera recuerdos olvidados, y
divergencia oficial vs popular que m12 (tension social) y m17 (historia
reescrita) consumen.

Todo qsd: umbrales derivados del contexto de cada civ, probabilidades
continuas (espiritu "ambas cosas" de core/culture.py), mismo rng
determinista con forks por (civ, memoria, año).
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType, Memory, MemoryType
from core.memory_engine import (
    MemoryArchive, ensure_fingerprint, retell, salience, institutional_threshold,
    infrastructure_present, institutionalize, myth_pressure, sacralize,
    apply_generational_transfer, apply_digital_preservation, digital_preservation_factor,
    archive_recovery, official_popular_divergence, distortion_rate,
    grievance_from_memory, collective_identity_pressure,
    excavation_capacity, excavation_pressure, excavate,
    destruction_pressure, destroy_monument, monument_sacredness,
)
from core.history import COLLECTIVE_MEMORY_MAX
from modules.base import Module

RETRANSMISSION_CHECK_YEARS = 20_000
INSTITUTIONALIZE_CHECK_YEARS = 20_000
MYTH_CHECK_YEARS = 20_000
GENERATIONAL_CHECK_YEARS = 50_000
ARCHIVE_CHECK_YEARS = 50_000
PRUNE_CHECK_YEARS = 100_000

# Deriva por recuento: oral distorsiona rapido, el canal oficial casi no,
# digital nada (lo maneja retell()). Tasas en % por byte, mismo orden que
# drift_vocabulary de los idiomas.
ORAL_DRIFT_PCT = 0.20
OFFICIAL_DRIFT_PCT = 0.02

# Memorias con saliencia por debajo de esto no circulan: nadie las cuenta.
RETELL_SALIENCE_FLOOR = 0.15


class MemoryModule(Module):
    def setup(self, state: SimState) -> None:
        self._state = state  # los callbacks de EventBus solo reciben el Event

        # -- formacion desde el bus (revive los eventos huerfanos) --
        self.bus.on(EventType.WAR_DECLARED, self._on_war_declared)
        self.bus.on(EventType.BATTLE, self._on_battle)
        self.bus.on(EventType.BATTLE, self._on_battle_destruction)
        self.bus.on(EventType.FAMINE, self._on_collective_trauma)
        self.bus.on(EventType.EPIDEMIC, self._on_collective_trauma)
        self.bus.on(EventType.NATURAL_DISASTER, self._on_collective_trauma)
        self.bus.on(EventType.MASS_EXTINCTION, self._on_collective_trauma)
        self.bus.on(EventType.CIVILIZATION_BORN, self._on_civ_born)
        self.bus.on(EventType.CIVILIZATION_COLLAPSED, self._on_civ_collapsed)
        self.bus.on(EventType.FIGURE_EMERGED, self._on_figure)

        self.myth_formation_chance = self.config.tuned.get("myth_formation_chance", 0.10)
        self.ready = True

    # -- archivos por civ ------------------------------------------------

    def _archive(self, state: SimState, civ_id: int) -> MemoryArchive:
        arch = state.memory_archives.get(civ_id)
        if arch is None:
            arch = MemoryArchive(civ_id=civ_id)
            state.memory_archives[civ_id] = arch
        else:
            # migracion defensiva: checkpoints pickleados antes de que un
            # campo existiera quedan completados con su default
            for f_name, f_def in MemoryArchive.__dataclass_fields__.items():
                if not hasattr(arch, f_name):
                    setattr(arch, f_name, f_def.default)
        return arch

    def _form_memory(self, state: SimState, civ, mtype: MemoryType, year: int,
                     description: str, intensity: float, metadata: dict | None = None) -> Memory:
        """Nace una memoria colectiva: con huella de contenido y marcada
        digital si la civ ya digitalizo cuando ocurrio."""
        memory = Memory(type=mtype, year=year, description=description, intensity=intensity)
        memory.metadata.update(metadata or {})
        ensure_fingerprint(memory, state.rng.fork(salt=f"mem_fp:{civ.id}:{year}:{description[:40]}"))
        archive = self._archive(state, civ.id)
        if archive.digitalized_year is not None and year >= archive.digitalized_year:
            memory.metadata["born_digital"] = True
        civ.collective_memory.append(memory)
        # el evento huerfano del enum por fin tiene emisor
        self.bus.emit(Event(
            type=EventType.AGENT_MEMORY,
            year=year,
            description=f"[memoria] {civ.name}: {description[:80]}",
            data={"civ_id": civ.id, "memory_type": mtype.value, "intensity": round(intensity, 3)},
        ))
        return memory

    # -- formacion reactiva -------------------------------------------------

    def _on_war_declared(self, event: Event) -> None:
        state = self._state
        defender = state.civilizations.get(event.data.get("defender"))
        attacker = state.civilizations.get(event.data.get("attacker"))
        if defender is not None:
            disadvantage = 0.0
            if attacker is not None and attacker.military_strength > 0:
                disadvantage = min(1.0, attacker.military_strength / max(0.1, defender.military_strength) - 1.0)
            intensity = min(1.0, 0.55 + 0.3 * max(0.0, disadvantage))
            self._form_memory(state, defender, MemoryType.TRAUMA, event.year,
                              f"Invasion de {attacker.name if attacker else 'un enemigo'}",
                              intensity, {"against_civ": attacker.id if attacker else None})
        if attacker is not None:
            self._form_memory(state, attacker, MemoryType.TRIUMPH, event.year,
                              f"Marcha sobre {defender.name if defender else 'el enemigo'}",
                              0.5, {"against_civ": defender.id if defender else None})

    def _on_battle(self, event: Event) -> None:
        state = self._state
        for key in ("attacker", "defender"):
            civ = state.civilizations.get(event.data.get(key))
            if civ is not None:
                self._form_memory(state, civ, MemoryType.TRAUMA, event.year,
                                  f"Batalla: {event.description[:60]}",
                                  0.45, {"against_civ": event.data.get("defender" if key == "attacker" else "attacker")})

    def _on_collective_trauma(self, event: Event) -> None:
        state = self._state
        civ_id = event.data.get("civ_id")
        civ = state.civilizations.get(civ_id) if civ_id else None
        if civ is not None:
            self._form_memory(state, civ, MemoryType.TRAUMA, event.year,
                              event.description[:90], 0.6)

    def _on_civ_born(self, event: Event) -> None:
        civ = self._state.civilizations.get(event.data.get("civ_id"))
        if civ is not None:
            self._form_memory(self._state, civ, MemoryType.TRIUMPH, event.year,
                              f"Fundacion de {civ.name}", 0.8, {"foundation": True})

    def _on_civ_collapsed(self, event: Event) -> None:
        civ = self._state.civilizations.get(event.data.get("civ_id"))
        if civ is not None:
            self._form_memory(self._state, civ, MemoryType.TRAUMA, event.year,
                              f"Colapso de {civ.name}: {civ.collapse_reason or 'causa desconocida'}",
                              0.9, {"collapse": True})

    def _on_figure(self, event: Event) -> None:
        civ = self._state.civilizations.get(event.data.get("civ_id"))
        if civ is not None:
            self._form_memory(self._state, civ, MemoryType.SOCIAL, event.year,
                              f"Figura historica: {event.description[:70]}", 0.5)

    def _on_battle_destruction(self, event: Event) -> None:
        """La guerra tambien se hace contra la memoria del otro: el templo
        se quema porque duele. Presion continua derivada del odio
        acumulado (grievance distorsionado) y de lo sagrado del atacante.
        Si cae un monumento, el atacante FORMA memoria del acto — el
        vandalismo es memorable — y el registro oficial del defensor
        pierde su soporte material (salvo canon digital: los bits no
        arden). Lo destruido no se excava: la arqueologia tambien pierde."""
        state = self._state
        defender = state.civilizations.get(event.data.get("defender"))
        attacker = state.civilizations.get(event.data.get("attacker"))
        if defender is None or attacker is None:
            return
        archive = self._archive(state, defender.id)
        grievance = grievance_from_memory(attacker, defender.id, event.year)
        pressure = destruction_pressure(attacker, archive, state.beliefs, grievance)
        if pressure <= 0.0:
            return
        rng = state.rng.fork(salt=f"destroy:{attacker.id}:{defender.id}:{event.year}:{event.description[:24]}")
        if not rng.chance(pressure):
            return
        # que se destruye: lo que mas duele — saliencia de fundacion x
        # sacredness del kind (templos antes que estelas comemorativas)
        weights = [m.salience_at_foundation * monument_sacredness(m)
                   for m in archive.monuments]
        monument = rng.weighted_choice(archive.monuments, weights)
        desprotegio = destroy_monument(monument, archive, defender, event.year)
        self._form_memory(state, attacker, MemoryType.TRIUMPH, event.year,
                          f"Destruccion del {monument.kind} de {defender.name}",
                          0.65, {"against_civ": defender.id, "desecration": True,
                                 "monument_kind": monument.kind})
        self.bus.emit(Event(
            type=EventType.AGENT_MEMORY,
            year=event.year,
            description=(
                f"[destruccion] {attacker.name} destruye el {monument.kind} de "
                f"{defender.name} ({'memoria oficial desprotegida' if desprotegio else 'canon digital resiste'})"
            ),
            data={"civ_id": attacker.id, "kind": "monument_destroyed",
                  "defender_id": defender.id, "monument_kind": monument.kind,
                  "official_unprotected": desprotegio},
        ))

    # -- dinamica proactiva ------------------------------------------------

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % RETRANSMISSION_CHECK_YEARS == 0:
            self._retransmit(state)
        if state.year > 0 and state.year % GENERATIONAL_CHECK_YEARS == 0:
            self._generational_transfer(state)
        if state.year > 0 and state.year % INSTITUTIONALIZE_CHECK_YEARS == 0:
            self._institutionalize(state)
        if state.year > 0 and state.year % MYTH_CHECK_YEARS == 0:
            self._mitos(state)
        if state.year > 0 and state.year % ARCHIVE_CHECK_YEARS == 0:
            self._archive_and_digital(state)
        if state.year > 0 and state.year % PRUNE_CHECK_YEARS == 0:
            self._prune(state)

    def _retransmit(self, state: SimState) -> None:
        """Las memorias que siguen vivas se cuentan. Cada recuento deriva
        la huella (core/memory_engine.retell) — la distorsion NO es un bug,
        ES el mecanismo: dos civs que vivieron lo mismo terminan
        recordandolo distinto."""
        for civ in state.living_civilizations():
            archive = self._archive(state, civ.id)
            # cuanta gente circula por el recuerdo: cultura y poblacion
            circulation = 1.0 + civ.culture_value * 2.0 + min(2.0, civ.population / 500_000.0)
            for memory in civ.collective_memory:
                if memory.metadata.get("institutionalized"):
                    continue  # la oficial no se retransmite por el canal oral
                sal = salience(memory, civ, state.year)
                if sal < RETELL_SALIENCE_FLOOR:
                    continue
                retells = max(1, int(circulation))
                rng = state.rng.fork(salt=f"retell:{civ.id}:{memory.year}:{memory.description[:24]}:{state.year}")
                for _ in range(retells):
                    before = memory.metadata.get("fingerprint")
                    dist = retell(memory, rng, ORAL_DRIFT_PCT)
                    if dist:
                        archive.total_retellings += 1
                        archive.distortion_events += 1

    def _generational_transfer(self, state: SimState) -> None:
        """Lo que no se fijo en institucion ni en mito se degrada al pasar
        de boca en boca entre generaciones (core/memory_engine)."""
        for civ in state.living_civilizations():
            alive = []
            for memory in civ.collective_memory:
                if apply_generational_transfer(memory, civ, state.year):
                    alive.append(memory)
            civ.collective_memory = alive

    def _institutionalize(self, state: SimState) -> None:
        """Memoria de saliencia alta + infraestructura -> memoria oficial
        congelada + monumento que la materializa en el espacio."""
        for civ in state.living_civilizations():
            archive = self._archive(state, civ.id)
            threshold = institutional_threshold(civ)
            if not infrastructure_present(civ):
                continue
            for memory in civ.collective_memory:
                if memory.metadata.get("institutionalized"):
                    continue
                sal = salience(memory, civ, state.year)
                if sal < threshold:
                    continue
                rng = state.rng.fork(salt=f"instit:{civ.id}:{memory.year}:{memory.description[:24]}")
                monument = institutionalize(memory, civ, archive, state.year, rng)
                self.bus.emit(Event(
                    type=EventType.AGENT_MEMORY,
                    year=state.year,
                    description=(
                        f"[oficial] {civ.name}: '{monument.kind}' fija la memoria "
                        f"de {memory.year} (saliencia={sal:.2f})"
                    ),
                    data={"civ_id": civ.id, "kind": "institutionalized",
                          "monument": monument.kind, "salience": round(sal, 3)},
                ))

    def _mitos(self, state: SimState) -> None:
        """mito = trauma x retransmisiones x sacredness. La presion es
        continua: no se fija nada, cada chequeo sortea con probabilidad
        proporcional (mismo espiritu 'ambas cosas' del cisma religioso).
        Un mundo sin mitos es un resultado valido: se reporta, no se fuerza."""
        for civ in state.living_civilizations():
            archive = self._archive(state, civ.id)
            for memory in civ.collective_memory:
                if memory.metadata.get("sacralized"):
                    continue
                pressure = myth_pressure(memory, civ, state.beliefs)
                if pressure <= 0.0:
                    continue
                rng = state.rng.fork(salt=f"myth:{civ.id}:{memory.year}:{memory.description[:24]}:{state.year}")
                if rng.chance(pressure * self.myth_formation_chance * 10.0):
                    frame = sacralize(memory, civ, state.beliefs, state.year)
                    archive.myths.append(memory)
                    archive.myths_formed += 1
                    self.bus.emit(Event(
                        type=EventType.AGENT_RELATIONSHIP,
                        year=state.year,
                        description=(
                            f"[mito] {civ.name}: un trauma de {memory.year} se vuelve "
                            f"relato sagrado ({frame}, {memory.metadata.get('retellings', 0)} retransmisiones)"
                        ),
                        data={"civ_id": civ.id, "kind": "myth_formed", "frame": frame,
                              "retellings": memory.metadata.get("retellings", 0)},
                    ))

    def _archive_and_digital(self, state: SimState) -> None:
        """Digital: cuando la civ digitaliza, las nuevas memorias nacen
        preservadas (huella estable). Archivo vivo: literacy alta recupera
        recuerdos olvidados. Divergencia oficial/popular alimenta m12/m17."""
        for civ in state.living_civilizations():
            archive = self._archive(state, civ.id)
            if archive.digitalized_year is None and digital_preservation_factor(civ) > 0.5:
                archive.digitalized_year = state.year
                self.bus.emit(Event(
                    type=EventType.AGENT_LEARNED,
                    year=state.year,
                    description=f"[digital] {civ.name}: la memoria colectiva pasa a preservacion digital",
                    data={"civ_id": civ.id, "kind": "digitalized"},
                ))
            for memory in civ.collective_memory:
                apply_digital_preservation(memory, civ)
            recovered = archive_recovery(civ, archive, state.year)
            if recovered:
                self.bus.emit(Event(
                    type=EventType.AGENT_LEARNED,
                    year=state.year,
                    description=f"[archivo] {civ.name}: {recovered} recuerdo(s) rescatado(s) del olvido",
                    data={"civ_id": civ.id, "kind": "archive_recovery", "count": recovered},
                ))
            divergence = official_popular_divergence(archive, civ, state.year)
            archive.divergence_peak = max(archive.divergence_peak, divergence)
            if divergence > 0.35 and not archive.divergence_flagged:
                archive.divergence_flagged = True
                self.bus.emit(Event(
                    type=EventType.MEMORY_DIVERGENCE,
                    year=state.year,
                    description=(
                        f"[divergencia] {civ.name}: lo que el Estado recuerda y lo que "
                        f"la gente recuerda ya no coinciden ({divergence:.2f})"
                    ),
                    data={"civ_id": civ.id, "kind": "official_popular_divergence",
                          "divergence": round(divergence, 3)},
                ))
            elif divergence <= 0.20:
                archive.divergence_flagged = False  # puede re-abrirse: la memoria es dinamica
            # ruinas y mitos ajenos: el pasado de las civs muertas del mismo
            # planeta es material de memoria para las vivas (mismo ciclo)
            self._archaeology(state, civ, archive)

    def _archaeology(self, state: SimState, civ, archive: MemoryArchive) -> None:
        """Una civ viva con capacidad (letrada, instituida, tecnificada)
        excava las ruinas de las civs MUERTAS de su planeta: el registro
        material del muerto (monumentos, lo que escribio) sobrevive al
        colapso. Lo que rescata entra a su memoria popular traducido y
        distorsionado, y si el origen era sagrado, como mito adoptado.
        El pasado ajeno se vuelve materia prima del mito propio: de ahi
        en adelante circula, se fija o se mitifica por los caminos
        normales del motor. Sin capacidad no hay excavacion: una tribu
        sin escritura no lee estelas."""
        if excavation_capacity(civ) <= 0.0:
            return
        for dead in state.civilizations.values():
            if dead.extinct_year is None or dead.id == civ.id:
                continue
            if dead.planet != civ.planet:
                continue
            dead_archive = state.memory_archives.get(dead.id)
            eternal = (getattr(state, "eternal_archives", {}) or {}).get(dead.id)
            # Fase C (IX): un archivo eterno tambien es excavable aunque no
            # quede monumento material: la memoria sobrevivio como informacion.
            if dead_archive is not None and dead_archive.monuments:
                pressure = excavation_pressure(civ, dead_archive, dead, state.year, state.beliefs)
            elif eternal is not None:
                transmission = float((civ.reflex_capacities or {}).get("transmission", 0.0))
                pressure = 0.15 + 0.25 * transmission
            else:
                continue
            if pressure <= 0.0:
                continue
            rng = state.rng.fork(salt=f"excav:{civ.id}:{dead.id}:{state.year}")
            if not rng.chance(pressure):
                continue
            # candidatas: lo que el muerto materializo (oficiales + mitos).
            # peso: intensidad x (1.5 si sacralizada) — lo sagrado resalta
            # del paisaje de ruinas; el resto del corpus popular se perdio
            # con la gente que lo contaba. Dedup por identidad: una memoria
            # puede ser oficial Y mito a la vez, pero se excava una vez.
            if dead_archive is not None and dead_archive.monuments:
                candidates = list({id(m): m for m in dead_archive.official + dead_archive.myths}.values())
            else:
                candidates = list({id(m): m for m in eternal.get("memories", [])}.values())
            if not candidates:
                continue
            budget = 1 + int(civ.culture_value * 2.0)  # curiosidad cultural = mas excavacion
            for _ in range(min(budget, len(candidates))):
                weights = [m.intensity * (1.5 if m.metadata.get("sacralized") else 1.0)
                           for m in candidates]
                chosen = rng.weighted_choice(candidates, weights)
                candidates.remove(chosen)
                memory = excavate(chosen, civ, dead, state.year, rng, state.beliefs)
                civ.collective_memory.append(memory)
                archive.excavated_count += 1
                if memory.metadata["excavation_kind"] == "myth_adopted":
                    archive.adopted_myths += 1
                self.bus.emit(Event(
                    type=EventType.AGENT_LEARNED,
                    year=state.year,
                    description=(
                        f"[arqueologia] {civ.name} excava las ruinas de {dead.name}: "
                        f"'{memory.description[:70]}' ({memory.metadata['excavation_kind']})"
                    ),
                    data={"civ_id": civ.id, "kind": "excavation",
                          "dead_civ_id": dead.id,
                          "excavation_kind": memory.metadata["excavation_kind"],
                          "original_year": memory.metadata["original_year"]},
                ))

    def _prune(self, state: SimState) -> None:
        """Poda por SALIENCIA, no por orden de llegada (m17 recortaba FIFO):
        una memoria vieja pero mitificada o de altisima carga sobrevive a
        otras mas recientes pero intrascendentes."""
        for civ in state.living_civilizations():
            if len(civ.collective_memory) <= COLLECTIVE_MEMORY_MAX:
                continue
            ranked = sorted(civ.collective_memory,
                            key=lambda m: salience(m, civ, state.year), reverse=True)
            kept = ranked[:COLLECTIVE_MEMORY_MAX]
            # las institucionalizadas/sacralizadas jamas se podan por saliencia baja
            protected = [m for m in civ.collective_memory
                         if (m.metadata.get("institutionalized") or m.metadata.get("sacralized"))
                         and m not in kept]
            civ.collective_memory = kept + protected

    # -- consultas para otros modulos ---------------------------------------
    # (implementacion en core/memory_engine.py como funciones libres: los
    # modulos consumen funciones puras sobre SimState, sin acoplarse a
    # este modulo — misma regla que el resto del motor)

    def grievance_from_memory(self, state: SimState, civ, target_civ_id: int) -> float:
        return grievance_from_memory(civ, target_civ_id, state.year)

    def collective_identity_pressure(self, state: SimState, civ) -> float:
        return collective_identity_pressure(civ, state.year)
