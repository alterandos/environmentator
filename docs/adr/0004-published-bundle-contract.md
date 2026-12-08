# 0004: The published bundle is the contract; commit it, not raw data

Date: 2026-12-08 · Status: Accepted

## Context
The site must not depend on running Python, and readers must be able to trace every number to a
source.

## Decision
- Each investigation publishes to `published/<slug>/`: `manifest.json` (Pydantic `Manifest`),
  tidy CSVs, Vega-Lite specs, PNG and SVG. This folder is committed.
- `Manifest`'s JSON Schema is exported to the site, which generates TypeScript types from it.
- Raw downloads go to `data/raw/` (gitignored), with a `.meta.json` per file recording the URL,
  retrieval time and SHA-256. Retrieval info is copied into the manifest.
- The manifest has a `schema_version`. Breaking changes bump it.

## Consequences
- Data updates show up as reviewable diffs.
- Repo size grows with PNGs. Acceptable at this scale; revisit (e.g. Git LFS) if it hurts.
- Licences must permit redistributing derived data. Checked when adding a source.
