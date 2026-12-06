"""Branch-and-bound Pareto; solo certifica si agota el árbol de búsqueda."""
import math
import time

from common.model import bateria_final
from common.pareto import agregar, debilmente_domina, objetivos
from common.routes import solucion
from geo_heuristic.solver import resolver as geometrico


def resolver(modelo, semilla=0, limite=2.0, **opciones):
    inicio = time.process_time()
    frente = list(geometrico(modelo)['front'])
    n = modelo['n']
    nodos = podas = 0
    etiquetas = {}
    minimos = {}
    for (u, v), tramos in modelo['legs'].items():
        if tramos:
            minimos[u, v] = (min(t['distance'] for t in tramos),
                              min(t['risk'] for t in tramos),
                              min(sum(a['energy'] for a in t['hops']) for t in tramos))
        else:
            minimos[u, v] = (math.inf, math.inf, math.inf)

    def cota(actual, pendientes, bateria, d, r, q):
        # Cada vértice restante y el actual deben tener una salida.
        destinos = list(pendientes) + [0]
        distancia = riesgo = energia = 0.0
        for u in [actual] + list(pendientes):
            posibles = [minimos[u, v] for v in destinos if u != v]
            distancia += min(a[0] for a in posibles)
            riesgo += min(a[1] for a in posibles)
            energia += min(a[2] for a in posibles)
        if not math.isfinite(energia):
            return (math.inf, math.inf, math.inf)
        recargas = max(0, math.ceil((energia - bateria) / modelo['capacity']))
        return d + distancia, r + riesgo, q + recargas

    def buscar(actual, pendientes, mascara, bateria, orden, tramos, d, r, q):
        nonlocal nodos, podas
        nodos += 1
        if limite is not None and nodos % 64 == 0:
            if time.process_time() - inicio >= limite:
                raise TimeoutError
        clave = mascara, actual
        etiqueta = (d, r, q, -bateria)
        anteriores = etiquetas.setdefault(clave, [])
        if any(debilmente_domina(a, etiqueta) for a in anteriores):
            podas += 1
            return
        anteriores[:] = [a for a in anteriores if not debilmente_domina(etiqueta, a)]
        anteriores.append(etiqueta)
        if not pendientes:
            for tramo in modelo['legs'][actual, 0]:
                if bateria_final(tramo, bateria) is not None:
                    agregar(frente, solucion(orden.copy(), tramos + [tramo]))
            return
        inferior = cota(actual, pendientes, bateria, d, r, q)
        if any(debilmente_domina(objetivos(s), inferior) for s in frente):
            podas += 1
            return
        def distancia_salida(v):
            return minimos[actual, v][0]
        siguientes = sorted(pendientes, key=distancia_salida)
        for siguiente in siguientes:
            for tramo in modelo['legs'][actual, siguiente]:
                restante = bateria_final(tramo, bateria)
                if restante is None:
                    continue
                buscar(siguiente, pendientes - {siguiente}, mascara | (1 << (siguiente - 1)),
                       restante, orden + [siguiente], tramos + [tramo],
                       d + tramo['distance'], r + tramo['risk'], q + tramo['charges'])
    completo = True
    try:
        buscar(0, set(range(1, n + 1)), 0, modelo['capacity'], [], [], 0.0, 0.0, 0)
    except TimeoutError:
        completo = False
    return {'front': frente, 'complete': completo,
            'status': 'certificado_en_grafo' if completo else 'limite_cpu',
            'nodes': nodos, 'pruned': podas}
