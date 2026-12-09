"""Parsers for upstream file formats shared by more than one investigation.

Each returns a tidy Polars frame with unit-suffixed column names and missing values dropped.
Format-specific quirks are handled here once; investigations never re-parse these formats.
"""

import io
from pathlib import Path

import polars as pl

NOAA_MISSING = -999.99


def noaa_trends_csv(path: Path) -> pl.DataFrame:
    """NOAA GML 'trends' CSVs (co2_mm_mlo.csv, co2_annmean_*.csv): '#' comment lines + header."""
    return pl.read_csv(path, comment_prefix="#")


def noaa_insitu_monthly(path: Path, *, value_name: str = "co2_ppm") -> pl.DataFrame:
    """NOAA GML in-situ surface monthly text files → (year, month, decimal_year, <value_name>)."""
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    frame = pl.read_csv(
        io.StringIO("\n".join(lines)), separator=" ", has_header=True, truncate_ragged_lines=True
    )
    return (
        frame.select(
            pl.col("year").cast(pl.Int64),
            pl.col("month").cast(pl.Int8),
            pl.col("time_decimal").cast(pl.Float64).alias("decimal_year"),
            pl.col("value").cast(pl.Float64).alias(value_name),
        )
        .filter(pl.col(value_name) > NOAA_MISSING + 1)
        .sort("decimal_year")
    )


_SCRIPPS_COLUMNS = [
    "year",
    "month",
    "excel_date",
    "decimal_year",
    "value",
    "value_seasonally_adjusted",
    "fit",
    "fit_seasonally_adjusted",
    "filled",
    "filled_seasonally_adjusted",
]


def scripps_monthly(path: Path, *, value_name: str) -> pl.DataFrame:
    """Scripps CO2/O2 programme monthly CSVs (quoted-line preamble, multi-line header).

    Returns (year, month, decimal_year, <value_name>, <value_name>_deseasonalised) using measured
    values only — never the programme's gap-filling fit, so we plot data we actually have.
    """
    rows = [
        ln
        for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
        if ln.strip()[:1].isdigit()
    ]
    frame = pl.read_csv(
        io.StringIO("\n".join(rows)),
        has_header=False,
        new_columns=_SCRIPPS_COLUMNS,
        null_values=["NaN"],
        schema_overrides={c: pl.Float64 for c in _SCRIPPS_COLUMNS},
    )
    return (
        frame.with_columns(pl.all().fill_nan(None))
        .select(
            pl.col("year").cast(pl.Int64),
            pl.col("month").cast(pl.Int8),
            "decimal_year",
            pl.col("value").alias(value_name),
            pl.col("value_seasonally_adjusted").alias(f"{value_name}_deseasonalised"),
        )
        .drop_nulls()
        .sort("decimal_year")
    )


def owid_co2_world(path: Path) -> pl.DataFrame:
    """Our World in Data CO2 dataset, World rows → (year, fossil_gt, land_use_gt, total_gt).

    OWID reports million tonnes CO2; we convert to billion tonnes (Gt). Years where the total
    (fossil + land-use change) is missing are dropped.
    """
    frame = pl.read_csv(
        path,
        columns=["country", "year", "co2", "land_use_change_co2", "co2_including_luc"],
        schema_overrides={
            "co2": pl.Float64,
            "land_use_change_co2": pl.Float64,
            "co2_including_luc": pl.Float64,
        },
    )
    return (
        frame.filter(pl.col("country") == "World")
        .select(
            pl.col("year").cast(pl.Int64),
            (pl.col("co2") / 1000).alias("fossil_gt"),
            (pl.col("land_use_change_co2") / 1000).alias("land_use_gt"),
            (pl.col("co2_including_luc") / 1000).alias("total_gt"),
        )
        .drop_nulls("total_gt")
        .sort("year")
    )
