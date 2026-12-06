"""Modelo finito compartido: corredores visibles y recargas completas."""
import heapq
import itertools
import json
import math
from pathlib import Path

from common.geometry import dentro, visible, peso_segmento
from common.pareto import debilmente_domina


def cargar(archivo):
    datos = json.loads(Path(archivo).read_text(encoding='utf-8'))
    puntos = [datos['hub']] + datos['destinations'] + datos.get('stations', [])
    if not datos['destinations'] or datos['battery_capacity'] <= 0:
        raise ValueError('Debe haber destinos y batería positiva')
    if len(set(map(tuple, puntos))) != len(puntos):
        raise ValueError('Los puntos de servicio deben tener coordenadas distintas')
    if any(len(p) != 2 or not all(math.isfinite(x) for x in p) for p in puntos):
        raise ValueError('Coordenadas inválidas')
    for pol in datos['no_fly']:
        if len(pol) < 3:
            raise ValueError('Un polígono necesita al menos tres vértices')
        if any(dentro(p, pol) for p in puntos):
            raise ValueError('Un punto de servicio está dentro de una zona no-fly')
    if any(z['radius'] <= 0 or z['weight'] < 0 for z in datos.get('sensitive_zones', [])):
        raise ValueError('Las zonas sensibles necesitan radio positivo y peso no negativo')
    if datos.get('safety_margin', 1) <= 0:
        raise ValueError('El margen de seguridad debe ser positivo')
    return construir(datos)


def camino_corto(inicio, fin, permitidos, aristas, peso_riesgo):
    cola = [(0.0, inicio, [inicio])]
    mejor = {inicio: 0.0}
    while cola:
        coste, u, camino = heapq.heappop(cola)
        if coste > mejor[u] + 1e-9:
            continue
        if u == fin:
            return camino
        for v in permitidos:
            arco = aristas.get((u, v))
            if arco is None:
                continue
            nuevo = coste + arco[0] + peso_riesgo * arco[1]
            if nuevo < mejor.get(v, math.inf) - 1e-9:
                mejor[v] = nuevo
                heapq.heappush(cola, (nuevo, v, camino + [v]))
    return None


def construir(datos):
    n = len(datos['destinations'])
    puntos = [datos['hub']] + datos['destinations'] + datos.get('stations', [])
    servicios = len(puntos)
    margen = datos.get('safety_margin', 1.0)
    # Desvíos fuera de las cajas de los obstáculos; nunca se toca su borde.
    for pol in datos['no_fly']:
        x0, x1 = min(p[0] for p in pol) - margen, max(p[0] for p in pol) + margen
        y0, y1 = min(p[1] for p in pol) - margen, max(p[1] for p in pol) + margen
        for p in [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]:
            if p not in puntos and not any(dentro(p, q) for q in datos['no_fly']):
                puntos.append(p)
    aristas = {}
    for u, a in enumerate(puntos):
        for v, b in enumerate(puntos):
            if u != v and visible(a, b, datos['no_fly']):
                aristas[u, v] = peso_segmento(a, b, datos)
    corredores = {}
    desvios = list(range(servicios, len(puntos)))
    for u in range(servicios):
        for v in range(servicios):
            if u == v:
                continue
            opciones = []
            vistos = set()
            for peso in datos.get('corridor_weights', [0, 0.5, 2]):
                camino = camino_corto(u, v, [u, v] + desvios, aristas, peso)
                if camino is None or tuple(camino) in vistos:
                    continue
                vistos.add(tuple(camino))
                d = r = 0.0
                e = 0
                for a, b in zip(camino, camino[1:]):
                    dd, rr, ee = aristas[a, b]
                    d += dd
                    r += rr
                    e += ee
                opciones.append({'distance': d, 'risk': r, 'energy': e, 'path': camino})
            # Un corredor dominado en distancia, riesgo y energía nunca es necesario.
            corredores[u, v] = [a for a in opciones if not any(
                b is not a and debilmente_domina((b['distance'], b['risk'], b['energy']),
                                                (a['distance'], a['risk'], a['energy']))
                and any(b[k] < a[k] - 1e-8 for k in ['distance', 'risk', 'energy'])
                for b in opciones)]
    modelo = {'data': datos, 'n': n, 'points': puntos,
              'stations': list(range(n + 1, servicios)), 'corridors': corredores,
              'capacity': datos['battery_capacity'], 'legs': {}}
    for u in range(n + 1):
        for v in range(n + 1):
            if u != v:
                modelo['legs'][u, v] = crear_tramos(modelo, u, v)
    modelo['reserve'] = {}
    for u in range(1, n + 1):
        energias = [a['energy'] for v in modelo['stations']
                    for a in corredores[u, v]]
        modelo['reserve'][u] = min(energias, default=0)
    return modelo


def crear_tramos(modelo, inicio, fin):
    """Entre dos servicios se permiten todas las cadenas de estaciones sin repetir."""
    estaciones = modelo['stations']
    capacidad = modelo['capacity']
    tramos = []
    for cantidad in range(len(estaciones) + 1):
        for paradas in itertools.permutations(estaciones, cantidad):
            ruta = [inicio] + list(paradas) + [fin]
            opciones = [modelo['corridors'][a, b] for a, b in zip(ruta, ruta[1:])]
            for arcos in itertools.product(*opciones):
                if any(a['energy'] > capacidad for a in arcos):
                    continue
                tramos.append({'distance': sum(a['distance'] for a in arcos),
                               'risk': sum(a['risk'] for a in arcos), 'charges': cantidad,
                               'need': arcos[0]['energy'],
                               'after': capacidad - arcos[-1]['energy'] if cantidad else None,
                               'stops': list(paradas), 'hops': list(arcos)})
    return tramos


def bateria_final(tramo, bateria):
    if tramo['need'] > bateria:
        return None
    if tramo['charges']:
        return tramo['after']
    return bateria - tramo['need']


def exportar_grafo(modelo, archivo):
    arcos = []
    for (u, v), opciones in modelo['corridors'].items():
        arcos.append({'from': u, 'to': v, 'options': opciones})
    Path(archivo).write_text(json.dumps({'points': modelo['points'], 'arcs': arcos},
                                      indent=2), encoding='utf-8')
