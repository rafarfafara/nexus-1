"""A8b -- Contratos en runtime (instrumentacion, solo lectura).

Corre la misma ventana que el golden (seed 42, 1.6M anios) y registra:
  * eventos emitidos por tipo y por modulo;
  * invocaciones reales de cada handler suscrito con bus.on;
  * handlers que nunca se invocaron y eventos que nunca se emitieron;
  * errores de handler (el bus los traga; aca se cuentan).

No modifica el motor ni el golden. Salida: CONTRATOS_RUNTIME.md.

Uso:
  python contratos_runtime.py [ruta_motor] [ruta_salida.md] [--stop 1600000]
"""

from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path


def _tabla(filas: list[list[str]], encabezado: list[str]) -> str:
    out = ["| " + " | ".join(encabezado) + " |",
           "|" + "|".join("---" for _ in encabezado) + "|"]
    for fila in filas:
        out.append("| " + " | ".join(fila) + " |")
    return "\n".join(out)


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    stop = 1_600_000
    if "--stop" in sys.argv:
        stop = int(sys.argv[sys.argv.index("--stop") + 1])
        args = [a for a in args if a != str(stop)]

    motor = Path(args[0]) if args else Path(__file__).resolve().parents[2] / "nexus0_memoria"
    salida = Path(args[1]) if len(args) > 1 else Path(__file__).resolve().parent.parent / "CONTRATOS_RUNTIME.md"
    if not (motor / "core").is_dir():
        print(f"motor invalido: {motor} (falta core/)")
        return 2
    sys.path.insert(0, str(motor))

    from core.config import Config
    from core.engine import Engine

    cfg = Config.load("tests/config_memory_test.toml")
    cfg.world.seed = 42
    cfg.stop_at = stop
    cfg.verbose = False
    engine = Engine(cfg)
    engine.setup()

    emitidos: Counter[str] = Counter()
    por_modulo: dict[str, Counter[str]] = defaultdict(Counter)
    handlers: Counter[tuple[str, str]] = Counter()
    errores: Counter[tuple[str, str]] = Counter()

    # Un solo wrapper por handler: cuenta invocacion y excepcion, y deja que
    # el bus haga su trabajo (si relanza, el bus imprime y sigue).
    for evt, cbs in list(engine.bus._subs.items()):
        for i, cb in enumerate(cbs):
            nombre = getattr(cb, "__name__", repr(cb))
            dueno = type(getattr(cb, "__self__", None)).__name__
            clave = (evt.value, f"{dueno}.{nombre}" if dueno != "NoneType" else nombre)
            handlers[clave] = 0

            def envuelto(event, original=cb, clave=clave):
                handlers[clave] += 1
                try:
                    return original(event)
                except Exception:
                    errores[clave] += 1
                    raise

            engine.bus._subs[evt][i] = envuelto

    # Envolver ticks de modulos para atribuir emisiones (incluye eventos
    # anidados emitidos por handlers durante ese tick).
    for modulo in engine.modules:
        original = modulo.tick
        nombre = modulo.name

        def tick(state, dt_years, original=original, nombre=nombre):
            antes = len(engine.bus.log)
            original(state, dt_years)
            for evento in engine.bus.log[antes:]:
                emitidos[evento.type.value] += 1
                por_modulo[nombre][evento.type.value] += 1

        modulo.tick = tick

    while engine.state.year < stop:
        for modulo in engine.modules:
            modulo.tick(engine.state, cfg.year_step)
        engine.state.year += cfg.year_step

    estado = engine.state
    consumidos = {evt.value for evt in engine.bus._subs}
    invocados = {clave for clave, n in handlers.items() if n > 0}
    handlers_muertos = sorted(
        (evt, nombre) for (evt, nombre), n in handlers.items() if n == 0
    )
    eventos_sin_emitir = sorted(consumidos - set(emitidos))
    modulos_sin_eventos = sorted(
        m.name for m in engine.modules if not por_modulo.get(m.name)
    )

    lineas = [
        "# CONTRATOS_RUNTIME — qué se ejercita de verdad\n",
        "*Generado por `herramientas/contratos_runtime.py` (A8b). Instrumentación de una"
        " corrida real: no modifica el motor ni el golden.*\n",
        f"- Motor: `{motor}`",
        f"- Ventana: seed 42, año 0 → **{estado.year:,}**",
        f"- Civilizaciones: **{estado.total_civilizations}** · eventos totales: **{sum(emitidos.values())}**",
        f"- Tipos de evento emitidos: **{len(emitidos)}** · handlers suscritos: **{len(handlers)}**",
        f"- Handlers invocados: **{len(invocados)}** · nunca invocados: **{len(handlers_muertos)}**",
        f"- Errores de handler: **{sum(errores.values())}**\n",
        "## 1. Eventos emitidos y handlers invocados\n",
    ]

    filas = []
    for evento in sorted(set(emitidos) | consumidos):
        inv = sum(n for (e, _), n in handlers.items() if e == evento)
        mods = ", ".join(f"`{m}`" for m in sorted(
            m for m, c in por_modulo.items() if c.get(evento)))
        filas.append([f"`{evento}`", str(emitidos.get(evento, 0)), str(inv), mods or "—"])
    lineas.append(_tabla(filas, ["Evento", "Emitido", "Handlers invocados", "Emitido por"]))

    lineas.append("\n## 2. Handlers que nunca se invocaron en la ventana\n")
    if handlers_muertos:
        lineas.append("No prueba que estén muertos: prueba que **esta ventana no los ejercita**."
                      " Un evento raro puede necesitar más años o condiciones que el golden no alcanza.\n")
        lineas.append(_tabla([[f"`{e}`", f"`{n}`"] for e, n in handlers_muertos],
                             ["Evento", "Handler"]))
    else:
        lineas.append("Ninguno: todos los handlers suscritos se invocaron al menos una vez.")

    lineas.append("\n## 3. Eventos consumidos que no se emitieron en la ventana\n")
    if eventos_sin_emitir:
        lineas.append(_tabla([[f"`{e}`"] for e in eventos_sin_emitir], ["Evento"]))
    else:
        lineas.append("Ninguno.")

    lineas.append("\n## 4. Módulos que no emitieron ningún evento\n")
    if modulos_sin_eventos:
        lineas.append(_tabla([[f"`{m}`"] for m in modulos_sin_eventos], ["Módulo"]))
    else:
        lineas.append("Ninguno.")

    lineas.append("\n## 5. Errores de handler (contados, no silenciados)\n")
    if errores:
        lineas.append(_tabla([[f"`{e}`", f"`{n}`", str(c)] for (e, n), c in sorted(errores.items())],
                             ["Evento", "Handler", "Errores"]))
    else:
        lineas.append("Ninguno: todos los handlers corrieron sin excepción.")

    lineas.append("\n## 6. Límites\n")
    lineas.append("- Una ventana corta no demuestra no-emergencia: solo lista lo no ejercitado.")
    lineas.append("- La atribución de emisiones es por tick de módulo; los eventos emitidos"
                  " dentro de un handler se atribuyen al módulo que disparó el tick.")
    lineas.append("- No se instrumentan escrituras de estado: el grafo estático (`CONTRATOS.md`)"
                  " cubre esa parte.")

    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"anio: {estado.year:,} | eventos: {sum(emitidos.values())} | tipos: {len(emitidos)}")
    print(f"handlers: {len(handlers)} | invocados: {len(invocados)} | muertos en ventana: {len(handlers_muertos)}")
    print(f"handlers muertos: {handlers_muertos}")
    print(f"eventos consumidos sin emitir: {eventos_sin_emitir}")
    print(f"modulos sin eventos: {modulos_sin_eventos}")
    print(f"errores de handler: {dict(errores)}")
    print(f"salida: {salida}")
    if "--check" in sys.argv and sum(errores.values()):
        print("CHECK FALLIDO: hubo errores de handler")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
