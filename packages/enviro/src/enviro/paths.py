"""Every filesystem location the project uses. Never build these paths elsewhere."""

from pathlib import Path


def _find_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "design" / "tokens.json").exists():
            return parent
    msg = "Could not locate repo root (no design/tokens.json above this file)."
    raise RuntimeError(msg)


ROOT = _find_root()
DESIGN = ROOT / "design"
TOKENS_FILE = DESIGN / "tokens.json"
BRAND_FILE = DESIGN / "brand.json"
RAW_DATA = ROOT / "data" / "raw"
PUBLISHED = ROOT / "published"
INVESTIGATIONS = ROOT / "investigations"
SITE = ROOT / "site"
SITE_TOKENS_CSS = SITE / "src" / "styles" / "tokens.generated.css"
CONTRACT_SCHEMA = SITE / "src" / "lib" / "contract" / "manifest.schema.json"
