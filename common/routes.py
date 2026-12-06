"""Construcción y comprobación de circuitos sobre el grafo de servicio."""
import math

from common.geometry import visible, peso_segmento
from common.model import bateria_final

PESOS = [(0.7, 0.2, 0.1), (0.2, 0.7, 0.1), (0.2, 0.2, 0.6),
         (0.45, 0.45, 0.1), (0.4, 0.1, 0.5), (0.1, 0.4, 0.5)]


def coste(solucion, pesos):
    return (pesos[0] * solucion['distance'] / 100
            + pesos[1] * solucion['risk'] / 50 + pesos[2] * solucion['charges'])


def elegir_tramo(modelo, u, v, bateria, pesos):
    mejor = None
    valor = math.inf
    for tramo in modelo['legs'][u, v]:
        restante = bateria_final(tramo, bateria)
        if restante is None:
            continue
        # Reserva heurística: poder alcanzar alguna estación tras una entrega.
        if v != 0 and restante < modelo['reserve'][v]:
            continue
        nuevo = coste(tramo, pesos)
        if nuevo < valor:
            mejor, valor = tramo, nuevo
    return mejor


def solucion(orden, tramos):
    return {'visits': orden, 'legs': tramos,
            'distance': sum(t['distance'] for t in tramos),
            'risk': sum(t['risk'] for t in tramos),
            'charges': sum(t['charges'] for t in tramos)}


def evaluar_orden(modelo, orden, pesos):
    bateria = modelo['capacity']
    tramos = []
    anterior = 0
    for siguiente in list(orden) + [0]:
        tramo = elegir_tramo(modelo, anterior, siguiente, bateria, pesos)
        if tramo is None:
            return None
        bateria = bateria_final(tramo, bateria)
        tramos.append(tramo)
        anterior = siguiente
    return solucion(list(orden), tramos)


def validar(modelo, ruta):
    """Recalcula geometría, costes y batería a partir de los segmentos reales."""
    assert sorted(ruta['visits']) == list(range(1, modelo['n'] + 1))
    assert len(ruta['legs']) == modelo['n'] + 1
    bateria = modelo['capacity']
    anterior = 0
    d = r = 0.0
    recargas = 0
    for destino, tramo in zip(ruta['visits'] + [0], ruta['legs']):
        assert len(tramo['hops']) == len(tramo['stops']) + 1
        for final, arco in zip(tramo['stops'] + [destino], tramo['hops']):
            camino = arco['path']
            assert camino[0] == anterior and camino[-1] == final
            assert all(i >= modelo['n'] + 1 + len(modelo['stations']) for i in camino[1:-1])
            consumo = 0
            for u, v in zip(camino, camino[1:]):
                a, b = modelo['points'][u], modelo['points'][v]
                assert visible(a, b, modelo['data']['no_fly'])
                dd, rr, ee = peso_segmento(a, b, modelo['data'])
                d += dd
                r += rr
                consumo += ee
            bateria -= consumo
            assert bateria >= 0
            if final in modelo['stations']:
                bateria = modelo['capacity']
                recargas += 1
            anterior = final
    assert anterior == 0
    assert math.isclose(d, ruta['distance'], rel_tol=1e-8)
    assert math.isclose(r, ruta['risk'], rel_tol=1e-8)
    assert recargas == ruta['charges']
    return True
