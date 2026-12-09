"""Write an investigation's outputs to published/<slug>/ — the only thing the site reads.

Layout (stable; the site depends on it):
    published/<slug>/manifest.json        contract.Manifest
    published/<slug>/data/<id>.csv        every Dataset, tidy
    published/<slug>/charts/<id>.vl.json  interactive Vega-Lite spec (site)
    published/<slug>/charts/<id>.png      static, titled + credited (Substack)
    published/<slug>/charts/<id>.svg      same, vector
"""

import json
import shutil
from datetime import UTC, datetime
from typing import Any

import altair as alt
import vl_convert as vlc

from enviro import paths
from enviro.charts.theme import THEME_NAME
from enviro.contract import (
    SCHEMA_VERSION,
    ChartRecord,
    ColumnRecord,
    DatasetRecord,
    KeyFigureRecord,
    Manifest,
    SourceRecord,
)
from enviro.design import brand, tokens
from enviro.outputs import ChartSpec, Dataset, KeyFigure
from enviro.sources import Citable, Reference

PNG_SCALE = 2
alt.theme.enable(THEME_NAME)  # every published spec embeds the house theme


def _source_record(src: Citable) -> SourceRecord:
    common: dict[str, Any] = {
        "id": src.id,
        "name": src.name,
        "publisher": src.publisher,
        "homepage": str(src.homepage),
        "licence": src.licence,
        "citation": src.citation,
    }
    if isinstance(src, Reference):
        return SourceRecord(kind="literature", note=src.note, **common)
    r = src.retrieval()
    return SourceRecord(
        kind="dataset", url=str(src.url), retrieved_at=r.retrieved_at, sha256=r.sha256, **common
    )


def _credit(chart: ChartSpec) -> str:
    publishers = " · ".join(dict.fromkeys(s.publisher for s in chart.sources))
    return f"Source: {publishers}  |  {brand().name}"


CREDIT_OFFSET_PX = 44  # below the plot area, clear of the x-axis title
_VIEW_KEYS = ("mark", "encoding", "params", "transform")


def static_spec(chart: ChartSpec) -> dict[str, Any]:
    """The Substack version: same spec, plus baked-in title, subtitle and source credit.

    Works on the serialised spec (not by wrapping the chart object) so interactive params are
    carried over untouched — wrapping duplicates them and Vega rejects the result.
    """
    t = tokens()
    spec = chart.chart.to_dict()
    if "layer" not in spec:
        if "mark" not in spec:
            msg = f"Chart {chart.id}: static export supports single or layered charts only"
            raise NotImplementedError(msg)
        spec["layer"] = [{k: spec.pop(k) for k in _VIEW_KEYS if k in spec}]
    spec["layer"].append(
        {
            "data": {"values": [{"credit": _credit(chart)}]},
            "mark": {
                "type": "text",
                "align": "left",
                "baseline": "top",
                "x": 0,
                "y": {"expr": f"height + {CREDIT_OFFSET_PX}"},
                "fontSize": t.font_size["xs"],
                "color": t.color["ink_secondary"],
            },
            "encoding": {"text": {"field": "credit", "type": "nominal"}},
        }
    )
    spec["title"] = {"text": chart.title, "subtitle": chart.subtitle or ""}
    return spec


def _write_dataset(ds: Dataset, out_dir: str) -> DatasetRecord:
    ds.validated()
    rel = f"data/{ds.id}.csv"
    ds.frame.write_csv(paths.PUBLISHED / out_dir / rel)
    return DatasetRecord(
        id=ds.id,
        title=ds.title,
        description=ds.description,
        file=rel,
        rows=ds.frame.height,
        columns=[
            ColumnRecord(name=n, dtype=str(d), description=ds.column_descriptions.get(n))
            for n, d in ds.frame.schema.items()
        ],
        source_ids=[s.id for s in ds.sources],
    )


def _write_chart(chart: ChartSpec, out_dir: str) -> ChartRecord:
    base = paths.PUBLISHED / out_dir / "charts"
    interactive = chart.chart.to_dict()
    (base / f"{chart.id}.vl.json").write_text(
        json.dumps(interactive, indent=1), encoding="utf-8", newline="\n"
    )
    static = static_spec(chart)
    (base / f"{chart.id}.png").write_bytes(vlc.vegalite_to_png(static, scale=PNG_SCALE))
    (base / f"{chart.id}.svg").write_text(
        vlc.vegalite_to_svg(static), encoding="utf-8", newline="\n"
    )
    return ChartRecord(
        id=chart.id,
        title=chart.title,
        subtitle=chart.subtitle,
        group=chart.group,
        view_label=chart.view_label,
        zoomable=chart.zoomable,
        alt_text=chart.alt_text,
        spec=f"charts/{chart.id}.vl.json",
        png=f"charts/{chart.id}.png",
        svg=f"charts/{chart.id}.svg",
        dataset_ids=[d.id for d in chart.datasets],
        source_ids=[s.id for s in chart.sources],
    )


def _figure_record(fig: KeyFigure) -> KeyFigureRecord:
    return KeyFigureRecord(
        id=fig.id,
        label=fig.label,
        value=fig.value,
        unit=fig.unit,
        display=fig.display,
        dataset_ids=[d.id for d in fig.datasets],
    )


def publish(
    *,
    slug: str,
    title: str,
    summary: str,
    datasets: list[Dataset],
    charts: list[ChartSpec],
    key_figures: list[KeyFigure],
) -> Manifest:
    out = paths.PUBLISHED / slug
    if out.exists():
        shutil.rmtree(out)  # stale outputs must never linger
    (out / "data").mkdir(parents=True)
    (out / "charts").mkdir()

    sources = {s.id: s for ds in datasets for s in ds.sources}
    manifest = Manifest(
        schema_version=SCHEMA_VERSION,
        slug=slug,
        title=title,
        summary=summary,
        generated_at=datetime.now(UTC),
        sources=[_source_record(s) for s in sources.values()],
        datasets=[_write_dataset(ds, slug) for ds in datasets],
        charts=[_write_chart(c, slug) for c in charts],
        key_figures=[_figure_record(f) for f in key_figures],
    )
    (out / "manifest.json").write_text(
        manifest.model_dump_json(indent=2), encoding="utf-8", newline="\n"
    )
    return manifest
