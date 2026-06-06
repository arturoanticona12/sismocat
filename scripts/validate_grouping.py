"""Valida el agrupamiento (paso 2.1 parte 1) contra GRUPO_ID del catálogo.

Métrica principal: fracción de eventos cuyo *conjunto* de compañeros de grupo
coincide exactamente con el del ground-truth (grupo puro y completo).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocat.grouping import assign_groups  # noqa: E402
from sismocat.io import load_catalog  # noqa: E402

CSV = Path(__file__).resolve().parents[1] / "catalogo_fuentes.csv"


def exact_group_match(my_ids: np.ndarray, gt_ids: np.ndarray) -> float:
    """Fracción de eventos cuyo grupo (como conjunto) es idéntico al ground-truth."""
    n = len(my_ids)
    # firma de cada partición: para cada evento, el id de su grupo. Dos eventos
    # están juntos en una partición sii comparten id. Comparamos las particiones
    # mapeando cada grupo a su conjunto de miembros (vía orden canónico).
    def members(ids):
        order = np.argsort(ids, kind="mergesort")
        out = {}
        start = 0
        sids = ids[order]
        for i in range(1, len(ids) + 1):
            if i == len(ids) or sids[i] != sids[start]:
                grp = tuple(order[start:i])
                for e in grp:
                    out[e] = grp
                start = i
        return out

    my_m = members(my_ids)
    gt_m = members(gt_ids)
    match = sum(1 for e in range(n) if my_m[e] == gt_m[e])
    return match / n


def main() -> None:
    df = load_catalog(str(CSV))
    print(f"Eventos: {len(df)}")

    my = assign_groups(df.LAT.values, df.LON.values, df.JD.values)
    gt = df["GRUPO_ID"].to_numpy()

    # remapear gt a ids densos
    _, gt_dense = np.unique(gt, return_inverse=True)

    n_my = len(np.unique(my))
    n_gt = len(np.unique(gt_dense))
    print(f"Grupos  mios: {n_my}")
    print(f"Grupos    GT: {n_gt}")

    frac = exact_group_match(my, gt_dense)
    print(f"Coincidencia exacta de grupos (por evento): {frac*100:.2f}%")

    # tamaños de grupo
    _, my_counts = np.unique(my, return_counts=True)
    _, gt_counts = np.unique(gt_dense, return_counts=True)
    print(f"Tam grupo  mio: max={my_counts.max()}  #singletons={(my_counts==1).sum()}")
    print(f"Tam grupo   GT: max={gt_counts.max()}  #singletons={(gt_counts==1).sum()}")


if __name__ == "__main__":
    main()
