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

# 1er criterio: tipo de magnitud. Mw > MS > mb > ML > otros (md, etc.).
MAG_TYPE_PRIORITY = {"mw": 0, "ms": 1, "mb": 2, "ml": 3}
_OTHER_MAG_RANK = 4

# 2do criterio: agencia, antes de 1960.
#   IGP (agencia nacional) > SARA > NOAA (grandes eventos históricos) > resto.
_AGENCY_PRE_1960 = {"IGP": 0, "SARA": 1, "NOAA": 2}
_OTHER_PRE_RANK = 3

# 2do criterio: agencia, 1960 en adelante.
#   CMT/GCMT (aporta mecanismo focal) > IGP > ISC-GEM/ISC-REV > SARA (hasta 2013) > resto.
_AGENCY_POST_1960 = {
    "GCMT": 0,
    "IGP": 1,
    "ISC-GEM": 2,
    "ISC-REVIEWED": 2,
    "SARA": 3,
}
_OTHER_POST_RANK = 4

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
