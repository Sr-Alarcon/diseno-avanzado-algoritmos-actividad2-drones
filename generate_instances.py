"""Genera mapas sintéticos reproducibles; no son datos de una ciudad real."""
import json
from pathlib import Path
import random

from common.geometry import dentro


def generar(carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    poligonos = [ [[30, 30], [42, 30], [42, 46], [30, 46]],
                  [[58, 52], [72, 52], [72, 68], [58, 68]],
                  [[25, 72], [40, 72], [40, 84], [25, 84]] ]
    for n in [10, 15, 20, 25]:
        rng = random.Random(20261206 + n)
        destinos = []
        while len(destinos) < n:
            p = [round(rng.uniform(5, 95), 2), round(rng.uniform(5, 95), 2)]
            if not any(dentro(p, pol) for pol in poligonos):
                destinos.append(p)
        datos = {'name': f'ciudad_{n}', 'seed': 20261206 + n,
                 'hub': [50, 50], 'destinations': destinos,
                 'stations': [[20, 55], [80, 40]], 'no_fly': poligonos,
                 'sensitive_zones': [{'center': [55, 22], 'radius': 18, 'weight': 3},
                                     {'center': [16, 65], 'radius': 16, 'weight': 4}],
                 'battery_capacity': 220, 'wind': [0.15, 0],
                 'safety_margin': 1.0, 'corridor_weights': [0, 0.5, 2.0]}
        (carpeta / f'ciudad_{n}.json').write_text(json.dumps(datos, indent=2) + '\n', encoding='utf-8')
