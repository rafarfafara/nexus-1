# Muestra del render determinista de fenotipo

**Estas imágenes no vienen de una corrida.** Son genomas sintéticos de prueba
usados para verificar que `core/render_graph.py` proyecta el grafo de desarrollo
sin inventar rasgos ni antropomorfizar. No deben citarse como evidencia del
motor ni del paper.

Cada PNG corresponde a un bloque `body_plan` distinto (tag 1 del genoma TLV)
bajo el mismo nicho hostil y presupuesto energético de 24 unidades. El color
sale de `senalizacion.bandas_pigmento` cuando el módulo está presente; si no,
de un hash del tipo de nodo. El fondo es el bioma `nicho_construido`.

`manifest.json` registra para cada imagen:
- `sha256` del archivo,
- `genome_hash` y `form_hash`,
- cantidad de nodos/aristas,
- módulos presentes y ausentes.

Formas observadas en la muestra: filamento (4 nodos), red (16), colonia (8),
cristal de un solo nodo (no-emergencia válida), simbionte (12) y enjambre (6).

Cuando el fenotipo V2 se integre al motor y las corridas se regeneren, se
generará una muestra equivalente con **genomas reales extraídos de las corridas**
y se reemplazará este directorio.
