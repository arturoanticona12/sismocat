"""sismocat — replicación del catálogo sísmico de Tarazona et al. (2023).

Paso 2.1: Eliminación de eventos duplicados.

El flujo completo está en :mod:`sismocat.pipeline`. Cada etapa del paper vive en
su propio módulo:

- :mod:`sismocat.timeutil`  — fechas a Julian Date (soporta años < 1677).
- :mod:`sismocat.geo`       — distancias haversine.
- :mod:`sismocat.grouping`  — agrupar por 150 km + 30 min (componentes conexas).
- :mod:`sismocat.subgroups` — subgrupos por catálogo predominante.
- :mod:`sismocat.duplicates`— criterio de variación + selección del representante.
- :mod:`sismocat.priorities`— prioridad de tipo de magnitud y de agencia (pre/post 1960).
"""

__version__ = "0.1.0"
