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


@dataclass(frozen=True)
class XAxis:
    """A quantitative x-axis. Defaults suit calendar years; override for odd scales.

    `scale` takes alt.Scale kwargs (e.g. {"type": "log", "reverse": True}); `values` pins tick
    positions; `label_expr` is a Vega expression for tick labels (e.g. to write "800k");
    `tick_min_step` stops fractional ticks (whole years by default, so labels never repeat).
    """

    field: str
    title: str
    format: str = "d"
    scale: dict[str, Any] | None = None
    values: Sequence[float] | None = None
    label_expr: str | None = None
    tick_min_step: float | None = 1

    def encoding(self) -> alt.X:
        axis: dict[str, Any] = {"format": self.format}
        if self.values is not None:
            axis["values"] = list(self.values)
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
        return alt.Tooltip(f"{self.field}:Q", title=self.title, format=self.format)


def year_axis(field: str = "year", title: str = "Year") -> XAxis:
    return XAxis(field=field, title=title)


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
    further right, so it never overlaps either.
    """
    t = tokens()
    data = frame.with_columns(_label_x=pl.max_horizontal(value, high))
    y_enc = alt.Y(f"{category}:N", title=None, sort=None, axis=alt.Axis(labelLimit=320))
    tooltip = [
        alt.Tooltip(f"{category}:N", title=" "),
        alt.Tooltip(f"{value}:Q", title="Central estimate", format=value_format),
        alt.Tooltip(f"{low}:Q", title="Low", format=value_format),
        alt.Tooltip(f"{high}:Q", title="High", format=value_format),
    ]
    base = alt.Chart(data).encode(y=y_enc)
    bars = base.mark_bar(color=t.categorical[0], size=t.chart["bar_max_width"]).encode(
        x=alt.X(f"{value}:Q", title=x_title), tooltip=tooltip
    )
    whisker = base.mark_rule(color=t.color["ink"], strokeWidth=1.5).encode(
        x=f"{low}:Q", x2=f"{high}:Q"
    )
    text = base.mark_text(align="left", dx=6, color=t.color["ink"]).encode(
        x="_label_x:Q", text=f"{label}:N"
    )
    height = len(frame) * t.chart["bar_max_width"] * 2.5  # bar plus equal air either side
    return alt.layer(bars, whisker, text).properties(height=height)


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


def event_markers(frame: pl.DataFrame, *, x: str, label: str, tooltip: str) -> ChartType:
    """Vertical marker lines for dated events (e.g. eruptions), labelled along the top edge.

    Labels sit right of their line, except the latest event's, which sits left so it never runs
    off the plot's right edge.
    """
    t = tokens()
    latest = frame[x].max()
    base = alt.Chart(frame).encode(x=f"{x}:Q")
    rules = base.mark_rule(color=t.chart["context"], strokeWidth=1).encode(
        tooltip=[alt.Tooltip(f"{tooltip}:N", title=" ")]
    )
    common: dict[str, Any] = {"baseline": "top", "y": 4, "color": t.color["ink_secondary"]}
    earlier = (
        base.transform_filter(alt.datum[x] < latest)
        .mark_text(align="left", dx=4, **common)
        .encode(text=f"{label}:N")
    )
    last = (
        base.transform_filter(alt.datum[x] == latest)
        .mark_text(align="right", dx=-4, **common)
        .encode(text=f"{label}:N")
    )
    return alt.layer(rules, earlier, last)
