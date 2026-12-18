# Comparativa — NEXUS-0 vs. MiroFish

*Análisis externo, sin modificación de código. Fuentes consultadas el 21/11/2026: README del repositorio `666ghj/MiroFish`, FAQ oficial (Issue #726, verificado 2026-07-23 contra `main@60757b3c`), cobertura de WPP Research y análisis de AI-Chain. No hay archivos de MiroFish en este equipo: todo lo aquí dicho es sobre el proyecto público.*

---

## 1. Qué es MiroFish

**MiroFish** — *"A Simple and Universal Swarm Intelligence Engine, Predicting Anything"* — es un motor de **ensayo de decisiones y predicción social** basado en multi-agentes LLM. Estado actual: **86.100 stars, 13.000 forks, 322 commits, licencia AGPL-3.0**, con incubación estratégica de Shanda Group.

No simula física ni civilizaciones desde reglas: **parte de un documento del mundo real**. Subís un seed (noticia, borrador de política, señal financiera, incluso una novela), describís la pregunta en lenguaje natural, y el sistema produce un informe más un mundo digital interactivo.

Su flujo de cinco pasos:

1. **Graph Building** — extracción del seed, inyección de memoria individual y colectiva, construcción de GraphRAG.
2. **Environment Setup** — extracción de entidades y relaciones, generación de *personas*, configuración de agentes.
3. **Simulation** — simulación paralela en dos plataformas (tipo Twitter y Reddit), análisis automático de requisitos, actualización temporal de memoria. El motor social es **OASIS**, de CAMEL-AI, que declara escala hasta 1M de agentes.
4. **Report Generation** — un `ReportAgent` con herramientas propias escribe el informe.
5. **Deep Interaction** — charlás con cualquier agente o con el reporte.

Stack: Node.js 18+, Python 3.11-3.12, `uv`, un LLM por API compatible con OpenAI SDK y **Zep Cloud como único grafo/memoria oficial** (`ZEP_API_KEY` obligatorio; la config rechaza `ZEP_API_URL`).

**Canales oficiales** (según FAQ Q2): `github.com/666ghj/MiroFish`, `mirofish.ai` y el demo estático `666ghj.github.io/mirofish-demo`. Dominios como `mirofish.my`, `mirofish.homes` o `mirofish.co.in` **no son oficiales** y venden planes no autorizados. El proyecto oficial **no vende planes de pago ni hosting**, y el demo es estático (no está conectado a un LLM vivo).

---

## 2. Comparación frontal

| Dimensión | **NEXUS-0** | **MiroFish** |
|---|---|---|
| Naturaleza | Laboratorio causal | Producto de ensayo de decisiones |
| Entrada | `seed=42` + constantes físicas (TOML) | Documento real + pregunta en lenguaje natural |
| Motor | Reglas deterministas, Python stdlib | LLM + OASIS + Zep Cloud |
| Qué emerge | Planeta, clima, vida, especies, civilizaciones, figuras, memoria, religión | Conversación, opinión, narrativa, reacciones en redes |
| Escala | 2.000 semillas / 4.000 agentes vivos | Hasta 1M de agentes (capacidad declarada por OASIS) |
| Reproducibilidad | Bit a bit; golden `5ab71214…`; 45 tests | No reproducible: depende de modelo, seed, prompt y APIs externas |
| Coste | CPU local, cero APIs | LLM + Zep Cloud; coste variable y sin total公开 |
| Interfaz | JSON, PNG, logs, `chronicle.py` | Web UI, informes Markdown, chat con agentes |
| Memoria | `MemoryArchive` / `BeliefArchive` por civ, con decaimiento y distorsión | Grafo Zep, episodios y memorias inyectadas |
| Fallos y recuperación | Snapshots periódicos, forks de RNG, migración defensiva de pickles | Sin checkpoint general; Step 3 con `force: true` borra estado previo (FAQ Q19) |
| Validez | Causalidad verificable con archivo:línea | Hipótesis a investigar, no evidencia empírica |
| Licencia | **Sin definir** (no hay `LICENSE`) | AGPL-3.0 |

---

## 3. ¿Es una versión mejorada de NEXUS-0?

**No. No es una versión: es la categoría opuesta.**

MiroFish no tiene geología, clima, energía, comida, agua ni mortalidad. Sus agentes互动úan en un vacío material: pueden discutir una policy pero nopadecen hambruna, migración climática ni colapso por población. NEXUS-0, en cambio, no sabe hablar, no lee documentos y no genera informes: es un motor sin interfaz.

La única coincidencia profunda es la **filosofía de la no-intervención parcial**: MiroFish permite inyectar variables "desde la mirada de Dios" y NEXUS-0 tiene un Observador con `inject()`. Pero NEXUS-0 lo trata como una **excepción explícita y auditada** (`OBSERVER_INTERVENTION`), mientras que MiroFish lo presenta como funcionalidad central.

En términos de potencial:

- **Potencial comercial e inmediato: MiroFish.** 86k stars, funding, UI usable, casos de uso claros (RRPP, opinión pública, creación).
- **Potencial epistémico y de largo plazo: NEXUS-0.** Es lo que a MiroFish le falta: causalidad calibrada, reproducibilidad y ausencia de coste de API.

---

## 4. Los límites de MiroFish (admitidos por sus propios maintainers)

Esto es clave para no copiar el marketing:

> FAQ Q1: *"Puede entenderse como una combinación de 'Agent-Based Simulation + LLM + Graph/Memory', pero **no debe equipararse con un ABM científicamente calibrado**. La implementación actual no garantiza polarización calibrada, deriva de opinión, confianza de predicción ni validez causal."*

> FAQ Q5: el output es para **simulación exploratoria**; *"tratá el resultado como hipótesis simulada, no como hecho empírico o evidencia causal"*. Para financial: *"no es un pronóstico de pretes backtesteado ni calibrado, y no es consejo de inversión"*.

> FAQ Q25: el `ReportAgent` produce Markdown cualitativo; **no hay contrato JSON estable ni `confidence` calibrado**. No apto para trading automatizado.

> AI-Chain: *"No encontré un benchmark reproducible de precisión predictiva… tratá la salida como hipótesis, no como conclusión lista para decidir"*. Y: *"un agente no es una muestra demográfica; si una visión importante falta en el material semilla, agregar agentes no crea mágicamente una muestra representativa"*.

> OASIS (motor subyacente): sus propios autores encontraron que los agentes **siguen a la mayoría más que la gente real**. Y todos los agentes son el mismo modelo interpretando roles: mil agentes no son mil personas independientes.

> FAQ Q16: la config por defecto **no es un servicio público multi-usuario**: `0.0.0.0`, CORS wildcard, sin capa completa de autenticación/tenant.

**Conclusión**: MiroFish es un generador de hipótesis con una UI excelente, no un oráculo.AI-Chain lo dice mejor: *"tratá MiroFish como una sala de simulación, no como una bola de cristal"*.

---

## 5. Qué ideas copiar (y cuáles no)

Regla: **copiar ideas, nunca código**. El código de MiroFish es AGPL-3.0 y arrastra dependencias que destruirían el determinismo de NEXUS-0.

### ✅ Ideas SÍ copiables

| Idea de MiroFish | Cómo aterrizarla en NEXUS-0 sin romper la filosofía |
|---|---|
| **ReportAgent / informe post-simulación** | Convertir `events.json` + `civilizations.json` + `memory.json` en una crónica legible. `scripts/chronicle.py` ya es el embrión. Hacerlo **determinista** (plantillas + consultas), no con LLM. |
| **Deep Interaction con el mundo** | En vez de chat con LLM, exponer un CLI/JSON "preguntá por la semilla 42": qué pasó, cuándo, qué evento lo causó. Es la interfaz de auditabilidad natural. |
| **Inyección desde "Dios" pero auditada** | Tu Observador ya hace esto. Copiar la **visibilidad**: que el informe final liste TODAS las intervenciones (`OBSERVER_INTERVENTION`), quién las hizo y en qué año. Decisiones del ADR:Observador no toca emociones. |
| **Personas con contexto, no fijas** | Ya tenés `str` libre para arquetipos y creencias. La idea a copiar es **derivar la persona del contexto de la civ** (como MiroFish deriva del grafo), pero resolviéndolo con `rng.fork` y pesos qsd, no con un modelo. |
| **Dos "arenas" de percepción** | MiroFish corre en Twitter y Reddit. Vos ya tenés memoria **popular / oficial / mito**. Eso es conceptualmente lo mismo: un mismo hecho se cuenta distinto en dos esferas. Solo falta reportarlo como tal. |
| **Disciplina de experimento** (AI-Chain) | Cambiar **una** variable, mantener baseline, guardar config + semilla + salida, y **preservar las corridas que contradicen la expectativa**. Vos ya tenés el golden; esta es la extensión natural a una matriz de corridas. |
| **Grafo de entidades para el reporte** | No hace falta Zep: un índice determinista que relacione `event → civ → figure → memory` en el export ya da el 80% del valor del GraphRAG para contar la historia. |

### ❌ Ideas NO copiables

| Idea | Por qué no |
|---|---|
| **LLM dentro del loop causal** | Rompe el determinismo bit a bit, invalida el golden y hace imposible defender un resultado con `archivo:línea`. Es lo que más te diferencia. |
| **Zep Cloud / API keys obligatorias** | Rompe "stdlib puro, corre offline, gratis". Además tu ventaja es no depender de servicios externos. |
| **Copiar código AGPL-3.0** | Contagio de licencia + dependencias. Tu proyecto **no tiene licencia**: ese es el primer paso, no el último. |
| **"Predecir cualquier cosa" sin backtest** | Es la promesa que los propios maintainers matizan. Vos no tenés validación contra el mundo real: no la hagas. |
| **Confianza = fracción de mayoría** | Es exactamente el tipo de "métrica mágica" que `MEGA_DOCUMENTATION.md:350-352` prohíbe (`civs_happiness`, `world_peace_index`). |
| **1M de agentes como eslogan** | Tu escala real es 4.000 y el salto exige densidad por celda. Copiar el número sin la arquitectura es marketing, no ingeniería. |
| **`force: true` que borra estado** | Vos tenés snapshots, forks y migración defensiva de pickles. Es superior: no lo cambies por el patrón de MiroFish. |
| **Exponerlo público sin auth** | Si algún día hacés UI, hacela con autenticación y aislamiento desde el día uno. FAQ Q16 lista los agujeros del default de MiroFish. |
| **Cazar dominios / planes de pago con el nombre** | Los clones no oficiales generan confusión y responsabilidad ajena. Si algún día monetizás, que sea con tu propia marca. |

---

## 6. Implicancias para tu hoja de ruta

1. **No cambies de stack.** MiroFish confirma que el mercado quiere ensayo de escenarios, pero tu activo es lo que nadie más tiene: causalidad + determinismo. Eso se vende como *simulaciones auditables*, no como pronósticos.
2. **La capa de informe es el hueco más grande y el más barato.** `chronicle.py` + un `ReportAgent` determinista cierran la distancia funcional con MiroFish sin tocar el motor. Encaja con la Onda 1 de `MAPA_ONDAS.md`.
3. **La escala sigue siendo el cuello.** MiroFish puede mostrar 1M de agentes porque no simula biología; vos no podés hasta migrar M4 a densidad por celda. Eso es realismo, no marketing.
4. **Licencia primero.** No hay `LICENSE` en ninguna versión. Definirla es condición para cualquier demo, publicación o venta.
5. **Posicionamiento**: NEXUS-0 = *"un mundo donde todo lo que pasa tiene una causa que podés verificar"*. MiroFish = *"un informe que explora qué podría pasar"*. No son competencia: son complementarios.

---

## 7. Fuentes

- [Repositorio oficial 666ghj/MiroFish](https://github.com/666ghj/MiroFish) — README, estadísticas, licencia AGPL-3.0, workflow de 5 pasos, requisitos.
- [FAQ oficial, Issue #726](https://github.com/666ghj/MiroFish/issues/726) — verificado 2026-07-23 contra `main@60757b3c`. Q1 (no es ABM calibrado), Q2 (canales oficiales y clones), Q5 (usos y límites), Q16 (seguridad), Q19 (sin checkpoint), Q25 (sin confianza calibrada).
- [WPP Research — *Is swarm intelligence worth the cloud bill?*](https://research.wpp.com/blog/mirofish-is-swarm-intelligence-worth-the-cloud-bill) — coste y complejidad frente a una sola llamada LLM.
- [AI-Chain — *MiroFish Is Not an Oracle*](https://ai-chain.tw/en/blog/mirofish-multi-agent-simulation/) — simulación vs. pronóstico, agentes no demográficos, método de experimento acotado.
- [OASIS (CAMEL-AI)](https://github.com/camel-ai/oasis) — motor social subyacente y sus límites documentados.
- Documentos propios: `COMPRENSION_PROFUNDA.md`, `MATURIDAD.md`, `MAPA_ONDAS.md`, `DECISION_EMOCION.md`.
