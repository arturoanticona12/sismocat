"""Prioridades para elegir el evento representante de un subgrupo (paso 2.1).

Del paper:

    "...prioritizing, in descending order of importance, the events containing the
     magnitude types Mw, MS, mb, ML, and others, as well as the catalogs in which
     they were reported. Similarly, a second priority order was established based on
     the agencies of the seismic catalogs, which were differentiated into two
     periods. For earthquakes occurring before 1960 [...] after 1960 [...]"

Criterio primario = tipo de magnitud; criterio secundario = agencia (con listas
distintas antes/después de 1960). Menor rango = mayor prioridad.
"""

from __future__ import annotations

# 1er criterio: tipo de magnitud. Mw > MS > mb > ML > md > msk > otros.
# Tabla completa del notebook de consolidación del usuario.
MAG_TYPE_PRIORITY = {"mw": 1, "ms": 2, "mb": 3, "ml": 4, "md": 5, "msk": 6}
_OTHER_MAG_RANK = 7

# 2do criterio: agencia, antes de 1960 (tablas completas del notebook).
_AGENCY_PRE_1960 = {
    "IGP": 1, "SARA": 2, "NOAA": 3, "ANSS": 4, "GHE": 5, "SISRA": 6,
    "ISC-GEM": 7, "ISC-REVIEWED": 8, "ISC-BULLETIN": 9, "USGS": 10,
    "CSN": 11, "GCMT": 12,
}
_OTHER_PRE_RANK = 99

# 2do criterio: agencia, 1960 en adelante.
#   GCMT (aporta mecanismo focal) > IGP > ISC-GEM > ISC-REV > USGS > ... > histéricos.
_AGENCY_POST_1960 = {
    "GCMT": 1, "IGP": 2, "ISC-GEM": 3, "ISC-REVIEWED": 4, "USGS": 5,
    "ISC-BULLETIN": 6, "CSN": 7, "ANSS": 8, "SARA": 9, "NOAA": 10,
    "GHE": 11, "SISRA": 12,
}
_OTHER_POST_RANK = 99

EPOCH_BOUNDARY_YEAR = 1960


def mag_type_rank(type_norm) -> int:
    """Rango por tipo de magnitud (0 = Mw, mejor)."""
    return MAG_TYPE_PRIORITY.get(str(type_norm).lower(), _OTHER_MAG_RANK)


def agency_rank(cat, year: int) -> int:
    """Rango por agencia, dependiente de la época (pre/post 1960)."""
    c = str(cat).upper()
    if year < EPOCH_BOUNDARY_YEAR:
        return _AGENCY_PRE_1960.get(c, _OTHER_PRE_RANK)
    return _AGENCY_POST_1960.get(c, _OTHER_POST_RANK)


def representative_key(type_norm, cat, year: int, mag: float, order: int):
    """Clave de orden para elegir el representante (menor = se conserva).

    Orden: (tipo de magnitud, agencia, -magnitud, índice original). La magnitud
    mayor desempata a igualdad de tipo y agencia; el índice da determinismo.
    """
    return (
        mag_type_rank(type_norm),
        agency_rank(cat, year),
        -float(mag),
        order,
    )
