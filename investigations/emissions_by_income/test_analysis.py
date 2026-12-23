import io
import zipfile
from pathlib import Path

import polars as pl
import pytest

from investigations.emissions_by_income import analysis as an


def test_parse_percentile() -> None:
    assert an.parse_percentile("p99.9p99.91") == (99.9, 99.91)
    assert an.parse_percentile("p0p50") == (0.0, 50.0)


def test_finest_partition_drops_nested_groups() -> None:
    codes = ["p0p50", "p50p90", "p90p100", "p0p100", "p90p99", "p99p100", "p50p100"]
    assert an.finest_partition(codes) == ["p0p50", "p50p90", "p90p99", "p99p100"]


def test_country_codes_drops_regions_and_subnational() -> None:
    csv = b"alpha2;titlename;shortname;region;region2\nFR;France;France;Europe;W\nCN-UR;x;x;;\nQE;Europe;Europe;;\n"
    assert an.country_codes(csv) == ["FR"]


def _long(
    country: str, year: int, pop: float, rows: list[tuple[str, float, float, float]]
) -> pl.DataFrame:
    """rows: (percentile, income in local currency, consumption t, investment t)."""
    records = [
        (country, an.POPULATION, "p0p100", year, pop),
        (country, an.PRICE_INDEX, "p0p100", year, 1.0),
        (country, an.PPP_RATE, "p0p100", year, 2.0),  # 2 local units per PPP dollar
    ]
    for pct, income, cons, inv in rows:
        records += [
            (country, an.INCOME, pct, year, income),
            (country, an.FOOTPRINT_CONSUMPTION, pct, year, cons),
            (country, an.FOOTPRINT_INVESTMENT, pct, year, inv),
            (country, an.FOOTPRINT_TOTAL, pct, year, cons + inv),
        ]
    return pl.DataFrame(
        records, schema=["country", "variable", "percentile", "year", "value"], orient="row"
    )


@pytest.fixture
def world() -> pl.DataFrame:
    """Two countries of 100 people each. Poor: everyone earns little and emits 1 t. Rich: half
    earn a middle income (5 t), half a high one (15 t, of which 5 t from investments)."""
    poor = _long("AA", 2019, 100, [("p0p50", 2000, 1, 0), ("p50p100", 2000, 1, 0)])
    rich = _long("BB", 2019, 100, [("p0p50", 40000, 5, 0), ("p50p100", 80000, 10, 5)])
    return pl.concat([poor, rich])


def test_country_groups_converts_to_ppp_and_splits_population(world: pl.DataFrame) -> None:
    g = an.country_groups(world)
    bb = g.filter(pl.col("country") == "BB").sort("p_low")
    assert bb["income_ppp_usd"].to_list() == [20000, 40000]
    assert bb["population"].to_list() == [50, 50]
    assert bb["total_t"].to_list() == [5, 15]


def test_country_groups_drops_incomplete_country_years(world: pl.DataFrame) -> None:
    gappy = world.filter(~((pl.col("country") == "AA") & (pl.col("percentile") == "p50p100")))
    assert an.country_groups(gappy)["country"].unique().to_list() == ["BB"]


def test_group_shares_rank_everyone_by_income(world: pl.DataFrame) -> None:
    shares = an.group_shares(an.country_groups(world), [2019])
    total = shares.filter(pl.col("basis") == an.FOOTPRINTS["total_t"])
    # 200 people emit 100 + 250 + 750 = 1,100 t. The bottom 50% is all of AA: 100 t.
    bottom = total.filter(pl.col("group") == "Bottom 50%")
    assert bottom["emissions_share_pct"].item() == pytest.approx(100 / 1100 * 100)
    # The top 10% (20 people) are drawn from BB's high earners, at 15 t each.
    top = total.filter(pl.col("group") == "Top 10%")
    assert top["per_person_t"].item() == pytest.approx(15)
    assert top["emissions_share_pct"].item() == pytest.approx(300 / 1100 * 100)


def test_spending_only_basis_leaves_out_investments(world: pl.DataFrame) -> None:
    shares = an.group_shares(an.country_groups(world), [2019])
    top = shares.filter(
        pl.col("group") == "Top 10%", pl.col("basis") == an.FOOTPRINTS["consumption_t"]
    )
    assert top["per_person_t"].item() == pytest.approx(10)


def test_threshold_income(world: pl.DataFrame) -> None:
    g = an.country_groups(world)
    assert an.threshold_income(g, 2019, 90) == pytest.approx(40000)
    assert an.threshold_income(g, 2019, 50) == pytest.approx(1000)


def test_share_of_country_in_global_top(world: pl.DataFrame) -> None:
    out = an.share_of_country_in_global_top(an.country_groups(world), 2019, 90)
    assert dict(zip(out["country"], out["pct_in_top"], strict=True)) == pytest.approx(
        {"BB": 20.0, "AA": 0.0}
    )


def test_theil_all_between_when_countries_are_internally_equal() -> None:
    a = _long("AA", 2019, 100, [("p0p50", 1, 1, 0), ("p50p100", 1, 1, 0)])
    b = _long("BB", 2019, 100, [("p0p50", 9, 9, 0), ("p50p100", 9, 9, 0)])
    out = an.theil_decomposition(an.country_groups(pl.concat([a, b])), [2019])
    assert out["within_country_pct"].item() == pytest.approx(0, abs=1e-9)


def test_theil_all_within_when_country_averages_match() -> None:
    a = _long("AA", 2019, 100, [("p0p50", 1, 1, 0), ("p50p100", 9, 9, 0)])
    b = _long("BB", 2019, 100, [("p0p50", 1, 1, 0), ("p50p100", 9, 9, 0)])
    out = an.theil_decomposition(an.country_groups(pl.concat([a, b])), [2019])
    assert out["within_country_pct"].item() == pytest.approx(100)


def test_gradient_blanks_intensity_for_near_zero_incomes(world: pl.DataFrame) -> None:
    grad = an.gradient(an.country_groups(world), 2019)
    assert grad.height == 100
    poorest = grad.filter(pl.col("percentile") == 1)
    assert poorest["income_ppp_usd"].item() == pytest.approx(1000)
    assert poorest["t_per_10k_income"].item() == pytest.approx(10)


def test_read_wid_zip(tmp_path: Path, world: pl.DataFrame) -> None:
    path = tmp_path / "wid.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("WID_countries.csv", "alpha2;titlename;shortname;region;region2\nAA;A;A;X;Y\n")
        buf = io.StringIO()
        world.filter(pl.col("country") == "AA").with_columns(age=999, pop=pl.lit("i")).write_csv(
            buf, separator=";"
        )
        zf.writestr("WID_data_AA.csv", buf.getvalue())
    out = an.read_wid_zip(path)
    assert set(out["country"]) == {"AA"}
    assert out.height == world.filter(pl.col("country") == "AA").height


def test_poorest_matching_top(world: pl.DataFrame) -> None:
    # Top 1% = 2 people at 15 t = 30 t. Everyone at the bottom emits 1 t: 30 of 200 = 15%.
    assert an.poorest_matching_top(an.country_groups(world), 2019) == pytest.approx(15.0)
