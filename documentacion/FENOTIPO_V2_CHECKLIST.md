# Checklist de integración del Fenotipo V2 (26/11/2026)

Cada mecanismo del diseño debe tener un call site real en el motor y un test.
Si no lo tiene, NO está integrado y no se cuenta como profundidad.

| mecanismo | función | call site en el motor | test |
|---|---|---|---|
| Genoma TLV | `genome_from_legacy` | `fenotipo_bridge.attach_from_species` | `test_fenotipo_bridge` |
| Mutación punto/duplicación/deleción/recombinación | `mutate_for_birth` | `m4._reproduce` | `test_fenotipo_integrado.test_mutacion_tlv_se_emite_en_corrida_corta` |
| Especiación por TLV | `hamming_bits` sobre `body_plan` + distancia clásica | `m4._reproduce`: exige distancia genética alta **y** ≥24 bits de cambio en el bloque corporal. Un hijo nunca es otra especie. | `check_speciacion.py`: 0 especies nuevas en 500k años |
| Tope de genoma | `mutate` duplicación limitada a 12 bloques | `core/genome_tlv.py` | `test_fenotipo_v2` |
| Muestreo de eventos de mutación | 1 de cada 101 mutaciones sustanciales | `m4._reproduce` | `check_speciacion.py`: 102 eventos / 827 totales |
| Desarrollo como grafo | `develop` | `core.phenotype.build_phenotype` | `test_fenotipo_v2` |
| 8 operaciones morfológicas | `OPERATIONS` | `core.morphogenesis.develop` | `test_fenotipo_v2` |
| Fenotipo con modulos ausentes | `build_phenotype` | `attach_from_species` (m3/m4/m5) | `test_fenotipo_integrado` |
| Presión qsd por módulo | `pressure` | `phenotype._emergence`, `niche`, `reflexivity`, `semiosis` | `test_fenotipo_v2` |
| Multiplicadores de decisión | `modifiers_from_species` | `m4` dispersión, `m5` investigación, `m18` necesidad hídrica, `m4` resistencia a enfermedad | `test_fenotipo_integrado` |
| Radio de contacto sensorial | `contact_radius_mult` | `core/contact.effective_contact_radius_deg` | `test_fenotipo_integrado.test_modalidades_amplian_el_radio` |
| Nicho desde estado | `niche_from_state` | `attach_from_species`, `m18` | `test_fenotipo_bridge` |
| Selección ecológica direccional | `selection_pressure`, `apply_selection` | `m4._apply_fenotype_selection` | `test_fenotipo_integrado` (clave `seleccion` en fenotipo) |
| Construcción de nicho | `construct_niche` | `fenotipo_bridge.culture_effect` → `m18` | `test_fenotipo_bridge.test_cultura_modifica_nicho` |
| Señales / copia cultural | `pattern`, `transmit` | `m11._diffuse` | `test_fenotipo_bridge.test_apareamiento_por_senales` (usa phenotype) |
| Tradición / institución | `persistence`, `institution` | `m11` (`_tradicion`, `_institucionalizado`) | `test_fenotipo_v2b` |
| Innovación | `innovation` | `m11` (`arch.innovaciones`) | `test_fenotipo_v2b` |
| Apareamiento por señales | `mate_choice`, `recombine_genomes` | `m4._reproduce` | `test_fenotipo_bridge` |
| Etapas de vida | `phenotype.stages` | `m4` (energía por etapa) | `test_fenotipo_v2` (forma determinista) |
| Microbioma | `disease_resistance` | `m4` (probabilidad de brote) | `modifiers` en tests |
| Detección por anomalía | `build_model`, `detection_pressure` | `m22._try_revelation` (`mode=anomaly`) | `test_fenotipo_v2b` |
| Respuesta qsd al observador | `choose_response` | `m22` (`civ.observer_response` → `intent`) | `test_fenotipo_v2b` |
| Render del grafo | `render_phenotype` | fuera del motor (generador de muestra) | `test_fenotipo_v2b.test_png_determinista_y_leyenda` |

Utilidades sin call site propio pero usadas por las anteriores: `compose_and/or/inhib/saturation`
(usadas por `pressure`), `revelation_event` (helper de export con la misma forma del evento
que ya emite `m22`), `report_dict` (serialización de coeficientes).

## Estado

Todas las filas de la tabla tienen call site real excepto `render_phenotype`, que por
diseño vive fuera del motor (la imagen es una proyección, no una decisión).

Este documento se escribió después de corregir dos errores de secuenciación:
(1) regenerar con el motor a medias integrado, y (2) dar por cerrada la integración
cuando aún faltaban selección ecológica, semiosis y respuesta al observador.
Ambos quedaron corregidos y registrados aquí.
