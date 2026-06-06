"""Distancias geodésicas (haversine) sobre una esfera terrestre media."""

from __future__ import annotations

import numpy as np

EARTH_RADIUS_KM = 6371.0088  # radio medio IUGG


def haversine_point_to_array(lat0, lon0, lats, lons):
    """Distancia en km desde un punto (lat0, lon0) a arrays de lat/lon.

    Vectorizado: devuelve un ``np.ndarray`` del mismo largo que ``lats``.
    """
    p0 = np.radians(lat0)
    lam0 = np.radians(lon0)
    p = np.radians(np.asarray(lats, dtype=np.float64))
    lam = np.radians(np.asarray(lons, dtype=np.float64))
    dp = p - p0
    dl = lam - lam0
    a = np.sin(dp / 2.0) ** 2 + np.cos(p0) * np.cos(p) * np.sin(dl / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
