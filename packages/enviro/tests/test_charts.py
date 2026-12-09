import json
from typing import Any, cast

import polars as pl
import pytest

from enviro import ChartSpec, Dataset, Reference, Source
from enviro.charts import lines, range_bars, split_axis, theme_config, year_axis
from enviro.design import brand, tokens
from enviro.publish import static_spec

SOURCE = Source(
    id="test-source",
    name="Test",
    publisher="Test Publisher",
    url="https://example.com/data.csv",  # type: ignore[arg-type]
    homepage="https://example.com",  # type: ignore[arg-type]
    licence="CC0",
    citation="Test.",
    filename="data.csv",
)
PAPER = Reference(
    id="test-paper",
    name="A paper",
    publisher="Author (2020)",
    homepage="https://doi.org/10.0/x",  # type: ignore[arg-type]
    citation="Author, 2020. A paper. Journal.",
    note="Table 1",
)
FRAME = pl.DataFrame({"year": [1, 2, 3, 1, 2, 3], "y": [1.0, 2, 3, 2, 3, 4], "s": list("aaabbb")})


def _chart(*, series: str | None = None) -> ChartSpec:
    ds = Dataset(id="d", title="D", description="D", frame=FRAME, sources=[SOURCE, PAPER])
    return ChartSpec(
        id="c",
        title="A title",
        subtitle="A subtitle",
        alt_text="alt",
        chart=lines(FRAME, x=year_axis(), y="y", y_title="Y", series=series),
        datasets=[ds],
    )


def test_theme_uses_token_palette() -> None:
    assert theme_config()["config"]["range"]["category"] == tokens().categorical


def test_interactive_spec_has_theme_but_no_title() -> None:
    spec = _chart().chart.to_dict()
    assert "title" not in spec
    assert spec["config"]["background"] == tokens().color["surface"]


def test_static_spec_adds_title_and_credit_naming_every_publisher() -> None:
    spec = static_spec(_chart())
    assert spec["title"] == {"text": "A title", "subtitle": "A subtitle"}
    assert f"Source: Test Publisher · Author (2020)  |  {brand().name}" in json.dumps(
        spec, ensure_ascii=False
    )


def test_series_colours_follow_given_order_not_rank() -> None:
    layer = lines(FRAME, x=year_axis(), y="y", y_title="Y", series="s", order=["b", "a"]).to_dict()
    scale = layer["layer"][0]["encoding"]["color"]["scale"]
    assert scale["domain"] == ["b", "a"]
    assert scale["range"] == tokens().categorical[:2]


def test_range_bars_label_sits_past_the_further_end() -> None:
    frame = pl.DataFrame({"k": ["x"], "v": [1.0], "lo": [0.5], "hi": [3.0], "label": ["1 Gt"]})
    spec = range_bars(
        frame, category="k", value="v", low="lo", high="hi", x_title="Gt", label="label"
    ).to_dict()
    data = next(iter(spec["datasets"].values()))
    assert data[0]["_label_x"] == pytest.approx(3.0)


def test_range_bars_skip_ranges_too_narrow_to_see() -> None:
    frame = pl.DataFrame(
        {"k": ["big", "small"], "v": [40.0, 0.26], "lo": [40.0, 0.13], "hi": [40.0, 0.44]}
    ).with_columns(label=pl.col("k"))
    spec = range_bars(
        frame, category="k", value="v", low="lo", high="hi", x_title="Gt", label="label"
    ).to_dict()
    assert not any(layer["mark"]["type"] == "rule" for layer in spec["layer"])


def test_split_axis_maps_two_sections_with_a_gap() -> None:
    axis, overlay = split_axis(
        "year",
        start=-800_000,
        split=1850,
        end=2025,
        ticks=[1900],
        label_expr="datum.value",
        left_title="Long ago",
        right_title="Year",
    )
    encoding = cast("dict[str, Any]", axis.encoding().to_dict())
    scale = encoding["scale"]
    assert scale["domain"] == [-800_000, 1849, 1850, 2025]
    assert len(scale["range"]) == 4
    assert len(overlay.to_dict()["layer"]) == 3
