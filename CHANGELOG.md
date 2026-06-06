# Changelog

Todas las versiones notables de `sismocat`.

## [0.3.0] — 2026-06-05

### Added
- **GUI web** (`docs/`, GitHub Pages): dashboard con resumen, mapa de epicentros,
  Figuras 2a/2b del paper, eliminaciones por catálogo y sensibilidad. Plotly, estática.
- `sismocat/figures.py`: variación temporal/espacial por subgrupo (datos de Fig. 2a/2b).
- `docs/build_data.py`: genera `docs/data/results.json` desde el catálogo crudo.
- QA del dashboard con el navegador headless `browse` (5/5 plots, sin errores JS).

## [0.2.0] — 2026-06-05

### Added
- CLI `sismocat dedup` con flags `--report`, `--keep-all`, `--time-window`,
  `--space-window`, `--mag-window`.
- Cargador `io.load_catalog` que acepta esquema con `TYPE_NORM` o solo `TYPE`
  (lo normaliza a minúsculas) — soporta `seismic_catalogue_pre-declustered_v3.csv`.
- Suite de tests (`tests/test_dedup.py`, 5 casos) cubriendo Julian Date,
  prioridades, agrupamiento y colapso de duplicados cross-catálogo.
- `README.md` con método y uso; `CLAUDE.md` con Health Stack y skill routing.

### Method (paso 2.1 del paper, con mejoras de criterio sismológico)
- Agrupamiento espacio-temporal 150 km / 30 min por componentes conexas
  (union-find). Validado al 99.64 % contra `GRUPO_ID` de referencia.
- Clustering iterativo de duplicados con invariante "≤1 evento por catálogo por
  cluster"; ventana temporal por defecto **90 s** (en vez de los 40 s del paper,
  ajustada al offset real de tiempos de origen entre agencias en esta data),
  100 km y |Δmag| < 1.0.
- Selección de representante por prioridad de tipo de magnitud (Mw>MS>mb>ML) y
  agencia (listas pre/post-1960).

### Quality
- Lint limpio (ruff), tests verdes. /health: 8.8 → 10 tras limpieza de lint.

## [0.1.0] — 2026-06-05
- Implementación inicial del paso 2.1 (eliminación de duplicados).
