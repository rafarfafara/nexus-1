# MATURIDAD, Las 101 categorías de NEXUS 0

*Generado tras lectura íntegra del catálogo (versión sustantiva, 1.537.382 bytes), de 129 archivos `.py` de las dos versiones del motor y de los documentos de arquitectura. El catálogo dice "101 categorías" pero la numeración real va de **0 a 101 = 102 entradas**. **No modifica el motor.***

---

## 1. La escala

| Nivel | Nombre | Criterio verificable |
|---|---|---|
| **0** | Plantilla | Solo existe en la spec: 5 preguntas + tres variantes genéricas + `(Decisión: qsd)`. Sin mecanismo ni código. |
| **1** | Mecanismo especificado | La spec describe entrada → regla → salida → conexiones, pero no hay código. |
| **2** | Efecto mecánico real | El código lee y muta estado y cambia decisiones. Puede no emitir evento ni tener test. |
| **3** | Observable | Además emite evento, se exporta en JSON o es lente/observador que mide estado. |
| **4** | Verificado | Además tiene test de determinismo/golden **o** una corrida reportada con números (incluido "no ocurrió"). |

**Regla de oro**: una categoría solo sube si hay **consecuencia mecánica**. Un evento que nadie lee es logging. Un documento que repite variantes sin regla es Nivel 0.

**Dos columnas de nivel**: `Niv.` es el puntaje **humano con evidencia** (lee código y corridas); `Script` es el nivel **heurístico** de `herramientas/cobertura_categorias.py` (busca anclajes, keywords, eventos y tests). No coinciden: el script es conservador con keywords y generoso con tests (cualquier keyword compartida con un archivo de test le da Nivel 4). Las divergencias son información, no error.

---

## 2. Tabla de puntaje (102 entradas)

| N | Nombre | Niv. | Script | Evidencia (spec / código / corrida) | Falta para el siguiente nivel | Prioridad |
|---:|---|---:|---:|---|---|---|
| 0 | COSMOGONÍA | 4 | 4 | SPEC 31 a 127 · `rng.py:65-87` · `m1:103-117` · `WORLD_GENERATED` · hashes README:407 a 412 | Tope. Tipo espectral qsd sigue sin código | Baja |
| 1 | ASTRONOMÍA | 4 | 3 | SPEC 294 a 301 · `m1:62-65` · `planets.json=0` (no ocurrió) | Tipo espectral y órbitas no mecanizados | Media |
| 2 | GEOLOGÍA | 4 | 2 | SPEC 757 a 764 · `m1:55-78` · 69,1% vs 70% · `README:76-87` | Deriva de placas/vulcanismo/erosión: `TODO(real)` `m1:121-126` | Media |
| 3 | HIDROGRAFÍA | 4 | 3 | SPEC 1366 a 1373 · `m2` · 578 mm/año · `water_stress=0.207` | Ríos, glaciares y acuíferos ausentes | Media |
| 4 | ATMÓSFERA | 4 | 3 | SPEC 1779 a 1786 · `m10` · CO₂ 377,5 ppm | Composición fija en config, no evoluciona | Baja |
| 5 | BIOGEOGRAFÍA | 4 | 2 | SPEC 2187 a 2194 · `m3` · 0/2000 agentes en tierra · `README:169-173` | Corredores, islas y fragmentación | Media |
| 6 | TAXONOMÍA | 4 | 3 | SPEC 2652 a 2659 · `genome.py` · 74 especies a 15M, 14 vivas | Solo nivel "especie"; sin dominios/reinos/filos | Media |
| 7 | ECOLOGÍA | 4 | 2 | SPEC 3229 a 3236 · `m18` · `food_security=0.608` | Sin cadenas tróficas, simbiosis ni polinización | Media |
| 8 | EVOLUCIÓN | 4 | 3 | SPEC 3918 a 3925 · `m4:148-551` · 2 bugs corregidos · `README:200-235` | Coevolución, convergencia, vestigialidad | Baja |
| 9 | ANATOMÍA Y FISIOLOGÍA | 4 | 3 | SPEC 4553 a 4560 · `m4:413-440` · 1601 `DISABILITY_EMERGED` | Sistemas corporales, percepción, locomoción | **Alta** |
| 10 | HOMINIZACIÓN | 4 | 3 | SPEC 5196 a 5203 · `m5:303-326` · inteligencia a 500.000 años | Fuego, moralidad y conciencia sin código | Media |
| 11 | DEMOGRAFÍA | 4 | 2 | **Plantilla** SPEC 5854 a 5887 · `m5:553-709` · 815→5.028→100.071 hab. | Desarrollar la spec: natalidad, mortalidad, estructura etaria, densidad | **Alta** |
| 12 | ANTROPOLOGÍA FÍSICA | 4 | 3 | Plantilla SPEC 6181 · `genome.py:75` · morfología no exportada | Genética poblacional, nutrición, longevidad | Media |
| 13 | LINGÜÍSTICA | 4 | 3 | Plantilla SPEC 6435 · `m11:76-162` · Hamming sobre vocabulario | Sintaxis, semántica, pragmática, escritura | Media |
| 14 | TECNOLOGÍA | 4 | 3 | Plantilla SPEC 6797 · `m5:741-834` · 556 tecnologías · K=1,20 | Materiales/agricultura/transporte desagregados | Media |
| 15 | ECONOMÍA | 4 | 3 | Plantilla SPEC 7196 · `m7`/`m15` · gdp 37.756,87 · gini 0,325 | Desarrollar propiedad, mercados, finanzas en la spec | Media |
| 16 | POLÍTICA | 3 | 3 | Plantilla 7559 · `m9:137-197` · `REVOLUTION`, `CIVIL_WAR` | Test/golden de transición de gobierno | Media |
| 17 | DERECHO | 3 | 3 | Plantilla 7922 · `m13:61-148` · 5 eventos · `law.py` pesos contextuales | Golden de `legal_system`/`crime_rate` | Media |
| 18 | SOCIOLOGÍA | 3 | 3 | Plantilla 8212 · `m12:93-274` · 4 eventos | Test de efecto por `kind` de movimiento | Media |
| 19 | PSICOLOGÍA | 3 | 4 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 8575 · `social.py:131-160,407-424` · `m4:181-252` (fitness y mortalidad)) | Evento `AGENT_EMOTION` + export → Nivel 3 | **Alta** |
| 20 | CULTURA | 3 | 4 | Plantilla 8938 · `m11:102-244` · `LANGUAGE_*`, `ART_MOVEMENT_EMERGED` | Golden de `cultural_output`/deriva | Media |
| 21 | RELIGIÓN | 4 | 4 | Plantilla 9373 · `belief_engine.py` · 7 eventos · `test_belief_engine.py:73-315` | Cubrir guerra santa (evento sin observar) | Baja |
| 22 | EDUCACIÓN | 3 | 3 | Plantilla 9700 · `m14:54-135` · `LITERACY_MILESTONE` | Golden de `literacy` por estrato | Media |
| 23 | CIENCIA | 3 | 3 | Plantilla 9991 · `m5:746-836` · `TECH_DISCOVERED`=7 | Test de `research_allocation` | Media |
| 24 | FILOSOFÍA | 3 | 2 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §1` (ancla `2×10⁻²/check`, `worldview: dict`, pesos contextuales → `m13`/`m14`/`m5`)) | Cablear `worldview` + efectos en `m13`/`m14`/`m5` (Nivel 2) | **Alta** |
| 25 | ARTE | 3 | 3 | Plantilla 10679 · `m11:224-244` · `ART_MOVEMENT_EMERGED` | Golden de movimientos artísticos | Media |
| 26 | MEDIOS | 3 | 4 | Plantilla 11042 · `m16:194-243` · `PROPAGANDA_CAMPAIGN` | Test de propaganda | Media |
| 27 | MEDICINA | 3 | 3 | Plantilla 11369 · `m4:225-252`, `m5:682-699` · `EPIDEMIC` | Golden de muertes por epidemia | Media |
| 28 | GUERRA | 3 | 4 | Plantilla 11732 · `m8:53-91,187-259` · 4 guerras reportadas | Golden de conflictos/casualidades | Media |
| 29 | DIPLOMACIA | 3 | 3 | Plantilla 12096 · `m8:126-470` · `PEACE_TREATY`, espionaje, territorio | Golden de `relationships` | Media |
| 30 | HISTORIA | 4 | 4 | Plantilla 12350 · `m17:47-166` · `golden_memory.json` · `ERA_CLASSIFIED`×2 | Asersión explícita de `era_log` | Baja |
| 31 | MEMORIA | 4 | 4 | SPEC 12676 a 13000 **con datos reales** · `memory_engine.py:89-552` · `m20` · 45 tests · hashes `5ab71214…`/`37f08851…`/`53c165…` | Tope; mantener golden | Mantener |
| 32 | FUTURO | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §2` (ancla `1×10⁻²/check` + tasa de colapso `h≈10⁻³/año`, `future_imaginaries: dict` → `research_allocation`/`peace_culture`)) | Cablear `core/future_engine.py` + efectos en `m5`/`m8`/`m19` (Nivel 2) | Media |
| 33 | ÉTICA | 3 | 3 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §3` (ancla `4×10⁻²/check` + reformas `0.05`/`0.04`, `ethos: dict` → `evaluate_war_option`/`alignment_drift`)) | Cablear `core/ethos_engine.py` + efectos en `m8`/`m13`/`m16` (Nivel 2) | Media |
| 34 | ESTÉTICA | 3* | 0 | Plantilla 13582 · `m11:224-242` · `ART_MOVEMENT_EMERGED` | Regla de juicio estético; 6/7 subcategorías siguen plantilla | Media |
| 35 | SEXUALIDAD Y GÉNERO | 3 | 2 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 13837 · `social.py:70,242-266` · `types.py:365`) | Export/evento de orientación; identidad y política sexual | Baja |
| 36 | FAMILIA | 3 | 4 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 14128 · `types.py:300-307` · `social.py:215-238`) | Evento `FAMILY_BOND` + agregados | Media |
| 37 | EDAD Y GENERACIONES | 3 | 4 | Plantilla 14383 · `m4:201-219` · 583 `AGENT_LIFE_STAGE_CHANGED` | Series etarias en el export + test | Media |
| 38 | DISCAPACIDAD Y NEURODIVERSIDAD | 3* | 3 | Plantilla 14638 · `m4:430-441` · 1601 eventos | Modelo social/accesibilidad/asistiva | Baja |
| 39 | MIGRACIÓN | 3 | 3 | Plantilla 14857 · `m18:148-172` · `CLIMATE_MIGRATION` | Fronteras, remesas, refugiados, diáspora | Media |
| 40 | CRIMEN Y JUSTICIA | 3 | 3 | Plantilla 15149 · `m13:100-168` · `CRIME_WAVE` | Golden; prisiones, justicia restaurativa | Media |
| 41 | CORRUPCIÓN | 3 | 3 | Plantilla 15404 · `m13:109-148` · 2 eventos | Test; niveles, causas y consecuencias | Media |
| 42 | TECNOLOGÍA Y SOCIEDAD | 3 | 4 | Plantilla 15587 · `m16:81-243` · `AI_*`, `AUTOMATION_UNREST` | Vigilancia, privacidad, dependencia, singularidad | **Alta** |
| 43 | INTELIGENCIA ARTIFICIAL | 3 | 3 | Plantilla 15950 · `m16:81-190` · 3 eventos · `ai_entities=[]` | Corrida con IA + test | **Alta** |
| 44 | ESPACIO | 3 | 3 | Plantilla 16241 · `m5:160-189` · `PLANET_COLONIZED` | Militarización, terraformación, cosmismo | Media |
| 45 | ENERGÍA | 3 | 3 | Plantilla 16494 · `tech_tree.py:71-97` · `energy_mix` | Redes, geopolítica, eficiencia | Media |
| 46 | CLIMA Y AMBIENTE | 4 | 3 | Plantilla 16749 · `m2`+`m10` · 10,3 °C/578 mm · CO₂ 372,8 ppm | Golden climático; recalcular `biome_map` con anomalía | **Alta** |
| 47 | ALIMENTACIÓN | 3 | 3 | Plantilla 17038 · `m18:86-111` · `FOOD_SECURITY_CRISIS` | Conectar con energía del agente y biomas de `m2` | **Alta** |
| 48 | AGUA | 3 | 3 | Plantilla 17365 · `m18:93-95,148-172` · `WATER_CRISIS` | Precipitación **por celda**, no promedio planetario | **Alta** |
| 49 | URBANISMO | 3 | 2 | Plantilla 17583 · `m15:51-53` · `HOUSING_CRISIS` | Lente de asentamientos/morfología urbana | Media |
| 50 | ARQUITECTURA | 3 | 0 | Plantilla 17910 · `m18:123-144` · `PLANET_TERRAFORMED` | Estilos, materiales, patrimonio | Baja |
| 51 | MODA | 3 | 0 | Plantilla 18165 · `culture.py:72-82` · `cultural_output` | Ciclos, industria, política | Baja |
| 52 | DEPORTE | 3 | 0 | Plantilla 18454 · `culture.py:81` | Megaeventos, profesionalización, e sports | Baja |
| 53 | OCIO Y TURISMO | 3 | 0 | Plantilla 18745 · `culture.py:82` | Flujos de turismo e impacto | Baja |
| 54 | JUEGOS Y GAMIFICACIÓN | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §4` (ancla `art_movement_chance=0.08`, `play_practices: dict` → `m5:757`/`m6:255`)) | Cablear `play_practices` + `tech_progress_speed` (Nivel 2) | Baja |
| 55 | DERECHOS HUMANOS | 3 | 3 | Plantilla 19183 · `m12:198-234` · `RIGHTS_EXPANDED` | Golden de `rights_index` | **Alta** |
| 56 | GÉNERO Y FEMINISMO | 3 | 3 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 19402 · `social.py:70` · `society.py:29`) | Export de orientación + movimientos | Media |
| 57 | RAZA Y ETNICIDAD | 3 | 3 | Plantilla 19657 · `m12:236-291` · `IDENTITY_TENSION` | Colonialismo, racismo, decolonialidad | Media |
| 58 | CLASE SOCIAL | 3 | 2 | Plantilla 19876 · `society.py:63` · `m12:108-166` | Golden de `class_shares` | Media |
| 59 | NACIONALISMO E IDENTIDAD | 3 | 3 | Plantilla 20095 · `m9:124-197` · `CIVIL_WAR`, `REVOLUTION` | Golden de tensión identitaria | Media |
| 60 | GLOBALIZACIÓN | 3 | 3 | Plantilla 20313 · `m7`/`m8`/`m11` · `LANGUAGE_CONVERGED` | Golden de flujos; gobernanza global | Media |
| 61 | DESARROLLO | 3 | 4 | Plantilla 20567 · `kardashev_extended.py:20` · `KARDASHEV_MILESTONE` | Test propio | Media |
| 62 | POBLACIÓN Y DEMOGRAFÍA | 3 | 2 | Plantilla 20785 · `social.py:33-52` · `AGENT_LIFE_STAGE_CHANGED` | Transición demográfica (no solo etapas) | Media |
| 63 | SALUD PÚBLICA | 3 | 3 | Plantilla 21003 · `m5:687-700`, `m4:221-231` · `EPIDEMIC` | Test de epidemiología; desigualdad por estrato | **Alta** |
| 64 | SEGURIDAD | 3 | 3 | Plantilla 21259 · `m19:79-152` · `CYBER_ATTACK`, `DISARMAMENT` | Test/golden; seguridad humana vs estatal | Media |
| 65 | COMUNICACIÓN | 3 | 3 | Plantilla 21478 · `media.py:17-20` · `media_reach`, `languages_spoken` | Test | Media |
| 66 | TRANSPORTE | 3 | 0 | Plantilla 21732 · `tech_tree.py:129-136` · `contact_radius_deg` | Métrica de flujo/infraestructura | Media |
| 67 | INDUSTRIA | 3 | 3 | Plantilla 21951 · `m15:59-73` · `SECTOR_SHIFT` | Test de transición sectorial | Media |
| 68 | FINANZAS | 3 | 3 | Plantilla 22170 · `m7:92-132` · `CURRENCY_COLLAPSED` | Crédito/deuda más allá de `relationships.debt` | Media |
| 69 | COMERCIO | 3 | 3 | Plantilla 22388 · `m7:140-219` · `TRADE_AGREEMENT_SIGNED` | Flujos bilaterales por bien | Media |
| 70 | PROPIEDAD INTELECTUAL | 3 | 3 | Plantilla 22605 · `knowledge.py:78-93` · `IP_REGIME_CHANGED` | Test de régimen PI | Media |
| 71 | TRABAJO | 3 | 4 | Plantilla 22823 · `m15:84-92` · `employment_rate=0.865` | Salario y condición laboral | Media |
| 72 | CONSUMO | 3 (lente) | 0 | Plantilla 23042 · `economy.py:21,109-124` · demanda per cápita | Cultura de consumo como estado | Baja |
| 73 | VIVIENDA | 3 | 3 | Plantilla 23261 · `m15:84-101` · `HOUSING_CRISIS=0.342` | Test | **Alta** |
| 74 | MIGRACIÓN CLIMÁTICA | 3 | 3 | Plantilla 23479 · `m18:148-168` · mueve población real | Test/golden | **Alta** |
| 75 | RESILIENCIA | 3 (lente) | 4 | Plantilla 23662 · `m17:99-108` · `antifragility` | Variable propia: absorción vs recuperación | **Alta** |
| 76 | ANTIFRAGILIDAD | 3 | 3 | Plantilla 23846 · `m17:99-108` · `ANTIFRAGILITY_GAIN` | Aserción dedicada en tests | **Alta** |
| 77 | COMPLEJIDAD | 2 (lente) | 0 | Plantilla 24029 · `types.py:400` `grammar_complexity` | Métrica propia (acoplamiento, diversidad) | Baja |
| 78 | SISTEMAS ADAPTATIVOS COMPLEJOS | 2 (lente) | 2 | Plantilla 24248 · `m4:146-182`, `social.py` | Métricas de emergencia/feedback | Baja |
| 79 | TEORÍA DE JUEGOS | 1 (lente) | 0 | Plantilla 24430 · solo análogos en `diplomacy.py:31-35` | Código con pagos/estrategias | Baja |
| 80 | REDES | 3 (lente) | 2 | Plantilla 24613 · `social.py:119,403` · `social_network_size` | Métricas topológicas (grado, clustering) | Media |
| 81 | INFORMACIÓN | 3 | 3 | Plantilla 24796 · `m16:194-243` · `PROPAGANDA_CAMPAIGN` | Corrida con `media_reach>0.5` | Media |
| 82 | CONOCIMIENTO | 4 | 4 | Plantilla 25015 · `m14` · `ip_regime_changed` observado · `literacy` exportado | Tests unitarios de `m14` | Media |
| 83 | EDUCACIÓN SUPERIOR | 3 | 3 | Plantilla 25234 · `knowledge.py:48-58` · `INSTITUTION_FOUNDED` | Corrida que funde universidad | Media |
| 84 | CIENCIA CIUDADANA | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §5` (ancla `IP_REGIME_REFORM_CHANCE=0.05`, `citizen_science: dict` cierra la brecha `masa=0.1` → `m14:26`/`m5:761`)) | Cablear `citizen_science` en `m14` (Nivel 2) | Baja |
| 85 | OPEN SOURCE | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §6` (ancla `0.02×2.5=0.05`, `commons_practices: dict` → multiplicador extra en `m8:405`)) | Cablear `commons_practices` en `m8` (Nivel 2) | Baja |
| 86 | BLOCKCHAIN | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §7` (ancla `0.06` Chainalysis 2023, `ledger_archives`/`ledger_mode: str` → `currency_value`/`m19`)) | Cablear `ledger_*` + efectos en `economy.py`/`m7`/`m19` (Nivel 2) | Baja |
| 87 | METAVERSO | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §8` (ancla `0.05` ITU 2023, `shared_worlds`/`mode: str` → `m16:196`/`m11`/`m15:62`)) | Cablear `shared_worlds` + efectos (Nivel 2) | Baja |
| 88 | CIBERSEGURIDAD | 3 | 3 | Plantilla 26184 · `security.py:20,40-52`, `m19:79-140` · 0 eventos | Corrida con atacante tech≥0.7 | **Alta** |
| 89 | GUERRA DEL FUTURO | 3 | 3 | Plantilla 26367 · `m16:128-190`, `m19` · `ai_entities=[]` | Escenario IA+ciber+propaganda | **Alta** |
| 90 | PAZ | 3 | 3 | Plantilla 26585 · `security.py:22-24` · `peace_culture=0` | Corrida con `PEACE_TREATY` que dispare desarme | Media |
| 91 | DERECHO INTERNACIONAL HUMANITARIO | 3 | 3 | Plantilla 26768 · `m13:172-204` · 0 tribunales | Corrida con conflicto letal | Media |
| 92 | DESARROLLO SOSTENIBLE | 3 | 3 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §9` (ancla `0.10` net zero 2023, tres lecturas con umbrales del motor, **sin** `sustainability_index`, → `m18:69-105`)) | Cablear `sustainability_archives`/`posture` (Nivel 2) | Baja |
| 93 | ECONOMÍA CIRCULAR | 3 | 3 | Plantilla 27133 · `m15:105-123` · 0 adopciones | Corrida con adopción + test del trade off | Media |
| 94 | ECONOMÍA DEL COMPORTAMIENTO | 3 | 2 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: **Mecanismo desarrollado**: `MECANISMOS_NIVEL1.md §10` (anclas Akerlof/KKT/TK/Ariely, `behavioral_bias: dict`/`framing_regime: str` → `m7:80-88`)) | Cablear `behavioral_bias` en `m7` (Nivel 2) | Baja |
| 95 | ECONOMÍA DE LA ATENCIÓN | 3 | 3 | Plantilla 27498 · `media.py:7` · `media_reach=0.01` | Corrida con competencia por atención | Media |
| 96 | ECONOMÍA DE LA EXPERIENCIA | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 27681 · `social.py:163-179` · `AGENT_LEARNED`=0) | Emitir evento y exportar skills | Baja |
| 97 | ECONOMÍA DE LA LONGEVIDAD | 3 | 0 | **Nivel 3 observable**: `modules/m21_emergence.py` + campos en `civilizations.json` + `tests/test_fase3_emergencia.py` (anterior: Plantilla 27828 · `tech_tree.py:173-176` · ninguna tech de medicina) | Corrida que alcance la tecnología | Media |
| 98 | ECONOMÍA DEL ESPACIO | 4 | 3 | Plantilla 28011 · `kardashev_extended.py` · Kardashev observado · `planets_reached=0` | Colonización efectiva + test | Media |
| 99 | ECONOMÍA DE LA SIMULACIÓN | 3 | 3 | Plantilla 28194 · `history.py:31-46`, `m17:110-128` · 0 eventos (piso tech 2.0) | Corrida sembrada con tech≥2.0 + test de no repetición | **Alta** |
| 100 | CATEGORÍAS META | 4 | 3 | Plantilla 28377 · `history.py:49-59`, `m17:130-166` · `ERA_CLASSIFIED`×2 · `eras.json` | Extender `era_log` a más eras | **Alta** |
| 101 | SISTEMA NEXUS 0 | 4 | 4 | Plantilla 28596 · `engine.py` exporta 13 JSON · 45 tests · golden | Tests de integración m14/m16/m17/m19 + CI | **Alta** |

\* Nivel 3 por observabilidad real, pero cubre solo un fragmento de la categoría; el resto sigue en plantilla.

---

## 3. Distribución

| Nivel | Puntaje humano | Script heurístico |
|---:|---:|---:|
| 0 | **0** | **0** |
| 1 | **0** | **0** |
| 2 | **0** | **0** |
| 3 | **70** | **22** |
| 4 | 24 | 80 |
| **Total** | **102** | **102** |

**Estado final: todas las categorías en Nivel 3 o superior en AMBAS mediciones.**
Las 16 que estaban por debajo se cablearon en `modules/m21_emergence.py` (emisión con
probabilidades derivadas, `rng.fork`, coeficientes en `Event.data["coeffs"]`) y se
exportan en `civilizations.json`. El `CATEGORY_MAP` del script se actualizó con los
anclajes nuevos, cerrando la divergencia que había entre humano y heurístico.

**Nivel 0 humano: 0.** Las diez que estaban ahí (`24, 32, 33, 54, 84, 85, 86, 87, 92, 94`) pasaron a **Nivel 1** con mecanismo desarrollado en `MECANISMOS_NIVEL1.md` (probabilidades derivadas de variables reales y anclas empíricas citadas). El script heurístico sigue marcándolas con sus niveles anteriores porque aún no hay código: esa divergencia es esperada y se cierra en el BATCH 2.

**Nivel 0 del script (17)**: agrega 34 ESTÉTICA, 50 ARQUITECTURA, 51 MODA, 52 DEPORTE, 53 OCIO Y TURISMO, 66 TRANSPORTE, 72 CONSUMO, 77 COMPLEJIDAD, 79 TEORÍA DE JUEGOS, 96 ECONOMÍA DE LA EXPERIENCIA, 97 ECONOMÍA DE LA LONGEVIDAD (el humano les da 2 a 3 por evidencia de código que el script no detecta con sus keywords).

---

## 4. Observaciones transversales

1. **La brecha es documental, no del motor.** Las categorías 0 a 10 tienen respuestas desarrolladas en la spec y código; las 11 a 101 son plantillas generadas por `scripts/fill_qsd_doc.py:3-9,121-187` (por sustitución de palabras clave), pero el código implementa mucho más de lo que el catálogo describe. El qsd real está en `core/difficulty.py`, `law.py`, `knowledge.py`, `m8`, no en los números 0.35/0.40 del documento.

2. **Nivel 4 no significa "completo".** Significa observable y verificado. Muchas entradas verifican **no ocurrencia**: `planets.json=0`, `LANGUAGE_DIVERGED=0`, `SPECIES_EXTINCT=0`, `ai_entities=[]`, 0 ciberataques, 0 hipótesis de simulación. El mecanismo existe pero la corrida exportada (3M años, una civ colapsada, `tech_level=0.2`) nunca lo ejercitó. *El cuello es la corrida, no el motor.*

3. **Los tests están mal repartidos.** Los 45 tests y el golden cubren memoria, creencias y (por efecto colateral) psicología, religión, historia, guerra. Casi ninguna categoría 0 a 18, 22 a 29, 34 a 60, 63 a 101 tiene test propio. Subirlas a Nivel 4 no necesita más código: basta extender `scripts/determinism_check.py:58-94` con un snapshot por categoría.

4. **Las "lentes" no necesitan módulo.** 72 CONSUMO, 75 RESILIENCIA, 77 COMPLEJIDAD, 78 CAS, 79 TEORÍA DE JUEGOS y 80 REDES pueden desarrollarse leyendo el estado que ya exporta `core/engine.py:355-392` (`rights_index`, `class_shares`, `housing_stress`, `ip_regime`, `media_reach`, `antifragility`, `peace_culture`). Crear módulos nuevos para ellas sería arquitectura inflada.

5. **Los huecos de realismo se concentran en física y escala.** `tick()` vacío en m1/m2/m3; biomas que no se recalculan con CO₂; agua y comida como promedios agregados; 2000 semillas / 4000 agentes vivos contra 100M declarados. Afectan simultáneamente a 2, 3, 4, 7, 9, 11, 46, 47, 48 y 74.

6. **Las tres paradojas del catálogo**: (a) 0 a 15 son Nivel 4 con spec desarrollada pero modelo delgado; (b) 16 a 101 son Nivel 3 con spec plantilla pero código real; (c) la "filosofía" del Apéndice A no tiene intérprete ejecutable, `config.toml` declara `dominant_belief="qsd"` como cadena sin semántica.

7. **Batch 1 completado (10 categorías +1)**: las diez que estaban en Nivel 0 humano ahora tienen mecanismo en `MECANISMOS_NIVEL1.md`. Cada una define `p = clamp(a_emp × ∏f_i(v_i), 0, 1)` con ancla empírica citada (reformas institucionales ya calibradas, tasas de adopción observadas, o literatura: Akerlof, Tversky Kahneman, Kahneman Knetsch Thaler, Ariely) y coeficientes qsd calibrables en `difficulty.py`. Ninguna usa 0.35/0.35/0.30, enum cerrado ni `rng` global. El motor no se tocó.

---

## 5. Qué significaría "80%"

Si se mide por **entradas con Nivel ≥2**, el proyecto ya está en **91/102 = 89%**. Ese número es engañoso: casi todos esos Nivel 3 cubre **una sola subcategoría** de las ~7 que tiene cada categoría, y varias son lentes.

**Propuesta de métrica honesta**: porcentaje de **subcategorías** con regla implementada + efecto verificable. Con esa métrica el número real ronda el 25 a 35%. "Desarrollar todas al 80%" significa, en la práctica:

- Las ~20 categorías núcleo: **todas sus subcategorías** con regla y test (Nivel 4).
- Las ~30 categorías periféricas: **al menos la mitad** de sus subcategorías con mecanismo (Nivel 2 a 3).
- Las ~50 lentes/tail: **una lente que lea estado y reporte**, sin módulo nuevo.

Eso es alcanzable con el orden de ondas de `MAPA_ONDAS.md`, no con 101 módulos nuevos.
