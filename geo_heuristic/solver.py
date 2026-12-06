"""Vecino factible de menor coste sobre los corredores de visibilidad."""
from common.model import bateria_final
from common.pareto import agregar
from common.routes import PESOS, coste, elegir_tramo, solucion


def resolver(modelo, semilla=0, **opciones):
    frente = []
    for pesos in PESOS:
        pendientes = set(range(1, modelo['n'] + 1))
        orden, tramos = [], []
        actual = 0
        bateria = modelo['capacity']
        while pendientes:
            candidatos = []
            for v in sorted(pendientes):
                tramo = elegir_tramo(modelo, actual, v, bateria, pesos)
                if tramo is not None:
                    candidatos.append((coste(tramo, pesos), v, tramo))
            if not candidatos:
                break
            _, siguiente, tramo = min(candidatos)
            orden.append(siguiente)
            tramos.append(tramo)
            bateria = bateria_final(tramo, bateria)
            actual = siguiente
            pendientes.remove(siguiente)
        if not pendientes:
            vuelta = elegir_tramo(modelo, actual, 0, bateria, pesos)
            if vuelta is not None:
                agregar(frente, solucion(orden, tramos + [vuelta]))
    return {'front': frente, 'complete': False, 'status': 'heuristica', 'nodes': 0}
