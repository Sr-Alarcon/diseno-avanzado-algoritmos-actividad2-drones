# Planificación multiobjetivo de rutas de drones

Actividad 2 de Diseño avanzado de Algoritmos. Se comparan branch-and-bound,
una heurística geométrica y recocido simulado sobre los mismos mapas sintéticos.
Se minimizan distancia, riesgo y número de recargas, visitando una sola vez
cada destino y regresando al hub.

Se ha utilizado apoyo de IA para la revisión del código, la corrección de
errores, la optimización de algunos apartados y la propuesta de pruebas para
comprobar la funcionalidad del proyecto.

## Empezar

Python 3.10 o posterior. Los algoritmos y las pruebas usan la biblioteca
estándar. Para generar gráficas se necesita matplotlib. Instálalo una vez:

```sh
python -m pip install -r requirements.txt
```

Desde esta carpeta, un único comando ejecuta las pruebas, las cinco réplicas
de las cuatro instancias y las gráficas:

```sh
python run.py --experimentos
```

Puede tardar varios minutos. Escribe en `resultados_nuevos/` para conservar
las medidas incluidas en `resultados/`. Si se reutiliza una carpeta de salida,
sus archivos se reemplazan. En Windows se puede usar `py -3` en lugar de `python`.

Para probar solamente las tres técnicas en un archivo JSON:

```sh
python run.py --instancia dataset/ciudad_10.json
python run.py --instancia dataset/ciudad_25.json --metodo sa
python run.py --solo-tests
```

Sin argumentos, `python run.py` resuelve la instancia de 10 destinos con los
tres métodos y guarda sus fronteras en JSON. Las opciones de `--metodo` son
`bb`, `geo`, `sa` y `todos`. Otras opciones:

```sh
python run.py --experimentos --limite-bb 2 --iteraciones 600 --salida otras_medidas
python run.py --instancia dataset/ciudad_15.json --metodo sa --semilla 11
```

## Qué significa el modelo

- **N cuenta destinos**. El hub, dos estaciones y los puntos de desvío son
  adicionales. El circuito es Hamiltoniano en los servicios de entrega;
  las estaciones pueden reutilizarse entre entregas.
- Las zonas no-fly son polígonos cerrados: tampoco se permite tocar su borde.
  Se usan orientación e intersección de segmentos, incluidos contactos y
  solapamientos, además de un test de punto en polígono.
- Se añaden cuatro puntos fuera de la caja de cada obstáculo, desplazados
  por `safety_margin` (1 unidad). Este parámetro desplaza los puntos auxiliares;
  **no garantiza un resguardo uniforme de una unidad en todo el vuelo**.
- Para cada par de servicios se calculan hasta tres corredores de visibilidad
  con Dijkstra, minimizando `distancia + lambda * riesgo`, lambda=0, 0.5 y 2.
  Se descartan corredores estrictamente dominados en distancia, riesgo y energía.
  Los corredores no pasan por otros servicios como vértices intermedios.
- Es un **grafo finito de corredores candidatos**. El método exacto es exacto
  en ese grafo si termina; no certifica el óptimo entre todas las curvas
  posibles del plano ni todos los corredores que no se generaron.
- Los pesos de cada segmento son distancia euclídea, riesgo integrado con
  ocho muestras y energía entera. El riesgo usa una base 0.02 más la exposición
  a los círculos sensibles. La energía es el techo de la distancia penalizada
  por la dirección del viento; por eso el grafo es dirigido.
- La batería inicial es 220 unidades, no puede ser negativa y se repone por
  completo al llegar a una estación. Cada llegada a estación cuenta una recarga.
  El inicio y final en el hub no cuentan. No se optimiza la cantidad recargada.
- Entre dos entregas se consideran todas las cadenas de estaciones sin repetir
  una estación. Repetirla antes de otra entrega sería un ciclo con costes
  positivos que vuelve al mismo estado de batería llena y resulta dominado.

Son mapas y unidades artificiales para comparar algoritmos, no datos operativos
de una ciudad ni un modelo físico detallado de drones.

## Tres métodos

1. `exact_bb/`: enumera órdenes y alternativas de recarga; poda por cotas
   inferiores de distancia, riesgo y recargas, y por dominancia de etiquetas
   con el mismo conjunto visitado y último destino. Usa el geométrico como
   solución inicial. Comprueba el presupuesto de CPU cada 64 nodos.
   `complete=true` solo significa **frontera certificada en el grafo finito**.
   Si se agota el presupuesto devuelve `limite_cpu` con la aproximación hallada.
2. `geo_heuristic/`: vecino factible más barato para seis preferencias de
   distancia/riesgo/recargas. Selecciona corredores y recargas de manera voraz,
   reservando batería para alcanzar una estación tras la entrega. Es rápida,
   pero esa reserva y las decisiones locales pueden excluir soluciones mejores.
3. `metaheuristic/`: comienza en soluciones geométricas y modifica el orden con
   intercambios e inversiones. Se hacen tres reinicios de 600 propuestas,
   T inicial=0.15, enfriamiento=0.992 y T mínima=0.001. Acepta empeoramientos
   con probabilidad exp(-delta/T). También usa la selección voraz de recargas.
   Conserva todas las propuestas factibles no dominadas, aunque no se acepten
   como estado actual. No es NSGA-II: se utiliza un archivo Pareto explícito.

Las preferencias minimizan `lambda1*D/100 + lambda2*R/50 + lambda3*Q`.
Los seis vectores están en `common/routes.py`; los factores 100 y 50 sirven
para escalar, sin convertir la frontera en una única solución.

## Datos y medidas

`dataset/` incluye cuatro JSON de 10, 15, 20 y 25 destinos, cada uno con tres
polígonos no-fly, dos estaciones, dos zonas sensibles y semilla `20261206+N`.
Pueden regenerarse con `generar()` de `generate_instances.py`.

Los campos JSON son `hub`, `destinations`, `stations`, `no_fly`,
`battery_capacity` y, opcionalmente, `sensitive_zones`, `wind`, `safety_margin`
y `corridor_weights`. Las coordenadas son parejas `[x,y]`. Las zonas sensibles
usan `center`, `radius`, `weight`. En `resultados/grafo_N.json` se conservan
los corredores y sus pesos vectoriales derivados del mapa.

Las medidas incluidas son de CPython 3.12.10, Windows 11 y AMD Ryzen 5 3600,
del 6 de diciembre de 2026:

- Cinco réplicas por técnica e instancia: **60 registros**. Las semillas
  estocásticas son 20261206 a 20261210. Cada registro tiene una pasada de CPU
  y otra de memoria; las calidades corresponden a la primera.
- CPU: `time.process_time()`. Las llamadas muy breves se repiten en una tanda
  de al menos 0.05 s y se divide entre las llamadas. Se informa la media de
  cinco réplicas y su desviación típica; el bucle añade sobrecarga pequeña.
- Memoria: pico de asignaciones Python con `tracemalloc`, en KiB, máximo de
  cinco pasadas separadas. No es RAM total ni incluye el modelo preprocesado.
  En B&B describe solo la búsqueda realizada dentro del presupuesto.
- El preprocesamiento común se excluye del tiempo de los algoritmos y se
  registra aparte en `preprocessing.json`. B&B y recocido sí incluyen su
  inicialización geométrica dentro de su tiempo.
- El límite de B&B es 2 s de CPU por llamada, con posible sobrepaso. El trazado
  de memoria puede permitir menos nodos que la pasada de CPU; no se usan sus
  soluciones para calcular la calidad.

## Pareto y métricas

Se minimiza `(D,R,Q)`. Una solución domina a otra si no es peor en ningún
objetivo y mejora al menos uno. Se conserva una ruta por vector objetivo,
con tolerancia numérica 1e-8.

El hipervolumen es la unión de las cajas dominadas hasta una referencia común
por instancia. Para cada componente, la referencia es 1.1 veces el máximo
observado entre **todos los métodos y réplicas**, más 1 para Q y 1e-6 para D/R.
Se divide cada objetivo por esa referencia y se calcula el volumen 3D hasta
(1,1,1). Mayor hipervolumen significa mejor cobertura con esta referencia.
Las referencias exactas se guardan en cada registro. Comparar métodos dentro
de la misma instancia; los valores de N diferentes usan referencias distintas.

La diversidad es la distancia euclídea media entre todas las parejas de
vectores normalizados; un frente con una sola solución tiene diversidad 0.
Más diversidad por sí sola no demuestra más calidad.

## Resultados principales y archivos

Ninguna de las 20 búsquedas grandes de B&B completó la certificación. Su
corrección se comprobó frente a un oráculo exhaustivo independiente en casos
pequeños. Con N=25, el hipervolumen medio de recocido fue 0.1091, el de B&B
limitado 0.0952 y el geométrico 0.0419. El recocido varió entre semillas
(desviación típica 0.0341); no mejora siempre a los demás en cada réplica.
Con N=10, B&B tuvo un hipervolumen medio ligeramente superior al recocido.

- `resultados/runs.json`: 60 registros, semillas, estados y rutas completas.
- `summary.csv` y `summary.json`: 12 filas con medias y dispersiones.
- `metadata.json`, `preprocessing.json` y `grafo_N.json`: parámetros y grafo.
- `tiempo.png`: CPU frente a N, escala logarítmica y barras de desviación típica.
- `hipervolumen.png`, `diversidad.png`, `pareto_25.png`: calidad y diversidad;
  el último usa tamaño de marcador para recargas y une las cinco réplicas
  de cada técnica, filtrando de nuevo por dominancia.
- `ruta_25.png`: mapa auxiliar de una ruta del recocido, con zonas prohibidas
  en rojo y sensibles en amarillo. No sustituye a la validación del código.
- `tests/test_project.py`: geometría, energía, Pareto, hipervolumen conocido,
  reproducibilidad, entradas inválidas y comparación exacta con oráculo.

El validador recalcula los segmentos, comprueba los polígonos, la batería,
las visitas y los objetivos de todas las rutas de CPU guardadas.

## Referencias

- Enunciado de la actividad 2 facilitado en el aula. No se redistribuye aquí.
- Lubiw, A. (2022). *CS 763 Lecture 16: Shortest Paths*. University of Waterloo.
  [Material docente](https://cs.uwaterloo.ca/~alubiw/CS763/2022/CS763-Lecture16.pdf).
- Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). *Optimization by Simulated
  Annealing*. Science, 220, 671-680. [Artículo](https://doi.org/10.1126/science.220.4598.671).
- Zitzler, E. y Thiele, L. (1999). *Multiobjective Evolutionary Algorithms:
  A Comparative Case Study and the Strength Pareto Approach*. IEEE TEC, 3(4),
  257-271. [Artículo](https://www.eckartzitzler.ch/img/publications/zt1999a.pdf).
