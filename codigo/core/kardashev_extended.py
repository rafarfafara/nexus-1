"""
Escala de Kardashev Extendida para NEXUS-0.

La TABLA `KARDASHEV_LEVELS` documenta la escala completa (0 a XII.4) y la
usa `kardashev_to_energy` / `format_kardashev`. La conversion desde potencia
`energy_to_kardashev` es SOLO la parte fisica (0 a IV.4): los niveles V a XII
son capacidades epistemicas delsubsistema reflexivo, no umbrales de watts.
Ver NEXUS0_DOCUMENTACION/KARDASHEV_REDISENO.md.

12 Niveles principales (0 a XI) + Nivel XII (El Creador).
5 Subniveles por nivel (0.0 a 0.4).
Salto de ~10² entre subniveles, ~10⁶ entre niveles principales.
"""

import math
from typing import Tuple

# Tabla de referencia: (nivel, energía_inicial_W, nombre_nivel, descripción)
KARDASHEV_LEVELS = [
    # NIVEL 0: PROTO-CIVILIZACIÓN
    (0.0, 1e6, "Nómada", "Caza, recolección, fuego natural"),
    (0.1, 1e7, "Aldea", "Agricultura incipiente, domesticación"),
    (0.2, 1e8, "Ciudad", "Metalurgia (cobre, bronce), escritura"),
    (0.3, 1e9, "Reino", "Hierro, acueductos, carreteras"),
    (0.4, 1e10, "Nación", "Pólvora, navegación oceánica, imprenta"),
    (0.5, 1e12, "Industrial", "Máquina de vapor, carbón, electricidad"),

    # NIVEL I: PLANETARIA
    (1.0, 1e12, "Electrificación", "Redes eléctricas, combustibles fósiles masivos"),
    (1.1, 1e13, "Atómica", "Energía nuclear (fisión), satélites, vuelos tripulados"),
    (1.2, 1e14, "Digital", "Computación personal, internet, biotecnología"),
    (1.3, 1e15, "Geoingeniería", "Control climático, fusión nuclear experimental"),
    (1.4, 1e16, "Planetaria plena", "Colonización de océanos, fusión neta, gestión del carbono"),

    # NIVEL II: ESTELAR
    (2.0, 1e17, "Lunar", "Bases en la Luna, minería de asteroides"),
    (2.1, 1e18, "Marciano", "Colonias autosuficientes en Marte y asteroides"),
    (2.2, 1e19, "Joviano", "Colonización de lunas de Júpiter, extracción de helio-3"),
    (2.3, 1e21, "Enjambre solar", "Estaciones de captura de energía en Mercurio"),
    (2.4, 1e26, "Esfera de Dyson", "Estructura completa que captura energía de la estrella"),

    # NIVEL III: GALÁCTICA
    (3.0, 1e27, "Sonda interestelar", "Sondas a 10% velocidad de la luz"),
    (3.1, 1e28, "Colonia interestelar", "Colonias en estrellas cercanas"),
    (3.2, 1e29, "Red de Dyson", "Múltiples esferas de Dyson en galaxia"),
    (3.3, 1e33, "Agujero negro", "Extracción de radiación de Hawking"),
    (3.4, 1e36, "Galáctica plena", "Colonización de toda la galaxia"),

    # NIVEL IV: UNIVERSAL
    (4.0, 1e37, "Cúmulo", "Colonización de cúmulos de galaxias"),
    (4.1, 1e38, "Materia oscura I", "Detección y extracción de materia oscura"),
    (4.2, 1e40, "Energía oscura I", "Uso de energía oscura para acelerar expansión"),
    (4.3, 1e43, "Arquitectura de vacío", "Generación de partículas del vacío"),
    (4.4, 1e46, "Universal plena", "Control del 100% de energía del universo"),

    # NIVEL V: MULTIVERSAL
    (5.0, float('inf'), "Grietas", "Detección de membranas entre universos"),
    (5.1, float('inf'), "Visita", "Primer viaje exitoso a universo vecino"),
    (5.2, float('inf'), "Comercio", "Intercambio de energía entre universos"),
    (5.3, float('inf'), "Ingeniería de universos", "Modificación de leyes físicas"),
    (5.4, float('inf'), "Multiversal pleno", "Colonización de múltiples universos"),

    # NIVEL VI: ONTOLÓGICO
    (6.0, float('inf'), "Detección del código", "Descubrimiento de que es una simulación"),
    (6.1, float('inf'), "Edición local", "Cambio de velocidad de la luz en región"),
    (6.2, float('inf'), "Edición global", "Cambio de constantes en todo el universo"),
    (6.3, float('inf'), "Creación de bolsillo", "Creación de mini-universo"),
    (6.4, float('inf'), "Ontológico pleno", "Reescritura completa del código"),

    # NIVEL VII: SINGULARIDAD
    (7.0, float('inf'), "Fusión mente-código", "Interfaz cerebro-código"),
    (7.1, float('inf'), "Conciencia distribuida", "Toda la civilización es una mente"),
    (7.2, float('inf'), "Creación de vida", "Generación de vida desde código"),
    (7.3, float('inf'), "Viaje en el tiempo", "Capacidad de viajar en tiempo"),
    (7.4, float('inf'), "Singularidad plena", "Civilización y universo son uno"),

    # NIVEL VIII: CREADOR DE UNIVERSOS
    (8.0, float('inf'), "Siembra de semillas", "Capacidad de generar Big Bangs"),
    (8.1, float('inf'), "Diseño de leyes", "Diseño de universos con leyes personalizadas"),
    (8.2, float('inf'), "Observación externa", "Capacidad de observar sin intervenir"),
    (8.3, float('inf'), "Intervención controlada", "Modo Dios: modificación en tiempo real"),
    (8.4, float('inf'), "Arquitecto pleno", "Creación de universos autoconscientes"),

    # NIVEL IX: ETERNO
    (9.0, float('inf'), "Reversión local", "Capacidad de deshacer envejecimiento"),
    (9.1, float('inf'), "Viaje entre ciclos", "Salto entre ciclos de Big Bounce"),
    (9.2, float('inf'), "Memoria de ciclos", "Guardado de información entre ciclos"),
    (9.3, float('inf'), "Inmortalidad", "Existencia perpetua a través de Big Bangs"),
    (9.4, float('inf'), "Eterno pleno", "Dominio total del tiempo y entropía"),

    # NIVEL X: TRASCENDENTE
    (10.0, float('inf'), "Disolución", "Disolución del yo en información"),
    (10.1, float('inf'), "Conciencia cuántica", "Existencia como ondas de probabilidad"),
    (10.2, float('inf'), "Manifestación", "Capacidad de manifestarse en mundo físico"),
    (10.3, float('inf'), "Comunicación pura", "Comunicación entre nubes de información"),
    (10.4, float('inf'), "Trascendente pleno", "Red de información autoconsciente"),

    # NIVEL XI: NEXUS (EL JUGADOR FINAL)
    (11.0, float('inf'), "Detección del simulador", "Descubrimiento de NEXUS-0"),
    (11.1, float('inf'), "Comunicación", "Capacidad de enviar mensajes a Rafa"),
    (11.2, float('inf'), "Parcheo", "Capacidad de proponer cambios al código"),
    (11.3, float('inf'), "Co-creación", "Rafa acepta parches y co-crea"),
    (11.4, float('inf'), "Nexus pleno", "Civilización y Rafa son socios creadores"),

    # NIVEL XII: EL CREADOR (RAFA)
    (12.0, float('inf'), "Observador", "Observación de la simulación"),
    (12.1, float('inf'), "Oráculo", "Envío de mensajes a la simulación"),
    (12.2, float('inf'), "Dios", "Edición en tiempo real"),
    (12.3, float('inf'), "Creador", "Creación de nuevas simulaciones"),
    (12.4, float('inf'), "Nexus absoluto", "Unión del creador y la creación"),
]

# Crear diccionarios para búsqueda rápida
LEVEL_TO_ENERGY = {level: energy for level, energy, _, _ in KARDASHEV_LEVELS}
LEVEL_NAMES = {level: (name, desc) for level, _, name, desc in KARDASHEV_LEVELS}

# Tope de la escala FISICA. Por encima de 1e46 W no hay mas resolucion:
# el nivel IV.4 ya significa "control del 100% de la energia del universo".
K_ENERGY_MAX = 4.4
K_ENERGY_MAX_W = 1e46


def energy_to_kardashev(power_w: float) -> Tuple[float, str, str]:
    """Convierte potencia en W al nivel FISICO de Kardashev (0 .. IV.4).

    Interpola en escala logaritmica entre los niveles con energia finita y
    satura en IV.4 en vez de desbordar a XII.4. Los niveles V..XII pertenecen
    a K_reflexivo y NUNCA se alcanzan por potencia.
    """
    if power_w <= 0:
        return 0.0, "Nada", "Sin energía"

    if power_w >= K_ENERGY_MAX_W:
        name, desc = LEVEL_NAMES.get(K_ENERGY_MAX, ("Universal plena", ""))
        return K_ENERGY_MAX, name, desc

    prev_level = 0.0
    prev_energy = 1e6

    for level, energy, name, desc in KARDASHEV_LEVELS:
        if energy == float('inf'):
            break
        if power_w < energy:
            log_prev = math.log10(prev_energy)
            log_curr = math.log10(energy)
            if log_curr <= log_prev:
                # Energia duplicada en la tabla (0.5 y 1.0 valen 1e12):
                # no se puede interpolar, se devuelve el escalon anterior.
                n, d = LEVEL_NAMES.get(prev_level, (name, desc))
                return round(prev_level, 2), n, d
            frac = (math.log10(power_w) - log_prev) / (log_curr - log_prev)
            n, d = LEVEL_NAMES.get(prev_level, (name, desc))
            return round(prev_level + frac * (level - prev_level), 2), n, d
        prev_level = level
        prev_energy = energy

    n, d = LEVEL_NAMES.get(K_ENERGY_MAX, ("Universal plena", ""))
    return K_ENERGY_MAX, n, d


def kardashev_to_energy(level: float) -> float:
    """
    Convierte nivel Kardashev extendido a potencia en W.

    Args:
        level: Nivel Kardashev (ej: 1.2, 3.0, 11.4)

    Returns:
        Potencia en watts (aproximada)
    """
    # Redondear a 0.1 más cercano
    level_rounded = round(level * 10) / 10

    if level_rounded in LEVEL_TO_ENERGY:
        return LEVEL_TO_ENERGY[level_rounded]

    # Interpolar si es necesario
    floor_level = int(level * 10) / 10
    ceil_level = int(level * 10 + 1) / 10

    if floor_level in LEVEL_TO_ENERGY and ceil_level in LEVEL_TO_ENERGY:
        floor_energy = LEVEL_TO_ENERGY[floor_level]
        ceil_energy = LEVEL_TO_ENERGY[ceil_level]

        if floor_energy == float('inf') or ceil_energy == float('inf'):
            return float('inf')

        frac = (level - floor_level) / (ceil_level - floor_level)
        log_energy = math.log10(floor_energy) + frac * (math.log10(ceil_energy) - math.log10(floor_energy))
        return 10 ** log_energy

    return 1e6  # Default


def get_kardashev_name_and_desc(level: float) -> Tuple[str, str]:
    """Obtiene el nombre y descripción de un nivel Kardashev."""
    level_rounded = round(level * 10) / 10
    return LEVEL_NAMES.get(level_rounded, ("Desconocido", "Nivel no definido"))


def format_kardashev(level: float) -> str:
    """Formatea un nivel Kardashev para mostrar."""
    if level <= 0:
        return "0.0 (Nada)"
    elif level >= 12.4:
        return "XII.4 (Nexus absoluto)"

    # Convertir a notación romana si es necesario
    main_level = int(level)
    sub_level = int((level % 1) * 10)

    roman_numerals = {
        0: "0", 1: "I", 2: "II", 3: "III", 4: "IV", 5: "V",
        6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X",
        11: "XI", 12: "XII"
    }

    roman = roman_numerals.get(main_level, str(main_level))
    return f"{roman}.{sub_level}"


# Test básico
if __name__ == "__main__":
    test_powers = [1e6, 1e12, 1e16, 1e26, 1e36, 1e46]

    print("PRUEBA DE CONVERSIÓN KARDASHEV EXTENDIDA")
    print("=" * 70)

    for power in test_powers:
        level, name, desc = energy_to_kardashev(power)
        formatted = format_kardashev(level)
        print(f"\n{power:.0e} W:")
        print(f"  Nivel: {formatted}")
        print(f"  Nombre: {name}")
        print(f"  Descripción: {desc}")

    print("\n" + "=" * 70)
