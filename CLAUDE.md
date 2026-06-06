# sismocat — instrucciones del proyecto

Librería/CLI Python que replica el procesamiento del catálogo sísmico de Tarazona
et al. (2023) para Perú. Paso **2.1 (dedup cross-catálogo)** implementado y validado;
en curso el paso **2.3 (declustering Gardner-Knopoff + completitud Stepp)**.

## Convenciones

- Python 3.12, solo `pandas`/`numpy` (sin dependencias pesadas). Tests con `pytest`.
- Fechas con Julian Date (`sismocat.timeutil`) porque el catálogo arranca en 1471
  (fuera del rango de `pandas.Timestamp`). Nunca usar `pandas.to_datetime` para tiempos.
- Distancias con haversine (`sismocat.geo`). Magnitud de trabajo: `MW_HOM` (Mw homogeneizada).
- El cwd de la sesión Claude es `C:\Windows\system32` (no escribible). Correr scripts/CLI
  con `cd` al proyecto.
- Input real: `seismic_catalogue_pre-declustered_v3.csv` (51.018 eventos, 11 catálogos).

## Health Stack

- test: python -m pytest tests/ -q
- lint: python -m ruff check sismocat/ scripts/ tests/

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- Code review/diff check → invoke /review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore
- Author a backlog-ready spec/issue → invoke /spec
