"""Orquesta el pipeline: consolidar -> homogeneizar -> filtrar -> dedup (2.1)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .duplicates import DEFAULT_CONFIG, deduplicate_group
from .grouping import assign_groups
from .homogenize import MW_HOM_MIN, add_mw_hom
from .ingest import filter_valid, load_raw_catalogs
from .timeutil import to_julian_date


def consolidate(folder: str, mw_min: float = MW_HOM_MIN) -> pd.DataFrame:
    """Construye el catálogo consolidado desde los CSV crudos de ``folder``.

    Encadena: ingesta multi-catálogo -> homogeneización de magnitudes a Mw
    (Scordilis 2006) -> filtro de validez (coords/fecha + MW_HOM >= ``mw_min``).
    Agrega ``JD`` (Julian Date) para que el resultado entre directo a
    :func:`run_dedup`.
    """
    raw = load_raw_catalogs(folder)
    raw = add_mw_hom(raw)
    raw = filter_valid(raw, mw_min)
    raw["JD"] = to_julian_date(raw.Y, raw.M, raw.D, raw.H.fillna(0),
                               raw.MN.fillna(0), raw.S.fillna(0))
    return raw


def run_dedup(df: pd.DataFrame, cfg=DEFAULT_CONFIG) -> pd.DataFrame:
    """Aplica la eliminación de duplicados (2.1) a un catálogo ya cargado.

    Espera las columnas derivadas de :func:`sismocat.io.load_catalog` (incluida
    ``JD``). Devuelve una copia del DataFrame con columnas nuevas, sin prefijo en
    conflicto con las del CSV original:

    - ``g_grupo``     : id de grupo (espacio-temporal).
    - ``g_subgrupo``  : id de subgrupo (global, único por grupo+seed).
    - ``g_cat_predom``: catálogo predominante del grupo (NaN si grupo unitario).
    - ``g_es_duplica``: True si el evento es duplicado (a eliminar).
    """
    out = df.copy()
    lat = df.LAT.to_numpy(float)
    lon = df.LON.to_numpy(float)
    jd = df.JD.to_numpy(float)
    mag = df.MW_HOM.to_numpy(float)
    cat = df.CAT.to_numpy(object)
    tnorm = df.TYPE_NORM.to_numpy(object)
    year = df.Y.to_numpy(int)

    groups = assign_groups(lat, lon, jd)
    out["g_grupo"] = groups

    n = len(df)
    es_dup = np.zeros(n, dtype=bool)
    subg = np.full(n, -1, dtype=np.int64)
    cat_predom = np.array([None] * n, dtype=object)

    # procesar grupo por grupo
    order = np.argsort(groups, kind="mergesort")
    g_sorted = groups[order]
    sg_offset = 0
    start = 0
    for i in range(1, n + 1):
        if i == n or g_sorted[i] != g_sorted[start]:
            idx = order[start:i]
            sub, dup, predom = deduplicate_group(
                idx, cat[idx], jd[idx], lat[idx], lon[idx],
                mag[idx], tnorm[idx], year[idx], cfg,
            )
            es_dup[idx] = dup
            # subgrupos locales -> globales únicos
            uniq_local, inv = np.unique(sub, return_inverse=True)
            subg[idx] = sg_offset + inv
            sg_offset += len(uniq_local)
            if predom is not None:
                cat_predom[idx] = predom
            start = i

    out["g_subgrupo"] = subg
    out["g_cat_predom"] = cat_predom
    out["g_es_duplica"] = es_dup
    return out


def deduplicated_catalog(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve solo los eventos conservados (no duplicados)."""
    res = run_dedup(df) if "g_es_duplica" not in df.columns else df
    return res[~res["g_es_duplica"]].copy()
