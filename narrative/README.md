# Traductores narrativos externos (C)

El motor nunca llama a un LLM. Cuando se corre con `NEXUS_POWER_VECTOR=1` y/o
`NEXUS_META_QSD=1`, `engine.export()` escribe `institutions.json` con vectores,
grafos, hashes y la ecuación social (meta-QSD) de cada civilización.

Después, fuera de la simulación:

```bash
python narrative/translator.py <out_dir>/institutions.json --civ-id 1 --mode template
python narrative/translator.py <out_dir>/institutions.json --civ-id 1 --mode brief > brief.json
```

- `--mode template`: traducción local determinista por plantilla (sin red ni LLM).
- `--mode brief`: brief JSON listo para pegar en cualquier LLM externo (o pasar a
  `translate_with_llm(record, llm_call)` con un callable provisto por usted).
- El prompt instruye a describir sólo la estructura matemática presente y no
  inventar nombres de gobiernos ni presentar la salida como pronóstico.
- `narrative/` no importa nada de `codigo/`; borrarlo no altera la simulación.
