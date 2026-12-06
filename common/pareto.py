"""Dominancia, hipervolumen tridimensional y diversidad."""
import itertools
import math

EPS = 1e-8


def debilmente_domina(a, b):
    return all(x <= y + EPS for x, y in zip(a, b))


def objetivos(solucion):
    return solucion['distance'], solucion['risk'], solucion['charges']


def agregar(frente, solucion):
    """Conservar una ruta por vector; no almacenar duplicados objetivos."""
    valor = objetivos(solucion)
    if any(debilmente_domina(objetivos(s), valor) for s in frente):
        return False
    frente[:] = [s for s in frente if not debilmente_domina(valor, objetivos(s))]
    frente.append(solucion)
    return True


def hipervolumen(puntos, referencia):
    """Volumen de la unión de cajas [p, referencia], para minimización."""
    puntos = [p for p in puntos if all(p[i] < referencia[i] for i in range(3))]
    xs = sorted(set([p[0] for p in puntos] + [referencia[0]]))
    volumen = 0.0
    for x, siguiente_x in zip(xs, xs[1:]):
        activos = [p for p in puntos if p[0] <= x]
        ys = sorted(set([p[1] for p in activos] + [referencia[1]]))
        area = 0.0
        for y, siguiente_y in zip(ys, ys[1:]):
            z = min(p[2] for p in activos if p[1] <= y)
            area += (siguiente_y - y) * (referencia[2] - z)
        volumen += (siguiente_x - x) * area
    return volumen


def normalizar(frente, referencia):
    return [tuple(x / r for x, r in zip(objetivos(s), referencia)) for s in frente]


def diversidad(puntos):
    pares = list(itertools.combinations(puntos, 2))
    if not pares:
        return 0.0
    return sum(math.dist(a, b) for a, b in pares) / len(pares)
