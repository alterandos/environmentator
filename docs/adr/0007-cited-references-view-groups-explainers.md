# 0007: Cited references, chart view groups and explainers (contract v2)

Date: 2026-12-09 · Status: Accepted

## Context
The CO₂ investigations needed three things the pilot didn't:
1. Numbers from papers (volcanic CO₂, unit conversions) with no dataset to download, cited as
   carefully as datasets.
2. One figure shown several ways (800k years, 2,000 years, log scale), with zoom.
3. Short explanations of basic ideas (ppm, ice cores, log scales) for general readers, shown
   in context without cluttering the article.

## Decision
- **`Reference`** (in `enviro.sources`) sits beside `Source`. It has the same citation fields,
  no download, and a `note` stating exactly which values are used. `Dataset.sources` accepts
  either. In the manifest, `SourceRecord.kind` is `"dataset"` or `"literature"`. Retrieval
  fields are optional because only datasets have them.
- **View groups.** `ChartSpec.group` and `view_label` put several charts into one figure.
  `<Figure chart="slug/group">` renders them as tabs, and each view keeps its own PNG for
  Substack. `ChartSpec.zoomable` asks the site to add scroll and drag zoom. The zoom parameter
  is injected client-side (`VegaChart.withZoom`) into the first layer only. Altair can't add it
  to a layered chart without duplicating signals, and static images don't need it.
- **Explainers** are a content collection (`site/src/content/explainers/*.md`, each with a
  ≤320-character `summary`). `<Explain id="…">term</Explain>` shows the summary in a hover or
  focus card that links to the full page at `/explainers/<id>/`. `<GoDeeper article="…">`
  links an article to its advanced companion.
- A **glossary** (`src/content/glossary.yaml`, `<Term>`) sits below explainers for simple terms
  that need a sentence or two, not a page. Added 2026-12-09.
- `SCHEMA_VERSION` goes from 1 to 2.

## Consequences
- Every quoted literature value is traceable in the manifest, with the same rigour as data.
- Explainers are written once and reused across articles.
- Inline components in MDX must sit mid-line (see CONVENTIONS § Writing). Prettier is
  therefore not run on MDX or on the inline components.
