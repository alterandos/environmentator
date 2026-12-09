"""The house Altair/Vega-Lite theme, built entirely from design/tokens.json.

The theme's `config` is embedded in every exported spec, so the site renders charts exactly as
the PNG/SVG exports look — one definition, one look, two outputs.
"""

from typing import Any, cast

import altair as alt

from enviro.design import tokens

THEME_NAME = "enviro"


def theme_config() -> dict[str, Any]:
    t = tokens()
    c, ch, fs = t.color, t.chart, t.font_size
    axis_common: dict[str, Any] = {
        "labelColor": c["ink_secondary"],
        "labelFont": t.font["sans"],
        "labelFontSize": fs["xs"],
        "titleColor": c["ink_secondary"],
        "titleFont": t.font["sans"],
        "titleFontSize": fs["xs"],
        "titleFontWeight": "normal",
        "tickSize": 0,
        "labelPadding": 6,
        "gridColor": c["gridline"],
        "gridWidth": 1,
        "domainColor": c["baseline"],
    }
    return {
        "config": {
            "background": c["surface"],
            "font": t.font["sans"],
            "padding": 12,
            "view": {
                "stroke": None,
                "continuousWidth": ch["width"],
                "continuousHeight": ch["height"],
            },
            "axis": axis_common,
            "axisX": {"grid": False},
            "axisY": {"domain": False, "titleAngle": 0, "titleAlign": "left", "titleY": -12},
            "legend": {
                "labelColor": c["ink_secondary"],
                "labelFontSize": fs["sm"],
                "titleColor": c["ink_secondary"],
                "titleFontSize": fs["xs"],
                "orient": "top",
                "offset": 28,
                "labelLimit": 0,
                "symbolStrokeWidth": ch["line_width"],
            },
            "title": {
                "color": c["ink"],
                "subtitleColor": c["ink_secondary"],
                "fontSize": fs["lg"],
                "subtitleFontSize": fs["sm"],
                "anchor": "start",
                "offset": 16,
            },
            "range": {
                "category": ch["categorical"],
                "ordinal": ch["sequential"],
                "ramp": ch["sequential"],
                "diverging": [
                    *ch["diverging"]["cool"],
                    ch["diverging"]["neutral"],
                    *ch["diverging"]["warm"],
                ],
            },
            "line": {"strokeWidth": ch["line_width"], "strokeCap": "round", "strokeJoin": "round"},
            "point": {
                "size": ch["point_size"],
                "filled": True,
                "stroke": c["surface"],
                "strokeWidth": 2,
            },
            "bar": {"cornerRadiusEnd": ch["corner_radius"], "maxBandSize": ch["bar_max_width"]},
            "area": {"opacity": 0.1},
            "rule": {"color": c["baseline"], "strokeWidth": 1},
            "text": {"color": c["ink_secondary"], "fontSize": fs["xs"], "font": t.font["sans"]},
        }
    }


@alt.theme.register(THEME_NAME, enable=True)
def _enviro_theme() -> alt.theme.ThemeConfig:
    return cast("alt.theme.ThemeConfig", theme_config())
