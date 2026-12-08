"""`uv run enviro <command>` — the single entry point for running anything."""

import importlib
import json
from typing import Annotated

import typer

from enviro import design, paths
from enviro.contract import Manifest
from enviro.investigation import Investigation

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _available() -> list[str]:
    return sorted(
        p.parent.name for p in paths.INVESTIGATIONS.glob("*/pipeline.py") if p.parent.name[0] != "_"
    )


def _load(name: str) -> Investigation:
    module = importlib.import_module(f"investigations.{name.replace('-', '_')}.pipeline")
    inv = getattr(module, "INVESTIGATION", None)
    if not isinstance(inv, Investigation):
        msg = f"{module.__name__} must define INVESTIGATION = <Investigation subclass>()"
        raise typer.BadParameter(msg)
    return inv


@app.command("list")
def list_() -> None:
    """List investigations."""
    for name in _available():
        typer.echo(name.replace("_", "-"))


@app.command()
def run(
    names: Annotated[list[str] | None, typer.Argument(help="Investigation slugs.")] = None,
    all_: Annotated[bool, typer.Option("--all", help="Run every investigation.")] = False,
    refresh: Annotated[bool, typer.Option(help="Re-download sources.")] = False,
) -> None:
    """Fetch, analyse, chart and publish investigations."""
    targets = _available() if all_ else (names or [])
    if not targets:
        raise typer.BadParameter("Name at least one investigation, or pass --all.")
    for name in targets:
        manifest = _load(name).run(refresh=refresh)
        typer.echo(
            f"ok  {manifest.slug}: {len(manifest.datasets)} datasets, {len(manifest.charts)} charts"
        )


@app.command()
def tokens() -> None:
    """Regenerate site CSS custom properties from design/tokens.json."""
    design.write_site_css()
    typer.echo(f"ok  wrote {paths.SITE_TOKENS_CSS.relative_to(paths.ROOT)}")


@app.command()
def schema() -> None:
    """Export the publishing contract's JSON Schema for the site's TypeScript types."""
    paths.CONTRACT_SCHEMA.parent.mkdir(parents=True, exist_ok=True)
    paths.CONTRACT_SCHEMA.write_text(
        json.dumps(Manifest.model_json_schema(mode="serialization"), indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    typer.echo(f"ok  wrote {paths.CONTRACT_SCHEMA.relative_to(paths.ROOT)}")


@app.command()
def generate() -> None:
    """Regenerate every derived artefact the site depends on (tokens + schema)."""
    tokens()
    schema()
