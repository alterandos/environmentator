"""Reusable chart layers. Compose these; don't hand-roll the same encoding in each investigation.

Rules (from docs/CONVENTIONS.md § Charts): one y-axis only, thin marks, tooltips on every
data mark, label selectively, text never wears the series colour.
"""

from typing import Literal

import altair as alt
import polars as pl
from altair.typing import ChartType

from enviro.design import tokens


def line_series(
    frame: pl.DataFrame,
    *,
    x: str,
    y: str,
    x_title: str,
    y_title: str,
    y_format: str = ",.2f",
    color: str | None = None,
) -> ChartType:
    """A single-series line with a hover tooltip on every point."""
    colour = color or tokens().categorical[0]
    base = alt.Chart(frame).encode(
        x=alt.X(f"{x}:Q", title=x_title, axis=alt.Axis(format="d"), scale=alt.Scale(nice=False)),
        y=alt.Y(f"{y}:Q", title=y_title, axis=alt.Axis(format=y_format)),
    )
    hover = alt.selection_point(on="pointerover", nearest=True, fields=[x], empty=False)
    line = base.mark_line(color=colour)
    points = (
        base.mark_point(color=colour)
        .encode(
            opacity=alt.condition(hover, alt.value(1), alt.value(0)),
            tooltip=[
                alt.Tooltip(f"{x}:Q", title=x_title, format="d"),
                alt.Tooltip(f"{y}:Q", title=y_title, format=y_format),
            ],
        )
        .add_params(hover)
    )
    return alt.layer(line, points)


Placement = Literal["above", "right", "left"]
Align = Literal["left", "center", "right"]
# placement → (text align, dx, dy) relative to the point
_OFFSETS: dict[Placement, tuple[Align, int, int]] = {
    "above": ("center", 0, -14),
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
