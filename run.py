"""Comando único para resolver un JSON, ejecutar pruebas o repetir experimentos."""
import argparse
from pathlib import Path
import unittest


def main():
    raiz = Path(__file__).parent
    parser = argparse.ArgumentParser(description='Rutas de drones multiobjetivo')
    parser.add_argument('--instancia', type=Path, default=raiz / 'dataset/ciudad_10.json')
    parser.add_argument('--metodo', choices=['bb', 'geo', 'sa', 'todos'], default='todos')
    parser.add_argument('--experimentos', action='store_true')
    parser.add_argument('--solo-tests', action='store_true')
    parser.add_argument('--salida', type=Path, default=Path('resultados_nuevos'))
    parser.add_argument('--limite-bb', type=float, default=2.0)
    parser.add_argument('--iteraciones', type=int, default=600)
    parser.add_argument('--semilla', type=int, default=20261206)
    args = parser.parse_args()
    if args.limite_bb <= 0 or args.iteraciones < 1:
        parser.error('El presupuesto y las iteraciones deben ser positivos')
    if args.solo_tests or args.experimentos:
        pruebas = unittest.defaultTestLoader.discover(str(raiz / 'tests'))
        if not unittest.TextTestRunner(verbosity=2).run(pruebas).wasSuccessful():
            raise SystemExit(1)
        if args.solo_tests:
            return
    if args.experimentos:
        from experiments import ejecutar
        from plots import graficas
        ejecutar(raiz / 'dataset', args.salida, args.limite_bb, args.iteraciones)
        graficas(args.salida, raiz / 'dataset')
    else:
        from common.model import cargar
        from common.routes import validar
        from experiments import METODOS, guardar
        nombres = {'bb': 'B&B', 'geo': 'Geométrico', 'sa': 'Recocido'}
        modelo = cargar(args.instancia)
        args.salida.mkdir(parents=True, exist_ok=True)
        for nombre, algoritmo in METODOS.items():
            if args.metodo != 'todos' and nombres[args.metodo] != nombre:
                continue
            resultado = algoritmo(modelo, semilla=args.semilla, limite=args.limite_bb,
                                  iteraciones=args.iteraciones)
            for ruta in resultado['front']:
                validar(modelo, ruta)
            guardar(args.salida / (nombre.replace('&', '') + '.json'), resultado)
            print(nombre, resultado['status'], len(resultado['front']), 'soluciones no dominadas')
            for ruta in resultado['front'][:5]:
                print('  distancia', round(ruta['distance'], 2), 'riesgo', round(ruta['risk'], 2),
                      'recargas', ruta['charges'])


if __name__ == '__main__':
    main()
