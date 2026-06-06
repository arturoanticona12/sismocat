"""Datos para las Figuras 2a y 2b del paper (Tarazona et al., 2023).

Fig. 2 grafica, por subgrupo, la **variación temporal promedio** (s) contra la
**variación espacial promedio** (km), donde un subgrupo de baja variación = eventos
que corresponden al mismo sismo físico reportado por varias agencias.

- 2a: dispersión, coloreada por el número de catálogos del grupo
  (rojo N<=3, azul 3<N<7, verde N>=7).
- 2b: distribución de densidad bivariada (heatmap) de los mismos ejes.

La "variación" se calcula respecto al evento representante del subgrupo (el que se
conserva): promedio de |Δt| en segundos y promedio de distancia en km de los demás
miembros al representante.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .geo import haversine_point_to_array


def ncat_class(n: int) -> str:
    """Clase de color del paper según el número de catálogos del grupo."""
    if n <= 3:
        return "<=3"
    if n < 7:
        return "3-7"
    return ">=7"


def subgroup_variation(res: pd.DataFrame) -> pd.DataFrame:
    """Variación temporal/espacial por subgrupo (para Fig. 2).

    Espera el DataFrame de :func:`sismocat.pipeline.run_dedup` (con columnas
    ``JD``, ``LAT``, ``LON``, ``CAT``, ``g_grupo``, ``g_subgrupo``, ``g_es_duplica``).
    Devuelve una fila por subgrupo con >= 2 miembros.
    """
    n_cat_by_group = res.groupby("g_grupo")["CAT"].nunique()

    rows = []
    for sg, grp in res.groupby("g_subgrupo"):
        if len(grp) < 2:
            continue
        jd = grp["JD"].to_numpy(float)
        lat = grp["LAT"].to_numpy(float)
        lon = grp["LON"].to_numpy(float)
        kept = (~grp["g_es_duplica"].to_numpy(bool))
        ri = int(np.where(kept)[0][0]) if kept.any() else 0

        dt_s = np.abs(jd - jd[ri]) * 86400.0
        dd_km = haversine_point_to_array(lat[ri], lon[ri], lat, lon)
        others = np.arange(len(grp)) != ri

        gid = int(grp["g_grupo"].iloc[0])
        n_cat = int(n_cat_by_group.loc[gid])
        rows.append({
            "g_subgrupo": int(sg),
            "n_members": int(len(grp)),
            "n_cat_group": n_cat,
            "ncat_class": ncat_class(n_cat),
            "temporal_s": float(dt_s[others].mean()),
            "spatial_km": float(dd_km[others].mean()),
        })

    return pd.DataFrame(rows)
