# Retro — sismocat 2.1 (2026-06-05)

Sesión: implementar el paso 2.1 (eliminación de duplicados) del paper de Tarazona
et al. (2023) sobre el catálogo sísmico real del usuario, y correrlo por el ciclo
de skills de gstack.

## Qué se entregó
- Paquete `sismocat` (timeutil, geo, grouping, priorities, duplicates, pipeline, cli).
- Agrupamiento 150 km / 30 min validado al **99.64 %** contra columna de referencia.
- Dedup cross-catálogo con clustering iterativo (≤1 evento/catálogo por cluster).
- CLI `sismocat dedup` con ventanas configurables. 5 tests verdes, lint limpio.
- Corrido sobre el catálogo real (51.018 eventos): **600 duplicados (1.2 %)** removidos.
- Shipped v0.2.0 con CHANGELOG, README, VERSION.

## Qué salió bien
- Tener una columna de referencia en la data permitió **validar el agrupamiento con un
  número duro** (99.64 %) en vez de a ojo.
- Analizar el histograma de Δt antes de fijar la ventana temporal: decisión basada en
  datos, no en el valor literal del paper.
- El invariante "≤1 evento por catálogo por cluster" evitó fusionar réplicas distintas.

## Qué costó / aprendizajes
- **El paper (40 s) no calza con esta data** (mediana de offset inter-agencia ~58-124 s).
  Mejor criterio experto que fidelidad literal. → ventana 90 s.
- Confusión inicial: tratar las columnas del CSV como ground-truth. El usuario aclaró
  que el CSV es **su data bruta**, no la del paper. Lección: confirmar la procedencia
  de los datos antes de "validar contra" sus columnas.
- Scope creep hacia el 2.3 (declustering) antes de tiempo; el usuario reencauzó a "solo 2.1".
- cwd de la sesión = `C:\Windows\system32` (protegido) → correr siempre con `cd` al proyecto.

## Siguientes pasos (cuando el usuario lo pida)
- Paso 2.3: declustering Gardner-Knopoff + ventanas de Uhrhammer.
- Análisis de completitud de Stepp.
- Decisión pendiente del 2.3: fórmula de ventana espacial (GK vs Uhrhammer).
