# Architecture

## Purpose

Answer environmental and environment-adjacent questions with real data, for a general audience.
Two outlets: a **website** (interactive charts, full data, methods) and **Substack** (articles
with static chart images that link back to the site). Geographic focus is global by default;
individual investigations may focus on any region.

## The shape of the system

```
                    ┌──────────────── design/ ────────────────┐
                    │ tokens.json  brand.json                 │  single source of look & identity
                    └──────┬──────────────────────┬───────────┘
                           │                      │ (enviro generate → CSS vars)
                           ▼                      ▼
 upstream data ──► investigations/*  ──►  published/<slug>/  ──►  site/ (Astro)  ──► website
   (NASA, ONS,       (Python, uses          manifest.json            reads only via
    surveys…)         packages/enviro)      data/*.csv               src/lib/published.ts
        │                                   charts/*.vl.json ──► interactive charts
        ▼                                   charts/*.png|svg ──► Substack images
   data/raw/ (cache, gitignored)
```

### Layers

| Layer | Location | Responsibility |
|---|---|---|
| Design | `design/` | Tokens (colour, type, space, chart palette) and brand. Nothing else defines these. |
| Shared library | `packages/enviro/` | Source catalogue + cached fetching with provenance; `Investigation` base class; chart theme + building blocks; publishing; the contract; CLI. |
| Investigations | `investigations/<name>/` | One question each. Pipeline, tests, README (method + caveats), optional marimo notebook. |
| Published bundle | `published/<slug>/` | The contract between Python and everything downstream. Committed to git, so the site builds without Python and data changes show up in diffs. |
| Site | `site/` | Astro static site. MDX articles compose components that pull charts, datasets and numbers from the bundle. |

### One chart definition, two outputs

Charts are written once in Python with Altair (Vega-Lite). The house theme, built from
`tokens.json`, is embedded in every spec. Publishing writes:

- `*.vl.json`: the interactive spec. The site renders it with vega-embed, sized to the
  container, and puts the title, subtitle, sources and data table in HTML around it.
- `*.png` / `*.svg`: the same chart with the title, subtitle and a source credit baked in, ready
  to drop into Substack.

### Numbers in prose come from data

Investigations emit `KeyFigure`s (for example "1998 now ranks 21st"). Articles quote them with
`<Num of="slug/id" />`, so prose can't drift from data when sources update.

### The contract

`enviro/contract.py` (Pydantic) defines `Manifest`. `enviro generate` exports it as JSON Schema,
and the site generates TypeScript types from that schema at build time. A shape change in Python
breaks the site's type-check rather than its pages.

### Provenance

Every `Source` records its publisher, licence and citation. Every fetch records a retrieval time,
URL and SHA-256 beside the cached file. Values taken from papers are `Reference`s with the same
citation fields and a note naming the values used (ADR 0007). All of it flows into the manifest
and appears under every figure.

### Figures with views, and explainers

A figure can group several charts as tabs (e.g. 800k years / 2,000 years / log scale). Long
time series are zoomable on the site. Basic concepts live once in the `explainers` content
collection and appear as hover cards in articles (ADR 0007).

## Tech stack

| Concern | Choice |
|---|---|
| Python | 3.13, uv (workspace), Polars, pandera, Pydantic, httpx, Typer |
| Charts | Altair → Vega-Lite; vl-convert for PNG/SVG; vega-embed on the site |
| Notebooks | marimo (plain `.py`, diffable) |
| Python quality | ruff (lint + format), pyright (standard), pytest |
| Site | Astro 6, MDX, React islands (charts only), TypeScript strictest |
| Site quality | astro check, ESLint (typescript-eslint strict), Prettier |
| CI | GitHub Actions: Python checks, site check and build |
| Hosting | Vercel (static build, Root Directory `site`), environmentator.vercel.app |

## Planned, not built

- **Scheduled refresh**: a GitHub Actions cron runs `enviro run --all --refresh` and opens a PR
  when published data changes.
- **Custom domain** once the name is final.
- **Dark mode**: tokens are light-only today. Adding it means dark token values plus a
  dark-validated chart palette (see the dataviz rules in CONVENTIONS).
- **Larger datasets** (e.g. household spending microdata, input–output models): may need Parquet
  in `published/` and charts that reference data by URL rather than inlining it. Decide in an ADR
  when the first one lands.

## Candidate investigations

- Climate myths series: the 1998 pause (done as the pilot), "it's the sun", "CO₂ is plant
  food", "climate always changed", "models are wrong". Sources: GISTEMP, HadCRUT, Berkeley Earth,
  NOAA Mauna Loa, PMOD/SORCE solar irradiance, CMIP archives.
- "How much of a personal footprint is junk consumption?" Household expenditure surveys (US CE,
  UK LCF, Eurostat HBS) × environmentally-extended input–output factors (EXIOBASE, USEEIO).
  Purchase-frequency behaviour from the open Amazon purchase-history dataset (Berke et al. 2024,
  *Scientific Data*).
