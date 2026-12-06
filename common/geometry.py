"""Geometría plana: los bordes de los polígonos también están prohibidos."""
import math

EPS = 1e-9


def orientacion(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def en_segmento(a, b, p):
    return (abs(orientacion(a, b, p)) <= EPS
            and min(a[0], b[0]) - EPS <= p[0] <= max(a[0], b[0]) + EPS
            and min(a[1], b[1]) - EPS <= p[1] <= max(a[1], b[1]) + EPS)


def intersecan(a, b, c, d):
    """Incluye cruces, contactos en extremos y solapamientos colineales."""
    o1, o2 = orientacion(a, b, c), orientacion(a, b, d)
    o3, o4 = orientacion(c, d, a), orientacion(c, d, b)
    if o1 * o2 < -EPS and o3 * o4 < -EPS:
        return True
    return (en_segmento(a, b, c) or en_segmento(a, b, d)
            or en_segmento(c, d, a) or en_segmento(c, d, b))


def dentro(p, poligono):
    """Regla del rayo horizontal; el borde se considera interior."""
    interior = False
    for i, a in enumerate(poligono):
        b = poligono[(i + 1) % len(poligono)]
        if en_segmento(a, b, p):
            return True
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x:
                interior = not interior
    return interior


def visible(a, b, poligonos):
    for poligono in poligonos:
        if dentro(a, poligono) or dentro(b, poligono):
            return False
        for i, c in enumerate(poligono):
            d = poligono[(i + 1) % len(poligono)]
            if intersecan(a, b, c, d):
                return False
    return True


def peso_segmento(a, b, datos):
    distancia = math.dist(a, b)
    exposicion = 0.02
    # Ocho muestras de punto medio: aproximación del riesgo sobre el segmento.
    for zona in datos.get('sensitive_zones', []):
        suma = 0.0
        for k in range(8):
            t = (k + 0.5) / 8
            p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
            suma += max(0, 1 - math.dist(p, zona['center']) / zona['radius'])
        exposicion += zona['weight'] * suma / 8
    viento = datos.get('wind', [0.15, 0])
    proyeccion = (viento[0] * (b[0] - a[0]) + viento[1] * (b[1] - a[1])) / distancia
    energia = max(1, math.ceil(distancia * max(0.1, 1 + proyeccion)))
    return distancia, distancia * exposicion, energia
