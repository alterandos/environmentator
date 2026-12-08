from pathlib import Path

import polars as pl
import pytest

from investigations.global_temperature.pipeline import (
    parse_gistemp,
    rank_of,
    trend_per_decade,
    warmer_streak_start,
)

GISTEMP_SAMPLE = """Land-Ocean: Global Means
Year,Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec,J-D,D-N,DJF,MAM,JJA,SON
1880,-.19,-.25,-.10,-.17,-.10,-.21,-.19,-.11,-.15,-.23,-.22,-.18,-.18,***,***,-.12,-.17,-.20
1881,-.20,-.15,.03,.05,.06,-.19,.00,-.03,-.15,-.22,-.19,-.07,-.09,-.10,-.18,.04,-.08,-.19
1882,.15,.13,.04,-.17,-.15,-.23,-.17,-.07,-.14,-.24,-.17,-.36,-.11,-.09,.07,-.09,-.16,-.18
"""


def test_parse_drops_incomplete_year(tmp_path: Path) -> None:
    partial = "1883,1.0,***,***,***,***,***,***,***,***,***,***,***,***,***,***,***,***,***\n"
    path = tmp_path / "gistemp.csv"
    path.write_text(GISTEMP_SAMPLE + partial, encoding="utf-8")
    frame = parse_gistemp(path)
    assert frame["year"].to_list() == [1880, 1881, 1882]
    assert frame["anomaly_c"].to_list() == pytest.approx([-0.18, -0.09, -0.11])


FRAME = pl.DataFrame(
    {"year": [2000, 2001, 2002, 2003, 2004], "anomaly_c": [0.5, 0.3, 0.6, 0.7, 0.8]}
)


def test_rank_of_counts_strictly_warmer_years() -> None:
    assert rank_of(FRAME, 2004) == 1
    assert rank_of(FRAME, 2000) == 4


def test_warmer_streak_starts_after_last_year_at_or_below_threshold() -> None:
    assert warmer_streak_start(FRAME, threshold=0.5) == 2002


def test_trend_per_decade_on_a_perfect_line() -> None:
    line = pl.DataFrame({"year": [2000, 2001, 2002], "anomaly_c": [0.0, 0.02, 0.04]})
    assert trend_per_decade(line, since=2000) == pytest.approx(0.2)
