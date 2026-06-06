"""Pruebas mínimas del paso 2.1."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocat.duplicates import DEFAULT_CONFIG, deduplicate_group  # noqa: E402
from sismocat.grouping import assign_groups  # noqa: E402
from sismocat.priorities import agency_rank, mag_type_rank  # noqa: E402
from sismocat.timeutil import to_julian_date  # noqa: E402


def test_julian_date_supports_ancient_years():
    # diferencia de 1 día entre dos fechas de 1471
    jd = to_julian_date([1471, 1471], [1, 1], [1, 2], [0, 0], [0, 0], [0, 0])
    assert np.isclose(jd[1] - jd[0], 1.0)


def test_priorities_paper_order():
    assert mag_type_rank("mw") < mag_type_rank("ms") < mag_type_rank("mb") < mag_type_rank("ml")
    # post-1960: GCMT manda sobre IGP
    assert agency_rank("GCMT", 2001) < agency_rank("IGP", 2001)
    # pre-1960: IGP manda
    assert agency_rank("IGP", 1900) < agency_rank("SARA", 1900)


def test_grouping_links_within_thresholds():
    # 2 eventos a ~10 km y 10 s -> mismo grupo; un 3ro lejos -> grupo aparte
    lat = np.array([-12.0, -12.05, -5.0])
    lon = np.array([-77.0, -77.0, -80.0])
    jd = to_julian_date([2000, 2000, 2000], [1, 1, 1], [1, 1, 1],
                        [0, 0, 0], [0, 0, 0], [0.0, 10.0, 0.0])
    g = assign_groups(lat, lon, jd)
    assert g[0] == g[1]
    assert g[2] != g[0]


def test_cross_catalog_duplicate_collapses_keeping_priority():
    # Mismo sismo reportado por IGP y GCMT (mismo tiempo/lugar/mag) -> 1 duplicado,
    # se conserva GCMT (mayor prioridad post-1960).
    idx = np.array([0, 1])
    cat = np.array(["IGP", "GCMT"], dtype=object)
    jd = to_julian_date([2001, 2001], [6, 6], [23, 23], [20, 20], [33, 33], [14.0, 14.0])
    lat = np.array([-16.20, -16.26])
    lon = np.array([-73.75, -73.64])
    mag = np.array([8.4, 8.4])
    tnorm = np.array(["mw", "mw"], dtype=object)
    year = np.array([2001, 2001])
    _, es_dup, predom = deduplicate_group(idx, cat, jd, lat, lon, mag, tnorm, year, DEFAULT_CONFIG)
    assert es_dup.sum() == 1
    assert es_dup[0] and not es_dup[1]  # IGP duplicado, GCMT conservado


def test_same_catalog_events_never_merge():
    # Dos eventos del MISMO catálogo, cercanos -> NO son duplicados entre sí.
    idx = np.array([0, 1])
    cat = np.array(["IGP", "IGP"], dtype=object)
    jd = to_julian_date([2001, 2001], [1, 1], [1, 1], [0, 0], [0, 0], [0.0, 5.0])
    lat = np.array([-12.0, -12.0])
    lon = np.array([-77.0, -77.0])
    mag = np.array([5.0, 5.1])
    tnorm = np.array(["mw", "mw"], dtype=object)
    year = np.array([2001, 2001])
    _, es_dup, _ = deduplicate_group(idx, cat, jd, lat, lon, mag, tnorm, year, DEFAULT_CONFIG)
    assert es_dup.sum() == 0


if __name__ == "__main__":
    import pytest

    sys.exit(pytest.main([__file__, "-q"]))
