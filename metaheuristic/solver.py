"""Refina el orden de entregas con intercambios e inversiones aleatorias."""
import math
import random

from common.pareto import agregar
from common.routes import PESOS, coste, evaluar_orden
from geo_heuristic.solver import resolver as geometrico


def resolver(modelo, semilla=0, iteraciones=600, **opciones):
    rng = random.Random(semilla)
    inicial = geometrico(modelo)['front']
    frente = list(inicial)
    if not inicial:
        return {'front': [], 'complete': False, 'status': 'sin_solucion_inicial', 'nodes': 0}
    if modelo['n'] == 1:
        return {'front': frente, 'complete': False, 'status': 'caso_trivial', 'nodes': 0}
    aceptados = factibles = 0
    # Tres preferencias por réplica; las cinco semillas ensayan todas las direcciones.
    for reinicio in range(3):
        pesos = PESOS[(semilla + reinicio) % len(PESOS)]
        actual = inicial[0]
        for candidata in inicial[1:]:
            if coste(candidata, pesos) < coste(actual, pesos):
                actual = candidata
        temperatura = 0.15
        for k in range(iteraciones):
            orden = actual['visits'].copy()
            i, j = sorted(rng.sample(range(modelo['n']), 2))
            if rng.random() < 0.5:
                orden[i], orden[j] = orden[j], orden[i]
            else:
                orden[i:j + 1] = reversed(orden[i:j + 1])
            nueva = evaluar_orden(modelo, orden, pesos)
            if nueva is not None:
                factibles += 1
                agregar(frente, nueva)
                diferencia = coste(nueva, pesos) - coste(actual, pesos)
                if diferencia <= 0 or rng.random() < math.exp(-diferencia / temperatura):
                    actual = nueva
                    aceptados += 1
            temperatura = max(0.001, temperatura * 0.992)
    return {'front': frente, 'complete': False, 'status': 'recocido',
            'nodes': 3 * iteraciones, 'accepted': aceptados, 'feasible': factibles}
