"""Base class every investigation subclasses. It fixes the stages so every pipeline reads the same:

    sources()  → declare upstream data           (fetched + cached by the base class)
    analyse()  → raw files → validated Datasets   (all the data science lives here)
    charts()   → Datasets → ChartSpecs            (presentation only — no analysis)
    key_figures() → Datasets → headline numbers   (optional; articles quote these)
    run()      → publish to published/<slug>/     (never override)

The slug is derived from the package name: investigations/global_temperature → global-temperature.
"""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, NamedTuple, final

from enviro.contract import Manifest
from enviro.outputs import ChartSpec, Dataset, KeyFigure
from enviro.publish import publish
from enviro.sources import Source


class Outputs(NamedTuple):
    datasets: list[Dataset]
    charts: list[ChartSpec]
    key_figures: list[KeyFigure]


class Investigation(ABC):
    title: ClassVar[str]
    summary: ClassVar[str]

    @property
    def slug(self) -> str:
        parts = type(self).__module__.split(".")
        if len(parts) < 2 or parts[0] != "investigations":  # noqa: PLR2004
            msg = f"{type(self).__name__} must live in investigations/<name>/pipeline.py"
            raise RuntimeError(msg)
        return parts[1].replace("_", "-")

    @abstractmethod
    def sources(self) -> list[Source]: ...

    @abstractmethod
    def analyse(self, raw: Mapping[str, Path]) -> list[Dataset]: ...

    @abstractmethod
    def charts(self, datasets: Mapping[str, Dataset]) -> list[ChartSpec]: ...

    def key_figures(self, datasets: Mapping[str, Dataset]) -> list[KeyFigure]:
        return []

    @final
    def build(self, *, refresh: bool = False) -> Outputs:
        """Run every stage except publishing. Tests and notebooks use this."""
        raw = {s.id: s.fetch(refresh=refresh) for s in self.sources()}
        datasets = [ds.validated() for ds in self.analyse(raw)]
        by_id = {ds.id: ds for ds in datasets}
        return Outputs(datasets, self.charts(by_id), self.key_figures(by_id))

    @final
    def run(self, *, refresh: bool = False) -> Manifest:
        out = self.build(refresh=refresh)
        return publish(
            slug=self.slug,
            title=self.title,
            summary=self.summary,
            datasets=out.datasets,
            charts=out.charts,
            key_figures=out.key_figures,
        )
