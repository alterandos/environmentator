"""Pure data functions for the CO2-rise investigation. No I/O beyond the parsers; no charts."""

import io
from pathlib import Path

import pandera.polars as pa
import polars as pl

# 1 ppm CO2 = 2.124 Gt C, and 1 Gt C = 3.664 Gt CO2 (Global Carbon Budget, Table 1).
GT_CO2_PER_PPM = 2.124 * 3.664
ICE_CORE_PRESENT = 1950  # "before present" in ice-core dating means before 1950
PREINDUSTRIAL = (1700, 1800)
RECENT_YEARS = 10  # averaging window for "per year" comparisons; single years are noisy
# Global volcanic CO2, Gt per year: (low, preferred, high). Gerlach 2011, a long-term average.
VOLCANIC_GT = (0.13, 0.26, 0.44)

ICE = "Ice cores (Antarctica)"
DIRECT = "Direct measurement (Mauna Loa)"
STATIONS = {  # station label → latitude, for ordering and explanation
    "Mauna Loa, Hawaii": 19.5,
    "Utqiaġvik (Barrow), Alaska": 71.3,
    "American Samoa": -14.2,
    "South Pole": -90.0,
}


class LongRecord(pa.DataFrameModel):
    year_ce: float = pa.Field(ge=-810_000, le=2100)
    years_ago: float = pa.Field(ge=1, le=820_000)
    co2_ppm: float = pa.Field(ge=150, le=600)
    record: str = pa.Field(isin=[ICE, DIRECT])


class StationsMonthly(pa.DataFrameModel):
    decimal_year: float = pa.Field(ge=1958, le=2100)
    station: str = pa.Field(isin=list(STATIONS))
    co2_ppm: float = pa.Field(ge=300, le=600)


class Budget(pa.DataFrameModel):
    year: int = pa.Field(ge=1959)
    emitted_ppm: float = pa.Field(ge=0, le=20)
    observed_rise_ppm: float = pa.Field(ge=-1, le=10)


def parse_ice_core(path: Path) -> pl.DataFrame:
    """NCEI ice-core composite → (age_bp, co2_ppm). Age is years before 1950."""
    text = path.read_text(encoding="utf-8-sig")
    body = "\n".join(ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#"))
    return pl.read_csv(io.StringIO(body), separator="\t").select(
        pl.col("age_gas_calBP").cast(pl.Float64).alias("age_bp"),
        pl.col("co2_ppm").cast(pl.Float64),
    )


def long_record(ice: pl.DataFrame, mlo_annual: pl.DataFrame) -> pl.DataFrame:
    """Ice cores up to the start of direct measurement, then Mauna Loa annual means.

    `years_ago` counts back from the year after the latest measurement, so the latest year is 1
    and every value is positive (needed for a log-scale time axis).
    """
    first_direct = int(mlo_annual["year"].min())  # type: ignore[arg-type]
    reference = int(mlo_annual["year"].max()) + 1  # type: ignore[arg-type]
    ice_part = (
        ice.with_columns(year_ce=ICE_CORE_PRESENT - pl.col("age_bp"))
        .filter(pl.col("year_ce") < first_direct)
        .select("year_ce", "co2_ppm", record=pl.lit(ICE))
    )
    direct = mlo_annual.select(
        pl.col("year").cast(pl.Float64).alias("year_ce"),
        pl.col("mean").cast(pl.Float64).alias("co2_ppm"),
        record=pl.lit(DIRECT),
    )
    return (
        pl.concat([ice_part, direct])
        .with_columns(years_ago=reference - pl.col("year_ce"))
        .select("year_ce", "years_ago", "co2_ppm", "record")
        .sort("year_ce")
    )


def natural_maximum(ice: pl.DataFrame) -> float:
    """Highest ice-core CO2 before industrialisation."""
    pre = ice.filter(ICE_CORE_PRESENT - pl.col("age_bp") < PREINDUSTRIAL[0])
    return float(pre["co2_ppm"].max())  # type: ignore[arg-type]


def preindustrial_level(ice: pl.DataFrame) -> float:
    """Mean ice-core CO2 across the 1700s."""
    lo, hi = PREINDUSTRIAL
    year = ICE_CORE_PRESENT - pl.col("age_bp")
    return float(ice.filter((year >= lo) & (year < hi))["co2_ppm"].mean())  # type: ignore[arg-type]


def stations_monthly(mlo_monthly: pl.DataFrame, others: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """One long frame of monthly CO2 per station. `others` maps station label → NOAA in-situ."""
    mlo = mlo_monthly.select(
        pl.col("decimal date").alias("decimal_year"),
        station=pl.lit("Mauna Loa, Hawaii"),
        co2_ppm=pl.col("average"),
    )
    rest = [
        f.select("decimal_year", station=pl.lit(label), co2_ppm="co2_ppm")
        for label, f in others.items()
    ]
    return pl.concat([mlo, *rest]).sort("station", "decimal_year")


def budget(emissions: pl.DataFrame, mlo_annual: pl.DataFrame) -> pl.DataFrame:
    """Per year: CO2 our emissions would add (ppm) vs the rise actually measured (ppm)."""
    rise = mlo_annual.sort("year").select(
        pl.col("year").cast(pl.Int64), observed_rise_ppm=pl.col("mean").diff()
    )
    added = emissions.select("year", emitted_ppm=pl.col("total_gt") / GT_CO2_PER_PPM)
    return added.join(rise, on="year", how="inner").drop_nulls().sort("year")


def decade_means(budget_frame: pl.DataFrame, years: int = 10) -> tuple[int, int, float, float]:
    """(first_year, last_year, mean emitted ppm/yr, mean observed rise ppm/yr) over the last
    `years` years with both values."""
    recent = budget_frame.tail(years)
    return (
        int(recent["year"].min()),  # type: ignore[arg-type]
        int(recent["year"].max()),  # type: ignore[arg-type]
        float(recent["emitted_ppm"].mean()),  # type: ignore[arg-type]
        float(recent["observed_rise_ppm"].mean()),  # type: ignore[arg-type]
    )


def humans_vs_volcanoes(emissions: pl.DataFrame, years: int = RECENT_YEARS) -> pl.DataFrame:
    """Average yearly human emissions over the last `years` years vs the long-term volcanic
    estimate. Both are yearly averages, so one unusual year on either side can't drive it."""
    recent = emissions.sort("year").tail(years)
    first, last = int(recent["year"].min()), int(recent["year"].max())  # type: ignore[arg-type]
    human = float(recent["total_gt"].mean())  # type: ignore[arg-type]
    low, mid, high = VOLCANIC_GT
    return pl.DataFrame(
        {
            "source": [
                "Humans: fossil fuels, cement, land clearing",
                "All volcanoes on Earth, on land and undersea",
            ],
            "period": [f"{first}–{last} average", "Long-term average"],
            "gt_co2": [human, mid],
            "low_gt_co2": [human, low],
            "high_gt_co2": [human, high],
        }
    )
