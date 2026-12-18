# MECANISMOS NIVEL 1 — Batch 1 (10 categorías que estaban en Nivel 0)

*Documento vivo de especificación. Convierte las respuestas plantilla en mecanismos **entrada → regla → salida → conexiones**. **No modifica el motor**: es diseño verificable contra variables reales de `nexus0_memoria` (fuente de verdad). Estado: **Batch 1 completo (10/10)** — categorías `24, 32, 33, 54, 84, 85, 86, 87, 92, 94`.*

---

## 0. Metodología: probabilidades derivadas (no inventadas)

La enmienda del usuario es ley en este batch: **si hace falta una probabilidad, se crea, pero realista y basada en otras cosas**. Ninguna respuesta dice "probabilidad base: 0.35". Todas dicen `p = clamp(...)` con nombres de variable.

### 0.1 Fórmula general

```
p = clamp( a_emp × ∏ f_i(v_i), 0, 1 )
```

- **`a_emp` (ancla empírica)**: magnitud observada en el mundo real **o** tasa ya calibrada del motor, citada en el texto. Da escala y dirección condicional; jamás se elige "a ojo". El protocolo qsd ya lo exige: *"Asignar probabilidades: basadas en evidencia física, convergencia evolutiva o contingencia histórica"* (`NEXUS0_CATEGORIAS_Y_PREGUNTAS.md:28819`).
- **`f_i(v_i)`**: transformación monótona, acotada, de una variable existente de `SimState`.
- **Coeficientes `c_i`**: **qsd calibrables**, declarados en `core/difficulty.py::PARAM_RANGES` como `(easy, realistic, hard, (low, high))`, resueltos en `setup()` por `config.tuned.get(...)` (`modules/m7_economy.py:50-53`, `m15:43-44`) y reportados en `Event.data["coeffs"]`. El ancla impide que el rango sea arbitrario; la semilla decide el punto del dial.

### 0.2 Seis reglas de probabilidad realista

1. **Anclada**: toda `a` lleva cita (autor/año o `archivo:línea`). Sin cita, no entra.
2. **Monótona en la variable correcta**: declarar la dirección esperada. Si cambia con el contexto, declarar ambos términos (ej. `media_reach` reduce la asimetría informativa pero amplifica el marco: `94`).
3. **Acotada**: `f_i ∈ [0,1]` y `p ∈ [0,1]` vía `clamp` antes de `rng.chance` (`core/rng.py:105-107`).
4. **Sin valencia universal**: prohibido `civ.happiness`, `world_peace_index`, `civs_fun_index`, `sustainability_index` (`MEGA_DOCUMENTATION.md:350-352`; `DECISION_EMOCION.md:25`). Claves `str`/`dict` abiertas.
5. ** reproducible vía fork**: `state.rng.fork(salt=f"<dominio>:{civ.id}:{state.year}:{clave}")` (`core/rng.py:141-155`), nunca `state.rng` directo. Cambiar la frecuencia de un check no altera la historia física (`COMPRENSION_PROFUNDA.md:179`).
6. **Audible**: si no mueve estado ni emite un evento que alguien lea, es logging (`MATURIDAD.md:17`). Reportar `p`, variables y coeficientes efectivos en `Event.data`.

### 0.3 Anclas usadas en este batch

| Categoría | Ancla | Origen |
|---|---|---|
| 24 FILOSOFÍA | `2×10⁻² / check 20 ka` | Aparición de filosofía especializada: pocos centros letrados en milenios, siempre tras escritura + excedente |
| 32 FUTURO | `1×10⁻² / check 20 ka`; `h ≈ 10⁻³/año`; `art_movement_chance=0.08` | Prospectiva tardía e institucional; tasa de colapso imperial histórica; producción cultural (`difficulty.py:112`) |
| 33 ÉTICA | `4×10⁻² / check 20 ka`; reformas `0.05`/`0.04` | Códigos normativos preceden a la teoría; anclas ya calibradas (`m14:34`, `m13:37`) |
| 54 JUEGOS | `art_movement_chance = 0.08` | Tasa calibrada de cultural inmaterial por check (`difficulty.py:112`, `m11:61`) |
| 84 CIENCIA CIUDADANA | `IP_REGIME_REFORM_CHANCE = 0.05` | Cambio de práctica institucional del estrato del saber (`m14:34,48-50`) |
| 85 OPEN SOURCE | `TECH_LEAKAGE_CHANCE × 2.5 = 0.05` | Difusión efectiva de un régimen abierto por contacto (`m8:44,405`; `knowledge.py:78,92`) |
| 86 BLOCKCHAIN | `≈0.06` | Prevalencia global de criptoactivos ~5,8% de adultos en 2023 (Chainalysis), con mayor uso donde hay inflación/débil confianza |
| 87 METAVERSO | `≈0.05` | ~67% de humanidad en internet (ITU 2023) pero entornos inmersivos compartidos siguen siendo nicho |
| 92 SOSTENIBILIDAD | `≈0.10` | >140 estados con metas net-zero para 2023, ejecución parcial y desigual |
| 94 COMPORTAMIENTO | Akerlof (1970), Kahneman-Knetsch-Thaler (1986), Tversky-Kahneman (1981), Ariely-Loewenstein-Prelec (2003) | Dirección y orden de magnitud de asimetría, precio injusto, encuadre y anclaje |

### 0.4 Cómo no repetir el fallo de `fill_qsd_doc.py`

`KEYWORD_VARIANTS` (`scripts/fill_qsd_doc.py:121-152`) y `DEFAULT_VARIANTS` (`:154-158`) asignan pesos constantes **por palabra clave**; `build_respuesta` (`:182-184`) los escribe como "probabilidad base: 0.35". El seed solo alimenta las preguntas, nunca los pesos. Ejemplo: la categoría 94 tenía 0.30/0.40/0.30 aunque la civ fuera analfabeta, aislada o estuviera en paz (`NEXUS0_CATEGORIAS:27336-27338`).

Remediación aplicada a los diez mecanismos:

1. Borrar "probabilidad base: X.XX"; sustituir por `p = clamp(...)` con nombres de variable.
2. Toda `a` lleva cita; todo `c_i` lleva rango en `difficulty.py` y default en `setup()`.
3. Resolver con `fork(salt=...)` + `chance`/`weighted_choice`; reportar `p` efectivo.
4. Test mínimo: **mismo seed + contexto distinto → `p` distinto; mismo seed + mismo fork → resultado idéntico**.
5. Excepción rescatable: `IP_REGIME_BASE_WEIGHTS` (`knowledge.py:69`) sobrevive porque `ip_regime_weights` (`:81-89`) aplica multiplicadores contextuales y `weighted_choice` los consume. Lección: un peso base sin cadena de derivación es decoración; con cadena, es un prior documentado.

### 0.5 Plantilla de reporte en el spec

> `p = clamp(a_emp · c₁ · A · (ε+media_reach)^γ · (1−literacy_masa)^δ · (1−trust)^η, 0, 1)`
> `a_emp`: fuente citada; orden de magnitud documentado, no constante. `c₁, γ, δ, η`: **qsd calibrables**, declarados en `core/difficulty.py::PARAM_RANGES` como `(easy, realistic, hard, (low, high))`, resueltos en `setup()` vía `config.tuned.get(...)`; valor efectivo reportado en `Event.data["coeffs"]`.

Nunca: "probabilidad base: 0.40", "valor óptimo por defecto", ni un número sin `rango + fuente + ruta de resolución`.

### 0.6 Variables más usadas → transformación → ancla

| Variable (`archivo:línea`) | Transformación | Rango plausible | Ancla |
|---|---|---|---|
| `literacy` `types.py:538` | `avg=Σwₖ·litₖ`; brecha `elite−masa` | mult `[0.3,1.5]`, brecha `[0,0.98]` | `knowledge.py:38-45` + difusión de innovación |
| `trust` `diplomacy.py:31`, `types.py:291` | `(1−trust)`; gate `1−1.5·grievance` | `[0,1]` | `belief_engine.py:63`; Akerlof (1970) |
| `media_reach` `types.py:549`, `media.py:17-20` | `1−0.5·reach` / `(ε+reach)^γ` | `[0,1]` | `m16:232`; Tversky-Kahneman (1981) |
| `gini` `types.py:518` | `max(0, gini−0.45)` | `[0.05,0.95]` | `m12:127-138` |
| `stability` `types.py:457` | `max(0.1, stability)` | `[0,1]` | `economy.py:78,91-95` |
| `tech_level` `types.py:452` | `max(0, tech−0.8)/0.9` | `[0,2+]` | `economy.py:147-162`; `media.py:23-27` |
| `ip_regime` `types.py:540` | `leak ∈ {0.4,1.0,2.5}` → `secrecy=1/leak` | `[0.4,2.5]` | `knowledge.py:78,92-93` |
| `cultural_output` `types.py:515` | fracción por clave | `[0,1]` | `m11` `ART_MOVEMENT_EMERGED` |
| `grievance` `memory_engine.py:357-368` | `min(0.6, c·(1+2·grievance))` | `[0,0.6]` | `m12:127-139` |
| `sacredness` `memory_engine.py:175-197` | `intensidad·min(1,retells/25)·sac` | `[0,1]` | `memory_engine.py:190-197`, `m20:294` |
| `population` `types.py:443` | `min(0.30, log10(pop)·0.03)` | `[0,0.30]` | `economy.py:165-171` |
| `contact_radius` `contact.py:18-20` | `radius/360`, decae con distancia | `[5,360]°` | `difficulty.py:76`; `tech_tree.py:132-142` |

---

## 1. Categoría 24 — FILOSOFÍA

**Entrada.** `literacy` (`types.py:538`), `institutions` (`:539`), `beliefs_held` (`:514`), `Belief.kind: str` (`:416`), `stability` (`:457`), `gini` (`:518`), `rights_index` (`:519`), `legal_system` (`:524`), `government` (`:449`), `tech_level` (`:452`), `research_allocation` (`:474`), `simulation_awareness` (`:562`); `belief_archives`/`memory_archives` (`state.py:70-71`), `sacredness` (`memory_engine.py:175-186`), `myth_count_pressure` (`:384`), `relationships` (`state.py:51`), contacto (`m11:131,268`).
**NUEVO (abierto):** `Civilization.worldview: dict` (`str → {kind, weight, year, source, axis}`) y `SimState.philosophy_archives: dict`. Un `PhilosophyType(Enum)` violaría `types.py:4-7`.

**Regla.** `articulate_worldview(civ, state, axis)` en `core/philosophy_engine.py`; los ocho ejes son claves `str` (`NEXUS0_CATEGORIAS:10320,10356,10427,10463,10499,10535,10571,10607,10643`), no enum.

```
lit   = sum(civ.literacy.values())/max(1,len(civ.literacy))
inst  = len(civ.institutions);  plural = len(civ.beliefs_held)
sac   = sacredness(civ, state.beliefs); myth = myth_count_pressure(archive)
p = clamp(a_filo × (0.3 + 2·lit) × (1 + 0.25·inst)
          × (1 + 0.2·plural) × (1 + 0.3·myth), 0, 1)      # a_filo≈0.02/check 20 ka
r = state.rng.fork(salt=f"worldview:{axis}:{civ.id}:{state.year}")
if not r.chance(p): return
w_auto  = 1 + inst·lit + plural
w_rule  = 1 + sac + (1−civ.rights_index) + (1 if civ.legal_system else 0)
w_chaos = 1 + (1−civ.stability) + civ.gini
kind = r.weighted_choice(("auto","rule","chaos"), (w_auto,w_rule,w_chaos))
```

Para epistemología, "importada" se pondera con el ancla real `conversion_rate_via_trade = 0.03` (`difficulty.py:75`): `w_import = 1 + contactos·0.03`. No se copian los 0.40/0.30/0.30 de `NEXUS0_CATEGORIAS:10337-10339`.

**Salida (efecto mecánico).** Metafísica `rule` → re-sorteo de `legal_system` (`m13_law.py:67,84-85`) cambiando `justice_effectiveness` (`:69,90`) y `target_crime_rate`/`target_corruption` (`:105,109`). Epistemología → re-sorteo de `ip_regime` (`m14:87,103`; `knowledge.py:81`) → fuga tecnológica (`knowledge.py:78,92`; `m8:405`). `kind=="auto"` → `accumulate_mult_effect(civ,"tech_progress_speed",k)` (patrón `m14:126`, `m17:124`) → `research_progress_years`. Nuevos `WORLDVIEW_ARTICULATED`, `EPISTEMIC_SHIFT`; `data["kind"]` str libre.

**Conexiones.** 21 RELIGIÓN ↔ 24 (sacralidad → `w_rule`; worldview ateo → `secularization_pressure`, `belief_engine.py:93-104); 5 SOCIEDAD ↔ 24 (`rights_index` ↔ reforma legal); 82 CONOCIMIENTO → 24 (`literacy`, instituciones); 24 → 14 TECNOLOGÍA (fuga vía `ip_regime`); 17 DERECHO ↔ 24 (bucle legal/epistemológico); 10 GUERRA → 24 (`grievance` eleva `w_chaos`); 33 ÉTICA ↔ 24 (justificación ↔ regla).

**Ausencia válida.** `articulations == 0` → civilización sin filosofía reflexiva, reportada como cero en `_snapshot()`/`export()`; sin evento forzado. Una civ muy tecnológica pero sin instituciones/pluralismo puede quedar ahí.

**No hacer.** Enum de filosofías, `philosophy_score`, 0.40/0.30/0.30, `inject()` sobre `worldview`, evento sin consumidor.

---

## 2. Categoría 32 — FUTURO

**Entrada.** `stability` (`types.py:457`), `food_security` (`:556`), `water_stress` (`:557`), `gini` (`:518`), `rights_index` (`:519`), `automation_rate` (`:550`), `media_reach` (`:549`), `ai_level` (`:548`), `literacy` (`:538`), `institutions` (`:539`), `antifragility` (`:561`), `simulation_awareness` (`:562`), `kardashev_composite` (`:570`), `era_log` (`state.py:65`), `h = recent_collapses / max(1, prev_living)` (`m17:136-141`), `collective_memory` con TRAUMA/TRIUMPH (`types.py:560`).
**NUEVO (abierto):** `civ.future_imaginaries: dict` (`str → {valence, horizon_years, salience, driver, year}`; claves compuestas libres como `"renacimiento-post-colapso"`) y `SimState.foresight_archives: dict`.

**Regla.** `project_imaginary(civ, state, horizon)` en `core/future_engine.py`; ocho ejes como `str` (`CAT:13004,13040,13076,13112,13148,13184,13220,13255`).

```
p_imag = clamp(a_imag × (0.4+2·lit) × (1+0.3·len(institutions))
               × (1+0.5·min(1,h)), 0, 1)          # a_imag≈0.01/check 20 ka
pesis  = clamp(a_sign × f(contexto) × g(memoria), 0, 1)
p_sign se resuelve con anclas ya calibradas: h (piso ≈10⁻³/año, difficulty.py:85-87)
y art_movement_chance=0.08 (difficulty.py:112) para utopía/distopía como géneros culturales
r = state.rng.fork(salt=f"imaginary:{horizon}:{civ.id}:{state.year}")
```

Contexto por eje: utopía `f=stability·food_security·rights_index`, `g=1+instituciones`; distopía `f=gini·(1−stability)·(0.5+automation_rate)`, `g=0.5+media_reach`; colapso `f=h·(1−food_security)`, `g=1+trauma_count`; transhumanismo `f=ai_level·tech_level`, `g=1+simulation_awareness`; renacimiento `f=antifragility·(1−gini)`, `g=1+triunfos`; eternidad `f=simulation_awareness·kardashev`, `g=1+instituciones`; ciencia ficción `f=literacy·media_reach`; prospectiva `f=len(instituciones)·tech_level`.

**Salida.** Reordena `research_allocation` (`types.py:474`; consumido `m5:788,806-807`, nudado por IA en `m16:155-157`): colapso sube `medicine`/`agriculture`; transhumanismo sube `communication`/`materials`; eternidad sube `communication` → `target_simulation_awareness` (`history.py:45`). Utopía con `salience` alta alimenta `peace_culture` (`types.py:488`; puntos `m12:67`, `m19:61`) → reduce `evaluate_war_option` (`m8:88-90`) y habilita desarme (`m19:146-154`). Distopía alta baja `rights_index` (consumidores `m13:125,198`, `m14:102`). Nuevos `FUTURE_IMAGINARY_FORMED/REVISED`.

**Conexiones.** 76 ANTIFRAGILIDAD ↔ 32 (renacimiento ↔ severidad percibida); 43 IA ↔ 32 (`ai_level` ↔ `research_allocation`); 99/15 ECONOMÍA ↔ 32 (`gdp`, inversión); 21 RELIGIÓN → 32 (`sacredness` → eternidad); 10 GUERRA ↔ 32 (`h` ↔ `evaluate_war_option`); 33 ÉTICA ↔ 32 (horizonte moral).

**Ausencia válida.** `contagions == 0` → sociedad presenteísta; sin evento, sin `salience` forzada, aunque `tech_level` sea alto (la prospectiva requiere instituciones, no solo ciencia).

**No hacer.** `FutureType(Enum)`, los ocho nombres como lista cerrada, `optimism_index`, 0.40/0.35/0.25, profecías autocumplidas, escribir `state.year` hacia adelante.

---

## 3. Categoría 33 — ÉTICA

**Entrada.** `legal_system` (`types.py:524`), `justice_effectiveness` (`:525`), `corruption` (`:527`), `crime_rate` (`:526`), `rights_index` (`:519`), `gini` (`:518`), `identity_groups` (`:521`) y `tension` (`m13:103`), `food_security` (`:556`), `water_stress` (`:557`), `employment_rate` (`:533`), `energy_mix` (`:553`), `ai_level` (`:548`), `automation_rate` (`:550`), `ai_entities` (`state.py:59`), `sectors` (`:530`), `class_shares` (`:545`), `literacy` (`:538`), más `worldview` (§24) y `future_imaginaries` (§32).
**NUEVO (abierto):** `civ.ethos: dict` (`dominio_str → {rule, weight, year, source}`; dominios libres `"normativa"`, `"bioetica"`, `"ambiental"`, `"ia"`, `"cuidado"`, `"existencial"` y los que emerjan — `CAT:13294,13330,13366,13402,13438,13474,13510,13546`) y `SimState.ethos_archives: dict`.

**Regla.** `codify_ethos(civ, state, domain)` en `core/ethos_engine.py`:

```
justice = civ.justice_effectiveness
tension = max((g.tension for g in civ.identity_groups), default=0.0)
p = clamp(a_etica × (0.5+2·justice) × (1+tension) × (1+0.5·lit), 0, 1)   # a_etica≈0.04/check 20 ka
r = state.rng.fork(salt=f"ethos:{domain}:{civ.id}:{state.year}")
if not r.chance(p): return
w_cons  = 1 + civ.employment_rate + civ.food_security + civ.tech_level
w_deont = 1 + justice + (1 if civ.legal_system else 0) + sacredness(civ, state.beliefs)
w_care  = 1 + civ.rights_index + tension
rule = r.weighted_choice(("consecuencialista","deontologica","cuidado"), (w_cons,w_deont,w_care))
```

Para reformas se reutilizan anclas calibradas: `IP_REGIME_REFORM_CHANCE=0.05` (`m14:34`) y `LEGAL_SYSTEM_REFORM_CHANCE=0.04` (`m13:37`), disparadas por desplazamiento de contexto (`m14:102`, `m13:83`). No se copian los 0.30/0.35/0.35 de `CAT:13311-13313`.

**Salida.** (1) `evaluate_war_option` (`m8:53-91`): término de restricción moral `expected_value × max(0.4, 1 − restraint·0.35)`; atraviesa `war_threshold` (`m8:176,199`) → cambia `WAR_DECLARED`. (2) Re-sorteo de `legal_system` (`m13:84-90`) e `ip_regime` (`m14:103-108`) → fuga tecnológica (`m8:405`). (3) Ética de IA entra en `alignment_drift(ai.autonomy, justice, estado.rng)` (`m16:139`; `core/ai_entity.py`) como tercer argumento → cambia `ai.alignment` (`:144`), `rogue_chance` (`:159,163`) y `AI_ROGUE`/`merged`. (4) Ética ambiental sube peso de `renovable` en `energy_mix` (`types.py:553`; `m18:69-82`) → baja `emissions_rate`. Nuevos `ETHOS_CODIFIED/REFORMED/VIOLATED`, dominio y regla como str libres.

**Conexiones.** 21 RELIGIÓN ↔ 33 (sacralidad → deontología; consecuencialismo → secularización); 24 FILOSOFÍA ↔ 33 (justificación ↔ regla); 43 IA ↔ 33 (`ethos["ia"]` ↔ `AI_ALIGNMENT_SHIFT`); 55 DERECHOS ↔ 33 (`rights_index` ↔ reforma legal); 10 GUERRA → 33 (`WAR_CRIME_TRIBUNAL`, `m13:172-204`); 9 ECONOMÍA ↔ 33 (empleo/corrupción ↔ fuga).

**Ausencia válida.** `codifications == 0`: normas implícitas sin código reflexivo; se reporta, no se genera "porque sí".

**No hacer.** `EthicsEnum`, `morality_score`, `world_ethics_index`, 0.30/0.35/0.35, dominios enumerados, `ethos` como solo logging, `inject()` sobre reglas morales concretas.

---

## 4. Categoría 54 — JUEGOS Y GAMIFICACIÓN

**Entrada.** `cultural_output["ocio"]`/`["deporte"]` (`types.py:515`; `culture.py:81-82`), `culture_value` (`types.py:510`), `employment_rate` (`:533`), `food_flow_ratio` (`:463`), `gdp/population` (`:464`,`:443`), `sectors["terciario"]` (`:530-532`), `media_reach` (`:549`), `institutions` (`:539`), `rights_index` (`:519`), `allies` (`:454`).
**NUEVO (abierto):** `civ.play_practices: dict` (`form:str`, `scope`, `year`) — no `ART_MOVEMENT_KINDS` (`culture.py:27-30`).

**Regla.** Ancla `A_play = art_movement_chance = 0.08` (`difficulty.py:112`; `m11:39,61`), tasa calibrada de cultural inmaterial por check de 20 ka. Evidencia: juego organizado crece con tiempo discrecional y excedente (`1−employment_rate`, `food_flow_ratio>1`, `gdp/pop`) y se amplifica con medios y servicios.

```
leisure = clamp(0.5·(1−employment_rate) + 0.25·max(0, food_flow_ratio−1)
                + 0.25·cultural_output.get("ocio",0))
reach   = clamp(0.5·media_reach + 0.5·(sectors.get("terciario",0)/0.45))
edu     = min(1, len(institutions & {"biblioteca","universidad"})/2)
p_play  = clamp(A_play·(0.4+1.6·leisure)·(0.6+0.8·reach)
                       ·(0.8+0.4·rights_index)·(0.7+0.6·edu), 0, 1)
r = state.rng.fork(salt=f"play:{civ.id}:{state.year}")
```

Estado mediano `p≈0.01–0.03`; con ocio alto + medios + universidad `p≈0.2`. Pesos de variantes derivados de `rights_index`, `government` (str libre) y `len(allies)` — nunca 0.35/0.35/0.30 (`CAT:18948-18950`).

**Salida.** `civ.play_practices[form]`; `accumulate_mult_effect(civ,"tech_progress_speed",1+k)` → `tech_effects_accum` (`types.py:480`) → `_advance_research` (`m5:757-761`) → `known_tech_keys` (`:810-814`) → `kardashev_science` (`m6:255,264`). Segundo efecto: `culture_value += δ` persistente (`m11:240` recomputa `cultural_output`, no `culture_value`) → `m11:226`, `m6:257,265`. Evento `GAME_PRACTICE_EMERGED`, `data["form"]` str libre.

**Conexiones.** 53 OCIO → 54; 52 DEPORTE ↔ 54; 54 → 23 CIENCIA y 84 CIENCIA CIUDADANA (`m5:757`); 54 → 20 CULTURA/25 ARTE; 81 INFORMACIÓN y 95 ATENCIÓN → 54 (`media.py:17-20`); 19 PSICOLOGÍA ← 54; 55 DERECHOS → 54.

**Ausencia válida.** Sin check superado: `play_practices == {}`, cero eventos, `culture_value` sigue por vía artística; se reporta "sin juegos emergentes".

**No hacer.** Catálogo de géneros, confundir `cultural_output` con juegos, `civs_fun_index`, umbral duro, `rng` directo, `inject()`.

---

## 5. Categoría 84 — CIENCIA CIUDADANA

**Entrada.** `literacy` por estrato (`types.py:538`) y pesos `LITERACY_RESEARCH_MULTIPLIER = {elite:0.6, media:0.3, masa:0.1}` (`knowledge.py:38,41-45`) — la brecha empírica interna; `institutions` (`types.py:539`; `knowledge.py:48-64`; `m14:118-131`), `media_reach` (`media.py:17-20`), `rights_index`/`stability`/`gini` (`types.py:519,457,518`), `class_shares` (`:545`), `researching_tech_key`/`research_progress_years` (`:471-472`), `research_allocation` (`:474`), `tech_level`/`population` (`:452,443`).
**NUEVO (abierto):** `civ.citizen_science: dict` con `{participation, domains:[str libre], governance, contribution_years}`.

**Regla.** Ancla `A_cs = IP_REGIME_REFORM_CHANCE = 0.05` (`m14:34,48-50`): probabilidad calibrada de cambiar una práctica institucional del saber por check de 20 ka. Evidencia: participación no élite crece con alfabetización de masa/media, acceso comunicativo y derechos; cae con desigualdad.

```
L = clamp(0.6·literacy["masa"] + 0.4·literacy["media"])
G = clamp((rights_index + stability − gini)/2)
I = min(1, len({"universidad","academia","observatorio"} & institutions)/3)
p_cs = clamp(A_cs·(0.5+2.0·L)·(0.5+1.0·media_reach)
                   ·(0.6+0.8·G)·(0.7+0.6·I), 0, 1)
r = state.rng.fork(salt=f"citsci:{civ.id}:{state.year}")
```

Estado inicial (`L≈0.052`, reach 0, I=0) → `p≈0.008`; estado moderno → `p≈0.3`. Coeficientes con la forma de `circular_economy_adoption_chance` (`difficulty.py:107`).

**Salida.** En el check de alfabetización (`LITERACY_CHECK_YEARS=10_000`, `m14:26`; damping `:32`), con práctica activa:
`research_progress_years += 10_000 · participation · L · (1−0.1) · LITERACY_RESEARCH_DAMPING`. El `(1−0.1)` **cierra explícitamente la brecha `masa=0.1`** (`knowledge.py:38`), sin subir alfabetización de forma mágica. Consumidor `m5:761` → `:810-814` → `m6:255,264`. Evento `CITIZEN_SCIENCE_EMERGED`, `data["domain"]` str libre.

**Conexiones.** 84 → 23 CIENCIA y 82 CONOCIMIENTO; 22 EDUCACIÓN → 84; 83 EDUCACIÓN SUPERIOR → 84; 85 OPEN SOURCE → 84; 81/65 → 84; 55 DERECHOS → 84; 70 PI ↔ 84; 84 → 54; 84 → 61 DESARROLLO.

**Ausencia válida.** `literacy["masa"]` bajo y/o `media_reach≈0` → `citizen_science == {}`, investigación sigue senda élite, cero eventos; se reporta.

**No hacer.** Subir `literacy["masa"]` al valor élite, promediar estratos, confundir con `INSTITUTION_FOUNDED` (`m14:127-131`), catálogo de disciplinas, número fijo tipo 0.9.

---

## 6. Categoría 85 — OPEN SOURCE

**Entrada.** `ip_regime` (`types.py:540`; `knowledge.py:67-69`; `m14:84-114`) **solo como antecedente**; `rel.tech_shared` (`m8:410`), `civs_in_contact` (`m8:392`), `STATUS_ALLY`/`TRADE_PARTNER` (`m8:406`), `allies`/`trade_agreement_ids` (`types.py:454,467`), `languages_spoken` (`:513`), `rights_index`/`stability` (`:519,457`), `literacy` (`:538`), `ai_level`/`automation_rate`/`sectors["cuaternario"]` (`:548,550,530`), `state.technologies` (`state.py:42`).
**NUEVO (abierto):** `civ.commons_practices: dict` con `{governance:str, contributors_est, fork_count, review_norm:str, since_year}`.

**Regla.** Ancla derivada `A_os = TECH_LEAKAGE_CHANCE × 2.5 = 0.02 × 2.5 = 0.05` (`m8:44`; `knowledge.py:78,92-93`; `m8:405`) — tasa calibrada de difusión efectiva de un régimen abierto por contacto. Evidencia: adopción de normas abiertas depende de densidad de vínculos e historial de cooperación, no de la etiqueta legal.

```
D = clamp(n_pares_con_tech_shared / max(1, len(allies)+len(trade_agreement_ids)))
O = ip_regime_leakage_multiplier(ip_regime)/2.5          # 1.0 / 0.4 / 0.16
K = clamp(0.5·literacy["media"] + 0.5·literacy["elite"])
C = clamp(0.4·ai_level + 0.3·automation_rate + 0.3·(sectors["cuaternario"]/0.4))
R = clamp(0.6·rights_index + 0.4·stability)
p_os = clamp(A_os·(0.3+1.7·D)·O·(0.6+0.8·K)·(0.7+0.6·C)·(0.7+0.6·R), 0, 1)
r = state.rng.fork(salt=f"commons:{civ.id}:{state.year}")
```

Sin `tech_shared`, `D=0` y `p≈0.002–0.01`: no aparece por decreto legal. Pesos de licencias/gobernanza derivados de `ip_regime`, `legal_system`, `rights_index`, reutilizando `ip_regime_weights` (`knowledge.py:81-89`), nunca 0.35/0.35/0.30 (`CAT:25655-25657`).

**Salida.** Efecto sobre decisión existente: en `m8:405`, si fuente `b` tiene comunidad activa, `leakage_chance` se multiplica por `1+δ(contributors_est)` **además** del multiplicador de `ip_regime`. Consumidor `m8:406-416` → `a.known_tech_keys` (`:407`), `apply_tech_effects` (`:408-409`), `rel.tech_shared` (`:410`), `TECHNOLOGY_TRANSFER` (`:411-416`) → `kardashev_science` (`m6:255,264`). Retroalimenta 84 incrementando `citizen_science["participation"]`. Evento `OPEN_COMMONS_FORMED`, `data["governance"]` str libre.

**Conexiones.** 70 PI → 85; 85 → 14 TECNOLOGÍA y 23 CIENCIA; 85 → 84; 85 ↔ 29 DIPLOMACIA → 60 GLOBALIZACIÓN; 85 → 82 CONOCIMIENTO; 42 TECNOLOGÍA Y SOCIEDAD → 85; 43 IA → 85; 65 COMUNICACIÓN → 85.

**Ausencia válida.** `ip_regime ∈ {"patentado","mixto"}` sin `tech_shared` → `commons_practices == {}`. **`ip_regime='abierto'` sin comunidad NO se reporta como emergencia**: se distingue "régimen abierto sin práctica de commons" (propiedad ≠ gobernanza).

**No hacer.** Confundir `ip_regime='abierto'` con open source, catálogo MIT/GPL, sobrescribir `ip_regime`, fijar `leakage_chance` a mano, `world_openness_index`, `rng` directo, evento huérfano, `inject()`.

---

## 7. Categoría 86 — BLOCKCHAIN

**Entrada.** `tech_level` (`types.py:452`) con piso `comm_internet` tier 0.9 (`tech_tree.py:192`); `corruption` (`:527`), `justice_effectiveness` (`:525`), `crime_rate` (`:526`), `gini` (`:518`), `rights_index` (`:519`), `legal_system` (`:524`), `government` (`:449`); `currency_id` (`:466`), `Currency.accepted_by`/`backing_reserves` (`economy.py:61-63`), `currency_value` y término `adoption` (`:69-82`, esp. `:79`), `collapse_chance=0.05` (`:90-93`); `trade_agreement_ids` (`types.py:467`), `TradeAgreement.breaches` (`economy.py:138`, `m7:175`); `Relationship.trust`/`war_count` (`diplomacy.py:31,35`), contacto (`m8:22`); `ip_regime`/`IP_REGIME_LEAKAGE_MULT` (`knowledge.py:78`), `TECH_LEAKAGE_CHANCE` (`m8:44,405`).
**NUEVO (abierto):** `SimState.ledger_archives` (`civ_id → {mode:str, reliance, partners, audits:dict, tamper_events:dict}`), `civ.ledger_mode: str`, `civ.ledger_reliance: float`.

**Regla.** Ancla `A0=0.06`: prevalencia real de criptoactivos ≈5,8% de adultos en 2023 (Chainalysis, *Geographies of Crypto*), con mayor uso donde hay inflación o débil confianza institucional. Lectura explícita, sin índice mágico:
`d = 0.5·(1−justice_effectiveness) + 0.5·corruption`; `trade_exposure = len(trade_agreement_ids)/max(1,n_vivas)`; `infra = 1[comm_internet en known_tech_keys]`. Factibilidad: `tech_level ≥ 0.9`, si no `p=0`.

```
p = clamp(A0·(1 + 2.0·d + 1.0·trade_exposure + 1.5·infra + 0.5·ai_level), 0, 1)
w_emerg  = 1 + 4d + 2·gini + 1·(1−rights)
w_inst   = 1 + 4·justice + 2·[legal_system=="codificado"] + 2·currency_value
w_import = 1 + 3·trade_exposure + 2·[ip_regime=="abierto"→2.5] + 2·contacto
r = state.rng.fork(salt=f"ledger:{civ.id}:{state.year}")
```

**Salida.** (a) pares verificados engrosan `adoption` de `currency_value` (`economy.py:79-81`; leído `m7:130`); (b) `collapse_chance` se atenúa ×0.6 pero **nunca a 0** (`economy.py:92`), se reporta en `CURRENCY_COLLAPSED` (`m7:132`); (c) `breaches` solo se registran si un fork lo confirma (`m7:175`, `economy.py:138`); (d) `counterintelligence_level` (`types.py:476`) +0.01 por auditoría → altera `m19:98-105`; (e) `TECH_LEAKAGE_CHANCE × mult` (`m8:405`) cambia si variante emergente + PI abierta. Export en `engine.py:342-392`.

**Conexiones.** 68 FINANZAS ↔ 86; 85 OPEN SOURCE ↔ 86; 15 ECONOMÍA ↔ 86; 88 CIBERSEGURIDAD ↔ 86; 41 CORRUPCIÓN ↔ 86; 70 PI → 86; 29 DIPLOMACIA → 86; 86 → 87 (identidad verificable).

**Ausencia válida.** Sin `comm_internet` o falla `chance` → `ledger_archives={}`, `ledger_mode=""`: "no emergió registro distribuido". No se fuerza adopción.

**No hacer.** Importar OASIS o motor de contratos externo, prometer infalibilidad (`economy.py:92` sigue >0), `blockchain_index`, 0.40/0.35/0.25 como empíricos, `rng` directo, Enum para `mode`, evento sin consumidor.

---

## 8. Categoría 87 — METAVERSO

**Entrada.** `media_reach` (`types.py:549`) con `target = tech·0.25+rights·0.30` (`media.py:17-20`; `m16:196-197`); `ai_level` (`:548`; `target_ai_level` `ai_entity.py:24-31`, piso `:18`, emergencia `m16:33`), `ai_entities` (`state.py:59`); `tech_level`, `comm_internet`/`comm_satellites` (`tech_tree.py:192-193`), `med_digital_consciousness` (`:174`), `comm_interplanetary` (`:195`); `cultural_output` (`types.py:515`), `culture_value` (`:510`), `compute_cultural_output` (`m11:238-241`), poder blando (`m11:53-54,134-137`); `sectors["cuaternario"]` (`:530`), `target_sectors` (`economy.py:147-162`), `automation_rate` (`:550`); `identity_groups` (`:521`), `beliefs_held` (`:514`), `literacy` (`:538`), `rights_index` (`:519`), `gini` (`:518`), `population_by_planet`/`unlocked_planets` (`:506,497`), contacto (`m8:22`).
**NUEVO (abierto):** `SimState.shared_worlds` (`id → {mode:str, governance:str, origin:str, participants:dict, year}`), `civ.shared_world_presence: dict`, `world.mode`/`world.governance: str`.

**Regla.** Ancla `A0=0.05`: ~67% de humanidad en internet (ITU 2023) pero entornos inmersivos compartidos siguen siendo nicho. Factibilidad derivada: `tech_level ≥ 0.9` (`tech_tree.py:192`) **y** `media_reach ≥ 0.5` (`PROPAGANDA_MEDIA_FLOOR`, `m16:53`).

```
p = clamp(A0·(1 + 2·media_reach + 2·ai_level + 1.5·cuaternario
               + 1·avg_cultural_output + 1·(rights−0.5)), 0, 1)
r = state.rng.fork(salt=f"world:{civ.id}:{state.year}")
```

Pesos por subcategoría (`CAT:26021-26023,26057-26059,26093-26095,26129-26131`): Tecnología (rápida ∝ `ai_level+tech`; regulada ∝ justicia+codificado; resistida ∝ `1−rights+gini+tensión`); Economía (libre/regulada/planificada ∝ `currency_id`, justicia, `government`); Identidad (cohesiva/fragmentada/híbrida ∝ `culture_value`, `identity_groups`, contacto); Gobernanza (auto-organizada/top-down/caótica ∝ `rights+media_reach`, `legal_system`, `corruption`). Ingreso de otra civ: `fork(salt=f"world_join:{world_id}:{civ.id}:{state.year}")`, `p_join = A0·(1+media_reach+trust+contacto)`.

**Salida.** (a) `presence` suma término al target de `m16:196-197` → mueve `media_reach` y vía `media.py:20` también `rights_index`; (b) bonus de cómputo en `m16:83` (`target_ai_level`) → emerge IA antes (`m16:33,91`); (c) `mode` entra como clave libre en `cultural_output` → `m11:53-54,134-137,238-241` cambia convergencia/conflicto cultural; (d) empuja `cuaternario` en `target_sectors` (`m15:62-68`) → `SECTOR_SHIFT` (`m15:71-80`); (e) export `engine.py:342-392`.

**Conexiones.** 43 IA ↔ 87; 54 JUEGOS → 87; 95 ATENCIÓN ← 87; 65 COMUNICACIÓN → 87; 20 CULTURA ↔ 87; 15 ECONOMÍA ← 87; 86 BLOCKCHAIN → 87; 19/57 IDENTIDAD → 87; 70 PI → 87.

**Ausencia válida.** `media_reach<0.5`, sin `comm_internet` o falla `chance` → `shared_worlds={}`: "ninguna civilización construyó entorno compartido". IA *rogue* (`m16:164`) puede disolver la participación; también es resultado.

**No hacer.** Importar OASIS o motor de juegos, prometer física propia (es un `dict`, no renderer), `metaverse_index`, 0.35/0.35/0.30 como empíricos, `rng` directo, Enum para `mode`, forzar que todas las civs tengan mundo.

---

## 9. Categoría 92 — DESARROLLO SOSTENIBLE

**Entrada.** Económico: `gdp`/`gdp_history` (`types.py:464-465`), `employment_rate` (`:533`), `sectors["cuaternario"]` (`:530`). Social: `food_security` (`:556`, `planet_ecology.py:52-56`, umbral `m18:33`), `water_stress` (`:557`, `PE:59-65`, umbral `m18:34`), `housing_stress` (`:534`, `economy.py:165-171`, umbral `m15:31`), `rights_index`/`literacy`/`gini` (`:519,538,518`). Ambiental: `emissions_rate` (`:481`), `energy_mix` (`:553`), `energy_mix_cleanliness` (`PE:30-34`), `state.global_temperature_anomaly` (`state.py:75`), `circular_economy` (`:535`). Capacidad: `tech_level`, `justice_effectiveness`, `corruption`, `institutions`, `media_reach`, `peace_culture` (`:452,525,527,539,549,488`), `antifragility` (`:561`; `m17:99-108`), migración (`m18:148-172`).
**NUEVO (abierto):** `SimState.sustainability_archives` (`civ_id → {posture:str, readings:dict, year, episodes:dict}`), `civ.sustainability_posture: str`.

**Regla.** Ancla `A0=0.10`: >140 estados con metas net-zero para 2023 pero ejecución parcial y desigual. **No hay `sustainability_index`**: hay tres lecturas explícitas con umbrales del motor:
`social_debt = (1/3)·([food_security<0.25:m18:33] + [water_stress>0.75:m18:34] + [housing_stress>0.6:m15:31])`; `environmental_cost = max(1−cleanliness(energy_mix) [PE:30-34], min(1,|anomaly|))`; `economic_pull = [crecimiento de gdp_history] + [cuaternario>0.3, derivado de economy.py:157]`. `tension_count` = número de lecturas activas (0-3), **no un promedio**. Mitigación factible solo si `tech_level≥0.9` (`CIRCULAR_ECONOMY_TECH_THRESHOLD`, `m15:36`).

```
p = clamp(A0·(1 + 1.5·tension_count + 1.0·environmental_cost
               + 0.5·social_debt + 1.0·media_reach), 0, 1)
w_mit = 1 + 3·environmental_cost + 2·tech + 2·rights + 2·len(institutions) + 2·circular_economy
w_adp = 1 + 3·social_debt + 2·|anomaly| + 2·antifragility + 1·[migración recibida]
w_neg = 1 + 3·corruption + 2·(1−literacy["masa"]) + 2·gini + 2·(1−justice)
r = state.rng.fork(salt=f"sustain:{civ.id}:{state.year}")
```

**Salida.** (a) Mitigación aumenta cuota renovable/fusión en `target_energy_mix` (`PE:37-49`; `m18:69-82`) → baja `emissions_rate` y altera Kardashev (`types.py:564-570`), con trade-off real: `accumulate_mult_effect(civ,"tech_progress_speed",0.85)` (`m5:110`, patrón `m15:113-115`). (b) Adaptación refuerza `tech_relief` de `target_water_stress` (`PE:64`; `m18:94-95`) y `damping` de crisis (`m18:101-105`), con `ANTIFRAGILITY_GAIN` (`m17:103`). (c) Negación deja `damping` en mínimo y emisiones sin atenuar (`m18:82`), efecto por omisión trazado en `episodes`. (d) Contagio entre civs en contacto (`m8:22`) vía `fork(salt=f"sustain_spread:{a}:{b}:{state.year}")` sobre `TECH_LEAKAGE_CHANCE` (`m8:44,405`).

**Conexiones.** 46 CLIMA ↔ 92; 61 DESARROLLO ↔ 92; 93 ECONOMÍA CIRCULAR ↔ 92; 45 ENERGÍA → 92; 47 ALIMENTACIÓN → 92; 48 AGUA → 92; 74 MIGRACIÓN CLIMÁTICA ← 92; 75 RESILIENCIA ↔ 92; 65 COMUNICACIÓN → 92; 41 CORRUPCIÓN → 92.

**Ausencia válida.** `tension_count == 0` → `posture=""`, lecturas reportan "sin tensión que responder". Y una civ con alta capacidad puede elegir **negación** por `weighted_choice`: se reporta, no se corrige forzando mitigación.

**No hacer.** Importar panel externo, `sustainability_index`/`world_peace_index`, promediar `gini+food+emissions`, 17 ODS como enum, 0.35/0.35/0.30 como ancla, confundir postura con resultado, `rng` directo, evento huérfano.

---

## 10. Categoría 94 — ECONOMÍA DEL COMPORTAMIENTO

**Entrada.** `literacy` por estrato (`types.py:538`; `knowledge.py:27-45`), `media_reach` (`:549`; `media.py:17-20`; `m16:194-197`), `Relationship.trust` (`diplomacy.py:31`), `LearningState.trust_in_species` (`types.py:291`; `social.py:159`), `gini`/`rights_index` (`types.py:518-519`), `stability` (`:457`), `tech_level` (`:452`), `ip_regime` (`:540`; `knowledge.py:67-89`), `cultural_output` (`:515`), `population`/`treasury`/`sectors`/`employment_rate` (`:443,462,530-533`), `class_shares`/`corruption` (`:545,527`), `espionage_level`/`counterintelligence_level` (`:475-476`), `grievance_from_memory`/`sacredness` (`memory_engine.py:357-368`, `:175-197`), `contact_radius_deg` (`contact.py:18-20`), `market.prices`/`global_demand`/`price_history` (`economy.py:100-106`, `state.py:49`).
**NUEVO (abierto):** `civ.behavioral_bias: dict` (`str → {intensidad:[0,1], ancla:str, año:int}`), `civ.framing_regime: str`, `SimState.behavioral_archives: dict` (patrón `state.py:70-71`, migración `_archive()` `m20:85-96`).

**Regla.** Anclas reales: Akerlof (1970) — asimetría deprimprecio/volumen; Kahneman-Knetsch-Thaler (1986) — precio percibido injusto reduce compra; Tversky-Kahneman (1981) — encuadre invierte elección; Ariely-Loewenstein-Prelec (2003) — anclaje desplaza valuaciones.

```
A = clamp(w_l·(lit_elite−lit_masa)·(1−0.5·media_reach)
          + w_i·ip_secrecy + w_e·(espionage−counterintelligence) + w_t·(1−trust), 0, 1)
B = clamp(a_emp·A·(ε+media_reach)^γ·(1−lit_masa)^δ·(1−trust)^η·(1+grievance), 0, 1)
r = state.rng.fork(salt=f"behavior:{civ.id}:{state.year}:{bias_key}")
if not r.chance(B): return
```

`ip_secrecy = 1/leak` (`knowledge.py:78`: patentado 0.4 → alto; abierto 2.5 → bajo). `media_reach` entra **dos veces con signos opuestos**: reduce `A` (más información) y amplifica el marco (más alcance); el signo neto es contextual, **sin valencia universal** (`DECISION_EMOCION.md:56,136`). Coeficientes `w_*`, `γ`, `δ`, `η` qsd calibrables en `difficulty.py:24-139`, resueltos en `setup()`, reportados en `Event.data["coeffs"]`.

**Salida.** Consumidor exacto: `m7_economy.py:80` `demand = Σ civ.population·0.01` (proxy uniforme) → `compute_market_price` (`economy.py:109-124`) → `global_demand`/`price_history` (`m7:84-88`). Se sustituye por `demand = Σ civ.population·0.01·(1+Δ(civ,recurso))` con `Δ ∈ [−0.3,+0.3]` anclado y derivado de `B`: sobrevaloración bajo asimetría/media alta aumenta demanda de `luxury`/escasos; reacción de "precio injusto" contra `price_history` la reduce. El signo depende de `gini`, `trust` y `framing_regime`. `Δ` altera `trade_agreement_benefit` (`economy.py:182-195`) y la crisis por caída de GDP (`m7:266-282`). Evento `BEHAVIORAL_BIAS_ACTED` con `{civ_id, bias_key, delta, price_before, price_after, coeffs}`; export en `engine.py:253-282,329-524`.

**Conexiones.** 15 ECONOMÍA ↔ 94; 19 PSICOLOGÍA ↔ 94 (`trust_in_species`, `record_trauma`, `get_behavioral_modifiers` `social.py:407-424`); 72 CONSUMO ↔ 94; 26 MEDIOS/81 INFORMACIÓN → 94; 22 EDUCACIÓN/58 CLASE SOCIAL → 94; 70 PI → 94; 94 → 68 FINANZAS/16 POLÍTICA; 95 ATENCIÓN ↔ 94.

**Ausencia válida.** Si `lit_elite≈lit_masa`, `media_reach` alto, `ip_regime='abierto'` y `trust` alto → `A≈0`, `B≈0`, `Δ=0`, demanda uniforme: **se reporta "no hubo sesgo"**. Es resultado, no bug.

**No hacer.** Copiar 0.30/0.40/0.30, Enum de sesgos, `civ.bias_score`, `state.rng` directo, umbral duro, evento que nadie lea, `inject()` sobre el campo, promediar `emotion_trace`, regenerar golden sin doble corrida.

---

## 11. Tabla de consistencia del batch

| Cat. | Campo nuevo (abierto) | Ancla | Consumidor del efecto | Nivel anterior → actual |
|---:|---|---|---|---|
| 24 | `worldview: dict`, `philosophy_archives` | `2×10⁻²/check` | `m13`, `m14`, `m5` | 0 → 1 |
| 32 | `future_imaginaries: dict`, `foresight_archives` | `1×10⁻²/check`, `h≈10⁻³/año`, `0.08` | `m5`, `m8`, `m19`, `m13` | 0 → 1 |
| 33 | `ethos: dict`, `ethos_archives` | `4×10⁻²/check`, `0.05`/`0.04` | `m8`, `m13`, `m14`, `m16`, `m18` | 0 → 1 |
| 54 | `play_practices: dict` | `0.08` (`m11`/`difficulty.py:112`) | `m5:757`, `m6:255`, `m11:226` | 0 → 1 |
| 84 | `citizen_science: dict` | `0.05` (`m14:34`) | `m14:26`, `m5:761`, `m6:255` | 0 → 1 |
| 85 | `commons_practices: dict` | `0.02×2.5=0.05` | `m8:405-416`, `m6:255` | 0 → 1 |
| 86 | `ledger_archives`, `ledger_mode: str` | `0.06` (Chainalysis 2023) | `economy.py:79`, `m7:130`, `m19:98` | 0 → 1 |
| 87 | `shared_worlds`, `shared_world_presence`, `mode/governance: str` | `0.05` (ITU 2023) | `m16:196`, `m11`, `m15:62` | 0 → 1 |
| 92 | `sustainability_archives`, `posture: str` | `0.10` (net-zero 2023) | `m18:69-105`, `m15`, `m8` | 0 → 1 |
| 94 | `behavioral_bias: dict`, `framing_regime: str`, `behavioral_archives` | Akerlof/KKT/TK/Ariely | `m7:80-88`, `economy.py:109` | 0 → 1 |

**Contratos compartidos por los diez**: mismos diez campos nuevos son `dict`/`str` abiertos (cero enum para lo emergente); las diez presiones usan `clamp` y `rng.fork(salt=...)`; las diez tienen efecto en un módulo existente; las diez reportan la no-emergencia como resultado válido. Ninguna toca `config.toml`, golden ni tests.

---

## 12. Estado y límites

- **`MECANISMOS_NIVEL1.md` = Nivel 1** para las diez categorías: mecanismo especificado con entrada/regla/salida/conexiones, verificable contra archivo:línea.
- **Sigue siendo Nivel 1 en el script heurístico**: ese script busca anclajes de código y keywords; como no hay código nuevo, seguirá marcando variantas de estas categorías como Nivel 0 hasta que se cableen (BATCH 2). La divergencia es esperada y se documenta en `MATURIDAD.md`.
- **No se escribió código**: ni un `.py` del motor, ni `config.toml`, ni golden, ni tests. Este documento es diseño, no implementación.
- **Siguiente paso (BATCH 2)**: convertir los efectos ya citados en código con `PARAM_RANGES` + `config.tuned` + `EventType` + export → Nivel 2/3, y cerrar con doble corrida y golden consciente → Nivel 4.
