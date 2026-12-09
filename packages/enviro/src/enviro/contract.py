"""The Python → website contract.

`Manifest` is serialised to published/<slug>/manifest.json. Its JSON Schema is exported to the
site (`uv run enviro schema`), which generates TypeScript types from it — so if this shape
changes, the site's type-check fails instead of silently rendering nonsense.

Bump SCHEMA_VERSION on any breaking change.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

SCHEMA_VERSION: Literal[2] = 2


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceRecord(_Model):
    """A downloaded dataset (kind="dataset") or a cited publication (kind="literature")."""

    id: str
    kind: Literal["dataset", "literature"]
    name: str
    publisher: str
    homepage: str
    licence: str
    citation: str
    url: str | None = None
    retrieved_at: datetime | None = None
    sha256: str | None = None
    note: str | None = None


class ColumnRecord(_Model):
    name: str
    dtype: str
    description: str | None = None


class DatasetRecord(_Model):
    id: str
    title: str
    description: str
    file: str
    rows: int
    columns: list[ColumnRecord]
    source_ids: list[str]


class ChartRecord(_Model):
    """One chart. Charts sharing a `group` are alternative views of one figure (site shows tabs)."""

    id: str
    title: str
    subtitle: str | None
    group: str | None
    view_label: str | None
    zoomable: bool
    alt_text: str
    spec: str
    png: str
    svg: str
    dataset_ids: list[str]
    source_ids: list[str]


class KeyFigureRecord(_Model):
    """A headline number, quoted in article prose. Articles cite these — never retype numbers."""

    id: str
    label: str
    value: float
    unit: str
    display: str
    dataset_ids: list[str]


class Manifest(_Model):
    schema_version: Literal[2]
    slug: str
    title: str
    summary: str
    generated_at: datetime
    sources: list[SourceRecord]
    datasets: list[DatasetRecord]
    charts: list[ChartRecord]
    key_figures: list[KeyFigureRecord]
