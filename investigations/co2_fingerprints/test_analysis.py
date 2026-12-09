from pathlib import Path

import polars as pl
import pytest

from investigations.co2_fingerprints import analysis as an


def _monthly(year: int, value: float, months: int = 12) -> pl.DataFrame:
    return pl.DataFrame({"year": [year] * months, "co2_ppm": [value] * months})


def test_gradient_uses_complete_years_only() -> None:
    north = pl.concat([_monthly(2000, 372.0), _monthly(2001, 375.0, months=11)])
    south = pl.concat([_monthly(2000, 368.0), _monthly(2001, 370.0)])
    emissions = pl.DataFrame({"year": [2000, 2001], "fossil_gt": [25.0, 25.5]})
    out = an.hemispheric_gradient(north, south, emissions)
    assert out["year"].to_list() == [2000]
    assert out["north_minus_south_ppm"].item() == pytest.approx(4.0)


def test_slope_per_year() -> None:
    frame = pl.DataFrame({"t": [0.0, 1.0, 2.0], "v": [10.0, 8.0, 6.0]})
    assert an.slope_per_year(frame, "t", "v") == pytest.approx(-2.0)


def test_parse_hot_reads_ph_and_drops_missing(tmp_path: Path) -> None:
    text = (
        "HOT_surface_CO2.txt\nheader\n\n"
        "cruise\tdays\tdate\tpHcalc_insitu\tnotes\n"
        "1\t30\t31-Oct-88\t8.1097\tabc\n"
        "2\t62\t2-Dec-88\t-999\t\n"
        "355\t13229\t20-Dec-24\t8.0550\t\n"
    )
    path = tmp_path / "hot.txt"
    path.write_text(text, encoding="utf-8")
    out = an.parse_hot(path)
    assert out["ph"].to_list() == pytest.approx([8.1097, 8.0550])
    assert out["decimal_year"][0] == pytest.approx(1988.83, abs=0.01)
    assert out["decimal_year"][1] == pytest.approx(2024.97, abs=0.01)
