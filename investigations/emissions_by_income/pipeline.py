"""Question: how much more do richer people emit, and why?

Global layer, from WID.world's carbon-by-income estimates (Chancel 2022 method):
  1. Rebuild the world distribution: pool every country's income groups, rank by PPP income.
  2. Shares of world emissions for the bottom 50%, middle 40%, top 10% and top 1%, counting
     emissions behind investments or not (the contested choice), shown both ways.
  3. The footprint at every global income percentile, and emissions per dollar of income.
  4. The same groups inside named countries; how many people in each are in the global top 10%.
  5. How much of the inequality is within countries rather than between them, 1990-2019.
  6. Why our shares differ from the widely quoted ones (income vs emitter ranking).
"""

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

import polars as pl
import polars.selectors as cs

from enviro import ChartSpec, Dataset, Investigation, KeyFigure, Source
from enviro import catalogue as cat
from enviro.charts import XAxis, bars, dot_rows, lines, year_axis
from enviro.sources import Citable
from investigations.emissions_by_income import analysis as an

YEAR = 2019  # latest year in WID's carbon series
# WID's distributional method changes in 1995 (the year its spending/investment split starts):
# several countries' group footprints jump between 1994 and 1995 with no real-world cause. Time
# comparisons therefore start in 1995. See README § Caveats.
FIRST_YEAR = 1995
# Countries for the comparison: the largest emitters and economies, plus the ones readers asked
# about. Order is by footprint of the top 10%, set in charts().
COUNTRIES = [
    "US",
    "CA",
    "SA",
    "AU",
    "DE",
    "GB",
    "FR",
    "JP",
    "RU",
    "CN",
    "ZA",
    "BR",
    "ID",
    "IN",
    "NG",
]
# WID's short names, where a plainer one reads better in a chart.
PLAIN_NAMES = {"US": "United States", "RU": "Russia"}
SHOWN_GROUPS = ["Bottom 50%", "Middle 40%", "Top 10%"]
POP, EMIT = "Share of world population", "Share of world emissions"
TOTAL, SPENDING = an.FOOTPRINTS["total_t"], an.FOOTPRINTS["consumption_t"]
PUBLISHED = pl.DataFrame({"group": ["Bottom 50%", "Top 10%"], "emissions_share_pct": [12.0, 48.0]})


def _pct(v: float) -> str:
    return f"{v:.0f}%"


def _share(shares: pl.DataFrame, group: str, basis: str, col: str = "emissions_share_pct") -> float:
    row = shares.filter(pl.col("year") == YEAR, pl.col("group") == group, pl.col("basis") == basis)
    return float(row.get_column(col).item())


class EmissionsByIncome(Investigation):
    title: ClassVar[str] = "How much more do the rich emit?"
    summary: ClassVar[str] = (
        "Carbon footprints by income, worldwide and country by country: who emits what, how much "
        "depends on counting investments, and why the rich still emit less per dollar."
    )

    def sources(self) -> list[Source]:
        return [cat.WID_ALL]

    def analyse(self, raw: Mapping[str, Path]) -> list[Dataset]:
        path = raw[cat.WID_ALL.id]
        long = an.read_wid_zip(path)
        names = an.country_names(path) | PLAIN_NAMES
        groups = an.country_groups(long)
        years = list(range(FIRST_YEAR, YEAR + 1))
        base_year = int(
            an.base_years(long).filter(pl.col("country") == "US").get_column("base_year").item()
        )
        dollars = f"PPP US dollars at {base_year} prices"
        sources: list[Citable] = [cat.WID_ALL]

        shares = an.group_shares(groups, years).filter(pl.col("per_person_t").is_not_nan())
        by_country = an.with_world_row(
            an.country_group_footprints(long, COUNTRIES, YEAR), shares, YEAR
        ).with_columns(country=pl.col("country").replace(names))
        matching = pl.DataFrame(
            {
                "basis": [TOTAL, SPENDING],
                "poorest_pct": [
                    an.poorest_matching_top(groups, YEAR, col)
                    for col in ("total_t", "consumption_t")
                ],
            }
        )
        in_top = (
            an.share_of_country_in_global_top(groups, YEAR)
            .with_columns(country_name=pl.col("country").replace_strict(names, default=None))
            .select("country", "country_name", "pct_in_top")
        )
        datasets = [
            Dataset(
                id="global-shares",
                title="Share of world emissions by global income group",
                description=(
                    "Everyone in the world ranked by pre-tax income per adult (PPP), cut into "
                    "groups. 'Spending + investments' adds emissions of firms, attributed to "
                    "their owners; 'Spending only' counts household consumption and government "
                    "spending. The split starts in 1995. The top 1% is part of the top 10%."
                ),
                frame=shares,
                sources=sources,
                schema=an.GroupShares,
                column_descriptions={"per_person_t": "Tonnes CO₂e per person per year"},
            ),
            Dataset(
                id="gradient",
                title=f"Carbon footprint by global income percentile, {YEAR}",
                description=(
                    f"Average footprint (tonnes CO₂e per person) and income ({dollars}, per "
                    "adult) for each 1% of the world population, poorest to richest. "
                    "Emissions per $10,000 are left blank below $1,000 of income."
                ),
                frame=an.gradient(groups, YEAR),
                sources=sources,
                schema=an.Gradient,
            ),
            Dataset(
                id="country-groups",
                title=f"Footprints by income group within countries, {YEAR}",
                description=(
                    "WID's within-country groups (each country's own bottom 50%, middle 40%, top "
                    "10%, top 1%), in tonnes CO₂e per person. 'World' is our global rebuild."
                ),
                frame=by_country,
                sources=sources,
                schema=an.CountryGroups,
            ),
            Dataset(
                id="in-global-top-10",
                title=f"Share of each country's people in the world's richest 10%, {YEAR}",
                description=f"By pre-tax income per adult, in {dollars}.",
                frame=in_top,
                sources=sources,
                schema=an.InGlobalTop,
            ),
            Dataset(
                id="inequality-split",
                title="Global carbon inequality: within vs between countries",
                description=(
                    "Theil index of per-person footprints (spending + investments), split into "
                    "the part due to differences within countries and between country averages."
                ),
                frame=an.theil_decomposition(groups, years),
                sources=sources,
                schema=an.Decomposition,
            ),
            Dataset(
                id="growth",
                title=f"Change in per-person footprint by global income percentile, {FIRST_YEAR}-{YEAR}",
                description=(
                    "Spending + investments. Each year is ranked afresh, so a percentile is a "
                    "position in the distribution, not the same people."
                ),
                frame=an.growth_by_percentile(groups, FIRST_YEAR, YEAR),
                sources=sources,
                schema=an.Growth,
            ),
            Dataset(
                id="top1-equivalent",
                title=f"The poorest group that emits as much as the richest 1%, {YEAR}",
                description=(
                    "Share of the world's people, counting up from the poorest (by income), whose "
                    "combined emissions equal those of the richest 1%."
                ),
                frame=matching,
                sources=sources,
                schema=an.Matching,
            ),
            Dataset(
                id="ranking-comparison",
                title=f"Share of world emissions, by ranking method, {YEAR}",
                description=(
                    "Spending + investments. Our rebuild ranked by income and by emissions, "
                    "beside the shares Chancel (2022) published (ranked by emissions)."
                ),
                frame=an.ranking_comparison(groups, YEAR, PUBLISHED),
                sources=[cat.WID_ALL, cat.CHANCEL_2022],
                schema=an.RankingComparison,
            ),
        ]
        # Published tables are for reading: three decimals is well beyond the data's precision.
        return [replace(ds, frame=ds.frame.with_columns(cs.float().round(3))) for ds in datasets]

    def charts(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]:
        shares, grad = datasets["global-shares"], datasets["gradient"]
        countries, in_top = datasets["country-groups"], datasets["in-global-top-10"]
        split, growth = datasets["inequality-split"], datasets["growth"]
        ranking = datasets["ranking-comparison"]
        return [
            *[self._shares_chart(shares, basis) for basis in (TOTAL, SPENDING)],
            self._gradient_chart(grad),
            self._per_dollar_chart(grad),
            *[self._country_chart(countries, basis) for basis in (TOTAL, SPENDING)],
            self._in_top_chart(in_top),
            self._split_chart(split),
            self._growth_chart(growth),
            self._ranking_chart(ranking),
        ]

    # --- charts -----------------------------------------------------------------------------

    def _shares_chart(self, shares: Dataset, basis: str) -> ChartSpec:
        frame = shares.frame.filter(pl.col("year") == YEAR, pl.col("basis") == basis)
        long = pl.concat(
            frame.select("group", measure=pl.lit(label), pct=pl.col(col))
            for label, col in [(POP, "population_share_pct"), (EMIT, "emissions_share_pct")]
        ).with_columns(label=pl.col("pct").map_elements(_pct, return_dtype=pl.String))
        top, bottom = (
            _share(shares.frame, "Top 10%", basis),
            _share(shares.frame, "Bottom 50%", basis),
        )
        spending = basis == SPENDING
        return ChartSpec(
            id="shares-spending" if spending else "shares",
            group="shares",
            view_label="Spending only" if spending else "Spending + investments",
            title=f"The richest 10% cause {top:.0f}% of emissions; the poorest half, {bottom:.0f}%",
            subtitle=(
                f"Share of world population and of world greenhouse-gas emissions, {YEAR}. People "
                "ranked by income. "
                + (
                    "Counts only what people buy and what governments spend on them, so it "
                    "leaves out emissions from building factories, machines and housing."
                    if spending
                    else "Includes emissions of the companies people own."
                )
                + " The top 1% is part of the top 10%."
            ),
            alt_text=(
                f"Bar chart. The top 10% are 10% of people and {top:.0f}% of emissions; the "
                f"bottom 50% are half of people and {bottom:.0f}% of emissions."
            ),
            chart=bars(
                long,
                category="group",
                value="pct",
                series="measure",
                order=[POP, EMIT],
                x_title="% of world total",
                label="label",
                category_order=list(an.GROUPS),
                value_format=".0f",
            ),
            datasets=[shares],
        )

    def _gradient_chart(self, grad: Dataset) -> ChartSpec:
        frame = pl.concat(
            grad.frame.select("percentile", basis=pl.lit(label), t=pl.col(col))
            for col, label in [("total_t", TOTAL), ("consumption_t", SPENDING)]
        )
        top = grad.frame.filter(pl.col("percentile") == 100)  # noqa: PLR2004
        median = grad.frame.filter(pl.col("percentile") == 50)  # noqa: PLR2004
        return ChartSpec(
            id="gradient",
            title=(
                f"The richest 1% average {top['total_t'].item():.0f} tonnes each; "
                f"the middle of the world, {median['total_t'].item():.0f} tonnes"
            ),
            subtitle=(
                f"Average carbon footprint at each 1% of the world's people, poorest to richest, "
                f"{YEAR} (tonnes CO₂e per person per year). The gap between the lines is "
                "emissions of companies people own."
            ),
            alt_text=(
                "Two lines rising slowly across the first 80 percentiles, then sharply in the top "
                "few, where the line including investments pulls far above spending only."
            ),
            chart=lines(
                frame,
                x=XAxis(field="percentile", title="World income percentile (poorest → richest)"),
                y="t",
                y_title="Tonnes CO₂e per person",
                y_format=",.0f",
                series="basis",
                order=[TOTAL, SPENDING],
                zero=True,
            ),
            datasets=[grad],
        )

    def _per_dollar_chart(self, grad: Dataset) -> ChartSpec:
        frame = grad.frame.drop_nulls("t_per_10k_income")
        median = frame.filter(pl.col("percentile") == 50)["t_per_10k_income"].item()  # noqa: PLR2004
        top = frame.filter(pl.col("percentile") == 100)["t_per_10k_income"].item()  # noqa: PLR2004
        return ChartSpec(
            id="per-dollar",
            title="Per dollar of income, the rich emit less, but far more in total",
            subtitle=(
                f"Tonnes CO₂e per $10,000 of income, by world income percentile, {YEAR}. "
                f"About {median:.1f} t in the middle, {top:.1f} t at the top 1%. Percentiles with "
                "incomes under $1,000 a year are left out."
            ),
            alt_text="Line falling from left to right: richer percentiles emit less per dollar.",
            chart=lines(
                frame,
                x=XAxis(field="percentile", title="World income percentile (poorest → richest)"),
                y="t_per_10k_income",
                y_title="Tonnes CO₂e per $10,000 of income",
                y_format=",.1f",
                zero=True,
            ),
            datasets=[grad],
        )

    def _country_chart(self, countries: Dataset, basis: str) -> ChartSpec:
        frame = countries.frame.filter(
            pl.col("basis") == basis, pl.col("group").is_in(SHOWN_GROUPS)
        )
        wide = frame.pivot(on="group", index="country", values="per_person_t").with_columns(
            ratio=pl.col("Top 10%") / pl.col("Bottom 50%")
        )
        order = wide.sort("Top 10%", descending=True).get_column("country").to_list()
        nations = wide.filter(pl.col("country") != "World")
        lo, hi = nations.sort("ratio").row(0, named=True), nations.sort("ratio").row(-1, named=True)
        spending = basis == SPENDING
        return ChartSpec(
            id="countries-spending" if spending else "countries",
            group="countries",
            view_label="Spending only" if spending else "Spending + investments",
            title=(
                f"In every country shown, the richest 10% emit {lo['ratio']:.0f} to "
                f"{hi['ratio']:.0f} times as much per person as the poorest half"
            ),
            subtitle=(
                f"Carbon footprint per person by income group within each country, {YEAR} "
                "(tonnes CO₂e). Each country's own groups; 'World' ranks everyone together. "
                f"Narrowest gap: {lo['country']}; widest: {hi['country']}."
            ),
            alt_text=(
                "Dot plot with a row per country and dots for the bottom 50%, middle 40% and top "
                "10%. Rich countries sit far to the right; the top 10% is always furthest right."
            ),
            chart=dot_rows(
                frame,
                category="country",
                value="per_person_t",
                series="group",
                order=SHOWN_GROUPS,
                category_order=order,
                x_title="Tonnes CO₂e per person per year",
                value_format=",.0f",
            ),
            datasets=[countries],
        )

    def _in_top_chart(self, in_top: Dataset) -> ChartSpec:
        frame = (
            in_top.frame.filter(pl.col("country").is_in(COUNTRIES))
            .sort("pct_in_top", descending=True)
            .with_columns(label=pl.col("pct_in_top").map_elements(_pct, return_dtype=pl.String))
        )

        def pct(code: str) -> float:
            return float(frame.filter(pl.col("country") == code)["pct_in_top"].item())

        return ChartSpec(
            id="in-global-top-10",
            title=(
                f"{pct('US'):.0f}% of Americans and {pct('GB'):.0f}% of Britons are in the "
                "world's richest 10%"
            ),
            subtitle=(
                f"Share of each country's people whose income puts them in the global top 10%, {YEAR}. "
                "Incomes are adjusted for local prices (PPP)."
            ),
            alt_text="Bar chart: around 40-50% in rich countries, under 10% in China, India and Brazil.",
            chart=bars(
                frame,
                category="country_name",
                value="pct_in_top",
                x_title="% of the country's people",
                label="label",
                value_format=".0f",
            ),
            datasets=[in_top],
        )

    def _split_chart(self, split: Dataset) -> ChartSpec:
        first = split.frame.filter(pl.col("year") == FIRST_YEAR)["within_country_pct"].item()
        last = split.frame.filter(pl.col("year") == YEAR)["within_country_pct"].item()
        if last > 50:  # noqa: PLR2004
            title = "Most carbon inequality is now inside countries, not between them"
        else:
            title = "Differences between countries still explain most carbon inequality"
        return ChartSpec(
            id="inequality-split",
            title=title,
            subtitle=(
                "Share of global inequality in personal carbon footprints that comes from gaps "
                f"within countries (Theil index). {first:.0f}% in {FIRST_YEAR}, {last:.0f}% in {YEAR}."
            ),
            alt_text=f"Line rising from {first:.0f}% in {FIRST_YEAR} to {last:.0f}% in {YEAR}.",
            chart=lines(
                split.frame,
                x=year_axis(),
                y="within_country_pct",
                y_title="% of inequality within countries",
                y_format=".0f",
                zero=True,
            ),
            datasets=[split],
        )

    def _growth_chart(self, growth: Dataset) -> ChartSpec:
        g = growth.frame
        falling = g.filter(pl.col("change_pct") < 0)
        if falling.height:
            lo, hi = int(falling["percentile"].min()) - 5, int(falling["percentile"].max())  # type: ignore[arg-type]
            title = (
                f"Since {FIRST_YEAR}, footprints fell only for the world's upper-middle "
                f"({lo}th to {hi}th percentile), and rose for everyone else"
                if falling.height == (hi - lo) // 5
                else f"Since {FIRST_YEAR}, footprints rose for most of the world but not all"
            )
        else:
            title = f"Since {FIRST_YEAR}, footprints rose at every income level"
        return ChartSpec(
            id="growth",
            title=title,
            subtitle=(
                f"Change in average footprint for each 5% of the world's people, poorest to "
                f"richest, {FIRST_YEAR} to {YEAR} (spending + investments). Positions in the "
                "distribution, not the same people."
            ),
            alt_text="Line showing % change in footprint across world income percentiles.",
            chart=lines(
                g,
                x=XAxis(field="percentile", title="World income percentile (poorest → richest)"),
                y="change_pct",
                y_title="% change in footprint",
                y_format="+.0f",
                zero=True,
            ),
            datasets=[growth],
        )

    def _ranking_chart(self, ranking: Dataset) -> ChartSpec:
        frame = ranking.frame.filter(pl.col("group").is_in(["Bottom 50%", "Top 10%"])).with_columns(
            label=pl.col("emissions_share_pct").map_elements(_pct, return_dtype=pl.String)
        )
        order = [*an.RANKINGS.values(), "Chancel (2022), published"]
        return ChartSpec(
            id="ranking",
            title="Ranking people by income gives a smaller share for the top than ranking by emissions",
            subtitle=(
                f"Share of world emissions, {YEAR}, spending + investments. The often-quoted "
                "figures rank people by how much they emit, not by how much they earn."
            ),
            alt_text="Grouped bars comparing shares under income ranking, emissions ranking and the published paper.",
            chart=bars(
                frame,
                category="group",
                value="emissions_share_pct",
                series="ranking",
                order=order,
                x_title="% of world emissions",
                label="label",
                value_format=".0f",
            ),
            datasets=[ranking],
        )

    # --- key figures ------------------------------------------------------------------------

    def key_figures(self, datasets: Mapping[str, Dataset]) -> list[KeyFigure]:
        shares, grad = datasets["global-shares"], datasets["gradient"]
        in_top, split = datasets["in-global-top-10"], datasets["inequality-split"]
        ranking, matching = datasets["ranking-comparison"], datasets["top1-equivalent"]
        s = shares.frame

        def share(group: str, basis: str = TOTAL) -> float:
            return _share(s, group, basis)

        def per_person(group: str, basis: str = TOTAL) -> float:
            return _share(s, group, basis, "per_person_t")

        def pct_top(code: str) -> float:
            return float(in_top.frame.filter(pl.col("country") == code)["pct_in_top"].item())

        def within(year: int) -> float:
            return float(split.frame.filter(pl.col("year") == year)["within_country_pct"].item())

        def ranked(group: str, how: str) -> float:
            row = ranking.frame.filter(pl.col("group") == group, pl.col("ranking") == how)
            return float(row["emissions_share_pct"].item())

        def grad_at(p: int, col: str) -> float:
            return float(grad.frame.filter(pl.col("percentile") == p)[col].item())

        top1 = s.filter(pl.col("year") == YEAR, pl.col("group") == "Top 1%")
        top1_inv = 1 - float(
            top1.filter(pl.col("basis") == SPENDING)["per_person_t"].item()
            / top1.filter(pl.col("basis") == TOTAL)["per_person_t"].item()
        )
        emitters = an.RANKINGS["total_t"]

        def poorest(basis: str) -> float:
            return float(matching.frame.filter(pl.col("basis") == basis)["poorest_pct"].item())

        figs = [
            KeyFigure("year", "Latest year of data", float(YEAR), "", [shares], fmt=".0f"),
            KeyFigure(
                "top10-share",
                "Top 10% share of world emissions",
                share("Top 10%"),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-share",
                "Top 1% share of world emissions",
                share("Top 1%"),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "bottom50-share",
                "Bottom 50% share of world emissions",
                share("Bottom 50%"),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top10-share-spending",
                "Top 10% share, spending only",
                share("Top 10%", SPENDING),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-share-spending",
                "Top 1% share, spending only",
                share("Top 1%", SPENDING),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "bottom50-share-spending",
                "Bottom 50% share, spending only",
                share("Bottom 50%", SPENDING),
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top10-per-person",
                "Top 10% footprint per person",
                per_person("Top 10%"),
                "t CO₂e",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-per-person",
                "Top 1% footprint per person",
                per_person("Top 1%"),
                "t CO₂e",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "bottom50-per-person",
                "Bottom 50% footprint per person",
                per_person("Bottom 50%"),
                "t CO₂e",
                [shares],
                fmt=".1f",
            ),
            KeyFigure(
                "top1-per-person-spending",
                "Top 1% footprint per person, spending only",
                per_person("Top 1%", SPENDING),
                "t CO₂e",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top10-vs-bottom50",
                "Top 10% vs bottom 50%, per person",
                per_person("Top 10%") / per_person("Bottom 50%"),
                "×",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-vs-bottom50",
                "Top 1% vs bottom 50%, per person",
                per_person("Top 1%") / per_person("Bottom 50%"),
                "×",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "poorest-matching-top1",
                "Poorest share of people emitting as much as the top 1%",
                poorest(TOTAL),
                "%",
                [matching],
                fmt=".0f",
            ),
            KeyFigure(
                "poorest-matching-top1-spending",
                "Poorest share emitting as much as the top 1%, spending only",
                poorest(SPENDING),
                "%",
                [matching],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-investment-share",
                "Share of the top 1%'s footprint from investments",
                top1_inv * 100,
                "%",
                [shares],
                fmt=".0f",
            ),
            KeyFigure(
                "top1-threshold",
                "Income to enter the world's top 1% (per adult, PPP $)",
                round(grad_at(100, "entry_income_ppp_usd"), -3),
                "",
                [grad],
                fmt=",.0f",
                prefix="$",
            ),
            KeyFigure(
                "top10-threshold",
                "Income to enter the world's top 10% (per adult, PPP $)",
                round(grad_at(91, "entry_income_ppp_usd"), -2),
                "",
                [grad],
                fmt=",.0f",
                prefix="$",
            ),
            KeyFigure(
                "pct-us-in-top10",
                "Americans in the world's top 10%",
                pct_top("US"),
                "%",
                [in_top],
                fmt=".0f",
            ),
            KeyFigure(
                "pct-gb-in-top10",
                "Britons in the world's top 10%",
                pct_top("GB"),
                "%",
                [in_top],
                fmt=".0f",
            ),
            KeyFigure(
                "pct-cn-in-top10",
                "Chinese in the world's top 10%",
                pct_top("CN"),
                "%",
                [in_top],
                fmt=".0f",
            ),
            KeyFigure(
                "pct-in-in-top10",
                "Indians in the world's top 10%",
                pct_top("IN"),
                "%",
                [in_top],
                fmt=".0f",
            ),
            KeyFigure(
                "within-first",
                f"Inequality within countries, {FIRST_YEAR}",
                within(FIRST_YEAR),
                "%",
                [split],
                fmt=".0f",
            ),
            KeyFigure(
                "within-latest",
                f"Inequality within countries, {YEAR}",
                within(YEAR),
                "%",
                [split],
                fmt=".0f",
            ),
            KeyFigure(
                "intensity-median",
                "Tonnes per $10,000 of income, middle of the world",
                grad_at(50, "t_per_10k_income"),
                "t",
                [grad],
                fmt=".1f",
            ),
            KeyFigure(
                "intensity-top1",
                "Tonnes per $10,000 of income, top 1%",
                grad_at(100, "t_per_10k_income"),
                "t",
                [grad],
                fmt=".1f",
            ),
            KeyFigure(
                "top10-share-emitters",
                "Top 10% of emitters' share",
                ranked("Top 10%", emitters),
                "%",
                [ranking],
                fmt=".0f",
            ),
            KeyFigure(
                "bottom50-share-emitters",
                "Bottom 50% of emitters' share",
                ranked("Bottom 50%", emitters),
                "%",
                [ranking],
                fmt=".0f",
            ),
        ]
        return figs


INVESTIGATION = EmissionsByIncome()
