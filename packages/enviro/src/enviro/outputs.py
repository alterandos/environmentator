"""In-memory outputs an investigation produces, before publishing."""

from dataclasses import dataclass, field

import pandera.polars as pa
import polars as pl
from altair.typing import ChartType

from enviro.sources import Source


@dataclass(frozen=True)
class Dataset:
    """A tidy, validated table we publish. `schema` is enforced before anything is written."""

    id: str
    title: str
    description: str
    frame: pl.DataFrame
    sources: list[Source]
    schema: type[pa.DataFrameModel] | None = None
    column_descriptions: dict[str, str] = field(default_factory=dict)

    def validated(self) -> "Dataset":
        if self.schema is not None:
            self.schema.validate(self.frame)
        return self


@dataclass(frozen=True)
class KeyFigure:
    """A headline number computed from data, for articles to quote (see contract.KeyFigureRecord).

    `fmt` is a Python format spec applied to `value` to produce the display string, e.g. "+.2f".
    """

    id: str
    label: str
    value: float
    unit: str
    datasets: list[Dataset]
    fmt: str = ",.1f"

    @property
    def display(self) -> str:
        sep = "" if not self.unit or self.unit[0] in "%°" else " "
        return f"{format(self.value, self.fmt)}{sep}{self.unit}"


@dataclass(frozen=True)
class ChartSpec:
    """A chart, defined once, rendered interactively on the site and as PNG/SVG for Substack.

    Leave title/subtitle OFF the Altair chart itself: the site renders them as HTML, and the
    static export adds them (plus a source credit) automatically.
    """

    id: str
    title: str
    alt_text: str
    chart: ChartType
    datasets: list[Dataset]
    subtitle: str | None = None

    @property
    def sources(self) -> list[Source]:
        seen: dict[str, Source] = {}
        for ds in self.datasets:
            for src in ds.sources:
                seen.setdefault(src.id, src)
        return list(seen.values())
