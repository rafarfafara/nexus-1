"""
Modulo 7: Economia — moneda, comercio, mercado, crisis.

Cada civilizacion decide POR SI MISMA si crear su propia moneda (no es
automatico): evalua su GDP, tecnologia y estabilidad, y si decide
hacerlo, negocia con otras civs en contacto si la aceptan (o si prefieren
comerciar en la moneda de la otra parte, o directamente trocar sin
moneda). El valor de una moneda no es fijo: se resuelve por reservas de
respaldo + reputacion + adopcion (core/economy.py:currency_value), y
puede colapsar (hiperinflacion) si el respaldo es insuficiente y la
civilizacion emisora esta inestable.

El mercado es un unico precio de equilibrio GLOBAL por recurso (no hay
order book por civilizacion — a la escala de esta simulacion, cientos de
civilizaciones y cientos de millones de años, un mercado walrasiano
simple es lo que se puede correr rapido).
"""

from __future__ import annotations

from core.state import SimState
from core.types import Event, EventType
from core.economy import (
    RESOURCES, Currency, TradeAgreement, MarketState,
    compute_market_price, currency_value, check_currency_collapse,
    trade_agreement_benefit,
)
from core.contact import civs_in_contact, contact_strength
from core.transport_engine import measure_flow
from core.emergence_readers import bias_modifiers
from core.game_theory import payoffs, perceived_payoffs, softmax_weights
from core.trade_network import (
    trade_network_targets, update_trade_network, trade_benefit_multiplier,
)
from core.cultural_fields import consumption_modifier
from core.diplomacy import reliability_at, STATUS_NEUTRAL
from modules.base import Module

MARKET_UPDATE_YEARS = 10_000
CURRENCY_DECISION_YEARS = 50_000
TRADE_CHECK_YEARS = 5_000

CURRENCY_CREATION_MIN_GDP = 50.0
CURRENCY_CREATION_MIN_TECH = 0.3

TRADE_SURPLUS_THRESHOLD = 2.0  # civ produce >2x lo que consume de un recurso -> puede exportar
MAX_TRADE_PAIRS_PER_CHECK = 400  # cota de rendimiento: no evaluar O(n^2) sin limite

RELIGIOUS_CONVERSION_CHECK_YEARS = 30_000
BELIEF_ATTRACTIVENESS = {
    "animismo": 0.3, "politeismo": 0.6, "monoteismo": 0.9,
    "ateismo": 0.5, "pantheismo": 0.4,
}


class EconomyModule(Module):
    def setup(self, state: SimState) -> None:
        self.currency_adoption_bias = self.config.tuned.get("currency_adoption_bias", 0.4)
        self.trade_range_multiplier = self.config.tuned.get("trade_range_multiplier", 1.0)
        self.market_price_volatility = self.config.tuned.get("market_price_volatility", 0.10)
        self.economic_crisis_gdp_drop_pct = self.config.tuned.get("economic_crisis_gdp_drop_pct", 30.0)
        self.ready = True

    def tick(self, state: SimState, dt_years: int) -> None:
        if state.year > 0 and state.year % MARKET_UPDATE_YEARS == 0:
            self._update_market(state)

        if state.year > 0 and state.year % CURRENCY_DECISION_YEARS == 0:
            self._maybe_create_currencies(state)
            self._check_currency_collapses(state)

        if state.year > 0 and state.year % TRADE_CHECK_YEARS == 0:
            self._process_trade(state)
            self._detect_economic_crises(state)

        if state.year > 0 and state.year % RELIGIOUS_CONVERSION_CHECK_YEARS == 0:
            self._maybe_religious_conversion(state)

    # -- mercado global ---------------------------------------------------

    def _update_market(self, state: SimState) -> None:
        civs = state.living_civilizations()
        if not civs:
            return

        for resource in RESOURCES:
            supply = sum(civ.treasury.get(resource, 0.0) for civ in civs)
            demand = sum(civ.population * 0.01 for civ in civs)  # demanda proxy uniforme
            target_price = compute_market_price(supply, demand, base_price=1.0)
            # behavioral_bias (m21): el anclaje colectivo hace que el precio
            # tard más en reflejar el nuevo equilibrio oferta/demanda.
            inercia = max(bias_modifiers(getattr(c, "behavioral_bias", {}), {})["price_inertia"]
                          for c in civs)
            prev = state.market.prices.get(resource, target_price)
            price = prev + (target_price - prev) / inercia
            state.market.prices[resource] = price
            state.market.global_supply[resource] = supply
            state.market.global_demand[resource] = demand
            history = state.market.price_history.setdefault(resource, [])
            history.append(price)
            if len(history) > 1000:
                history.pop(0)

    # -- moneda -------------------------------------------------------------

    def _maybe_create_currencies(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if civ.currency_id is not None:
                continue
            if civ.gdp < CURRENCY_CREATION_MIN_GDP or civ.tech_level < CURRENCY_CREATION_MIN_TECH:
                continue
            creation_chance = 0.05 * (1.0 + civ.stability) * (1.0 + self.currency_adoption_bias)
            if not state.rng.chance(min(0.5, creation_chance)):
                continue

            backing_type = "commodity" if civ.tech_level < 1.0 else ("energy" if civ.tech_level < 2.0 else "hybrid")
            currency = Currency(
                id=state.next_id("currency"),
                civ_id=civ.id,
                name=f"moneda-{civ.name}",
                year_created=state.year,
                backing_type=backing_type,
                backing_reserves={"energy": civ.treasury.get("energy", 0.0) * 0.3},
                total_supply=max(1000.0, civ.population * 0.1),
                accepted_by={civ.id},
            )
            state.currencies[currency.id] = currency
            civ.currency_id = currency.id
            self.bus.emit(Event(
                type=EventType.CURRENCY_CREATED,
                year=state.year,
                description=f"{civ.name} crea su moneda '{currency.name}' (respaldo: {backing_type})",
                data={"civ_id": civ.id, "currency_id": currency.id, "backing_type": backing_type},
            ))

    def _check_currency_collapses(self, state: SimState) -> None:
        for currency in state.currencies.values():
            if currency.collapse_year is not None:
                continue
            civ = state.civilizations.get(currency.civ_id)
            if civ is None:
                continue
            stability = civ.stability if not civ.collapsed else 0.0
            ledger_value = currency_value(
                currency, stability, len(state.civilizations), state.year,
                getattr(civ, "ledger_mode", ""),
            )
            if check_currency_collapse(currency, stability, state.year, state.rng,
                                       ledger_value):
                self.bus.emit(Event(
                    type=EventType.CURRENCY_COLLAPSED,
                    year=state.year,
                    description=f"Moneda '{currency.name}' colapsa: {currency.collapse_reason}",
                    data={"currency_id": currency.id, "civ_id": currency.civ_id},
                ))

    # -- comercio -------------------------------------------------------------

    def _process_trade(self, state: SimState) -> None:
        civs = state.living_civilizations()
        n = len(civs)
        if n < 2:
            return

        for civ in civs:
            acuerdos = [state.trade_agreements.get(i)
                        for i in civ.trade_agreement_ids]
            recursos = {ag.resource for ag in acuerdos if ag and ag.active}
            relaciones = [r for r in state.relationships.values()
                          if r.civ_a == civ.id or r.civ_b == civ.id]
            n_socios = sum(1 for r in relaciones if r.status != "enemy")
            n_tech = sum(len(r.tech_shared) for r in relaciones)
            civ.trade_network = update_trade_network(
                civ.trade_network,
                trade_network_targets(n_socios, len(recursos), n_tech, state.year))

        checked_pairs = 0
        for i in range(n):
            if checked_pairs >= MAX_TRADE_PAIRS_PER_CHECK:
                break
            for j in range(i + 1, n):
                if checked_pairs >= MAX_TRADE_PAIRS_PER_CHECK:
                    break
                checked_pairs += 1
                civ_a, civ_b = civs[i], civs[j]
                if not civs_in_contact(civ_a, civ_b):
                    continue
                self._evaluate_trade_pair(state, civ_a, civ_b)

    def _evaluate_trade_pair(self, state: SimState, civ_a, civ_b) -> None:
        rel = state.get_relationship(civ_a.id, civ_b.id)
        if rel.status == "enemy":
            return  # en guerra/enemistad no se comercia
        rel.last_contact_year = state.year

        # Existentes: evaluar ruptura
        for agreement_id in list(civ_a.trade_agreement_ids):
            agreement = state.trade_agreements.get(agreement_id)
            if agreement is None or not agreement.active:
                continue
            market_price = state.market.prices.get(agreement.resource, 1.0)
            benefit_a = trade_agreement_benefit(agreement, market_price, True)
            if benefit_a < -market_price * agreement.quantity_per_check * 0.5:
                if state.rng.chance(0.2):
                    agreement.active = False
                    agreement.breaches.append({"year": state.year, "reason": "beneficio negativo"})
                    self.bus.emit(Event(
                        type=EventType.TRADE_AGREEMENT_BROKEN,
                        year=state.year,
                        description=f"{civ_a.name} rompe acuerdo comercial con {civ_b.name}",
                        data={"civ_a": civ_a.id, "civ_b": civ_b.id, "resource": agreement.resource},
                    ))
                    rel.trust = max(0.0, rel.trust - 0.15)

        if rel.status == STATUS_NEUTRAL and len(civ_a.trade_agreement_ids) < 5:
            # T0.1: comerciar compite con incumplir. Lo que se compara no
            # es el beneficio real sino el percibido, segun cuanta confianza
            # quede en lo que civ_a sabe de civ_b.
            real = payoffs(
                war_value=0.1 * rel.war_count,
                trade_benefit=(rel.trust
                               * trade_benefit_multiplier(civ_a.trade_network)
                               * consumption_modifier(
                                   getattr(civ_a, "consumption_profile", {}))),
                alliance_value=0.0,
            )
            historical = {
                "war": rel.war_count * 0.1,
                "trade": rel.trust * 0.5,
                "alliance": 0.0,
                "defect": 0.05,
            }
            mem = state.civ_memories.get(civ_a.id)
            info = mem.known_civs.get(civ_b.id) if mem else None
            reliability = reliability_at(info, state.year) if info else 0.5
            perceived = perceived_payoffs(real, reliability, historical)
            weights = softmax_weights(perceived, 2.0)
            strength = contact_strength(civ_a, civ_b)
            if weights["trade"] * strength > weights["defect"]:
                self._negotiate_new_trade(state, civ_a, civ_b, rel, strength)

    def _negotiate_new_trade(self, state: SimState, civ_a, civ_b, rel,
                             strength: float = 1.0) -> None:
        for resource in RESOURCES:
            price = state.market.prices.get(resource, 1.0)
            per_capita_a = civ_a.treasury.get(resource, 0.0) / max(1, civ_a.population)
            per_capita_b = civ_b.treasury.get(resource, 0.0) / max(1, civ_b.population)

            if per_capita_a > per_capita_b * TRADE_SURPLUS_THRESHOLD:
                direction = "a_to_b"
            elif per_capita_b > per_capita_a * TRADE_SURPLUS_THRESHOLD:
                direction = "b_to_a"
            else:
                continue

            if not state.rng.chance(0.1):
                continue

            quantity = min(civ_a.treasury.get(resource, 0.0), civ_b.treasury.get(resource, 0.0)) * 0.05 + 1.0
            # Flujo de transporte medible: cobertura real + volumen acordado
            # escalan la cantidad efectiva del acuerdo.
            flow = measure_flow(strength, quantity, 0.0,
                                min(civ_a.population, civ_b.population))
            quantity *= (0.5 + flow)
            agreement = TradeAgreement(
                id=state.next_id("trade_agreement"),
                civ_a=civ_a.id, civ_b=civ_b.id,
                year_signed=state.year,
                resource=resource,
                quantity_per_check=quantity,
                price_per_unit=price,
                direction=direction,
            )
            state.trade_agreements[agreement.id] = agreement
            civ_a.trade_agreement_ids.append(agreement.id)
            civ_b.trade_agreement_ids.append(agreement.id)
            rel.status = "trading_partner"
            rel.trust = min(1.0, rel.trust + 0.05)
            self.bus.emit(Event(
                type=EventType.TRADE_AGREEMENT_SIGNED,
                year=state.year,
                description=f"{civ_a.name} y {civ_b.name} firman acuerdo comercial de {resource}",
                data={"civ_a": civ_a.id, "civ_b": civ_b.id, "resource": resource, "direction": direction},
            ))
            return  # un acuerdo nuevo por chequeo alcanza

    # -- conversion religiosa (via contacto comercial) -------------------------

    def _maybe_religious_conversion(self, state: SimState) -> None:
        for key, rel in list(state.relationships.items()):
            if rel.status not in ("trading_partner", "ally"):
                continue
            civ_a = state.civilizations.get(rel.civ_a)
            civ_b = state.civilizations.get(rel.civ_b)
            if civ_a is None or civ_b is None or civ_a.collapsed or civ_b.collapsed:
                continue
            belief_a = state.beliefs.get(civ_a.belief_id)
            belief_b = state.beliefs.get(civ_b.belief_id)
            if belief_a is None or belief_b is None or belief_a.kind == belief_b.kind:
                continue

            attract_a = BELIEF_ATTRACTIVENESS.get(belief_a.kind, 0.4)
            attract_b = BELIEF_ATTRACTIVENESS.get(belief_b.kind, 0.4)

            if attract_a > attract_b and civ_b.stability < civ_a.stability:
                source, target, target_belief = civ_a, civ_b, belief_a
            elif attract_b > attract_a and civ_a.stability < civ_b.stability:
                source, target, target_belief = civ_b, civ_a, belief_b
            else:
                continue

            conversion_rate = 0.02 * max(attract_a, attract_b)
            if not state.rng.chance(conversion_rate):
                continue

            target.belief_id = target_belief.id
            target.stability = max(0.0, target.stability - 0.1)
            self.bus.emit(Event(
                type=EventType.RELIGIOUS_CONVERSION,
                year=state.year,
                description=f"{target.name} se convierte a '{target_belief.kind}' (influencia de {source.name})",
                data={"civ_id": target.id, "from_civ": source.id, "belief": target_belief.kind},
            ))

    # -- crisis economica -----------------------------------------------------

    def _detect_economic_crises(self, state: SimState) -> None:
        for civ in state.living_civilizations():
            if len(civ.gdp_history) < 10:
                continue
            recent = civ.gdp_history[-1]
            prior = civ.gdp_history[-10]
            if prior <= 0:
                continue
            growth = (recent - prior) / prior
            if growth < -0.3:
                civ.stability = max(0.0, civ.stability - 0.1)
                self.bus.emit(Event(
                    type=EventType.ECONOMIC_CRISIS,
                    year=state.year,
                    description=f"{civ.name}: crisis economica (GDP cae {growth*100:.0f}%)",
                    data={"civ_id": civ.id, "gdp_decline": growth},
                ))
