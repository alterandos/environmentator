"""Pure data functions for the emissions-by-income investigation.

The world distribution is rebuilt here from WID's country files rather than copied from a paper:
every country's fine income groups (down to 0.001% of the population) are pooled, ranked by
income in PPP dollars, and cut into global groups. This mirrors Chancel (2022). Its published
shares are a cross-check (see test_pipeline.py and the README), not an input.

Nothing here touches the network.
"""

import io
import itertools
import zipfile
from collections.abc import Iterable, Sequence
from pathlib import Path

import pandera.polars as pa
import polars as pl

# WID variable codes (see WID codes dictionary). Footprints are tonnes CO2e per person, all ages,
# individual unit; income is pre-tax national income per adult, equal-split between couples.
FOOTPRINT_TOTAL = "lpfghg999i"  # consumption + government + investments
FOOTPRINT_CONSUMPTION = "lcfghg999i"  # consumption + government spending, no investments
FOOTPRINT_INVESTMENT = "lifghg999i"  # emissions of firms, attributed to their owners
INCOME = "aptinc992j"
POPULATION = "npopul999i"
PPP_RATE = "xlcusp999i"  # local currency per PPP US dollar
PRICE_INDEX = "inyixx999i"  # 1.0 in the base year of WID's constant-currency amounts
VARIABLES = (
    FOOTPRINT_TOTAL,
    FOOTPRINT_CONSUMPTION,
    FOOTPRINT_INVESTMENT,
    INCOME,
    POPULATION,
    PPP_RATE,
    PRICE_INDEX,
)

# Global groups used throughout. Bounds are population percentiles, ranked by income.
GROUPS: dict[str, tuple[float, float]] = {
    "Bottom 50%": (0.0, 50.0),
    "Middle 40%": (50.0, 90.0),
    "Top 10%": (90.0, 100.0),
    "Top 1%": (99.0, 100.0),
}
MIN_INCOME_FOR_INTENSITY = 1_000.0  # PPP $ per adult per year
FOOTPRINTS = {"total_t": "Spending + investments", "consumption_t": "Spending only"}


# --- Schemas --------------------------------------------------------------------------------


class GroupShares(pa.DataFrameModel):
    year: int = pa.Field(ge=1980, le=2030)
    group: str = pa.Field(isin=list(GROUPS))
    basis: str = pa.Field(isin=list(FOOTPRINTS.values()))
    population_share_pct: float = pa.Field(ge=0, le=100)
    emissions_share_pct: float = pa.Field(ge=0, le=100)
    per_person_t: float = pa.Field(ge=0, le=500)


class Gradient(pa.DataFrameModel):
    percentile: int = pa.Field(ge=1, le=100)
    entry_income_ppp_usd: float = pa.Field(ge=0)
    income_ppp_usd: float = pa.Field(ge=0)
    consumption_t: float = pa.Field(ge=0, le=500)
    investment_t: float = pa.Field(ge=-50, le=500)
    total_t: float = pa.Field(ge=0, le=500)
    t_per_10k_income: float = pa.Field(ge=0, nullable=True)


class CountryGroups(pa.DataFrameModel):
    country: str
    group: str = pa.Field(isin=list(GROUPS))
    basis: str = pa.Field(isin=list(FOOTPRINTS.values()))
    per_person_t: float = pa.Field(ge=-1, le=1000)


class Decomposition(pa.DataFrameModel):
    year: int = pa.Field(ge=1980, le=2030)
    within_country_pct: float = pa.Field(ge=0, le=100)
    between_country_pct: float = pa.Field(ge=0, le=100)


class InGlobalTop(pa.DataFrameModel):
    country: str
    country_name: str
    pct_in_top: float = pa.Field(ge=0, le=100)


class RankingComparison(pa.DataFrameModel):
    group: str = pa.Field(isin=list(GROUPS))
    ranking: str
    emissions_share_pct: float = pa.Field(ge=0, le=100)


class Matching(pa.DataFrameModel):
    basis: str = pa.Field(isin=list(FOOTPRINTS.values()))
    poorest_pct: float = pa.Field(ge=0, le=100)


class Growth(pa.DataFrameModel):
    percentile: int = pa.Field(ge=1, le=100)
    change_pct: float = pa.Field(ge=-100, le=1000)


# --- Reading WID ----------------------------------------------------------------------------


def country_codes(countries_csv: bytes) -> list[str]:
    """Two-letter codes of actual countries in WID_countries.csv (drops regions and sub-national
    units, which have a suffix like CN-UR or an empty region field)."""
    frame = pl.read_csv(io.BytesIO(countries_csv), separator=";", infer_schema=False)
    return (
        frame.filter(
            pl.col("alpha2").str.len_chars() == 2,  # noqa: PLR2004
            pl.col("region").is_not_null(),
            pl.col("region") != "",
        )
        .get_column("alpha2")
        .sort()
        .to_list()
    )


def read_country(raw_csv: bytes, *, variables: Iterable[str] = VARIABLES) -> pl.DataFrame:
    """One WID_data_XX.csv → long frame (country, variable, percentile, year, value)."""
    return (
        pl.read_csv(
            io.BytesIO(raw_csv),
            separator=";",
            columns=["country", "variable", "percentile", "year", "value"],
            schema_overrides={"country": pl.String, "value": pl.Float64, "year": pl.Int64},
        )
        .filter(pl.col("variable").is_in(list(variables)))
        .drop_nulls("value")
    )


def country_names(path: Path) -> dict[str, str]:
    """Two-letter code → short English name, from the bulk zip's WID_countries.csv."""
    with zipfile.ZipFile(path) as zf:
        frame = pl.read_csv(
            io.BytesIO(zf.read("WID_countries.csv")), separator=";", infer_schema=False
        )
    return dict(zip(frame["alpha2"], frame["shortname"], strict=True))


def read_wid_zip(path: Path) -> pl.DataFrame:
    """Every country's needed variables from the WID bulk zip, as one long frame."""
    with zipfile.ZipFile(path) as zf:
        names = {Path(n).name: n for n in zf.namelist()}
        codes = country_codes(zf.read(names["WID_countries.csv"]))
        frames = [
            read_country(zf.read(names[f"WID_data_{code}.csv"]))
            for code in codes
            if f"WID_data_{code}.csv" in names
        ]
    return pl.concat(frames)


# --- Country income groups ------------------------------------------------------------------


def parse_percentile(code: str) -> tuple[float, float]:
    """'p99.9p99.91' → (99.9, 99.91)."""
    low, high = code.removeprefix("p").split("p")
    return float(low), float(high)


def finest_partition(codes: Iterable[str]) -> list[str]:
    """The smallest percentile groups: those that contain no other group.

    WID publishes nested groups (p90p100, p99p100, p99.9p99.91, ...). The finest set tiles
    0-100 without overlap, which the caller checks.
    """
    spans = {c: parse_percentile(c) for c in set(codes)}
    return sorted(
        (
            c
            for c, (lo, hi) in spans.items()
            if not any(
                other != c and lo <= olo and ohi <= hi for other, (olo, ohi) in spans.items()
            )
        ),
        key=lambda c: spans[c],
    )


_TOLERANCE = 1e-9


def _tiles_0_100(codes: Sequence[str]) -> bool:
    spans = [parse_percentile(c) for c in codes]
    edges_ok = all(abs(a[1] - b[0]) < _TOLERANCE for a, b in itertools.pairwise(spans))
    return bool(spans) and spans[0][0] == 0 and spans[-1][1] == 100 and edges_ok  # noqa: PLR2004


def _wide(long: pl.DataFrame, variables: Sequence[str]) -> pl.DataFrame:
    return long.filter(pl.col("variable").is_in(list(variables))).pivot(
        on="variable", index=["country", "percentile", "year"], values="value"
    )


def base_years(long: pl.DataFrame) -> pl.DataFrame:
    """Per country: the base year of WID's constant-currency amounts (price index = 1)."""
    return (
        long.filter(
            pl.col("variable") == PRICE_INDEX,
            (pl.col("value") - 1.0).abs() < 1e-6,  # noqa: PLR2004
        )
        .group_by("country")
        .agg(base_year=pl.col("year").max())
    )


def ppp_rates(long: pl.DataFrame) -> pl.DataFrame:
    """Per country: local currency per PPP dollar in the base year of WID's constant amounts."""
    base_year = base_years(long)
    rates = long.filter(pl.col("variable") == PPP_RATE).select(
        "country", base_year="year", lcu_per_ppp_usd="value"
    )
    return base_year.join(rates, on=["country", "base_year"]).select("country", "lcu_per_ppp_usd")


def country_groups(long: pl.DataFrame) -> pl.DataFrame:
    """Each country's finest income groups, with population, PPP income and footprints.

    Columns: country, year, p_low, p_high, population, income_ppp_usd, consumption_t,
    investment_t, total_t. Country-years whose groups don't tile 0-100 are dropped.
    """
    fp = _wide(long, [FOOTPRINT_TOTAL, FOOTPRINT_CONSUMPTION, FOOTPRINT_INVESTMENT, INCOME])
    fp = fp.drop_nulls([FOOTPRINT_TOTAL, INCOME])
    finest = finest_partition(fp.get_column("percentile").unique().to_list())
    fp = fp.filter(pl.col("percentile").is_in(finest))
    complete = (
        fp.group_by("country", "year")
        .agg(pl.col("percentile"))
        .filter(
            pl.col("percentile").map_elements(
                lambda s: _tiles_0_100(sorted(s, key=parse_percentile)), return_dtype=pl.Boolean
            )
        )
        .select("country", "year")
    )
    pop = long.filter(pl.col("variable") == POPULATION, pl.col("percentile") == "p0p100").select(
        "country", "year", total_population="value"
    )
    bounds = pl.col("percentile").str.extract_groups(r"^p([\d.]+)p([\d.]+)$")
    return (
        fp.join(complete, on=["country", "year"])
        .join(pop, on=["country", "year"])
        .join(ppp_rates(long), on="country")
        .with_columns(
            p_low=bounds.struct.field("1").cast(pl.Float64),
            p_high=bounds.struct.field("2").cast(pl.Float64),
        )
        .select(
            "country",
            "year",
            "p_low",
            "p_high",
            population=pl.col("total_population") * (pl.col("p_high") - pl.col("p_low")) / 100,
            income_ppp_usd=pl.col(INCOME) / pl.col("lcu_per_ppp_usd"),
            consumption_t=pl.col(FOOTPRINT_CONSUMPTION),
            investment_t=pl.col(FOOTPRINT_INVESTMENT),
            total_t=pl.col(FOOTPRINT_TOTAL),
        )
        .sort("country", "year", "p_low")
    )


# --- The global distribution ----------------------------------------------------------------


RANKINGS = {"income_ppp_usd": "Ranked by income", "total_t": "Ranked by emissions"}


def ranked_world(groups: pl.DataFrame, year: int, rank_by: str = "income_ppp_usd") -> pl.DataFrame:
    """All countries' groups for one year, ranked (by income unless told otherwise), with each
    group's start and end position as a cumulative % of world population."""
    share = pl.col("population") / pl.col("population").sum() * 100
    return (
        groups.filter(pl.col("year") == year)
        .sort(rank_by)
        .with_columns(cum_end=share.cum_sum())
        .with_columns(cum_start=pl.col("cum_end") - share)
    )


def _slice(world: pl.DataFrame, low: float, high: float) -> pl.DataFrame:
    """Rows of a ranked world inside global percentiles [low, high], splitting a straddling group
    by population (its members are assumed alike, which is what a group average means)."""
    overlap = pl.min_horizontal(pl.col("cum_end"), pl.lit(high)) - pl.max_horizontal(
        pl.col("cum_start"), pl.lit(low)
    )
    width = pl.col("cum_end") - pl.col("cum_start")
    return (
        world.with_columns(weight=(overlap / width).clip(0, 1))
        .filter(pl.col("weight") > 0)
        .with_columns(population=pl.col("population") * pl.col("weight"))
    )


def _summarise(part: pl.DataFrame) -> dict[str, float]:
    """Population-weighted means. Each column averages over the people who have that column:
    the consumption/investment split starts in 1995 and is missing for Taiwan."""
    pop = part.get_column("population").sum()

    def mean(col: str) -> float:
        known = part.filter(pl.col(col).is_not_null())
        if known.height == 0:
            return float("nan")
        weights = known.get_column("population")
        return float((known.get_column(col) * weights).sum()) / float(weights.sum())

    return {
        "population": float(pop),
        "income_ppp_usd": mean("income_ppp_usd"),
        "consumption_t": mean("consumption_t"),
        "investment_t": mean("investment_t"),
        "total_t": mean("total_t"),
    }


def group_shares(
    groups: pl.DataFrame, years: Iterable[int], rank_by: str = "income_ppp_usd"
) -> pl.DataFrame:
    """Share of world population and emissions for each global group, on both footprint bases."""
    rows: list[dict[str, object]] = []
    for year in years:
        world = ranked_world(groups, year, rank_by)
        everyone = _summarise(world)
        for name, (low, high) in GROUPS.items():
            part = _summarise(_slice(world, low, high))
            for col, basis in FOOTPRINTS.items():
                rows.append(
                    {
                        "year": year,
                        "group": name,
                        "basis": basis,
                        "population_share_pct": part["population"] / everyone["population"] * 100,
                        "emissions_share_pct": part[col]
                        * part["population"]
                        / (everyone[col] * everyone["population"])
                        * 100,
                        "per_person_t": part[col],
                    }
                )
    return pl.DataFrame(rows)


def gradient(groups: pl.DataFrame, year: int, width: int = 1) -> pl.DataFrame:
    """Average footprint and income for each band of `width` global income percentiles
    (100 bands by default). `percentile` is the band's top edge: 5 means the poorest 5%."""
    world = ranked_world(groups, year)
    rows = []
    for p in range(width, 101, width):
        s = _summarise(_slice(world, p - width, p))
        entry = float(world.filter(pl.col("cum_end") > p - width)["income_ppp_usd"][0])
        rows.append(
            {
                "percentile": p,
                "entry_income_ppp_usd": entry,
                **{k: v for k, v in s.items() if k != "population"},
            }
        )
    # Below ~$1,000 a year WID's modelled incomes are close to zero, so emissions per dollar
    # would be meaningless (or infinite). Leave them blank.
    return pl.DataFrame(rows).with_columns(
        t_per_10k_income=pl.when(pl.col("income_ppp_usd") >= MIN_INCOME_FOR_INTENSITY)
        .then(pl.col("total_t") / pl.col("income_ppp_usd") * 10_000)
        .otherwise(None)
    )


def threshold_income(groups: pl.DataFrame, year: int, percentile: float) -> float:
    """Income (PPP $ per adult) at which a person enters the given global percentile."""
    world = ranked_world(groups, year)
    return float(world.filter(pl.col("cum_end") >= percentile).get_column("income_ppp_usd")[0])


def share_of_country_in_global_top(
    groups: pl.DataFrame, year: int, percentile: float = 90.0
) -> pl.DataFrame:
    """For each country, the % of its people who are in the global top (100 - percentile)%."""
    world = ranked_world(groups, year)
    part = _slice(world, percentile, 100.0)
    total = world.group_by("country").agg(all_pop=pl.col("population").sum())
    inside = part.group_by("country").agg(top_pop=pl.col("population").sum())
    return (
        total.join(inside, on="country", how="left")
        .select("country", pct_in_top=pl.col("top_pop").fill_null(0) / pl.col("all_pop") * 100)
        .sort("pct_in_top", descending=True)
    )


def theil_decomposition(groups: pl.DataFrame, years: Iterable[int]) -> pl.DataFrame:
    """Split global inequality in per-person emissions (Theil T) into within- and between-country
    parts. Uses each country's finest groups as the units, so inequality inside a group is not
    counted (a small understatement of the within part)."""
    rows = []
    for year in years:
        g = groups.filter(pl.col("year") == year, pl.col("total_t") > 0)
        w, x = g.get_column("population"), g.get_column("total_t")
        mu = float((w * x).sum()) / float(w.sum())
        total = float((w / w.sum() * x / mu * (x / mu).log()).sum())
        means = g.group_by("country").agg(
            pop=pl.col("population").sum(),
            mean=(pl.col("population") * pl.col("total_t")).sum() / pl.col("population").sum(),
        )
        pw, pm = means.get_column("pop"), means.get_column("mean")
        between = float((pw / pw.sum() * pm / mu * (pm / mu).log()).sum())
        rows.append(
            {
                "year": year,
                "within_country_pct": (total - between) / total * 100,
                "between_country_pct": between / total * 100,
            }
        )
    return pl.DataFrame(rows)


def growth_by_percentile(
    groups: pl.DataFrame, start: int, end: int, width: int = 5
) -> pl.DataFrame:
    """% change in per-person footprint for each band of global income percentiles between two
    years. Bands of 5 by default: single percentiles are too noisy to read.

    Percentiles are re-ranked each year (anonymous growth, as in the 'elephant curve'): the
    people in the 40th percentile in 2019 are not the same people as in 1990.
    """
    a = gradient(groups, start, width).select("percentile", start_t="total_t")
    b = gradient(groups, end, width).select("percentile", end_t="total_t")
    return a.join(b, on="percentile").select(
        "percentile", change_pct=(pl.col("end_t") / pl.col("start_t") - 1) * 100
    )


def country_group_footprints(
    long: pl.DataFrame, countries: Sequence[str], year: int
) -> pl.DataFrame:
    """WID's own within-country groups (bottom 50%, middle 40%, top 10%, top 1%) for named countries."""
    codes = {f"p{int(lo)}p{int(hi)}": name for name, (lo, hi) in GROUPS.items()}
    variables = {
        FOOTPRINT_TOTAL: FOOTPRINTS["total_t"],
        FOOTPRINT_CONSUMPTION: FOOTPRINTS["consumption_t"],
    }
    return (
        long.filter(
            pl.col("country").is_in(list(countries)),
            pl.col("year") == year,
            pl.col("variable").is_in(list(variables)),
            pl.col("percentile").is_in(list(codes)),
        )
        .select(
            "country",
            group=pl.col("percentile").replace_strict(codes),
            basis=pl.col("variable").replace_strict(variables),
            per_person_t="value",
        )
        .sort("country", "group", "basis")
    )


def ranking_comparison(groups: pl.DataFrame, year: int, published: pl.DataFrame) -> pl.DataFrame:
    """Share of emissions (spending + investments) by global group under each ranking, beside
    the shares Chancel (2022) published. `published` has columns group, emissions_share_pct."""
    ours = pl.concat(
        group_shares(groups, [year], rank_by)
        .filter(pl.col("basis") == FOOTPRINTS["total_t"])
        .select("group", "emissions_share_pct", ranking=pl.lit(label))
        for rank_by, label in RANKINGS.items()
    )
    paper = published.select(
        "group", "emissions_share_pct", ranking=pl.lit("Chancel (2022), published")
    )
    return pl.concat([ours, paper])


def with_world_row(by_country: pl.DataFrame, shares: pl.DataFrame, year: int) -> pl.DataFrame:
    """Append the global groups (income-ranked, as the country groups are) as country 'World'."""
    world = shares.filter(pl.col("year") == year).select(
        country=pl.lit("World"), group="group", basis="basis", per_person_t="per_person_t"
    )
    return pl.concat([by_country, world])


def poorest_matching_top(
    groups: pl.DataFrame, year: int, column: str = "total_t", top_pct: float = 1.0
) -> float:
    """How far up from the bottom (in % of world population, income-ranked) you must go before
    that group's combined emissions equal those of the richest `top_pct`%. Resolution: 0.1%."""
    world = ranked_world(groups, year).filter(pl.col(column).is_not_null())
    top = _summarise(_slice(world, 100 - top_pct, 100))
    target = top[column] * top["population"]
    for tenth in range(1, 1000):
        p = tenth / 10
        part = _summarise(_slice(world, 0, p))
        if part[column] * part["population"] >= target:
            return p
    return 100.0
