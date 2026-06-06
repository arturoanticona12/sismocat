"""Genera docs/data/results.json para la GUI.

Acepta una **carpeta** de catálogos crudos (pipeline completo: consolidar +
homogeneizar + filtrar + dedup) o un **CSV** ya consolidado (solo dedup). Computa
resumen, Figuras 2a/2b, mapa de epicentros (con downsampling), eliminaciones por
catálogo y barrido de sensibilidad. Serializa todo a un único JSON.

Uso:
    python docs/build_data.py [catalogos/ | INPUT.csv]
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
from sismocat.pipeline import consolidate, run_dedup  # noqa: E402

DEFAULT_INPUT = ROOT / "catalogos"
OUT = Path(__file__).resolve().parent / "data" / "results.json"
MAP_MAX_POINTS = 45000  # downsample del mapa para que la página cargue ágil


def main() -> None:
    inp = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    if inp.is_dir():
        df = consolidate(str(inp))
    else:
        df = load_catalog(str(inp))
    res = run_dedup(df)

    n = len(res)
    removed = res["g_es_duplica"].to_numpy(bool)
    n_removed = int(removed.sum())

    # --- Figura 2: variación por subgrupo ---
    var = subgroup_variation(res)

    # --- Mapa de epicentros (downsample estratificado por kept/removed) ---
    lon = res["LON"].to_numpy(float)
    lat = res["LAT"].to_numpy(float)
    mag = res["MW_HOM"].to_numpy(float)
    if n > MAP_MAX_POINTS:
        rng = np.random.default_rng(42)
        sel = rng.choice(n, MAP_MAX_POINTS, replace=False)
        sel.sort()
    else:
        sel = np.arange(n)
    mp = {
        "lon": [round(float(lon[i]), 3) for i in sel],
        "lat": [round(float(lat[i]), 3) for i in sel],
        "mag": [round(float(mag[i]), 2) for i in sel],
        "removed": [int(removed[i]) for i in sel],
        "sampled": int(len(sel)),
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
