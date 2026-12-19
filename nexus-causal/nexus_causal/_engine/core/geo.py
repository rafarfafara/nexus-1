"""
NEXUS 0: Utilidades geometricas para el planeta.

Distribucion de puntos sobre la esfera (semillas de placas tectonicas) y
asignacion de Voronoi esferico: cada celda del grid pertenece a la placa
cuyo centroide esta angularmente mas cerca.
"""

from __future__ import annotations
import math

from core.noise import latlon_to_xyz


def fibonacci_sphere(n: int) -> list[tuple[float, float]]:
    """N puntos distribuidos uniformemente sobre la esfera (lat, lon en grados).

    Espiral de Fibonacci: evita el amontonamiento en los polos que da un
    grid lat/lon regular, sin necesitar aleatoriedad.
    """
    points = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))  # ~2.399963 rad
    for i in range(n):
        y = 1 - (i / (n - 1)) * 2 if n > 1 else 0.0  # de 1 a -1
        radius_at_y = math.sqrt(max(0.0, 1 - y * y))
        theta = golden_angle * i
        x = math.cos(theta) * radius_at_y
        z = math.sin(theta) * radius_at_y
        lat = math.degrees(math.asin(max(-1.0, min(1.0, y))))
        lon = math.degrees(math.atan2(z, x))
        points.append((lat, lon))
    return points


def dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def nearest_point_index(lat: float, lon: float,
                         points_xyz: list[tuple[float, float, float]]) -> int:
    """Indice del punto angularmente mas cercano a (lat, lon).

    Usa producto punto (mayor = mas cercano) sobre la esfera unitaria, que
    evita calcular arcos/distancias reales y es monotono con el angulo.
    """
    p = latlon_to_xyz(lat, lon)
    best_i, best_dot = 0, -2.0
    for i, q in enumerate(points_xyz):
        d = dot(p, q)
        if d > best_dot:
            best_dot, best_i = d, i
    return best_i


def angular_distance(a_xyz: tuple[float, float, float],
                      b_xyz: tuple[float, float, float]) -> float:
    """Distancia angular en radianes entre dos puntos unitarios."""
    d = max(-1.0, min(1.0, dot(a_xyz, b_xyz)))
    return math.acos(d)


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Rumbo inicial (grados, 0 a 360) del punto 1 hacia el punto 2, sobre la
    esfera (formula estandar de navegacion, correcta en los polos)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)
    y = math.sin(dlambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    theta = math.atan2(y, x)
    return (math.degrees(theta) + 360.0) % 360.0
