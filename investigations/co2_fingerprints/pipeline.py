"""Question: how do we know the extra CO2 comes from fossil fuels specifically?

Four independent fingerprints, each pointing at burning plant-derived (fossil) carbon:
  1. Carbon isotopes: δ13C falling, as expected when 13C-poor fossil carbon is added.
  2. Oxygen falling: burning consumes O2; volcanoes or ocean outgassing would not.
  3. North–south gap: most burning is in the north; the gap tracks fossil emissions.
  4. Ocean pH falling: the ocean is absorbing CO2, so it cannot be the source.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

import altair as alt
import polars as pl

from enviro import ChartSpec, Dataset, Investigation, KeyFigure, Source, readers
from enviro import catalogue as cat
from enviro.charts import XAxis, highlight_points, lines, scatter, year_axis
from investigations.co2_fingerprints import analysis as an

NORTH, SOUTH = "Alert, Canada (Arctic)", "Cape Grim, Australia"


def _label_points(frame: pl.DataFrame, *, year: str) -> pl.DataFrame:
    """First and last rows, labelled with their year."""
    ends = pl.concat([frame.head(1), frame.tail(1)])
    return ends.with_columns(label=pl.col(year).cast(pl.String))


class Co2Fingerprints(Investigation):
    title: ClassVar[str] = "How we know it's fossil fuels: the fingerprints"
    summary: ClassVar[str] = (
        "Carbon isotopes, falling oxygen, a growing north-south gap and an acidifying ocean all "
        "point to the same culprit: burning fossil fuels."
    )

    def sources(self) -> list[Source]:
        return [
            cat.SCRIPPS_C13_MLO,
            cat.SCRIPPS_O2_ALT,
            cat.SCRIPPS_O2_CGO,
            cat.NOAA_INSITU_BRW,
            cat.NOAA_INSITU_SPO,
            cat.OWID_CO2,
            cat.HOT_SURFACE_CO2,
        ]

    def analyse(self, raw: Mapping[str, Path]) -> list[Dataset]:
        c13 = readers.scripps_monthly(raw[cat.SCRIPPS_C13_MLO.id], value_name="d13c")
        o2 = pl.concat(
            [
                readers.scripps_monthly(raw[src.id], value_name="o2").select(
                    "decimal_year", station=pl.lit(name), o2_permeg="o2_deseasonalised"
                )
                for name, src in [(NORTH, cat.SCRIPPS_O2_ALT), (SOUTH, cat.SCRIPPS_O2_CGO)]
            ]
        )
        return [
            Dataset(
                id="d13c-mauna-loa",
                title="Carbon-13 in atmospheric CO2, Mauna Loa",
                description="δ13C (per mil), seasonal cycle removed, measured months only.",
                frame=c13.select("decimal_year", d13c_permil="d13c_deseasonalised"),
                sources=[cat.SCRIPPS_C13_MLO],
                schema=an.Isotope,
            ),
            Dataset(
                id="oxygen",
                title="Atmospheric oxygen (O2/N2 ratio)",
                description="per meg relative to a reference, seasonal cycle removed.",
                frame=o2,
                sources=[cat.SCRIPPS_O2_ALT, cat.SCRIPPS_O2_CGO],
                schema=an.Oxygen,
            ),
            Dataset(
                id="north-south-gap",
                title="Arctic minus South Pole CO2, vs fossil emissions",
                description=(
                    "Annual mean CO2 at Utqiaġvik (Alaska) minus the South Pole (complete years "
                    "only), with that year's fossil CO2 emissions in billion tonnes."
                ),
                frame=an.hemispheric_gradient(
                    readers.noaa_insitu_monthly(raw[cat.NOAA_INSITU_BRW.id]),
                    readers.noaa_insitu_monthly(raw[cat.NOAA_INSITU_SPO.id]),
                    readers.owid_co2_world(raw[cat.OWID_CO2.id]),
                ),
                sources=[cat.NOAA_INSITU_BRW, cat.NOAA_INSITU_SPO, cat.OWID_CO2],
                schema=an.Gradient,
            ),
            Dataset(
                id="ocean-ph",
                title="Surface ocean pH, Station ALOHA (Hawaii)",
                description="Calculated in-situ pH of surface seawater, one value per cruise.",
                frame=an.parse_hot(raw[cat.HOT_SURFACE_CO2.id]),
                sources=[cat.HOT_SURFACE_CO2],
                schema=an.OceanPh,
            ),
        ]

    def charts(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]:
        c13, o2 = datasets["d13c-mauna-loa"], datasets["oxygen"]
        gap, ph = datasets["north-south-gap"], datasets["ocean-ph"]
        years = year_axis("decimal_year")
        r = an.correlation(gap.frame, "fossil_gt", "north_minus_south_ppm")
        return [
            ChartSpec(
                id="isotopes",
                title="The carbon in the air increasingly looks like fossil carbon",
                subtitle=(
                    "Carbon-13 in CO₂ at Mauna Loa (δ¹³C, ‰). Plants and fossil fuels are low in "
                    "carbon-13, so adding them pushes this down."
                ),
                alt_text="Line chart: δ13C at Mauna Loa falls steadily from about -7.6 in 1980 to about -8.8 recently.",
                chart=lines(
                    c13.frame, x=years, y="d13c_permil", y_title="δ¹³C (‰)", y_format=".1f"
                ),
                datasets=[c13],
                zoomable=True,
            ),
            ChartSpec(
                id="oxygen",
                title="Oxygen is falling, because burning uses it up",
                subtitle=(
                    "Change in atmospheric oxygen, per meg (seasonal cycle removed). "
                    "About 5 per meg equals 1 ppm of oxygen."
                ),
                alt_text="Two lines, Alert (Arctic) and Cape Grim (Australia), both falling steadily since about 1990.",
                chart=lines(
                    o2.frame,
                    x=years,
                    y="o2_permeg",
                    y_title="per meg",
                    y_format=",.0f",
                    series="station",
                    order=[NORTH, SOUTH],
                ),
                datasets=[o2],
                zoomable=True,
            ),
            ChartSpec(
                id="north-south-gap",
                title="The more fossil fuel we burn, the bigger the north–south gap",
                subtitle=(
                    "Each dot is a year: CO₂ in the Arctic minus the South Pole (ppm), against "
                    f"global fossil emissions. Correlation r = {r:.2f}."
                ),
                alt_text=(
                    "Scatter plot: as yearly fossil emissions grow from about 17 to 37 billion "
                    "tonnes, the Arctic-minus-South-Pole CO2 difference grows with it."
                ),
                chart=alt.layer(
                    scatter(
                        gap.frame,
                        x=XAxis(
                            field="fossil_gt",
                            title="Fossil CO₂ emissions (billion tonnes per year)",
                            format=".0f",
                        ),
                        y="north_minus_south_ppm",
                        y_title="Arctic minus South Pole (ppm)",
                        y_format=".1f",
                        extra_tooltip=[alt.Tooltip("year:Q", title="Year", format="d")],
                    ),
                    highlight_points(
                        _label_points(gap.frame, year="year"),
                        x="fossil_gt",
                        y="north_minus_south_ppm",
                        label="label",
                        placement="above",
                    ),
                ),
                datasets=[gap],
            ),
            ChartSpec(
                id="ocean-ph",
                title="The ocean is turning more acidic: it is soaking up CO₂, not releasing it",
                subtitle="Surface seawater pH near Hawaii. Lower pH = more acidic.",
                alt_text="Line chart of surface ocean pH at Station ALOHA falling from about 8.11 in 1988.",
                chart=lines(ph.frame, x=years, y="ph", y_title="pH", y_format=".2f"),
                datasets=[ph],
                zoomable=True,
            ),
        ]

    def key_figures(self, datasets: Mapping[str, Dataset]) -> list[KeyFigure]:
        c13, o2 = datasets["d13c-mauna-loa"], datasets["oxygen"]
        gap, ph = datasets["north-south-gap"], datasets["ocean-ph"]
        alert = o2.frame.filter(pl.col("station") == NORTH)
        o2_rate = an.slope_per_year(alert, "decimal_year", "o2_permeg")
        return [
            KeyFigure(
                "d13c-change-per-decade",
                "Change in carbon-13 per decade",
                an.slope_per_year(c13.frame, "decimal_year", "d13c_permil") * 10,
                "‰",
                [c13],
                fmt="+.2f",
            ),
            KeyFigure(
                "o2-per-year",
                "Oxygen change per year (Alert)",
                o2_rate,
                "per meg",
                [o2],
                fmt="+.0f",
            ),
            KeyFigure(
                "o2-ppm-per-year",
                "Oxygen change per year, in ppm",
                o2_rate / an.PER_MEG_PER_PPM_O2,
                "ppm",
                [o2],
                fmt="+.1f",
            ),
            KeyFigure(
                "gap-correlation",
                "Correlation of north–south gap with fossil emissions",
                an.correlation(gap.frame, "fossil_gt", "north_minus_south_ppm"),
                "",
                [gap],
                fmt=".2f",
            ),
            KeyFigure(
                "ph-change-per-decade",
                "Ocean pH change per decade",
                an.slope_per_year(ph.frame, "decimal_year", "ph") * 10,
                "",
                [ph],
                fmt="+.3f",
            ),
        ]


INVESTIGATION = Co2Fingerprints()
