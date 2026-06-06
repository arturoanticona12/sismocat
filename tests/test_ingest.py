"""Tests de la ingesta multi-catálogo."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocat.homogenize import add_mw_hom  # noqa: E402
from sismocat.ingest import filter_valid, load_raw_catalogs  # noqa: E402

CATALOGOS = Path(__file__).resolve().parents[1] / "catalogos"


def _write_mini(tmp_path):
    d = tmp_path / "catalogos"
    d.mkdir()
    # un catálogo válido con encabezado en minúsculas y tokens NaN
    (d / "1_IGP.csv").write_text(
        "cat,id,y,m,d,h,mn,s,lat,lon,depth,ddepth,type,mag,dmag\n"
        "IGP,IGP_1,2001,6,23,20,33,14,-16.2,-73.7,30,NN,Mw ,8.4,\n"
        "IGP,IGP_2,2005,1,1,0,0,0,-12.0,-77.0,40,,mb,5.0,\n",
        encoding="utf-8",
    )
    return d


def test_load_normalizes_headers_and_tokens(tmp_path):
    d = _write_mini(tmp_path)
    df = load_raw_catalogs(str(d))
    assert len(df) == 2
    assert df["CAT"].iloc[0] == "IGP"
    assert df["TYPE_NORM"].tolist() == ["mw", "mb"]  # 'Mw ' -> 'mw'
    assert "N" in df.columns


def test_filter_valid_applies_mw_min(tmp_path):
    d = _write_mini(tmp_path)
    df = add_mw_hom(load_raw_catalogs(str(d)))
    keep = filter_valid(df, mw_min=4.0)
    # ambos eventos superan Mw 4 (mb 5.0 -> 0.85*5+1.03 = 5.28)
    assert len(keep) == 2
    keep_hi = filter_valid(df, mw_min=6.0)
    assert len(keep_hi) == 1  # solo el Mw 8.4


def test_real_catalogos_folder_if_present():
    if not CATALOGOS.exists():
        return
    df = load_raw_catalogs(str(CATALOGOS))
    assert len(df) > 1000
    assert df["CAT"].nunique() >= 10


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
