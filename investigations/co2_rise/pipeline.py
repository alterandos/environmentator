"""Question: is CO2 rising since we started burning fossil fuels, and is the rise caused by us?

Main-article evidence: the 800,000-year record, every station agreeing, volcanoes vs humans,
and a simple budget (we emit about twice what stays in the air, so nature is a net sink and
cannot be the cause). The detailed budget chart feeds the advanced article.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

import altair as alt
import polars as pl
from altair.typing import ChartType

from enviro import ChartSpec, Dataset, Investigation, KeyFigure, Source, readers
from enviro import catalogue as cat
from enviro.charts import (
    XAxis,
    event_markers,
    highlight_points,
    labelled_rule,
    lines,
    range_bars,
    split_axis,
    year_axis,
)
from investigations.co2_rise import analysis as an

# Major eruptions since direct measurement began (start dates, Smithsonian GVP).
ERUPTIONS = pl.DataFrame(
    {
        "name": ["Agung", "El Chichón", "Pinatubo", "Mauna Loa"],
        "decimal_year": [1963.21, 1982.26, 1991.45, 2022.91],
        "date": ["17 Mar 1963", "4 Apr 1982", "15 Jun 1991", "27 Nov 2022"],
    }
).with_columns(
    label=pl.col("name"),
    tooltip=pl.format("{} erupted {}", "name", "date"),
)

LONG_VIEW_TITLE = "CO₂ is higher now than at any point in the last 800,000 years"
SPLIT_YEAR = 1850  # the "both" view: years-ago scale before this, calendar years after


class Co2Rise(Investigation):
    title: ClassVar[str] = "Is CO₂ rising, and is it us?"
    summary: ClassVar[str] = (
        "CO₂ is higher than at any time in 800,000 years, the rise is the same at every station "
        "on Earth, volcanoes emit about 1% of what humans do, and nature absorbs about half of "
        "our emissions rather than adding to them."
    )

    def sources(self) -> list[Source]:
        return [
            cat.ICE_CORE_CO2_800K,
            cat.NOAA_MLO_ANNUAL,
            cat.NOAA_MLO_MONTHLY,
            cat.NOAA_INSITU_BRW,
            cat.NOAA_INSITU_SMO,
            cat.NOAA_INSITU_SPO,
            cat.OWID_CO2,
        ]

    # --- analysis -----------------------------------------------------------------------------

    def analyse(self, raw: Mapping[str, Path]) -> list[Dataset]:
        ice = an.parse_ice_core(raw[cat.ICE_CORE_CO2_800K.id])
        mlo_annual = readers.noaa_trends_csv(raw[cat.NOAA_MLO_ANNUAL.id])
        mlo_monthly = readers.noaa_trends_csv(raw[cat.NOAA_MLO_MONTHLY.id])
        emissions = readers.owid_co2_world(raw[cat.OWID_CO2.id])
        others = {
            "Utqiaġvik (Barrow), Alaska": cat.NOAA_INSITU_BRW,
            "American Samoa": cat.NOAA_INSITU_SMO,
            "South Pole": cat.NOAA_INSITU_SPO,
        }
        return [
            Dataset(
                id="long-record",
                title="Atmospheric CO2 over 800,000 years",
                description=(
                    "Antarctic ice-core composite until direct measurement began, then Mauna Loa "
                    "annual means. ppm."
                ),
                frame=an.long_record(ice, mlo_annual),
                sources=[cat.ICE_CORE_CO2_800K, cat.NOAA_MLO_ANNUAL],
                schema=an.LongRecord,
                column_descriptions={
                    "year_ce": "Calendar year (negative = BCE)",
                    "years_ago": "Years before the year after the latest measurement",
                    "co2_ppm": "CO2, parts per million",
                    "record": "Ice core or direct measurement",
                },
            ),
            Dataset(
                id="stations-monthly",
                title="Monthly CO2 at four monitoring stations",
                description="Mauna Loa from 1958; Utqiaġvik, American Samoa, South Pole from the 1970s.",
                frame=an.stations_monthly(
                    mlo_monthly,
                    {label: readers.noaa_insitu_monthly(raw[s.id]) for label, s in others.items()},
                ),
                sources=[cat.NOAA_MLO_MONTHLY, *others.values()],
                schema=an.StationsMonthly,
            ),
            Dataset(
                id="major-eruptions",
                title="Major volcanic eruptions since 1958",
                description="Start dates of the largest eruptions during the direct CO2 record.",
                frame=ERUPTIONS,
                sources=[cat.GVP_ERUPTIONS],
            ),
            Dataset(
                id="humans-vs-volcanoes",
                title="Annual CO2 emissions: humans vs all volcanoes",
                description=(
                    "Billion tonnes (Gt) CO2 per year, averaged: humans over the latest ten "
                    "years, volcanoes long-term. Volcanic value is a published range."
                ),
                frame=an.humans_vs_volcanoes(emissions),
                sources=[cat.OWID_CO2, cat.GERLACH_2011_VOLCANIC_CO2],
            ),
            Dataset(
                id="budget",
                title="CO2 we emit vs CO2 that stays in the air",
                description=(
                    "Human emissions (fossil + land use) converted to ppm, and the measured annual "
                    "rise at Mauna Loa."
                ),
                frame=an.budget(emissions, mlo_annual),
                sources=[cat.OWID_CO2, cat.NOAA_MLO_ANNUAL, cat.GCB_PPM_CONVERSION],
                schema=an.Budget,
            ),
        ]

    # --- charts -------------------------------------------------------------------------------

    def charts(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]:
        return [
            *self._long_views(datasets),
            self._stations(datasets),
            self._volcanoes(datasets),
            self._budget(datasets),
        ]

    def _long_views(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]:
        ds = datasets["long-record"]
        # Tooltips say "12,300 years ago" for the deep past and plain years after year 0.
        frame = ds.frame.with_columns(
            when=pl.when(pl.col("year_ce") >= 0)
            .then(pl.col("year_ce").round(0).cast(pl.Int64).cast(pl.String))
            .otherwise(
                ((pl.col("years_ago") / 100).round(0) * 100)
                .cast(pl.Int64)
                .map_elements(lambda v: f"{v:,} years ago", return_dtype=pl.String)
            )
        )
        ice = frame.filter(pl.col("record") == an.ICE)
        natural_max = float(ice.filter(pl.col("year_ce") < an.PREINDUSTRIAL[0])["co2_ppm"].max())  # type: ignore[arg-type]
        latest = frame.tail(1).with_columns(
            label=pl.format(
                "{}: {} ppm",
                pl.col("year_ce").cast(pl.Int32),
                pl.col("co2_ppm").round(0).cast(pl.Int32),
            )
        )
        rule = labelled_rule(
            y=natural_max, label=f"Natural peak before 1700: {natural_max:.0f} ppm"
        )
        order = [an.ICE, an.DIRECT]
        first_year, last_year = float(frame["year_ce"].min()), float(frame["year_ce"].max())  # type: ignore[arg-type]
        reference = last_year + 1  # years_ago counts back from here (see an.long_record)
        split_x, split_overlay = split_axis(
            "year_ce",
            start=first_year,
            split=SPLIT_YEAR,
            end=last_year,
            ticks=[reference - k for k in (800_000, 600_000, 400_000, 200_000)]
            + [1850, 1900, 1950, 2000],
            label_expr=(
                f"datum.value < {SPLIT_YEAR} ? format(({reference} - datum.value) / 1000, ',d') "
                "+ 'k' : format(datum.value, 'd')"
            ),
            left_title="Thousands of years ago",
            right_title="Year",
            tooltip_field="when",
            tooltip_title="When",
        )

        # (key, tab label, x-axis, data, subtitle, overlay, zoomable)
        views: list[tuple[str, str, XAxis, pl.DataFrame, str, ChartType | None, bool]] = [
            (
                "800k",
                "800,000 years",
                XAxis(
                    field="years_ago",
                    title="Thousands of years ago",
                    format=",d",
                    scale={"reverse": True, "domain": [0, 820_000]},
                    values=[800_000, 600_000, 400_000, 200_000, 0],
                    label_expr="datum.value == 0 ? 'Today' : format(datum.value / 1000, ',') + 'k'",
                    tooltip_field="when",
                    tooltip_title="When",
                ),
                frame,
                "Ice cores trap tiny bubbles of ancient air. The modern rise is the vertical line at the far right.",
                None,
                True,
            ),
            (
                "2000",
                "Last 2,000 years",
                XAxis(field="year_ce", title="Year", tooltip_field="when"),
                frame.filter(pl.col("year_ce") >= 0),
                "Steady for nearly 2,000 years, then a sharp rise from the 1800s.",
                None,
                True,
            ),
            (
                "split",
                "Both, side by side",
                split_x,
                frame,
                f"Left: 800,000 years, squeezed. Right: {SPLIT_YEAR} to today, stretched out. "
                "The time scale changes at the gap.",
                split_overlay,
                False,
            ),
        ]
        specs = []
        for key, label, x, data, subtitle, overlay, zoomable in views:
            layers: list[ChartType] = [
                lines(
                    data,
                    x=x,
                    y="co2_ppm",
                    y_title="CO₂ (ppm)",
                    y_format=".0f",
                    series="record",
                    order=order,
                ),
                rule,
                highlight_points(
                    latest, x=x.field, y="co2_ppm", label="label", placement="above-left"
                ),
            ]
            if overlay is not None:
                layers.insert(1, overlay)  # above the line it masks, below the labels
            chart = alt.layer(*layers)
            specs.append(
                ChartSpec(
                    id=f"long-view-{key}",
                    title=LONG_VIEW_TITLE,
                    subtitle=subtitle,
                    alt_text=(
                        f"Line chart of atmospheric CO2. Ice cores show it ranging between about "
                        f"{ice['co2_ppm'].min():.0f} and {natural_max:.0f} ppm for 800,000 years; "
                        f"direct measurements then rise to {latest['co2_ppm'].item():.0f} ppm in "
                        f"{int(latest['year_ce'].item())}."
                    ),
                    chart=chart,
                    datasets=[ds],
                    group="long-view",
                    view_label=label,
                    zoomable=zoomable,
                )
            )
        return specs

    def _stations(self, datasets: Mapping[str, Dataset]) -> ChartSpec:
        ds, eruptions = datasets["stations-monthly"], datasets["major-eruptions"]
        x = XAxis(field="decimal_year", title="Year", tooltip_field="month", tooltip_title="Month")
        year = pl.col("decimal_year").floor()
        frame = ds.frame.with_columns(
            month=pl.date(
                year.cast(pl.Int32),
                ((pl.col("decimal_year") - year) * 12).floor().cast(pl.Int8) + 1,
                1,
            ).dt.strftime("%b %Y")
        )
        chart = alt.layer(
            event_markers(eruptions.frame, x=x, label="label", tooltip="tooltip"),
            lines(
                frame,
                x=x,
                y="co2_ppm",
                y_title="CO₂ (ppm)",
                y_format=".0f",
                series="station",
                order=list(an.STATIONS),
            ),
        )
        return ChartSpec(
            id="stations",
            title="The same rise everywhere, from the Arctic to the South Pole",
            subtitle="Monthly CO₂ at four monitoring stations. Grey lines mark major volcanic eruptions.",
            alt_text=(
                "Line chart of monthly CO2 at Mauna Loa, Utqiaġvik (Alaska), American Samoa and the "
                "South Pole. All four rise together; the Alaska line rises and falls strongly each year, "
                "the South Pole line barely at all. Vertical lines mark the Agung, El Chichón, "
                "Pinatubo and Mauna Loa eruptions; none causes a visible jump."
            ),
            chart=chart,
            datasets=[ds, eruptions],
            zoomable=True,
        )

    def _volcanoes(self, datasets: Mapping[str, Dataset]) -> ChartSpec:
        ds = datasets["humans-vs-volcanoes"]
        human, volcanic = ds.frame["gt_co2"].to_list()
        human_period = ds.frame["period"].item(0)
        ratio = round(human / volcanic, -1)
        frame = ds.frame.with_columns(
            source=pl.format("{}\n({})", "source", pl.col("period").str.to_lowercase()),
            label=pl.when(pl.col("low_gt_co2") == pl.col("high_gt_co2"))
            .then(pl.format("{} billion tonnes", pl.col("gt_co2").round(1)))
            .otherwise(
                pl.format(
                    "{} billion tonnes (estimates {} to {})",
                    pl.col("gt_co2").round(2),
                    pl.col("low_gt_co2"),
                    pl.col("high_gt_co2"),
                )
            ),
        )
        chart = range_bars(
            frame,
            category="source",
            value="gt_co2",
            low="low_gt_co2",
            high="high_gt_co2",
            x_title="Billion tonnes of CO₂ per year",
            label="label",
        )
        return ChartSpec(
            id="humans-vs-volcanoes",
            title=f"Each year, humans emit about {ratio:.0f} times more CO₂ than all the world's volcanoes",
            subtitle=(
                f"Billion tonnes of CO₂ per year. Humans: {human_period.replace(' average', '')} "
                "average. Volcanoes: long-term average, with the range of published estimates."
            ),
            alt_text=(
                f"Bar chart. Human emissions averaged {human:.1f} billion tonnes of CO2 a year "
                f"({human_period}). All volcanoes: about {volcanic} billion tonnes a year, too "
                "small to see at this scale."
            ),
            chart=chart,
            datasets=[ds],
        )

    def _budget(self, datasets: Mapping[str, Dataset]) -> ChartSpec:
        ds = datasets["budget"]
        emitted, observed = "What our emissions would add", "What the air actually gained"
        long = ds.frame.unpivot(
            index="year",
            on=["emitted_ppm", "observed_rise_ppm"],
            variable_name="kind",
            value_name="ppm",
        ).with_columns(
            kind=pl.col("kind").replace({"emitted_ppm": emitted, "observed_rise_ppm": observed})
        )
        first, last, e, o = an.decade_means(ds.frame)
        return ChartSpec(
            id="budget",
            title=f"Only about {o / e * 100:.0f}% of the CO₂ we emit stays in the air",
            subtitle="ppm per year. The gap between the lines is CO₂ absorbed by oceans and land.",
            alt_text=(
                f"Two lines from {ds.frame['year'].min()} to {last}. Emissions converted to ppm rise "
                f"steadily to about {e:.1f} ppm a year; the measured rise is noisier and averages "
                f"{o:.1f} ppm a year over {first}-{last}, always below the emissions line."
            ),
            chart=lines(
                long,
                x=year_axis(),
                y="ppm",
                y_title="ppm per year",
                y_format=".1f",
                series="kind",
                order=[emitted, observed],
                zero=True,
            ),
            datasets=[ds],
            zoomable=True,
        )

    # --- key figures --------------------------------------------------------------------------

    def key_figures(self, datasets: Mapping[str, Dataset]) -> list[KeyFigure]:
        long, compare, budget = (
            datasets["long-record"],
            datasets["humans-vs-volcanoes"],
            datasets["budget"],
        )
        ice = long.frame.filter(pl.col("record") == an.ICE).select(
            age_bp=an.ICE_CORE_PRESENT - pl.col("year_ce"), co2_ppm="co2_ppm"
        )
        direct = long.frame.filter(pl.col("record") == an.DIRECT)
        latest_year, latest_ppm = (
            int(direct["year_ce"].max()),  # type: ignore[arg-type]
            float(direct["co2_ppm"].tail(1).item()),
        )
        pre = an.preindustrial_level(ice)
        human, volcanic = compare.frame["gt_co2"].to_list()
        human_period = compare.frame["period"].item(0)
        first, last, e, o = an.decade_means(budget.frame)
        return [
            KeyFigure(
                "latest-ppm",
                f"Mauna Loa average, {latest_year}",
                latest_ppm,
                "ppm",
                [long],
                fmt=".0f",
            ),
            KeyFigure(
                "natural-max-ppm",
                "Highest natural level in 800,000 years",
                an.natural_maximum(ice),
                "ppm",
                [long],
                fmt=".0f",
            ),
            KeyFigure(
                "preindustrial-ppm",
                "Before the Industrial Revolution (1700s)",
                pre,
                "ppm",
                [long],
                fmt=".0f",
            ),
            KeyFigure(
                "rise-since-preindustrial",
                "Increase since the 1700s",
                (latest_ppm / pre - 1) * 100,
                "%",
                [long],
                fmt=".0f",
            ),
            KeyFigure(
                "human-gt",
                f"Human CO₂ emissions per year ({human_period})",
                human,
                "billion tonnes",
                [compare],
                fmt=".1f",
            ),
            KeyFigure(
                "volcanic-gt",
                "All volcanoes, per year (long-term average)",
                volcanic,
                "billion tonnes",
                [compare],
                fmt=".2f",
            ),
            KeyFigure(
                "human-volcano-ratio",
                "Human emissions vs volcanoes",
                human / volcanic,
                "×",
                [compare],
                fmt=".0f",
            ),
            KeyFigure(
                "emitted-ppm",
                f"CO₂ our emissions would add each year ({first}–{last} average)",
                e,
                "ppm",
                [budget],
                fmt=".1f",
            ),
            KeyFigure(
                "observed-ppm",
                f"How much CO₂ actually rose each year ({first}–{last})",
                o,
                "ppm",
                [budget],
                fmt=".1f",
            ),
            KeyFigure(
                "absorbed-pct",
                "Share soaked up by oceans and plants",
                (1 - o / e) * 100,
                "%",
                [budget],
                fmt=".0f",
            ),
        ]


INVESTIGATION = Co2Rise()
