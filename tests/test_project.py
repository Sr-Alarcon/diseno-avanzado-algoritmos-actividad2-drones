"""Pruebas de geometría, energía, Pareto y búsqueda con oráculo exhaustivo."""
import copy
import itertools
import json
from pathlib import Path
import tempfile
import unittest

from common.geometry import dentro, intersecan, visible, peso_segmento
from common.model import construir, cargar, bateria_final
from common.pareto import agregar, diversidad, hipervolumen, objetivos
from common.routes import validar
from exact_bb.solver import resolver as exacto
from geo_heuristic.solver import resolver as geometrico
from metaheuristic.solver import resolver as recocido


def pequeno():
    return {'hub': [0, 0], 'destinations': [[8, 0], [8, 8], [0, 8]],
            'stations': [[4, 4]], 'no_fly': [], 'battery_capacity': 18,
            'wind': [0.15, 0], 'sensitive_zones': [
                {'center': [7, 1], 'radius': 4, 'weight': 2}]}


def oraculo(modelo):
    """Todas las permutaciones y combinaciones de tramos, sin cotas ni etiquetas."""
    valores = []
    for orden in itertools.permutations(range(1, modelo['n'] + 1)):
        visitas = [0] + list(orden) + [0]
        opciones = [modelo['legs'][a, b] for a, b in zip(visitas, visitas[1:])]
        for tramos in itertools.product(*opciones):
            bateria = modelo['capacity']
            factible = True
            for tramo in tramos:
                bateria = bateria_final(tramo, bateria)
                if bateria is None:
                    factible = False
                    break
            if factible:
                valores.append(tuple(sum(t[k] for t in tramos)
                                     for k in ['distance', 'risk', 'charges']))
    frente = set()
    for a in valores:
        if not any(all(b[i] <= a[i] + 1e-8 for i in range(3))
                   and any(b[i] < a[i] - 1e-8 for i in range(3)) for b in valores):
            frente.add(tuple(round(v, 6) for v in a))
    return frente


class TestProyecto(unittest.TestCase):
    def test_intersecciones(self):
        self.assertTrue(intersecan((0, 0), (2, 2), (0, 2), (2, 0)))
        self.assertTrue(intersecan((0, 0), (2, 0), (1, 0), (3, 0)))
        self.assertTrue(intersecan((0, 0), (1, 0), (1, 0), (1, 2)))
        self.assertFalse(intersecan((0, 0), (1, 0), (2, 0), (3, 0)))
        self.assertFalse(intersecan((0, 0), (1, 0), (0, 1), (1, 1)))

    def test_poligono_y_segmento(self):
        pol = [[1, 1], [3, 1], [3, 3], [1, 3]]
        self.assertTrue(dentro((2, 2), pol))
        self.assertTrue(dentro((1, 2), pol))
        self.assertFalse(visible((0, 2), (4, 2), [pol]))
        self.assertFalse(visible((0, 1), (4, 1), [pol]))
        self.assertFalse(visible((1.5, 1.5), (2, 2), [pol]))
        self.assertTrue(visible((0, 0), (4, 0), [pol]))

    def test_viento_y_recarga(self):
        datos = pequeno()
        a = peso_segmento((0, 0), (10, 0), datos)
        b = peso_segmento((10, 0), (0, 0), datos)
        self.assertNotEqual(a[2], b[2])
        self.assertIsNone(bateria_final({'need': 5}, 4))
        self.assertEqual(bateria_final({'need': 5, 'charges': 0}, 9), 4)
        self.assertEqual(bateria_final({'need': 5, 'charges': 1, 'after': 12}, 9), 12)

    def test_pareto(self):
        frente = []
        for d, r, q in [(2, 5, 1), (3, 6, 1), (2, 5, 1), (4, 2, 0)]:
            agregar(frente, {'distance': d, 'risk': r, 'charges': q})
        self.assertEqual(len(frente), 2)

    def test_hipervolumen_conocido(self):
        self.assertAlmostEqual(hipervolumen([(1, 1, 1)], (3, 3, 3)), 8)
        self.assertAlmostEqual(hipervolumen([(1, 2, 1), (2, 1, 1)], (3, 3, 3)), 6)
        self.assertEqual(hipervolumen([], (3, 3, 3)), 0)
        self.assertEqual(diversidad([(0, 0, 0)]), 0)

    def test_exacto_con_oraculo(self):
        for bateria in [18, 30]:
            datos = pequeno()
            datos['battery_capacity'] = bateria
            modelo = construir(datos)
            resultado = exacto(modelo, limite=None)
            self.assertTrue(resultado['complete'])
            observado = {tuple(round(v, 6) for v in objetivos(s)) for s in resultado['front']}
            self.assertEqual(observado, oraculo(modelo))
            for s in resultado['front']:
                validar(modelo, s)

    def test_desvio_y_empate_de_corredores(self):
        datos = pequeno()
        datos['destinations'] = [[10, 0]]
        datos['stations'] = []
        datos['battery_capacity'] = 100
        datos['sensitive_zones'] = []
        datos['no_fly'] = [[[4, -1], [6, -1], [6, 1], [4, 1]]]
        modelo = construir(datos)
        self.assertTrue(modelo['corridors'][0, 1])
        ruta = exacto(modelo, limite=None)['front'][0]
        self.assertGreater(ruta['distance'], 20)
        validar(modelo, ruta)

    def test_heuristicas_y_semilla(self):
        modelo = construir(pequeno())
        a = recocido(modelo, semilla=11, iteraciones=30)
        b = recocido(modelo, semilla=11, iteraciones=30)
        self.assertEqual([objetivos(s) for s in a['front']], [objetivos(s) for s in b['front']])
        for resultado in [geometrico(modelo), a]:
            self.assertTrue(resultado['front'])
            for s in resultado['front']:
                validar(modelo, s)

    def test_validador_detecta_ruta_incorrecta(self):
        modelo = construir(pequeno())
        ruta = copy.deepcopy(geometrico(modelo)['front'][0])
        ruta['visits'] = [1, 1, 2]
        with self.assertRaises(AssertionError):
            validar(modelo, ruta)

    def test_json_invalido(self):
        datos = pequeno()
        datos['battery_capacity'] = 0
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / 'datos.json'
            archivo.write_text(json.dumps(datos), encoding='utf-8')
            with self.assertRaises(ValueError):
                cargar(archivo)


if __name__ == '__main__':
    unittest.main()
