"""Typed access to design/tokens.json and design/brand.json, plus the CSS generator."""

import re
from functools import cache
from typing import Any

from pydantic import BaseModel

from enviro import paths


class Brand(BaseModel):
    name: str
    tagline: str
    url: str
    substack_url: str


class Tokens(BaseModel):
    color: dict[str, str]
    chart: dict[str, Any]
    font: dict[str, str]
    font_size: dict[str, int]
    space: dict[str, int]
    layout: dict[str, int]
    radius: dict[str, int]

    @property
    def categorical(self) -> list[str]:
        return list(self.chart["categorical"])


@cache
def tokens() -> Tokens:
    return Tokens.model_validate_json(paths.TOKENS_FILE.read_text(encoding="utf-8"))


@cache
def brand() -> Brand:
    return Brand.model_validate_json(paths.BRAND_FILE.read_text(encoding="utf-8"))


def _css_name(*parts: str) -> str:
    return "--" + "-".join(re.sub(r"_", "-", p) for p in parts)


def to_css(t: Tokens) -> str:
    """Flatten tokens into CSS custom properties. Px for numeric sizes."""
    lines: list[str] = []

    def emit(prefix: tuple[str, ...], value: Any) -> None:
        if isinstance(value, dict):
            for key, sub in value.items():
                emit((*prefix, key), sub)
        elif isinstance(value, list):
            for i, sub in enumerate(value, start=1):
                emit((*prefix, str(i)), sub)
        elif isinstance(value, int | float) and prefix[0] in {
            "font_size",
            "space",
            "layout",
            "radius",
        }:
            lines.append(f"  {_css_name(*prefix)}: {value}px;")
        else:
            lines.append(f"  {_css_name(*prefix)}: {value};")

    for group, values in t.model_dump().items():
        emit((group,), values)

    header = "/* GENERATED from design/tokens.json by `uv run enviro tokens`. Do not edit. */"
    return f"{header}\n:root {{\n" + "\n".join(lines) + "\n}\n"


def write_site_css() -> None:
    paths.SITE_TOKENS_CSS.parent.mkdir(parents=True, exist_ok=True)
    paths.SITE_TOKENS_CSS.write_text(to_css(tokens()), encoding="utf-8", newline="\n")
