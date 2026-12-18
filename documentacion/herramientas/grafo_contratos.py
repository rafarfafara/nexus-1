"""A8 -- Grafo de contratos NEXUS-0 (estatico, solo lectura).

Responde, sin ejecutar la simulacion:
  modulo -> campos de SimState que escribe/lee -> eventos que emite -> modulos que consumen.

No modifica el motor. Salida: CONTRATOS.md + resumen por stdout.
Aproximacion estatica: no resuelve alias, getattr() ni tipos de evento
calculados en runtime; esos casos se reportan como "dinamicos", no se adivinan.

Uso:
  python grafo_contratos.py [ruta_motor] [ruta_salida.md]
"""

from __future__ import annotations

import ast
import sys
from collections import defaultdict
from pathlib import Path

MUTADORES = {
    "append", "extend", "insert", "add", "update", "pop", "remove",
    "discard", "clear", "setdefault", "sort", "reverse",
}


def _cadena_atributos(nodo: ast.AST) -> list[str]:
    """['state','market','price'] para state.market.price; [] si no arranca en un Name."""
    partes: list[str] = []
    while isinstance(nodo, ast.Attribute):
        partes.append(nodo.attr)
        nodo = nodo.value
    if isinstance(nodo, ast.Name):
        partes.append(nodo.id)
        return list(reversed(partes))
    return []


def _campo_state(nodo: ast.AST, raices: set[str], campos: set[str]) -> str | None:
    """Busca `<raiz>.<campo>` en cualquier posicion: cubre `state.x` y `self.state.x`."""
    cadena = _cadena_atributos(nodo)
    for i, parte in enumerate(cadena[:-1]):
        if parte in raices and cadena[i + 1] in campos:
            return cadena[i + 1]
    return None


def _campos_state(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    campos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ClassDef) and nodo.name == "SimState":
            for hijo in nodo.body:
                if isinstance(hijo, ast.AnnAssign) and isinstance(hijo.target, ast.Name):
                    campos.add(hijo.target.id)
    return campos


def _eventos_definidos(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    eventos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ClassDef) and nodo.name == "EventType":
            for hijo in nodo.body:
                if isinstance(hijo, ast.Assign):
                    for objetivo in hijo.targets:
                        if isinstance(objetivo, ast.Name):
                            eventos.add(objetivo.id)
    return eventos


def _campos_inicializados(rutas: list[Path], campos: set[str]) -> set[str]:
    """Campos pasados por keyword al construir SimState(...): no son 'nunca escritos'."""
    inicializados: set[str] = set()
    for ruta in rutas:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) \
                    and nodo.func.id == "SimState":
                for kw in nodo.keywords:
                    if kw.arg in campos:
                        inicializados.add(kw.arg)
    return inicializados


class Contrato:
    def __init__(self, archivo: str):
        self.archivo = archivo
        self.escribe: set[str] = set()
        self.lee: set[str] = set()
        self.toca: set[str] = set()
        self.emite: set[str] = set()
        self.consume: set[str] = set()
        self.emisiones_dinamicas = 0
        self.consumos_dinamicos = 0


def _analizar(ruta: Path, campos: set[str], raices: set[str]) -> Contrato:
    c = Contrato(ruta.name)
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))

    def marcar_escritura(objetivo: ast.AST) -> None:
        if isinstance(objetivo, (ast.Tuple, ast.List)):
            for el in objetivo.elts:
                marcar_escritura(el)
            return
        if isinstance(objetivo, ast.Subscript):
            marcar_escritura(objetivo.value)
            return
        campo = _campo_state(objetivo, raices, campos)
        if campo:
            c.escribe.add(campo)

    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            objetivos = nodo.targets if isinstance(nodo, ast.Assign) else [nodo.target]
            for objetivo in objetivos:
                marcar_escritura(objetivo)

        if isinstance(nodo, ast.Call):
            f = nodo.func
            es_on = isinstance(f, ast.Attribute) and f.attr == "on"
            es_of_type = isinstance(f, ast.Attribute) and f.attr == "of_type"

            # self.bus.on(EventType.X, cb)
            if es_on:
                if nodo.args and isinstance(nodo.args[0], ast.Attribute) \
                        and isinstance(nodo.args[0].value, ast.Name) \
                        and nodo.args[0].value.id == "EventType":
                    c.consume.add(nodo.args[0].attr)
                else:
                    c.consumos_dinamicos += 1

            # Event(type=EventType.X, ...) y _emit(EventType.X, ...)
            candidatos = list(nodo.args) + [k.value for k in nodo.keywords if k.arg]
            for arg in candidatos:
                if isinstance(arg, ast.Attribute) and isinstance(arg.value, ast.Name) \
                        and arg.value.id == "EventType":
                    if not es_on and not es_of_type:
                        c.emite.add(arg.attr)

            # Event(type=<variable>) no resoluble estaticamente
            if isinstance(f, ast.Name) and f.id == "Event":
                kw = {k.arg: k.value for k in nodo.keywords if k.arg}
                tipo = kw.get("type")
                if tipo is not None and not (
                        isinstance(tipo, ast.Attribute) and isinstance(tipo.value, ast.Name)
                        and tipo.value.id == "EventType"):
                    c.emisiones_dinamicas += 1

            # state.algo.mutador(...) cuenta como escritura directa
            if isinstance(f, ast.Attribute) and f.attr in MUTADORES:
                campo = _campo_state(f.value, raices, campos)
                if campo:
                    c.escribe.add(campo)

            # cualquier state.algo.metodo(...) puede mutar: se registra como "toca"
            if isinstance(f, ast.Attribute):
                campo = _campo_state(f.value, raices, campos)
                if campo and f.attr not in MUTADORES and not f.attr.startswith("__"):
                    c.toca.add(campo)

        if isinstance(nodo, ast.Attribute) and isinstance(nodo.ctx, ast.Load):
            campo = _campo_state(nodo, raices, campos)
            if campo:
                c.lee.add(campo)

    return c


def _tabla(filas: list[list[str]], encabezado: list[str]) -> str:
    out = ["| " + " | ".join(encabezado) + " |",
           "|" + "|".join("---" for _ in encabezado) + "|"]
    for fila in filas:
        out.append("| " + " | ".join(fila) + " |")
    return "\n".join(out)


def main() -> int:
    check = "--check" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    motor = Path(args[0]) if len(args) > 0 else Path(__file__).resolve().parents[2] / "nexus0_memoria"
    salida = Path(args[1]) if len(args) > 1 else Path(__file__).resolve().parent.parent / "CONTRATOS.md"

    state_py = motor / "core" / "state.py"
    types_py = motor / "core" / "types.py"
    campos = _campos_state(state_py)
    if not campos:
        print(f"ERROR: no se encontro SimState en {state_py}")
        return 2
    eventos_definidos = _eventos_definidos(types_py) if types_py.exists() else set()

    rutas: list[tuple[Path, set[str]]] = []
    for ruta in sorted((motor / "modules").glob("m*.py")):
        rutas.append((ruta, {"state"}))
    for ruta in sorted((motor / "core").glob("*.py")):
        rutas.append((ruta, {"self"} if ruta.name == "state.py" else {"state"}))
    main_py = motor / "main.py"
    if main_py.exists():
        rutas.append((main_py, {"state"}))

    inicializados = _campos_inicializados([r for r, _ in rutas], campos)

    contratos: list[Contrato] = []
    for ruta, raices in rutas:
        c = _analizar(ruta, campos, raices)
        if ruta.parent.name in ("core",):
            c.archivo = f"core/{ruta.name}"
        elif ruta.name == "main.py":
            c.archivo = "main.py"
        contratos.append(c)

    escritores: dict[str, set[str]] = defaultdict(set)
    lectores: dict[str, set[str]] = defaultdict(set)
    tocan: dict[str, set[str]] = defaultdict(set)
    emisores: dict[str, set[str]] = defaultdict(set)
    consumidores: dict[str, set[str]] = defaultdict(set)
    for c in contratos:
        for campo in c.escribe:
            escritores[campo].add(c.archivo)
        for campo in c.lee:
            lectores[campo].add(c.archivo)
        for campo in c.toca:
            tocan[campo].add(c.archivo)
        for ev in c.emite:
            emisores[ev].add(c.archivo)
        for ev in c.consume:
            consumidores[ev].add(c.archivo)

    eventos_emitidos = set(emisores)
    eventos_consumidos = set(consumidores)
    sin_lectura = sorted(f for f in campos if escritores.get(f) and not lectores.get(f))
    candidatos_muertos = [f for f in sin_lectura if not tocan.get(f)]
    solo_mutados = sorted(f for f in campos
                          if not escritores.get(f) and tocan.get(f) and f not in inicializados)
    nunca_escritos = sorted(f for f in campos if not escritores.get(f) and f not in inicializados
                            and not tocan.get(f))
    consumidos_sin_emisor = sorted(eventos_consumidos - eventos_emitidos)
    emitidos_sin_consumidor = sorted(eventos_emitidos - eventos_consumidos)
    definidos_sin_emisor = sorted(eventos_definidos - eventos_emitidos)
    modulos_mudos = [c.archivo for c in contratos
                     if c.archivo.startswith("m") and c.archivo != "main.py"
                     and not c.escribe and not c.lee and not c.emite and not c.consume]

    lineas: list[str] = []
    lineas.append("# CONTRATOS — grafo módulo → estado → evento → consumidor\n")
    lineas.append("*Generado por `herramientas/grafo_contratos.py` (A8). Análisis estático, "
                  "solo lectura: no ejecuta la simulación ni modifica el motor.*\n")
    lineas.append(f"- Motor: `{motor}`")
    lineas.append(f"- Campos de `SimState`: **{len(campos)}**")
    lineas.append(f"- Módulos analizados: **{sum(1 for c in contratos if c.archivo.startswith('m') and c.archivo != 'main.py')}**")
    lineas.append(f"- Campos escritos: **{sum(1 for f in campos if escritores.get(f))}** · "
                  f"leídos: **{sum(1 for f in campos if lectores.get(f))}** · "
                  f"mutados por método: **{len(solo_mutados)}**")
    lineas.append(f"- Eventos definidos: **{len(eventos_definidos)}** · "
                  f"emitidos: **{len(eventos_emitidos)}** · "
                  f"consumidos con `bus.on`: **{len(eventos_consumidos)}**\n")

    lineas.append("## 1. Módulos\n")
    filas = []
    for c in contratos:
        if not c.archivo.startswith("m") or c.archivo == "main.py":
            continue
        filas.append([
            f"`{c.archivo}`",
            ", ".join(f"`{x}`" for x in sorted(c.escribe)) or "—",
            ", ".join(f"`{x}`" for x in sorted(c.lee)) or "—",
            ", ".join(f"`{x}`" for x in sorted(c.emite)) or "—",
            ", ".join(f"`{x}`" for x in sorted(c.consume)) or "—",
        ])
    lineas.append(_tabla(filas, ["Módulo", "Escribe estado", "Lee estado", "Emite", "Consume"]))

    lineas.append("\n## 2. Campos escritos sin lectura estática\n")
    if sin_lectura:
        lineas.append("Se actualizan y ningún archivo del motor los vuelve a leer. Si el export"
                      " los serializa (`asdict`/JSON), son **salida**, no cableado muerto.\n")
        filas = []
        for f in sin_lectura:
            filas.append([f"`{f}`", ", ".join(sorted(escritores[f])),
                          "sí" if tocan.get(f) else "no"])
        lineas.append(_tabla(filas, ["Campo", "Escrito por", "¿Mutado por método?"]))
    else:
        lineas.append("Ninguno: todo campo escrito tiene al menos un lector en el motor.")

    lineas.append("\n### 2b. Candidatos a cableado muerto (sin lectura y sin método)\n")
    if candidatos_muertos:
        lineas.append(_tabla([[f"`{f}`", ", ".join(sorted(escritores[f]))] for f in candidatos_muertos],
                             ["Campo", "Escrito por"]))
    else:
        lineas.append("Ninguno.")

    lineas.append("\n## 3. Campos sin asignación directa\n")
    if solo_mutados:
        lineas.append("Se inicializan por constructor/default y solo se mutan mediante métodos"
                      " (`state.territory.claim(...)`): el análisis no los cuenta como escritura"
                      " directa, pero están vivos.\n")
        lineas.append(_tabla([[f"`{f}`", ", ".join(sorted(tocan[f]))] for f in solo_mutados],
                             ["Campo", "Mutado desde"]))
    else:
        lineas.append("Ninguno.")
    if nunca_escritos:
        lineas.append("\n**Declarados sin escritura, mutación ni inicialización detectada:**\n")
        lineas.append(_tabla([[f"`{f}`"] for f in nunca_escritos], ["Campo"]))
    if inicializados:
        lineas.append("\nInicializados por constructor (no cuentan como escritura): "
                      + ", ".join(f"`{f}`" for f in sorted(inicializados)) + ".")

    lineas.append("\n## 4. Eventos consumidos que nadie emite\n")
    if consumidos_sin_emisor:
        lineas.append("Handler suscrito a un evento sin emisor estático: cableado muerto"
                      " (o emisión dinámica no resuelta).\n")
        lineas.append(_tabla([[f"`{e}`", ", ".join(sorted(consumidores[e]))] for e in consumidos_sin_emisor],
                             ["Evento", "Consumidores"]))
    else:
        lineas.append("Ninguno: todo `bus.on` tiene al menos un emisor estático.")

    lineas.append("\n## 5. Eventos definidos que nunca se emiten\n")
    if definidos_sin_emisor:
        lineas.append("Ningún handler está suscrito a ellos: no es cableado muerto."
                      " Son enum reservado, o categorías de `m21` que se observan por campo"
                      " exportado y no por evento. Se listan para no confundir «sin emisor»"
                      " con «sin observación».\n")
        lineas.append(_tabla([[f"`{e}`"] for e in definidos_sin_emisor], ["EventType"]))
    else:
        lineas.append("Ninguno.")

    lineas.append("\n## 6. Eventos emitidos sin consumidor\n")
    lineas.append(f"**{len(emitidos_sin_consumidor)}** eventos se emiten y no tienen `bus.on`."
                  " Por diseño son historia/export (el Observador los lee del log), no reactividad."
                  " Se listan completos para que la distinción sea explícita, no supuesta.\n")
    lineas.append(_tabla([[f"`{e}`", ", ".join(sorted(emisores[e]))] for e in emitidos_sin_consumidor],
                         ["Evento", "Emitido por"]))

    lineas.append("\n## 7. Módulos sin efecto sobre el estado ni eventos\n")
    if modulos_mudos:
        lineas.append(_tabla([[f"`{m}`"] for m in modulos_mudos], ["Módulo"]))
    else:
        lineas.append("Ninguno.")

    lineas.append("\n## 8. Límites de este análisis\n")
    lineas.append("- No resuelve alias (`s = state`), `getattr`, ni tipos de evento calculados.")
    lineas.append("- Un campo leído solo por el export aparece como «sin lectura»: el script"
                  " no puede distinguir export de código muerto sin revisar el consumidor final.")
    lineas.append("- `toca` registra llamadas `state.campo.metodo(...)`: puede mutar, pero el"
                  " script no verifica que efectivamente mute (métodos de lectura también caen ahí).")
    lineas.append("- No prueba conducta: prueba **cableado**. La conducta está cubierta por"
                  " `tests/test_fase3_comportamiento*.py`.")
    lineas.append(f"- Emisiones dinámicas no resueltas: **{sum(c.emisiones_dinamicas for c in contratos)}**;"
                  f" consumos dinámicos: **{sum(c.consumos_dinamicos for c in contratos)}**.")

    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"campos SimState: {len(campos)}")
    print(f"escritos: {sum(1 for f in campos if escritores.get(f))} | leidos: {sum(1 for f in campos if lectores.get(f))}")
    print(f"sin lectura: {len(sin_lectura)} | candidatos muertos: {len(candidatos_muertos)} {candidatos_muertos}")
    print(f"solo mutados por metodo: {solo_mutados}")
    print(f"nunca escritos: {len(nunca_escritos)} {nunca_escritos}")
    print(f"eventos definidos: {len(eventos_definidos)} | emitidos: {len(eventos_emitidos)} | consumidos: {len(eventos_consumidos)}")
    print(f"consumidos sin emisor: {len(consumidos_sin_emisor)} {consumidos_sin_emisor}")
    print(f"definidos sin emisor: {len(definidos_sin_emisor)} {definidos_sin_emisor}")
    print(f"emitidos sin consumidor: {len(emitidos_sin_consumidor)}")
    print(f"modulos mudos: {modulos_mudos}")
    print(f"salida: {salida}")
    if check:
        if consumidos_sin_emisor:
            print(f"CHECK FALLIDO: eventos consumidos sin emisor: {consumidos_sin_emisor}")
            return 1
        print("CHECK OK: todo bus.on tiene emisor estatico")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
