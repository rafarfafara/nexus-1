# Ventana 8,3 M → 40 M años

Misma corrida `qsd` seed 42, reanudada desde checkpoint. Comparación del export a 8.345.100 años contra el export a 40.000.000.

| Métrica | 8,3 M | 40 M |
|---|---:|---:|
|Eventos totales|27,761|400,877|
|Civilizaciones exportadas|3|43|
|Especies totales / vivas / extintas|16 / 7 / 7|21.788 / 550 / 21.236|
|Eras clasificadas|8|39|
|Kardashev energía máx|12.4|12.4|
|Kardashev compuesto máx|2.9903|3.0460|
|Tier tecnológico máx|49.2|402.7|
|Población de la civ líder|19,999,999,999|19,999,999,999|

## Tipos de evento que aparecen **recién después** de 8,3 M

- `disarmament`: 160 vez/veces, primero en 12,820,000
- `economic_crisis`: 8 vez/veces, primero en 30,135,000
- `fundamentalism_rose`: 21 vez/veces, primero en 8,440,000
- `language_diverged`: 31 vez/veces, primero en 13,640,000
- `natural_disaster`: 7 vez/veces, primero en 25,720,000
- `open_commons_formed`: 94 vez/veces, primero en 8,620,000
- `peace_culture_milestone`: 77 vez/veces, primero en 28,650,000
- `religious_conversion`: 1 vez/veces, primero en 37,020,000
- `technology_transfer`: 5 vez/veces, primero en 29,520,000
- `territory_claimed`: 7092 vez/veces, primero en 25,500,000
- `war_crime_tribunal`: 3 vez/veces, primero en 27,140,000

## Eventos que más crecieron en la ventana

- `belief_diffused`: +89,341 (de 330 a 89,671)
- `tech_discovered`: +65,372 (de 6,363 a 71,735)
- `agent_learned`: +37,394 (de 10,314 a 47,708)
- `espionage_success`: +30,488 (de 183 a 30,671)
- `species_emerged`: +21,772 (de 13 a 21,785)
- `species_extinct`: +21,229 (de 7 a 21,236)
- `disability_emerged`: +17,713 (de 4,615 a 22,328)
- `propaganda_campaign`: +12,709 (de 50 a 12,759)
- `disease_outbreak_local`: +10,989 (de 21 a 11,010)
- `agent_memory`: +10,883 (de 324 a 11,207)
- `espionage_caught`: +6,928 (de 25 a 6,953)
- `kardashev_advanced`: +5,229 (de 2,714 a 7,943)
- `agent_life_stage_changed`: +5,023 (de 1,335 a 6,358)
- `figure_emerged`: +5,020 (de 232 a 5,252)
- `social_movement_emerged`: +3,267 (de 133 a 3,400)
- `schism_religious`: +2,402 (de 12 a 2,414)
- `social_movement_resolved`: +1,972 (de 123 a 2,095)
- `rights_restricted`: +1,682 (de 11 a 1,693)

## Eras

- 34,000,000: `colapsos_en_cascada` · estabilidad 0.019 · derechos 0.053 · colapsos 2
- 35,000,000: `transicion` · estabilidad 0.039 · derechos 0.068 · colapsos 1
- 36,000,000: `transicion` · estabilidad 0.048 · derechos 0.065 · colapsos 1
- 37,000,000: `transicion` · estabilidad 0.116 · derechos 0.076 · colapsos 3
- 38,000,000: `transicion` · estabilidad 0.011 · derechos 0.045 · colapsos 1
- 39,000,000: `transicion` · estabilidad 0.115 · derechos 0.076 · colapsos 1

## Conclusión

**Mi conclusión anterior ("con 8,3 M alcanza; no hace falta seguir") era incorrecta.** En 31,7 M años adicionales aparecen **11 tipos de evento que no existían en el export a 8,3 M**, cuatro de ellos con mecanismos que la auditoría había calificado solo por código:

- `disarmament` (D4 en PAZ) recién a 12,82 M — en 8,3 M nunca había disparado.
- `war_crime_tribunal` (D3 en DIH) recién a 27,14 M.
- `open_commons_formed` (D1 en OPEN SOURCE) recién a 8,62 M.
- `language_diverged` (D3 en LINGÜÍSTICA) recién a 13,64 M.
- Más: `fundamentalism_rose`, `natural_disaster`, `peace_culture_milestone`, `religious_conversion`, `technology_transfer`, `territory_claimed`, `economic_crisis`.

Además, la **biodiversidad recién despega a largo plazo**: de 16 especies totales / 7 vivas a 8,3 M se pasa a **21.788 totales / 550 vivas / 21.236 extintas** a 40 M. Eso cambia la lectura de TAXONOMÍA y ECOLOGÍA: no es que el modelo no tenga especiación y extinción, es que a 8 M todavía no había entrado en régimen.

El **compuesto de Kardashev sí se mueve, pero despreciablemente**: 2,9903 → 3,0460 en 31,7 M años (+0,056). Con `tech_level` 402,7 y energía 12,4, queda confirmado que no escala: es un techo de la fórmula, no del tiempo.

**Corolario para el muestreo:** para afirmar "no emerge" hace falta una combinación de (a) varias semillas, (b) varias dificultades y (c) horizonte ≥ 30 M. Una sola corrida a 8 M describe esa historia, no el espacio de posibilidades del motor.
