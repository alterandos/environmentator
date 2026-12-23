"""Reusable chart layers. Compose these; don't hand-roll the same encoding in each investigation.

Rules (from docs/CONVENTIONS.md § Charts): one y-axis only, thin marks, tooltips on every
data mark, label selectively, text never wears the series colour, categorical colours in token
order.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import altair as alt
import polars as pl
from altair.typing import ChartType

from enviro.design import tokens

PX_PER_TICK = 90  # default tick density: about one label per 90px of axis


@dataclass(frozen=True)
class XAxis:
    """A quantitative x-axis. Defaults suit calendar years; override for odd scales.

    `scale` takes alt.Scale kwargs (e.g. {"reverse": True}); `values` pins tick positions;
    `label_expr` is a Vega expression for tick labels (e.g. to write "800k"); `tick_min_step`
    stops fractional ticks (whole years by default, so labels never repeat); `px_per_tick` sets
    tick density from the chart's width, so narrow screens get fewer labels and zooming in
    gets finer ones. `tooltip_field` names a text column to show in tooltips instead of the raw
    x value (e.g. "12,000 years ago").
    """

    field: str
    title: str | None
    format: str = "d"
    scale: dict[str, Any] | None = None
    values: Sequence[float] | None = None
    label_expr: str | None = None
    tick_min_step: float | None = 1
    px_per_tick: int | None = PX_PER_TICK
    tooltip_field: str | None = None
    tooltip_title: str | None = None

    def encoding(self) -> alt.X:
        axis: dict[str, Any] = {"format": self.format}
        if self.values is not None:
            axis["values"] = list(self.values)
        elif self.px_per_tick is not None:
            axis["tickCount"] = {"expr": f"ceil(width / {self.px_per_tick})"}
        if self.label_expr is not None:
            axis["labelExpr"] = self.label_expr
        if self.tick_min_step is not None:
            axis["tickMinStep"] = self.tick_min_step
        return alt.X(
            f"{self.field}:Q",
            title=self.title,
            axis=alt.Axis(**axis),
            scale=alt.Scale(**{"nice": False, "zero": False, **(self.scale or {})}),
        )

    def tooltip(self) -> alt.Tooltip:
        title = self.tooltip_title or self.title or self.field
        if self.tooltip_field is not None:
            return alt.Tooltip(f"{self.tooltip_field}:N", title=title)
        return alt.Tooltip(f"{self.field}:Q", title=title, format=self.format)


def year_axis(field: str = "year", title: str = "Year") -> XAxis:
    return XAxis(field=field, title=title)


def split_axis(
    field: str,
    *,
    start: float,
    split: float,
    end: float,
    ticks: Sequence[float],
    label_expr: str,
    left_title: str,
    right_title: str,
    tooltip_field: str | None = None,
    tooltip_title: str | None = None,
    left_share: float = 0.48,
    gap_share: float = 0.04,
) -> tuple[XAxis, ChartType]:
    """One x-axis in two linear sections, for a long past followed by a short recent period.

    Values from `start` to `split - 1` fill the left `left_share` of the width; `split` to `end`
    fill the right. A blank band between them marks where the scale changes, and each section
    gets its own title under the axis. Returns the axis and an overlay to layer *on top* of the
    data (the band masks the line where it crosses the change). Not zoomable: zooming would
    flatten the sections back into one scale.
    """
    t = tokens()
    gap_from = split - 1
    axis = XAxis(
        field=field,
        title=None,
        scale={
            "domain": [start, gap_from, split, end],
            "range": [
                0,
                {"expr": f"width * {left_share}"},
                {"expr": f"width * {left_share + gap_share}"},
                {"expr": "width"},
            ],
        },
        values=ticks,
        label_expr=label_expr,
        tick_min_step=None,
        px_per_tick=None,
        tooltip_field=tooltip_field,
        tooltip_title=tooltip_title,
    )
    band = (
        alt.Chart(pl.DataFrame({"a": [gap_from], "b": [split]}))
        .mark_rect(color=t.color["surface"])
        .encode(x=alt.X("a:Q"), x2="b:Q")
    )
    edges = (
        alt.Chart(pl.DataFrame({"x": [gap_from, split]}))
        .mark_rule(color=t.chart["context"], strokeWidth=1, strokeDash=[3, 3])
        .encode(x="x:Q")
    )
    titles = (
        alt.Chart(
            pl.DataFrame(
                {
                    "x": [(start + gap_from) / 2, (split + end) / 2],
                    "text": [left_title, right_title],
                }
            )
        )
        .mark_text(
            baseline="top",
            y={"expr": "height + 30"},
            color=t.color["ink_secondary"],
            fontSize=t.font_size["xs"],
        )
        .encode(x="x:Q", text="text:N")
    )
    return axis, alt.layer(band, edges, titles)


def lines(
    frame: pl.DataFrame,
    *,
    x: XAxis,
    y: str,
    y_title: str,
    y_format: str = ",.2f",
    series: str | None = None,
    order: Sequence[str] | None = None,
    color: str | None = None,
    zero: bool = False,
) -> ChartType:
    """Line chart with a nearest-point hover tooltip.

    One series → a single colour, no legend. With `series`, colours follow `order` through the
    categorical palette (colour follows the entity, never its rank) and a legend is shown.
    """
    t = tokens()
    y_enc = alt.Y(
        f"{y}:Q", title=y_title, axis=alt.Axis(format=y_format), scale=alt.Scale(zero=zero)
    )
    base = alt.Chart(frame).encode(x=x.encoding(), y=y_enc)
    tooltip: list[alt.Tooltip] = [
        x.tooltip(),
        alt.Tooltip(f"{y}:Q", title=y_title, format=y_format),
    ]
    fields = [x.field]

    if series is None:
        colour = color or t.categorical[0]
        line = base.mark_line(color=colour)
        point_mark = base.mark_point(color=colour)
    else:
        domain = list(order) if order else frame[series].unique(maintain_order=True).to_list()
        colour_enc = alt.Color(
            f"{series}:N",
            title=None,
            scale=alt.Scale(domain=domain, range=t.categorical[: len(domain)]),
            sort=domain,
        )
        line = base.mark_line().encode(color=colour_enc, detail=f"{series}:N")
        point_mark = base.mark_point().encode(color=colour_enc)
        tooltip = [alt.Tooltip(f"{series}:N", title=" "), *tooltip]
        fields = [x.field, series]

    hover = alt.selection_point(on="pointerover", nearest=True, fields=fields, empty=False)
    points = point_mark.encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0)), tooltip=tooltip
    ).add_params(hover)
    return alt.layer(line, points)


def scatter(
    frame: pl.DataFrame,
    *,
    x: XAxis,
    y: str,
    y_title: str,
    y_format: str = ",.2f",
    extra_tooltip: Sequence[alt.Tooltip] = (),
) -> ChartType:
    """Single-series scatter, ringed dots, tooltip on every point."""
    return (
        alt.Chart(frame)
        .mark_point(color=tokens().categorical[0], opacity=0.9)
        .encode(
            x=x.encoding(),
            y=alt.Y(
                f"{y}:Q", title=y_title, axis=alt.Axis(format=y_format), scale=alt.Scale(zero=False)
            ),
            tooltip=[
                *extra_tooltip,
                x.tooltip(),
                alt.Tooltip(f"{y}:Q", title=y_title, format=y_format),
            ],
        )
    )


MIN_VISIBLE_RANGE = 0.02  # share of the axis below which a range bar is invisible


def range_bars(
    frame: pl.DataFrame,
    *,
    category: str,
    value: str,
    low: str,
    high: str,
    x_title: str,
    label: str,
    value_format: str = ",.2f",
) -> ChartType:
    """Horizontal bars with an uncertainty range (low to high) and one end label per bar.

    `label` is a column of display text; it sits just past the bar or range end, whichever is
    further right, so it never overlaps either. Ranges too narrow to see at the chart's scale
    are not drawn, so `label` must state the range itself.
    """
    t = tokens()
    data = frame.with_columns(_label_x=pl.max_horizontal(value, high))
    # A newline in a category name breaks the axis label onto two lines.
    y_enc = alt.Y(
        f"{category}:N",
        title=None,
        sort=None,
        axis=alt.Axis(labelLimit=320, labelExpr="split(datum.label, '\\n')"),
    )
    tooltip = [
        alt.Tooltip(f"{category}:N", title=" "),
        alt.Tooltip(f"{value}:Q", title="Central estimate", format=value_format),
        alt.Tooltip(f"{low}:Q", title="Low", format=value_format),
        alt.Tooltip(f"{high}:Q", title="High", format=value_format),
    ]
    base = alt.Chart(data).encode(y=y_enc)
    bars = base.mark_bar(color=t.categorical[0], size=t.chart["bar_max_width"]).encode(
        x=alt.X(
            f"{value}:Q",
            title=x_title,
            axis=alt.Axis(tickCount={"expr": f"ceil(width / {PX_PER_TICK})"}),
        ),
        tooltip=tooltip,
    )
    text = base.mark_text(align="left", dx=6, color=t.color["ink"]).encode(
        x="_label_x:Q", text=f"{label}:N"
    )
    layers: list[ChartType] = [bars, text]
    # A range under ~2% of the axis renders as a stray dash, not a range: leave it to the label.
    visible = data.filter(
        (pl.col(high) - pl.col(low)) >= MIN_VISIBLE_RANGE * float(data["_label_x"].max())  # type: ignore[arg-type]
    )
    if len(visible):
        layers.insert(
            1,
            alt.Chart(visible)
            .mark_rule(color=t.color["ink"], strokeWidth=1.5)
            .encode(y=y_enc, x=f"{low}:Q", x2=f"{high}:Q"),
        )
    height = len(frame) * t.chart["bar_max_width"] * 2.5  # bar plus equal air either side
    return alt.layer(*layers).properties(height=height)


Placement = Literal["above", "above-left", "right", "left"]
Align = Literal["left", "center", "right"]
# placement → (text align, dx, dy) relative to the point
_OFFSETS: dict[Placement, tuple[Align, int, int]] = {
    "above": ("center", 0, -14),
    "above-left": ("right", 0, -14),
    "right": ("left", 10, 0),
    "left": ("right", -10, 0),
}


def highlight_points(
    frame: pl.DataFrame,
    *,
    x: str,
    y: str,
    label: str,
    placement: Placement = "above",
    color: str | None = None,
) -> ChartType:
    """Emphasise a few named points: a ringed dot plus a text label in ink (not series colour).

    Call once per placement if different points need their labels on different sides.
    """
    colour = color or tokens().chart["highlight"]
    base = alt.Chart(frame).encode(x=f"{x}:Q", y=f"{y}:Q")
    dots = base.mark_point(color=colour, opacity=1, size=tokens().chart["point_size"] * 1.5)
    align, dx, dy = _OFFSETS[placement]
    text = base.mark_text(
        align=align, dx=dx, dy=dy, baseline="middle", color=tokens().color["ink"]
    ).encode(text=f"{label}:N")
    return alt.layer(dots, text)


def labelled_rule(*, y: float, label: str) -> ChartType:
    """A horizontal reference line with a short label at its left end (usually the emptiest)."""
    frame = pl.DataFrame({"y": [y], "label": [label]})
    base = alt.Chart(frame).encode(y="y:Q")
    rule = base.mark_rule(color=tokens().color["ink_secondary"], strokeWidth=1)
    text = base.mark_text(align="left", baseline="bottom", dy=-4, x=4).encode(text="label:N")
    return alt.layer(rule, text)


def event_markers(frame: pl.DataFrame, *, x: XAxis, label: str, tooltip: str) -> ChartType:
    """Vertical marker lines for dated events (e.g. eruptions), labelled along the top edge.

    Labels sit right of their line, except the latest event's, which sits left so it never runs
    off the plot's right edge. Pass the same `XAxis` as the data layers, so the merged axis
    keeps its formatting whichever layer comes first.
    """
    t = tokens()
    latest = frame[x.field].max()
    base = alt.Chart(frame).encode(x=x.encoding())
    rules = base.mark_rule(color=t.chart["context"], strokeWidth=1).encode(
        tooltip=[alt.Tooltip(f"{tooltip}:N", title=" ")]
    )
    common: dict[str, Any] = {"baseline": "top", "y": 4, "color": t.color["ink_secondary"]}
    earlier = (
        base.transform_filter(alt.datum[x.field] < latest)
        .mark_text(align="left", dx=4, **common)
        .encode(text=f"{label}:N")
    )
    last = (
        base.transform_filter(alt.datum[x.field] == latest)
        .mark_text(align="right", dx=-4, **common)
        .encode(text=f"{label}:N")
    )
    return alt.layer(rules, earlier, last)


def _series_colour(frame: pl.DataFrame, series: str, order: Sequence[str] | None) -> alt.Color:
    """Categorical colour by entity, in token order, with a legend."""
    domain = list(order) if order else frame[series].unique(maintain_order=True).to_list()
    return alt.Color(
        f"{series}:N",
        title=None,
        scale=alt.Scale(domain=domain, range=tokens().categorical[: len(domain)]),
        sort=domain,
        legend=alt.Legend(orient="top", direction="horizontal"),
    )


def bars(
    frame: pl.DataFrame,
    *,
    category: str,
    value: str,
    x_title: str,
    label: str,
    series: str | None = None,
    order: Sequence[str] | None = None,
    category_order: Sequence[str] | None = None,
    value_format: str = ",.1f",
) -> ChartType:
    """Horizontal bars, one per category, or grouped side by side per `series` (in `order`).

    `label` is a column of display text placed just past each bar's end, in ink. Categories keep
    `category_order` (default: as they appear in the frame).
    """
    t = tokens()
    cats = (
        list(category_order)
        if category_order
        else frame[category].unique(maintain_order=True).to_list()
    )
    y_enc = alt.Y(
        f"{category}:N",
        title=None,
        sort=cats,
        axis=alt.Axis(labelLimit=320, labelExpr="split(datum.label, '\\n')"),
    )
    tooltip = [
        alt.Tooltip(f"{category}:N", title=" "),
        alt.Tooltip(f"{value}:Q", title=x_title, format=value_format),
    ]
    x_enc = alt.X(
        f"{value}:Q",
        title=x_title,
        axis=alt.Axis(format=value_format, tickCount={"expr": f"ceil(width / {PX_PER_TICK})"}),
    )
    if series is None:
        n_series = 1
        base = alt.Chart(frame).encode(y=y_enc)
        bar_size = t.chart["bar_max_width"]
        bar = base.mark_bar(
            size=bar_size, cornerRadiusEnd=t.chart["corner_radius"], color=t.categorical[0]
        ).encode(x=x_enc, tooltip=tooltip)
    else:
        n_series = len(order) if order else frame[series].n_unique()
        offset = alt.YOffset(f"{series}:N", sort=list(order) if order else None)
        tooltip.insert(1, alt.Tooltip(f"{series}:N", title="Measure"))
        base = alt.Chart(frame).encode(y=y_enc, yOffset=offset)
        bar_size = t.chart["bar_max_width"] * 0.75
        bar = base.mark_bar(size=bar_size, cornerRadiusEnd=t.chart["corner_radius"]).encode(
            x=x_enc, tooltip=tooltip, color=_series_colour(frame, series, order)
        )
    text = base.mark_text(align="left", dx=6, color=t.color["ink"]).encode(
        x=f"{value}:Q", text=f"{label}:N"
    )
    height = len(cats) * (bar_size * n_series + t.chart["bar_max_width"] * 1.2)
    return alt.layer(bar, text).properties(height=height)


def dot_rows(
    frame: pl.DataFrame,
    *,
    category: str,
    value: str,
    series: str,
    x_title: str,
    order: Sequence[str] | None = None,
    category_order: Sequence[str] | None = None,
    value_format: str = ",.1f",
) -> ChartType:
    """One row per category with a dot per series, joined by a grey line from lowest to highest.

    For comparing a few groups (e.g. income groups) across many categories (e.g. countries).
    """
    t = tokens()
    cats = (
        list(category_order)
        if category_order
        else frame[category].unique(maintain_order=True).to_list()
    )
    y_enc = alt.Y(f"{category}:N", title=None, sort=cats, axis=alt.Axis(labelLimit=320))
    x_enc = alt.X(
        f"{value}:Q",
        title=x_title,
        axis=alt.Axis(format=value_format, tickCount={"expr": f"ceil(width / {PX_PER_TICK})"}),
    )
    span = frame.group_by(category).agg(lo=pl.col(value).min(), hi=pl.col(value).max())
    rule = (
        alt.Chart(span)
        .mark_rule(color=t.chart["context"], strokeWidth=2)
        .encode(y=y_enc, x=alt.X("lo:Q"), x2="hi:Q")
    )
    dots = (
        alt.Chart(frame)
        .mark_point(
            filled=True,
            opacity=1,
            size=t.chart["point_size"] * 1.2,
            stroke=t.color["surface"],
            strokeWidth=1.5,
        )
        .encode(
            y=y_enc,
            x=x_enc,
            color=_series_colour(frame, series, order),
            tooltip=[
                alt.Tooltip(f"{category}:N", title=" "),
                alt.Tooltip(f"{series}:N", title="Group"),
                alt.Tooltip(f"{value}:Q", title=x_title, format=value_format),
            ],
        )
    )
    return alt.layer(rule, dots).properties(height=len(cats) * t.chart["bar_max_width"] * 1.4)
