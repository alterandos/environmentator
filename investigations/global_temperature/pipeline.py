"""Myth: "Global warming stopped in 1998."

1998 was an exceptionally hot El Niño year, so starting a trend there was a popular way to claim
warming had paused. We test it directly: how many years since 1998 were warmer than 1998, and
what is the warming trend since then?
"""

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

import altair as alt
import pandera.polars as pa
import polars as pl

from enviro import ChartSpec, Dataset, Investigation, Source
from enviro.catalogue import GISTEMP_GLOBAL
from enviro.charts import highlight_points, labelled_rule, lines, year_axis
from enviro.outputs import KeyFigure

MYTH_YEAR = 1998
BASELINE = "1951-1980"


class AnnualAnomaly(pa.DataFrameModel):
    year: int = pa.Field(ge=1880, unique=True)
    anomaly_c: float = pa.Field(ge=-2, le=4)


def parse_gistemp(path: Path) -> pl.DataFrame:
    """GISTEMP CSV → complete calendar years only (the current, partial year shows `***`)."""
    return (
        pl.read_csv(path, skip_rows=1, null_values="***", infer_schema=False)
        .select(
            pl.col("Year").cast(pl.Int64).alias("year"),
            pl.col("J-D").cast(pl.Float64).alias("anomaly_c"),
        )
        .drop_nulls()
        .sort("year")
    )


def myth_year_value(frame: pl.DataFrame) -> float:
    return float(frame.filter(pl.col("year") == MYTH_YEAR)["anomaly_c"].item())


def rank_of(frame: pl.DataFrame, year: int) -> int:
    """1 = warmest year on record."""
    value = frame.filter(pl.col("year") == year)["anomaly_c"].item()
    return frame.filter(pl.col("anomaly_c") > value).height + 1


def warmer_streak_start(frame: pl.DataFrame, *, threshold: float) -> int:
    """First year of the unbroken run, up to the latest year, of years above `threshold`."""
    last_not_warmer = frame.filter(pl.col("anomaly_c") <= threshold)["year"].max()
    return int(last_not_warmer) + 1  # type: ignore[arg-type]


def trend_per_decade(frame: pl.DataFrame, *, since: int) -> float:
    """Ordinary least-squares slope of anomaly on year, in °C per decade."""
    sub = frame.filter(pl.col("year") >= since)
    slope = sub.select(pl.cov("year", "anomaly_c") / pl.col("year").var()).item()
    return float(slope) * 10


class GlobalTemperature(Investigation):
    title: ClassVar[str] = "Did global warming stop in 1998?"
    summary: ClassVar[str] = (
        "1998 was a record-breaking El Niño year, so it was used to claim warming had stopped. "
        "NASA's record shows it is now nowhere near the top: every year since 2012 has been hotter."
    )

    def sources(self) -> list[Source]:
        return [GISTEMP_GLOBAL]

    def analyse(self, raw: Mapping[str, Path]) -> list[Dataset]:
        return [
            Dataset(
                id="annual-anomaly",
                title="Global annual mean surface temperature anomaly",
                description=f"Land + ocean, °C relative to the {BASELINE} average.",
                frame=parse_gistemp(raw[GISTEMP_GLOBAL.id]),
                sources=[GISTEMP_GLOBAL],
                schema=AnnualAnomaly,
                column_descriptions={
                    "year": "Calendar year",
                    "anomaly_c": f"Temperature anomaly, °C vs {BASELINE} mean",
                },
            )
        ]

    def charts(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]:
        ds = datasets["annual-anomaly"]
        frame = ds.frame
        myth_value = myth_year_value(frame)
        streak = warmer_streak_start(frame, threshold=myth_value)
        latest = frame.tail(1)

        def marker(row: pl.DataFrame) -> pl.DataFrame:
            year, value = row["year"].item(), row["anomaly_c"].item()
            return row.with_columns(label=pl.lit(f"{year}: {value:+.2f}°C"))

        chart = alt.layer(
            lines(
                frame,
                x=year_axis(),
                y="anomaly_c",
                y_title=f"°C vs {BASELINE}",
                y_format="+.1f",
            ),
            labelled_rule(y=myth_value, label=f"{MYTH_YEAR} level"),
            highlight_points(
                marker(frame.filter(pl.col("year") == MYTH_YEAR)),
                x="year",
                y="anomaly_c",
                label="label",
                placement="above",
            ),
            highlight_points(
                marker(latest), x="year", y="anomaly_c", label="label", placement="right"
            ),
        )
        return [
            ChartSpec(
                id="since-1998",
                title=f"Every year since {streak} has been hotter than {MYTH_YEAR}",
                subtitle=f"Global surface temperature, °C above the {BASELINE} average",
                alt_text=(
                    f"Line chart of global temperature anomaly from {frame['year'].min()} to "
                    f"{latest['year'].item()}. A horizontal line marks the {MYTH_YEAR} value of "
                    f"{myth_value:+.2f}°C; the line rises well above it, reaching "
                    f"{latest['anomaly_c'].item():+.2f}°C in {latest['year'].item()}."
                ),
                chart=chart,
                datasets=[ds],
                zoomable=True,
            )
        ]

    def key_figures(self, datasets: Mapping[str, Dataset]) -> list[KeyFigure]:
        ds = datasets["annual-anomaly"]
        frame = ds.frame
        myth_value = myth_year_value(frame)
        after = frame.filter(pl.col("year") > MYTH_YEAR)
        warmer = after.filter(pl.col("anomaly_c") > myth_value).height
        latest_year = int(after["year"].max())  # type: ignore[arg-type]
        figures = [
            ("years-since", f"Complete years since {MYTH_YEAR}", after.height, "years", "d"),
            ("years-warmer", f"Years since {MYTH_YEAR} that were warmer", warmer, "years", "d"),
            (
                "streak-start",
                f"Every year since this one has beaten {MYTH_YEAR}",
                warmer_streak_start(frame, threshold=myth_value),
                "",
                "d",
            ),
            ("myth-year-rank", f"Where {MYTH_YEAR} now ranks", rank_of(frame, MYTH_YEAR), "", "d"),
            (
                "trend-since-1999",
                f"Warming trend since {MYTH_YEAR + 1}",
                trend_per_decade(frame, since=MYTH_YEAR + 1),
                "°C per decade",
                "+.2f",
            ),
            (
                "latest-anomaly",
                f"{latest_year} vs the {BASELINE} average",
                after["anomaly_c"].tail(1).item(),
                "°C",
                "+.2f",
            ),
        ]
        return [KeyFigure(i, label, v, unit, [ds], fmt=f) for i, label, v, unit, f in figures]


INVESTIGATION = GlobalTemperature()
