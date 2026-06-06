"""Genera web/data/results.json para la GUI a partir del catálogo crudo.

Corre el paso 2.1 (dedup) y computa los datos de las Figuras 2a/2b, el mapa de
epicentros, las eliminaciones por catálogo y el barrido de sensibilidad. Todo se
serializa a un único JSON que la página estática carga.

Uso:
    python web/build_data.py [INPUT.csv]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sismocat.duplicates import DedupConfig  # noqa: E402
from sismocat.figures import subgroup_variation  # noqa: E402
from sismocat.io import load_catalog  # noqa: E402
from sismocat.pipeline import run_dedup  # noqa: E402

DEFAULT_INPUT = ROOT / "seismic_catalogue_pre-declustered_v3.csv"
OUT = Path(__file__).resolve().parent / "data" / "results.json"


def main() -> None:
    inp = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    df = load_catalog(str(inp))
    res = run_dedup(df)

    n = len(res)
    removed = res["g_es_duplica"].to_numpy(bool)
    n_removed = int(removed.sum())

    # --- Figura 2: variación por subgrupo ---
    var = subgroup_variation(res)

    # --- Mapa de epicentros (compacto, coords redondeadas) ---
    mp = {
        "lon": [round(float(x), 3) for x in res["LON"]],
        "lat": [round(float(x), 3) for x in res["LAT"]],
        "mag": [round(float(x), 2) for x in res["MW_HOM"]],
        "removed": [int(x) for x in removed],
    }

    # --- Eliminados por catálogo ---
    rbc = res[removed]["CAT"].value_counts().to_dict()

    # --- Sensibilidad de la ventana temporal ---
    sens = []
    for t in [40, 60, 90, 120, 180]:
        r = run_dedup(df, DedupConfig(time_window_s=t))
        d = int(r["g_es_duplica"].sum())
        sens.append({"t": t, "removed": d, "kept": len(r) - d})

    payload = {
        "meta": {
            "input": inp.name,
            "n_total": n,
            "n_removed": n_removed,
            "n_kept": n - n_removed,
            "pct_removed": round(n_removed / n * 100, 2),
            "n_groups": int(res["g_grupo"].nunique()),
            "n_catalogs": int(res["CAT"].nunique()),
            "time_window_s": 90,
            "space_window_km": 100,
            "mag_window": 1.0,
        },
        "fig2": {
            "temporal_s": [round(x, 2) for x in var["temporal_s"]],
            "spatial_km": [round(x, 2) for x in var["spatial_km"]],
            "ncat_class": list(var["ncat_class"]),
        },
        "map": mp,
        "removed_by_cat": rbc,
        "sensitivity": sens,
        "catalogs": res["CAT"].value_counts().to_dict(),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload), encoding="utf-8")
    size_kb = OUT.stat().st_size / 1024
    print(f"Escrito {OUT} ({size_kb:.0f} KB)")
    print(f"  total={n}  eliminados={n_removed} ({payload['meta']['pct_removed']}%)  "
          f"subgrupos Fig2={len(var)}")


if __name__ == "__main__":
    main()
