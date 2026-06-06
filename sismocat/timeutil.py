"""Conversión de fechas a Julian Date.

El catálogo incluye eventos históricos desde el año 1471, fuera del rango de
``pandas.Timestamp`` (que arranca en 1677). Para poder medir diferencias de
tiempo de forma uniforme usamos el Julian Date (días continuos), calculado con
la fórmula del calendario gregoriano proléptico. Las diferencias dentro de un
mismo grupo (misma época) son exactas; el desfase Juliano/Gregoriano para fechas
muy antiguas es irrelevante porque solo usamos *diferencias* relativas.
"""

from __future__ import annotations

import numpy as np


def to_julian_date(Y, M, D, H, MN, S):
    """Vectoriza (año, mes, día, hora, min, seg) -> Julian Date (float, en días).

    Acepta arrays de numpy / columnas de pandas. El resultado es un ``float64``
    donde la parte entera es el día juliano y la fracción es la hora del día.
    """
    Y = np.asarray(Y, dtype=np.int64)
    M = np.asarray(M, dtype=np.int64)
    D = np.asarray(D, dtype=np.int64)
    H = np.asarray(H, dtype=np.float64)
    MN = np.asarray(MN, dtype=np.float64)
    S = np.asarray(S, dtype=np.float64)

    a = (14 - M) // 12
    y = Y + 4800 - a
    m = M + 12 * a - 3
    jdn = D + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    return jdn + (H - 12.0) / 24.0 + MN / 1440.0 + S / 86400.0


# Factores de conversión cómodos para diferencias en Julian Date (días).
DAYS_PER_MINUTE = 1.0 / 1440.0
DAYS_PER_SECOND = 1.0 / 86400.0
