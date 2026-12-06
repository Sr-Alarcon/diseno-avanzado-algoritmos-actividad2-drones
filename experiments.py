"""Cinco réplicas; CPU y memoria Python en ejecuciones separadas."""
import csv
import gc
import json
from pathlib import Path
import platform
import statistics
import time
import tracemalloc

from common.model import cargar, exportar_grafo
from common.pareto import diversidad, hipervolumen, normalizar, objetivos
from common.routes import validar
from exact_bb.solver import resolver as exacto
from geo_heuristic.solver import resolver as geometrico
from metaheuristic.solver import resolver as recocido

METODOS = {'B&B': exacto, 'Geométrico': geometrico, 'Recocido': recocido}


def guardar(archivo, datos):
    Path(archivo).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def ejecutar(carpeta_datos, salida, limite=2.0, iteraciones=600):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    registros = []
    preprocesado = []
    for archivo in sorted(Path(carpeta_datos).glob('ciudad_*.json'),
                          key=lambda p: int(p.stem.split('_')[1])):
        inicio = time.process_time()
        modelo = cargar(archivo)
        preprocesado.append({'n': modelo['n'], 'cpu_s': time.process_time() - inicio,
                             'corridors': sum(map(len, modelo['corridors'].values())),
                             'legs': sum(map(len, modelo['legs'].values()))})
        exportar_grafo(modelo, salida / f'grafo_{modelo["n"]}.json')
        por_instancia = []
        for nombre, algoritmo in METODOS.items():
            for replica in range(5):
                semilla = 20261206 + replica
                gc.collect()
                inicio = time.process_time()
                llamadas = 0
                while True:
                    resultado = algoritmo(modelo, semilla=semilla, limite=limite, iteraciones=iteraciones)
                    llamadas += 1
                    total_cpu = time.process_time() - inicio
                    if total_cpu >= 0.05:
                        break
                cpu = total_cpu / llamadas
                for s in resultado['front']:
                    validar(modelo, s)
                # Segunda ejecución independiente, solo para el pico Python.
                gc.collect()
                tracemalloc.start()
                memoria = algoritmo(modelo, semilla=semilla, limite=limite, iteraciones=iteraciones)
                _, pico = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                registro = {'n': modelo['n'], 'method': nombre, 'replica': replica + 1,
                            'seed': semilla, 'cpu_s': cpu, 'peak_kib': pico / 1024,
                            'timing_calls': llamadas,
                            'complete': resultado['complete'], 'status': resultado['status'],
                            'memory_status': memoria['status'], 'nodes': resultado['nodes'],
                            'front': resultado['front']}
                registros.append(registro)
                por_instancia.append(registro)
                guardar(salida / 'runs.json', registros)
                print(modelo['n'], nombre, replica + 1, round(cpu, 4), 's',
                      len(resultado['front']), 'soluciones', resultado['status'], flush=True)
        # Misma referencia para todos los métodos y réplicas de una instancia.
        todos = [objetivos(s) for r in por_instancia for s in r['front']]
        referencia = [max(p[i] for p in todos) * 1.1 + (1 if i == 2 else 1e-6) for i in range(3)]
        for r in por_instancia:
            puntos = normalizar(r['front'], referencia)
            r['reference'] = referencia
            r['hypervolume'] = hipervolumen(puntos, [1, 1, 1])
            r['diversity'] = diversidad(puntos)
        guardar(salida / 'runs.json', registros)
    resumen = []
    for n in sorted(set(r['n'] for r in registros)):
        for nombre in METODOS:
            grupo = [r for r in registros if r['n'] == n and r['method'] == nombre]
            fila = {'n': n, 'method': nombre, 'cpu_mean_s': statistics.mean(r['cpu_s'] for r in grupo),
                    'cpu_sd_s': statistics.stdev(r['cpu_s'] for r in grupo),
                    'peak_max_kib': max(r['peak_kib'] for r in grupo),
                    'hv_mean': statistics.mean(r['hypervolume'] for r in grupo),
                    'hv_sd': statistics.stdev(r['hypervolume'] for r in grupo),
                    'diversity_mean': statistics.mean(r['diversity'] for r in grupo),
                    'front_mean': statistics.mean(len(r['front']) for r in grupo),
                    'certified': sum(r['complete'] for r in grupo)}
            resumen.append(fila)
    guardar(salida / 'summary.json', resumen)
    guardar(salida / 'preprocessing.json', preprocesado)
    guardar(salida / 'metadata.json', {'python': platform.python_version(),
            'system': platform.platform(), 'date': time.strftime('%Y-%m-%d'),
            'bb_cpu_limit_s': limite, 'annealing_steps_per_restart': iteraciones,
            'replicas': 5, 'memory': 'pico Python con tracemalloc; modelo compartido excluido',
            'cpu': 'CPU por llamada; tandas de al menos 0,05 s para evitar medidas de cero',
            'quality': 'frentes de la pasada de CPU; referencia agrupada por instancia'})
    with (salida / 'summary.csv').open('w', newline='', encoding='utf-8-sig') as f:
        escritor = csv.DictWriter(f, fieldnames=resumen[0])
        escritor.writeheader()
        escritor.writerows(resumen)
    return resumen
