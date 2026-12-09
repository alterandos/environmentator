from pathlib import Path

import pytest

from enviro import readers

NOAA_INSITU = """# header_lines : 2
# comment
site_code year month day hour minute second datetime time_decimal midpoint_time value value_std_dev nvalue latitude longitude altitude elevation intake_height qcflag
SPO 1975 1 1 0 0 0 1975-01-01T00:00:00Z 1975.0 159080400 328.19 0.13 13 -89.98 -24.8 2820.0 2810.0 10.0 ...
SPO 1975 2 1 0 0 0 1975-02-01T00:00:00Z 1975.0849 161758800 -999.99 -99.99 0 -89.98 -24.8 2820.0 2810.0 10.0 *..
SPO 1975 3 1 0 0 0 1975-03-01T00:00:00Z 1975.1616 161758800 328.40 0.10 20 -89.98 -24.8 2820.0 2810.0 10.0 ...
"""

SCRIPPS = """"-----"
" Monthly average 13C "
"-----"
  Yr, Mn,    Date,      Date,     13C,seasonally,        fit,  seasonally,      13C, seasonally
    ,   ,        ,          ,        ,  adjusted,           ,adjusted fit,   filled,adjusted filled
1980, 01,   29235, 1980.0410,      NaN,      NaN,      -7.51,    -7.51,      -7.51,    -7.51
1980, 02,   29266, 1980.1257,    -7.60,    -7.55,      -7.52,    -7.51,      -7.60,    -7.55
"""


def test_noaa_insitu_drops_missing_values(tmp_path: Path) -> None:
    path = tmp_path / "spo.txt"
    path.write_text(NOAA_INSITU, encoding="utf-8")
    frame = readers.noaa_insitu_monthly(path)
    assert frame["co2_ppm"].to_list() == pytest.approx([328.19, 328.40])
    assert frame.columns == ["year", "month", "decimal_year", "co2_ppm"]


def test_scripps_keeps_measured_values_only(tmp_path: Path) -> None:
    path = tmp_path / "c13.csv"
    path.write_text(SCRIPPS, encoding="utf-8")
    frame = readers.scripps_monthly(path, value_name="d13c")
    assert frame.height == 1  # the January row is a gap-filling fit, not a measurement
    assert frame["d13c"].item() == pytest.approx(-7.60)
    assert frame["d13c_deseasonalised"].item() == pytest.approx(-7.55)
