"""Data sources: one declaration per upstream dataset, fetched once and cached with provenance.

Every number we publish must trace back to a `Source`. Fetching is cached under data/raw/
(gitignored, re-fetchable); a sidecar `.meta.json` records when and what we downloaded.
"""

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, HttpUrl

from enviro import paths

_TIMEOUT = httpx.Timeout(60.0)
_HEADERS = {"User-Agent": "enviro-data-pipeline/0.1"}


class Retrieval(BaseModel):
    """What we actually downloaded — written beside the cached file."""

    url: str
    retrieved_at: datetime
    sha256: str
    bytes: int


class Source(BaseModel):
    """Declaration of an upstream dataset. Define each once, in a sources module, and reuse it."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    publisher: str
    url: HttpUrl
    homepage: HttpUrl
    licence: str
    citation: str
    filename: str

    @property
    def cache_path(self) -> Path:
        return paths.RAW_DATA / self.id / self.filename

    @property
    def meta_path(self) -> Path:
        return self.cache_path.with_suffix(self.cache_path.suffix + ".meta.json")

    def fetch(self, *, refresh: bool = False) -> Path:
        """Return the local path of this source, downloading it if not cached (or if refresh)."""
        if self.cache_path.exists() and self.meta_path.exists() and not refresh:
            return self.cache_path

        # Stream to a temporary file: some sources (e.g. the WID bulk zip) are close to 1 GB, and
        # a failed download must never leave a truncated file where a cached one is expected.
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.cache_path.with_suffix(self.cache_path.suffix + ".part")
        digest, size = hashlib.sha256(), 0
        with (
            httpx.stream(
                "GET", str(self.url), timeout=_TIMEOUT, headers=_HEADERS, follow_redirects=True
            ) as response,
            partial.open("wb") as out,
        ):
            response.raise_for_status()
            for chunk in response.iter_bytes(chunk_size=1 << 20):
                out.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        partial.replace(self.cache_path)

        retrieval = Retrieval(
            url=str(self.url),
            retrieved_at=datetime.now(UTC),
            sha256=digest.hexdigest(),
            bytes=size,
        )
        self.meta_path.write_text(
            retrieval.model_dump_json(indent=2), encoding="utf-8", newline="\n"
        )
        return self.cache_path

    def retrieval(self) -> Retrieval:
        return Retrieval.model_validate_json(self.meta_path.read_text(encoding="utf-8"))


class Reference(BaseModel):
    """A cited publication or curated database: values we take from literature, not a download.

    Use for constants and small hand-entered tables (e.g. a volcanic emission estimate, a list of
    eruption dates). Put the exact values' location in `note` (table, page, section).
    """

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    publisher: str
    homepage: HttpUrl
    citation: str
    note: str
    licence: str = "Cited values (facts, not reproduced text)"


Citable = Source | Reference
"""Anything a Dataset can cite."""
