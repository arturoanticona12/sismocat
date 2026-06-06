"""Carga del catálogo y normalización de columnas de entrada."""

from __future__ import annotations

import pandas as pd

from .timeutil import to_julian_date

# Columnas mínimas que el algoritmo 2.1 necesita del CSV de entrada.
REQUIRED_COLUMNS = [
    "CAT",        # catálogo / agencia de origen
    "Y", "M", "D", "H", "MN", "S",  # fecha-hora de origen
    "LAT", "LON",  # epicentro (grados)
    "MW_HOM",      # magnitud homogeneizada a Mw
]


def load_catalog(path: str) -> pd.DataFrame:
    """Lee el CSV del catálogo y agrega columnas derivadas.

    Acepta dos esquemas: con ``TYPE_NORM`` ya presente, o solo con ``TYPE`` (en cuyo
    caso se normaliza a minúsculas). Agrega:

    - ``TYPE_NORM`` : tipo de magnitud normalizado (mw/ms/mb/ml/md/...), si falta.
    - ``JD``  : Julian Date (días continuos) calculado desde Y/M/D/H/MN/S.
      Se usa ``JD`` en vez de cualquier columna ``DATETIME`` (suele venir corrupta) y
      porque pandas no soporta años < 1677 (el catálogo arranca en 1471).
    """
    df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas requeridas en el CSV: {missing}")
    if "TYPE_NORM" not in df.columns:
        if "TYPE" not in df.columns:
            raise ValueError("El CSV no tiene ni 'TYPE_NORM' ni 'TYPE'.")
        df["TYPE_NORM"] = df["TYPE"].astype(str).str.lower()
    df["JD"] = to_julian_date(df.Y, df.M, df.D, df.H, df.MN, df.S)
    return df
