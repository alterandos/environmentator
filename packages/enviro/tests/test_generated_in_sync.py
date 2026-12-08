"""Generated files are committed; these tests fail if someone edits a source but forgets to
regenerate (fix: `uv run enviro generate`)."""

import json

from enviro import design, paths
from enviro.contract import Manifest


def test_site_css_matches_tokens() -> None:
    assert paths.SITE_TOKENS_CSS.read_text(encoding="utf-8") == design.to_css(design.tokens())


def test_contract_schema_matches_model() -> None:
    on_disk = json.loads(paths.CONTRACT_SCHEMA.read_text(encoding="utf-8"))
    assert on_disk == Manifest.model_json_schema(mode="serialization")
