# sismocat — Eliminación de eventos duplicados (paso 2.1)

Replica el **método** de la sección 2.1 "Elimination of Duplicate Events" de
Tarazona et al. (2023), *Seismicity Based Maximum Magnitude Estimation of
Subduction Earthquakes in Peru* (JDR 18(4)), aplicado al catálogo crudo del usuario
`seismic_catalogue_pre-declustered_v3.csv` (51.018 eventos, 11 catálogos/agencias).

> El CSV es **data bruta del usuario** (con duplicados), distinta a la data del
> paper. El cargador acepta tanto el esquema con `TYPE_NORM` como el que solo trae
> `TYPE` (lo normaliza a minúsculas).

## Instalación

```bash
pip install -r requirements.txt   # pandas, numpy
```

## Uso

```bash
# PIPELINE COMPLETO desde los 12 catálogos crudos (consolida + homogeneiza Mw + dedup):
python -m sismocat.cli pipeline catalogos/ -o catalogo_consolidado_dedup.csv --report

# Solo consolidar (ingesta multi-catálogo + homogeneización Scordilis 2006, sin dedup):
python -m sismocat.cli consolidate catalogos/ -o consolidado.csv --report

# Solo dedup sobre un catálogo ya consolidado:
python -m sismocat.cli dedup seismic_catalogue_pre-declustered_v3.csv -o catalogo_sin_duplicados_v3.csv --report

# Todos los eventos con columnas de diagnóstico (g_grupo, g_subgrupo, g_cat_predom, g_es_duplica):
python -m sismocat.cli dedup seismic_catalogue_pre-declustered_v3.csv -o diagnostico.csv --keep-all

# Ajustar las ventanas del criterio de duplicado:
python -m sismocat.cli dedup seismic_catalogue_pre-declustered_v3.csv -o out.csv \
    --time-window 90 --space-window 100 --mag-window 1.0
```

## GUI / visualización

Dashboard web estático (en `docs/`, desplegado en GitHub Pages):

**https://arturoanticona12.github.io/sismocat/**

Muestra el resultado de la dedup sobre el catálogo real: resumen, mapa de epicentros
(conservados vs. eliminados), **Figura 2a** (variación temporal vs. espacial por
subgrupo, coloreada por n.° de catálogos), **Figura 2b** (densidad bivariada),
eliminaciones por catálogo y sensibilidad de la ventana temporal.

Regenerar los datos del dashboard tras cambiar el catálogo o el método:

```bash
python docs/build_data.py [INPUT.csv]   # escribe docs/data/results.json
```

## Uso como librería

```python
from sismocat.io import load_catalog
from sismocat.pipeline import run_dedup, deduplicated_catalog
from sismocat.duplicates import DedupConfig

df = load_catalog("seismic_catalogue_pre-declustered_v3.csv")
res = run_dedup(df, DedupConfig(time_window_s=90))   # agrega g_grupo, g_subgrupo, g_es_duplica...
limpio = deduplicated_catalog(res)                   # solo eventos conservados
```

## El método (y dos mejoras de criterio)

1. **Agrupamiento** (`grouping.py`): eventos a < 150 km y < 30 min se enlazan;
   un grupo es una componente conexa de ese grafo. Validado al **99.64 %** contra
   `GRUPO_ID` del CSV.
2. **Subgrupos / clustering** (`duplicates.py`): dentro de cada grupo, el catálogo
   con más eventos siembra los clusters; cada cluster recibe, de cada *otro*
   catálogo, el evento más cercano dentro de la ventana espacio-temporal-magnitud.
   **Invariante: ≤ 1 evento por catálogo en cada cluster** (un sismo físico = a lo
   más un reporte por agencia).
3. **Representante** (`priorities.py`): por cluster se conserva un evento según la
   prioridad del paper — tipo de magnitud (Mw > MS > mb > ML > otros) y luego
   agencia (listas distintas antes/después de 1960). El resto se marca duplicado.

### Mejoras sismológicas sobre el 2.1 literal

- **Ventana temporal 90 s (def.)** en vez de 40 s. En esta data el offset de tiempo
  de origen entre agencias para un mismo sismo tiene mediana ~58–124 s (distinta
  práctica de localización; catálogos que redondean al minuto). El histograma del
  vecino cross-catálogo más cercano muestra el grueso de duplicados < 90 s y un valle
  natural en 90–120 s antes de la cola de réplicas distintas. Configurable con
  `--time-window`.
- **Duplicados entre catálogos secundarios:** el paper solo asocia al catálogo
  predominante; aquí el clustering iterativo también captura duplicados entre dos
  catálogos no predominantes, sin fusionar réplicas distintas del mismo catálogo.

## Resultado (ventana por defecto, sobre el catálogo real v3)

- **600 duplicados (1.2 %)** eliminados → 50.418 eventos conservados (de 51.018).
- Clusters de duplicados de tamaño medio 2.0. Mayoría eliminada: SARA (438),
  coherente con su fuerte solape con IGP y menor prioridad.

Sensibilidad: `t=40s→165`, `60s→445`, `90s→600`, `120s→639`, `180s→693`.

> Nota: la baja tasa (1.2 %) es física: IGP aporta ~23 k eventos pequeños locales que
> los demás catálogos no reportan; el solape cross-catálogo se concentra en eventos
> grandes. La eliminación de **réplicas** (no duplicados) es otro paso (2.3,
> declustering), no implementado aquí.

## Estructura

```
sismocat/
  timeutil.py   Julian Date (soporta años < 1677, p.ej. 1471)
  geo.py        distancias haversine
  grouping.py   agrupamiento 150 km / 30 min (union-find)
  priorities.py prioridad de tipo de magnitud y agencia (pre/post 1960)
  duplicates.py clustering por catálogo + criterio de duplicado + representante
  pipeline.py   orquestación
  cli.py        interfaz de línea de comandos
scripts/        validación y exploración
tests/          pruebas
```
