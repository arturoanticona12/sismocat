"""Paso 2.1 (partes 2 y 3): subgrupos, criterio de duplicado y representante.

Método del paper (Tarazona et al., 2023, sec. 2.1) con dos mejoras de criterio
sismológico justificadas sobre *esta* data (data bruta del usuario, distinta a la
del paper):

1. **Ventana temporal.** El paper declara duplicados con variación temporal < 40 s.
   En esta data el offset de tiempo de origen entre agencias para un mismo sismo
   tiene mediana ~58-124 s (catálogos que redondean al minuto, distinta práctica de
   localización). El histograma del vecino cross-catálogo más cercano muestra el
   grueso de duplicados por debajo de ~90 s y un valle natural en 90-120 s antes de
   la cola de réplicas distintas. Se usa por defecto **90 s** (configurable).

2. **Duplicados entre catálogos secundarios.** El paper solo asocia eventos al
   catálogo predominante. Aquí se hace clustering iterativo en el que **cada cluster
   contiene a lo más un evento por catálogo** (un sismo físico = a lo más un reporte
   por agencia). Así se capturan también duplicados entre dos catálogos no
   predominantes y se evita fusionar réplicas distintas reportadas por el mismo
   catálogo.

Reglas espacial (100 km) y de magnitud (|Δmag| < 1.0) se mantienen del paper.
La selección del representante usa :mod:`sismocat.priorities` (prioridad del paper).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geo import haversine_point_to_array
from .priorities import agency_rank, representative_key
from .timeutil import DAYS_PER_SECOND


@dataclass(frozen=True)
class DedupConfig:
    """Umbrales del criterio de duplicado (sección 2.1)."""

    time_window_s: float = 90.0     # ventana temporal (paper: 40 s; ver módulo)
    space_window_km: float = 100.0  # ventana espacial (paper: 100 km)
    mag_window: float = 1.0         # diferencia de magnitud (paper: < 1.0)


DEFAULT_CONFIG = DedupConfig()


def _predominant_catalog(cats, years) -> str:
    """Catálogo con más eventos; desempate por prioridad de agencia (época del grupo)."""
    uniq, counts = np.unique(cats, return_counts=True)
    year0 = int(np.min(years))
    best = max(range(len(uniq)), key=lambda i: (counts[i], -agency_rank(uniq[i], year0)))
    return uniq[best]


def deduplicate_group(idx, cat, jd, lat, lon, mag, type_norm, year, cfg=DEFAULT_CONFIG):
    """Procesa UN grupo. Devuelve (cluster_local_ids, es_duplica, cat_predom).

    Clustering iterativo: en cada ronda se toma como *semillas* el catálogo con más
    eventos sin asignar; cada semilla forma un cluster y atrae, de cada *otro*
    catálogo, el evento sin asignar más cercano dentro de la ventana
    (tiempo/espacio/magnitud). Se repite con el siguiente catálogo hasta agotar.
    """
    n = len(idx)
    if n == 1:
        return np.zeros(1, dtype=np.int64), np.zeros(1, dtype=bool), None

    cat_predom = _predominant_catalog(cat, year)
    cluster_of = np.full(n, -1, dtype=np.int64)
    remaining = set(range(n))
    tmax_days = cfg.time_window_s * DAYS_PER_SECOND
    cid = 0

    while remaining:
        # catálogo semilla = el de más eventos restantes (desempate por agencia)
        rem = np.fromiter(remaining, dtype=np.int64)
        seed_cat = _predominant_catalog(cat[rem], year[rem])
        seeds = [p for p in rem if cat[p] == seed_cat]

        for s in seeds:
            if s not in remaining:
                continue
            cluster_of[s] = cid
            remaining.discard(s)
            # de cada OTRO catálogo, atraer el evento restante más cercano en la ventana
            others = [p for p in remaining if cat[p] != seed_cat]
            for c in {cat[p] for p in others}:
                cands = [p for p in others if cat[p] == c and p in remaining]
                best, best_nd = None, np.inf
                for p in cands:
                    dt = abs(jd[s] - jd[p])
                    if dt >= tmax_days or abs(mag[s] - mag[p]) >= cfg.mag_window:
                        continue
                    dd = haversine_point_to_array(lat[s], lon[s],
                                                  np.array([lat[p]]), np.array([lon[p]]))[0]
                    if dd >= cfg.space_window_km:
                        continue
                    nd = (dt / tmax_days) ** 2 + (dd / cfg.space_window_km) ** 2
                    if nd < best_nd:
                        best, best_nd = p, nd
                if best is not None:
                    cluster_of[best] = cid
                    remaining.discard(best)
            cid += 1

    # representante por cluster (los singleton no son duplicados)
    es_duplica = np.zeros(n, dtype=bool)
    for cl in np.unique(cluster_of):
        members = np.where(cluster_of == cl)[0]
        if len(members) == 1:
            continue
        keys = [representative_key(type_norm[m], cat[m], int(year[m]), mag[m], int(idx[m]))
                for m in members]
        keep = members[min(range(len(members)), key=lambda j: keys[j])]
        es_duplica[members[members != keep]] = True

    return cluster_of, es_duplica, cat_predom
