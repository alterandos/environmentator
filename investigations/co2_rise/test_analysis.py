from pathlib import Path

import polars as pl
import pytest

from investigations.co2_rise import analysis as an

ICE_SAMPLE = """﻿# Antarctic Ice Cores Revised 800KYr CO2 Data
# comment
age_gas_calBP\tco2_ppm\tco2_1s_ppm
-51.03\t368.02\t0.06
150.0\t280.0\t0.5
200.0\t276.0\t0.5
330000.0\t299.0\t1.0
800000.0\t190.0\t1.0
"""
MLO_ANNUAL = pl.DataFrame({"year": [1959, 1960, 1961], "mean": [316.0, 317.0, 318.5]})


@pytest.fixture
def ice(tmp_path: Path) -> pl.DataFrame:
    path = tmp_path / "ice.txt"
    path.write_text(ICE_SAMPLE, encoding="utf-8")
    return an.parse_ice_core(path)


def test_long_record_switches_to_direct_measurement(ice: pl.DataFrame) -> None:
    rec = an.long_record(ice, MLO_ANNUAL)
    ice_years = rec.filter(pl.col("record") == an.ICE)["year_ce"]
    assert ice_years.max() < 1959  # type: ignore[operator] — the 2001 ice-core sample is dropped
    assert rec.filter(pl.col("record") == an.DIRECT).height == 3
    assert rec["years_ago"].min() == 1  # latest year → 1, so log scales work


def test_natural_maximum_and_preindustrial(ice: pl.DataFrame) -> None:
    assert an.natural_maximum(ice) == pytest.approx(299.0)
    assert an.preindustrial_level(ice) == pytest.approx(276.0)  # 1700s only: 1800 is excluded


def test_budget_converts_emissions_to_ppm() -> None:
    emissions = pl.DataFrame({"year": [1960, 1961], "total_gt": [an.GT_CO2_PER_PPM * 2] * 2})
    out = an.budget(emissions, MLO_ANNUAL)
    assert out["emitted_ppm"].to_list() == pytest.approx([2.0, 2.0])
    assert out["observed_rise_ppm"].to_list() == pytest.approx([1.0, 1.5])


def test_humans_vs_volcanoes_averages_recent_years() -> None:
    emissions = pl.DataFrame(
        {"year": list(range(2000, 2024)), "total_gt": [float(y - 1990) for y in range(2000, 2024)]}
    )
    out = an.humans_vs_volcanoes(emissions, years=10)
    assert out["period"][0] == "2014–2023 average"
    assert out["gt_co2"][0] == pytest.approx(sum(range(24, 34)) / 10)
    assert out["gt_co2"][1] == an.VOLCANIC_GT[1]
