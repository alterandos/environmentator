"""In-memory outputs an investigation produces, before publishing."""

from dataclasses import dataclass, field

import pandera.polars as pa
import polars as pl
from altair.typing import ChartType

from enviro.sources import Citable


@dataclass(frozen=True)
class Dataset:
    """A tidy, validated table we publish. `schema` is enforced before anything is written."""

    id: str
    title: str
    description: str
    frame: pl.DataFrame
    sources: list[Citable]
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
    prefix: str = ""  # e.g. "$": Python format specs can't add a currency sign

    @property
    def display(self) -> str:
        sep = "" if not self.unit or self.unit[0] in "%°×‰" else " "
        return f"{self.prefix}{format(self.value, self.fmt)}{sep}{self.unit}"


@dataclass(frozen=True)
class ChartSpec:
    """A chart, defined once, rendered interactively on the site and as PNG/SVG for Substack.

    Leave title/subtitle OFF the Altair chart itself: the site renders them as HTML, and the
    static export adds them (plus a source credit) automatically.

    Alternative views of one figure (e.g. different time spans) share a `group` id and each set a
    short `view_label`; the site shows them as tabs. `zoomable` charts get x-axis scroll-zoom and
    drag-to-pan on the site (added at render time; the static export is unaffected).
    """

    id: str
    title: str
    alt_text: str
    chart: ChartType
    datasets: list[Dataset]
    subtitle: str | None = None
    group: str | None = None
    view_label: str | None = None
    zoomable: bool = False

    @property
    def sources(self) -> list[Citable]:
        seen: dict[str, Citable] = {}
        for ds in self.datasets:
            for src in ds.sources:
                seen.setdefault(src.id, src)
        return list(seen.values())
