"""Gráficas de la memoria. Requiere únicamente matplotlib."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
from matplotlib.lines import Line2D

from common.model import cargar
from common.pareto import agregar

COLORES = {'B&B': '#2864a5', 'Geométrico': '#df8b21', 'Recocido': '#278064'}


def graficas(carpeta, dataset):
    carpeta = Path(carpeta)
    resumen = json.loads((carpeta / 'summary.json').read_text(encoding='utf-8'))
    runs = json.loads((carpeta / 'runs.json').read_text(encoding='utf-8'))
    plt.rcParams.update({'font.size': 13, 'axes.spines.top': False, 'axes.spines.right': False})
    for campo, ylabel, nombre, log in [
        ('cpu_mean_s', 'CPU media (s)', 'tiempo', True),
        ('hv_mean', 'Hipervolumen', 'hipervolumen', False),
        ('diversity_mean', 'Diversidad media', 'diversidad', False)]:
        fig, ax = plt.subplots(figsize=(7.1, 2.85), layout='constrained')
        for metodo, color in COLORES.items():
            filas = [r for r in resumen if r['method'] == metodo]
            error = None
            if campo == 'cpu_mean_s':
                error = [r['cpu_sd_s'] for r in filas]
            elif campo == 'hv_mean':
                error = [r['hv_sd'] for r in filas]
            ax.errorbar([r['n'] for r in filas], [r[campo] for r in filas], yerr=error,
                        fmt='o-', color=color, label=metodo, capsize=3)
        if log:
            ax.set_yscale('log')
        ax.set(xlabel='Número de destinos N', ylabel=ylabel, xticks=[10, 15, 20, 25])
        ax.grid(alpha=0.2)
        if nombre == 'diversidad':
            ax.legend(ncols=3, fontsize=12.5, loc='lower center', bbox_to_anchor=(0.5, 1.01))
        else:
            ax.legend(ncols=3, fontsize=12.5)
        fig.savefig(carpeta / f'{nombre}.png', dpi=180)
        plt.close(fig)
    # Dos objetivos en el plano; el tamaño identifica el número de recargas.
    n = 25
    fig, ax = plt.subplots(figsize=(7.1, 3.0), layout='constrained')
    recargas = set()
    for metodo, color in COLORES.items():
        frente = []
        for r in runs:
            if r['n'] == n and r['method'] == metodo:
                for s in r['front']:
                    agregar(frente, s)
        ax.scatter([s['distance'] for s in frente], [s['risk'] for s in frente],
                   s=[30 + 22 * s['charges'] for s in frente], alpha=0.75,
                   edgecolors='white', linewidths=0.4, color=color, label=metodo)
        recargas.update(s['charges'] for s in frente)
    ax.set(xlabel='Distancia total (unidades del mapa)', ylabel='Riesgo acumulado (u. a.)')
    leyenda = ax.legend(ncols=3, fontsize=12.5, loc='upper right')
    ax.add_artist(leyenda)
    simbolos = [Line2D([], [], linestyle='', marker='o', color='gray',
                       markersize=(30 + 22 * q) ** 0.5, label=str(q)) for q in sorted(recargas)]
    ax.legend(handles=simbolos, loc='center right', title='Recargas', fontsize=12.5, title_fontsize=12.5)
    ax.grid(alpha=0.2)
    fig.savefig(carpeta / 'pareto_25.png', dpi=180)
    plt.close(fig)
    # Ruta representativa del recocido: menor distancia en la primera réplica.
    modelo = cargar(Path(dataset) / 'ciudad_25.json')
    candidatas = next(r['front'] for r in runs if r['n'] == 25 and r['method'] == 'Recocido')
    ruta = min(candidatas, key=lambda s: s['distance'])
    fig, ax = plt.subplots(figsize=(6.3, 5.2), layout='constrained')
    for pol in modelo['data']['no_fly']:
        ax.add_patch(Polygon(pol, facecolor='#cf6969', alpha=0.65))
    for z in modelo['data']['sensitive_zones']:
        ax.add_patch(Circle(z['center'], z['radius'], facecolor='#e9c14c', alpha=0.16))
    for tramo in ruta['legs']:
        for arco in tramo['hops']:
            puntos = [modelo['points'][i] for i in arco['path']]
            ax.plot([p[0] for p in puntos], [p[1] for p in puntos], color='#278064', linewidth=1)
    destinos = modelo['data']['destinations']
    ax.scatter(*zip(*destinos), color='#2864a5', s=22, label='Entregas')
    ax.scatter(*zip(*modelo['data']['stations']), color='#c17117', marker='s', s=55, label='Recarga')
    ax.scatter(*modelo['data']['hub'], color='black', marker='*', s=140, label='Hub')
    for i, p in enumerate(modelo['points'][1:26], 1):
        ax.annotate(str(i), p, xytext=(3, 3), textcoords='offset points', fontsize=7)
    ax.set(xlim=(0, 100), ylim=(0, 100), xlabel='x (unidades)', ylabel='y (unidades)', aspect='equal')
    ax.legend(ncols=3, fontsize=9, loc='upper left')
    ax.grid(alpha=0.15)
    fig.savefig(carpeta / 'ruta_25.png', dpi=180)
    plt.close(fig)
