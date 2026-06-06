"""Tests de la homogeneización de magnitudes (Scordilis 2006)."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocat.homogenize import (  # noqa: E402
    add_mw_hom,
    homogenize_to_mw,
    mb_to_mw,
    ms_to_mw,
    msk_to_mw,
)


def test_ms_scordilis_branches():
    # rama débil 3.0-6.1: Mw = 0.67*Ms + 2.07
    assert ms_to_mw(5.0, 30)[0] == round(0.67 * 5.0 + 2.07, 3)
    # rama fuerte 6.1-8.2: Mw = 0.99*Ms + 0.08
    assert ms_to_mw(7.0, 30)[0] == round(0.99 * 7.0 + 0.08, 3)
    # saturación > 8.2 → identidad
    assert ms_to_mw(8.5, 30)[0] == 8.5


def test_mb_scordilis():
    # 3.5-6.2: Mw = 0.85*mb + 1.03
    assert mb_to_mw(5.0)[0] == round(0.85 * 5.0 + 1.03, 3)
    # > 6.2 → identidad
    assert mb_to_mw(6.5)[0] == 6.5
    # < 3.5 → fuera de rango
    assert np.isnan(mb_to_mw(3.0)[0])


def test_msk_branches_and_saturation():
    assert msk_to_mw(5.0)[0] == round(0.80 * 5.0 + 1.31, 3)
    assert np.isnan(msk_to_mw(8.5)[0])  # saturado


def test_homogenize_policy_all_convertible():
    # mw nativo
    assert homogenize_to_mw("mw", 6.0)[1] == "NATIVE_MW"
    # md/ml asumidos = Mw
    assert homogenize_to_mw("md", 4.5)[0] == 4.5
    assert homogenize_to_mw("ml", 4.2)[0] == 4.2
    # tipo desconocido → asumido = Mw
    assert homogenize_to_mw("mlg", 5.0)[0] == 5.0
    # sin magnitud → NaN
    assert np.isnan(homogenize_to_mw("mw", np.nan)[0])


def test_add_mw_hom_columns():
    import pandas as pd
    df = pd.DataFrame({
        "TYPE_NORM": ["mw", "ms", "mb"],
        "MAG": [6.0, 5.0, 5.0],
        "DEPTH": [30.0, 30.0, 30.0],
    })
    out = add_mw_hom(df)
    assert {"MW_HOM", "MW_HOM_SOURCE", "MW_HOM_QUALITY"}.issubset(out.columns)
    assert out["MW_HOM"].notna().all()


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
