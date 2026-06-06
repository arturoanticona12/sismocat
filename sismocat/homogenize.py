"""Homogeneización de magnitudes a Mw (Scordilis, 2006).

Portado del notebook de consolidación del usuario (catalogo_sismico_consolidado).
Política "todos convertibles": todo evento con magnitud numérica recibe un MW_HOM;
solo queda NaN si la magnitud está ausente. Cada conversión deja una fuente y un
flag de calidad para trazabilidad.

Relaciones de Scordilis (2006):
- Ms→Mw:  3.0≤Ms≤6.1 → Mw=0.67·Ms+2.07 ;  6.1<Ms≤8.2 → Mw=0.99·Ms+0.08 ; Ms>8.2 → Mw=Ms.
- mb→Mw:  3.5≤mb≤6.2 → Mw=0.85·mb+1.03 ;  mb>6.2 → Mw=mb.
- Msk→Mw (Europa, indicativo): tres ramas piecewise.
mw nativo; md/ml/otros asumidos = Mw (decisión metodológica del usuario).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PROF_MAX_MS_KM = 70.0   # profundidad máxima para validez plena de Ms (solo se anota)
MW_HOM_MIN = 4.0        # umbral de magnitud mínima del catálogo final


def ms_to_mw(ms, depth=None):
    """Convierte Ms a Mw (Scordilis 2006, 3 ramas). Devuelve (mw, calidad)."""
    if pd.isna(ms):
        return (np.nan, "FAIL_NO_VALUE")
    ms = float(ms)
    if ms < 3.0:
        return (np.nan, "FAIL_OUT_OF_RANGE")

    desconocida = depth is None or pd.isna(depth)
    profundo = (not desconocida) and float(depth) > PROF_MAX_MS_KM

    if 3.0 <= ms <= 6.1:
        mw, calidad = 0.67 * ms + 2.07, "OK_WEAK"
    elif 6.1 < ms <= 8.2:
        mw, calidad = 0.99 * ms + 0.08, "OK_STRONG"
    else:  # ms > 8.2 → saturación, identidad
        mw, calidad = ms, "OK_ASSUMED_EQ_MW_FROM_MS_GT_8_2"

    if desconocida:
        calidad += "_NO_DEPTH"
    elif profundo:
        calidad += "_DEEP"
    return (round(mw, 3), calidad)


def mb_to_mw(mb):
    """Convierte mb a Mw (Scordilis 2006). Devuelve (mw, calidad)."""
    if pd.isna(mb):
        return (np.nan, "FAIL_NO_VALUE")
    mb = float(mb)
    if mb < 3.5:
        return (np.nan, "FAIL_OUT_OF_RANGE")
    if mb > 6.2:
        return (round(mb, 3), "OK_ASSUMED_EQ_MW_FROM_MB_GT_6_2")
    return (round(0.85 * mb + 1.03, 3), "OK_RELIABLE")


def msk_to_mw(msk):
    """Convierte Msk (Karnik) a Mw (Scordilis 2006, relación europea). (mw, calidad)."""
    if pd.isna(msk):
        return (np.nan, "FAIL_NO_VALUE")
    msk = float(msk)
    if msk > 8.1:
        return (np.nan, "FAIL_SATURATED")
    if msk < 4.0:
        return (np.nan, "FAIL_OUT_OF_RANGE")
    if msk <= 5.3:
        mw, calidad = 0.80 * msk + 1.31, "OK_INDICATIVE_EU"
    elif msk <= 6.2:
        mw, calidad = 0.70 * msk + 1.80, "OK_RELIABLE_EU"
    else:  # 6.3 ≤ msk ≤ 8.1
        mw, calidad = 1.04 * msk - 0.33, "OK_RELIABLE_EU"
    return (round(mw, 3), calidad)


def homogenize_to_mw(type_norm, mag, depth=None):
    """Devuelve (mw, fuente, calidad) para un evento. NaN solo si falta la magnitud."""
    if pd.isna(mag):
        return (np.nan, "NO_MAG", "FAIL_NO_VALUE")
    t = str(type_norm).strip().lower()

    if t == "mw":
        return (round(float(mag), 3), "NATIVE_MW", "NATIVE")
    if t == "md":
        return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_MD", "OK_ASSUMED_EQ_MW_FROM_MD")
    if t == "ml":
        return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_ML", "OK_ASSUMED_EQ_MW_FROM_ML")
    if t == "ms":
        mw, q = ms_to_mw(mag, depth)
        if pd.isna(mw):
            return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_MS_LOW", "OK_ASSUMED_EQ_MW_FROM_MS_LOW")
        return (mw, "SCORDILIS_2006_MS", q)
    if t == "mb":
        mw, q = mb_to_mw(mag)
        if pd.isna(mw):
            return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_MB_LOW", "OK_ASSUMED_EQ_MW_FROM_MB_LOW")
        return (mw, "SCORDILIS_2006_MB", q)
    if t == "msk":
        mw, q = msk_to_mw(mag)
        if pd.isna(mw):
            return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_MSK_OOR", "OK_ASSUMED_EQ_MW_FROM_MSK_OOR")
        return (mw, "SCORDILIS_2006_MSK", q)

    safe = t.upper().replace(" ", "_")
    return (round(float(mag), 3), "ASSUMED_EQ_MW_FROM_OTHER", f"OK_ASSUMED_EQ_MW_FROM_{safe}")


def add_mw_hom(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega columnas MW_HOM, MW_HOM_SOURCE, MW_HOM_QUALITY a un catálogo crudo.

    Requiere ``TYPE_NORM``, ``MAG`` y (opcional) ``DEPTH``. No filtra; solo homogeneiza.
    """
    depth = df["DEPTH"] if "DEPTH" in df.columns else pd.Series([np.nan] * len(df), index=df.index)
    res = [homogenize_to_mw(t, m, d) for t, m, d in zip(df["TYPE_NORM"], df["MAG"], depth)]
    out = df.copy()
    out["MW_HOM"] = [r[0] for r in res]
    out["MW_HOM_SOURCE"] = [r[1] for r in res]
    out["MW_HOM_QUALITY"] = [r[2] for r in res]
    return out
