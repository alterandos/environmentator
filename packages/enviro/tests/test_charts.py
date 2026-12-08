import json

import polars as pl

from enviro import ChartSpec, Dataset, Source
from enviro.charts import line_series, theme_config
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


def _chart() -> ChartSpec:
    frame = pl.DataFrame({"x": [1, 2, 3], "y": [1.0, 2.0, 3.0]})
    ds = Dataset(id="d", title="D", description="D", frame=frame, sources=[SOURCE])
    return ChartSpec(
        id="c",
        title="A title",
        subtitle="A subtitle",
        alt_text="alt",
        chart=line_series(frame, x="x", y="y", x_title="X", y_title="Y"),
        datasets=[ds],
    )


def test_theme_uses_token_palette() -> None:
    config = theme_config()["config"]
    assert config["range"]["category"] == tokens().categorical


def test_interactive_spec_has_theme_but_no_title() -> None:
    spec = _chart().chart.to_dict()
    assert "title" not in spec
    assert spec["config"]["background"] == tokens().color["surface"]


def test_static_spec_adds_title_and_credit() -> None:
    spec = static_spec(_chart())
    assert spec["title"]["text"] == "A title"
    assert spec["title"]["subtitle"] == "A subtitle"
    assert f"Source: Test Publisher  |  {brand().name}" in json.dumps(spec)
