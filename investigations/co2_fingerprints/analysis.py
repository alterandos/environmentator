"""Pure data functions for the CO2 fingerprints investigation."""

import io
from pathlib import Path

import pandera.polars as pa
import polars as pl

PER_MEG_PER_PPM_O2 = 4.8  # O2 is 20.95% of air: 1 ppm O2 ≈ 4.8 per meg of O2/N2
MONTHS = 12


class Isotope(pa.DataFrameModel):
    decimal_year: float = pa.Field(ge=1977)
    d13c_permil: float = pa.Field(ge=-10, le=-6)


class Oxygen(pa.DataFrameModel):
    decimal_year: float = pa.Field(ge=1985)
    station: str
    o2_permeg: float = pa.Field(ge=-1500, le=200)


class Gradient(pa.DataFrameModel):
    year: int = pa.Field(ge=1970)
    fossil_gt: float = pa.Field(ge=0, le=60)
    north_minus_south_ppm: float = pa.Field(ge=-2, le=10)


class OceanPh(pa.DataFrameModel):
    decimal_year: float = pa.Field(ge=1988)
    ph: float = pa.Field(ge=7.8, le=8.3)


def annual_complete(monthly: pl.DataFrame, value: str) -> pl.DataFrame:
    """Annual means from months, keeping only years with all 12 months present."""
    return (
        monthly.group_by("year")
        .agg(pl.col(value).mean(), n=pl.len())
        .filter(pl.col("n") == MONTHS)
        .drop("n")
        .sort("year")
    )


def hemispheric_gradient(
    north: pl.DataFrame, south: pl.DataFrame, emissions: pl.DataFrame
) -> pl.DataFrame:
    """Annual (north − south) CO2 difference alongside that year's fossil emissions."""
    n = annual_complete(north, "co2_ppm").rename({"co2_ppm": "north"})
    s = annual_complete(south, "co2_ppm").rename({"co2_ppm": "south"})
    return (
        n.join(s, on="year")
        .join(emissions.select("year", "fossil_gt"), on="year")
        .select("year", "fossil_gt", north_minus_south_ppm=pl.col("north") - pl.col("south"))
        .sort("year")
    )


def correlation(frame: pl.DataFrame, a: str, b: str) -> float:
    return float(frame.select(pl.corr(a, b)).item())


def slope_per_year(frame: pl.DataFrame, x: str, y: str) -> float:
    """Ordinary least-squares slope of y on x."""
    return float(frame.select(pl.cov(x, y) / pl.col(x).var()).item())


def parse_hot(path: Path) -> pl.DataFrame:
    """Hawaii Ocean Time-series surface CO2 product → (decimal_year, ph). Calculated in-situ pH."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("cruise\t"))
    frame = pl.read_csv(
        io.StringIO("\n".join(lines[start:])),
        separator="\t",
        infer_schema=False,
        truncate_ragged_lines=True,
    )
    date = pl.col("date").str.to_date("%d-%b-%y")
    return (
        frame.select(date.alias("date"), pl.col("pHcalc_insitu").cast(pl.Float64).alias("ph"))
        .filter(pl.col("ph") > 0)
        .select(
            decimal_year=pl.col("date").dt.year() + (pl.col("date").dt.ordinal_day() - 1) / 365.25,
            ph="ph",
        )
        .sort("decimal_year")
    )
