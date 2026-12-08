"""The Python → website contract.

`Manifest` is serialised to published/<slug>/manifest.json. Its JSON Schema is exported to the
site (`uv run enviro schema`), which generates TypeScript types from it — so if this shape
changes, the site's type-check fails instead of silently rendering nonsense.

Bump SCHEMA_VERSION on any breaking change.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

SCHEMA_VERSION: Literal[1] = 1


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceRecord(_Model):
    id: str
    name: str
    publisher: str
    url: str
    homepage: str
    licence: str
    citation: str
    retrieved_at: datetime
    sha256: str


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
    id: str
    title: str
    subtitle: str | None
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
    schema_version: Literal[1]
    slug: str
    title: str
    summary: str
    generated_at: datetime
    sources: list[SourceRecord]
    datasets: list[DatasetRecord]
    charts: list[ChartRecord]
    key_figures: list[KeyFigureRecord]
