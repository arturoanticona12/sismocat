"""Ingesta y limpieza de los catálogos crudos por agencia.

Lee todos los CSV de una carpeta (uno por agencia), normaliza encabezados y
valores, y los consolida en un único catálogo crudo listo para homogeneizar y
deduplicar. Portado del notebook de consolidación del usuario.
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

CATALOGOS_VALIDOS = [
    "IGP", "USGS", "GCMT", "ISC-GEM", "ISC-BULLETIN", "ISC-REVIEWED",
    "CSN", "GHE", "NOAA", "SISRA", "SARA", "ANSS",
]

COLUMNAS_ESPERADAS = [
    "CAT", "ID", "Y", "M", "D", "H", "MN", "S",
    "LAT", "LON", "DEPTH", "DDEPTH", "TYPE", "MAG", "DMAG",
]

_NUMERIC = ["Y", "M", "D", "H", "MN", "S", "LAT", "LON", "DEPTH", "DDEPTH", "MAG", "DMAG"]
_NA_TOKENS = {"", "nn", "nan", "na", "n/a", "none", "null", "-", "--"}


def _clean_token(v):
    """Normaliza tokens tipo NaN ('NN', 'nan', vacío, ...) a np.nan."""
    if v is None:
        return np.nan
    if isinstance(v, str):
        s = v.strip()
        if s.lower() in _NA_TOKENS:
            return np.nan
        return s
    return v


def load_raw_catalogs(folder: str) -> pd.DataFrame:
    """Lee y consolida todos los CSV de catálogos de ``folder``.

    Normaliza encabezados (mayúsculas/strip/BOM, variantes Lat/Lon/Depth), descarta
    columnas extra (p.ej. las vacías de USGS), limpia tokens NaN, fuerza tipos
    numéricos, normaliza ``CAT`` (mayúsculas) y agrega ``TYPE_NORM`` (minúsculas).

    Returns
    -------
    pd.DataFrame con ``COLUMNAS_ESPERADAS`` + ``TYPE_NORM`` + ``N`` (índice 1..n).
    """
    # set() evita leer dos veces en filesystems case-insensitive (Windows),
    # donde *.csv y *.CSV devuelven el mismo archivo.
    paths = sorted(set(glob.glob(os.path.join(folder, "*.csv"))
                       + glob.glob(os.path.join(folder, "*.CSV"))))
    if not paths:
        raise FileNotFoundError(f"No se encontraron CSV en {folder}")

    frames = []
    for p in paths:
        df = pd.read_csv(p, encoding="utf-8-sig", low_memory=False, dtype=str)
        df.columns = [str(c).strip().upper().lstrip("﻿") for c in df.columns]
        # quedarnos solo con las columnas esperadas que existan
        cols = [c for c in COLUMNAS_ESPERADAS if c in df.columns]
        if "CAT" not in cols:
            continue
        df = df[cols].copy()
        for c in df.columns:
            df[c] = df[c].map(_clean_token)
        frames.append(df)

    if not frames:
        raise ValueError(f"Ningún CSV en {folder} tiene las columnas esperadas.")

    cat = pd.concat(frames, ignore_index=True)

    # tipos numéricos
    for c in _NUMERIC:
        if c in cat.columns:
            cat[c] = pd.to_numeric(cat[c], errors="coerce")

    # normalización de catálogo y tipo de magnitud
    cat["CAT"] = cat["CAT"].astype(str).str.strip().str.upper()
    cat["TYPE_NORM"] = cat["TYPE"].astype(str).str.strip().str.lower()

    # solo catálogos válidos
    cat = cat[cat["CAT"].isin(CATALOGOS_VALIDOS)].reset_index(drop=True)
    cat.insert(0, "N", np.arange(1, len(cat) + 1))
    return cat


def filter_valid(df: pd.DataFrame, mw_min: float = 4.0) -> pd.DataFrame:
    """Filtra eventos con coordenadas/fecha válidas y MW_HOM >= ``mw_min``.

    Requiere que ``MW_HOM`` ya exista (ver :mod:`sismocat.homogenize`).
    """
    geo_ok = (
        df["LAT"].between(-90, 90) & df["LON"].between(-180, 180)
        & df["Y"].notna() & df["M"].notna() & df["D"].notna()
    )
    mw_ok = df["MW_HOM"].notna() & (df["MW_HOM"] >= mw_min)
    return df[geo_ok & mw_ok].reset_index(drop=True)
