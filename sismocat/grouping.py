"""Paso 2.1 (parte 1): agrupamiento espacio-temporal.

Del paper:

    "we first created groups of events located within 150 km of each other and
     whose time of origin was less than 30 min apart."

Dos eventos quedan *enlazados* si su distancia es <= 150 km Y su diferencia de
tiempo de origen es <= 30 min. Un **grupo** es una componente conexa de ese
grafo de enlaces (el enlace es transitivo: A-B y B-C ponen a A, B, C en el mismo
grupo aunque A y C no se enlacen directamente). Validado contra ``GRUPO_ID`` del
catálogo original, donde existen grupos con spans > 150 km / > 30 min producto de
ese encadenamiento.
"""

from __future__ import annotations

import numpy as np

from .geo import haversine_point_to_array
from .timeutil import DAYS_PER_MINUTE


class _UnionFind:
    """Union-Find con compresión de caminos y unión por rango."""

    __slots__ = ("parent", "rank")

    def __init__(self, n: int):
        self.parent = np.arange(n, dtype=np.int64)
        self.rank = np.zeros(n, dtype=np.int8)

    def find(self, x: int) -> int:
        p = self.parent
        root = x
        while p[root] != root:
            root = p[root]
        # compresión de caminos
        while p[x] != root:
            p[x], x = root, p[x]
        return root

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1


def assign_groups(lat, lon, jd, max_km: float = 150.0, max_minutes: float = 30.0):
    """Asigna un id de grupo (componente conexa) a cada evento.

    Parameters
    ----------
    lat, lon : array-like
        Coordenadas en grados.
    jd : array-like
        Julian Date de cada evento (días continuos).
    max_km : float
        Umbral espacial del enlace (km).
    max_minutes : float
        Umbral temporal del enlace (min).

    Returns
    -------
    np.ndarray
        Vector de ids de grupo (enteros densos 0..G-1) en el orden de entrada.

    Notas de implementación
    ------------------------
    Recorrido en ventana temporal: ordenamos por tiempo y, para cada evento, solo
    comparamos con los eventos previos cuyo ``Δt`` cabe en la ventana de
    ``max_minutes``. La condición temporal del enlace queda garantizada por la
    ventana; dentro de ella la distancia haversine se evalúa vectorizada. Así
    evitamos el O(n^2) global (46k eventos) sin perder ningún enlace.
    """
    lat = np.asarray(lat, dtype=np.float64)
    lon = np.asarray(lon, dtype=np.float64)
    jd = np.asarray(jd, dtype=np.float64)
    n = lat.shape[0]

    uf = _UnionFind(n)
    order = np.argsort(jd, kind="mergesort")  # estable
    jd_s = jd[order]
    max_days = max_minutes * DAYS_PER_MINUTE

    lo = 0
    for k in range(n):
        i = order[k]
        ti = jd_s[k]
        # avanzar el inicio de la ventana mientras el evento más viejo quede fuera
        while jd_s[lo] < ti - max_days:
            lo += 1
        if k == lo:
            continue
        win = order[lo:k]  # candidatos previos dentro de la ventana temporal
        d = haversine_point_to_array(lat[i], lon[i], lat[win], lon[win])
        for j in win[d <= max_km]:
            uf.union(i, int(j))

    # densificar las raíces a ids 0..G-1
    roots = np.fromiter((uf.find(i) for i in range(n)), dtype=np.int64, count=n)
    _, group_ids = np.unique(roots, return_inverse=True)
    return group_ids
