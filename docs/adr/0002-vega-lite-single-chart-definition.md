# 0002: Vega-Lite (via Altair) as the single chart definition

Date: 2026-12-08 · Status: Accepted

## Context
Every chart is needed twice: interactive on the website, static on Substack (which can't embed
interactive charts). Defining charts separately in Python and JS would duplicate work and let
the two drift apart.

## Decision
Charts are written once in Python with Altair, producing Vega-Lite specs with the house theme
embedded. vl-convert renders PNG/SVG (with title and source credit added) for Substack.
vega-embed renders the same spec interactively on the site.

## Alternatives considered
- Observable Plot/D3 in JS plus matplotlib in Python: two definitions per chart, two themes.
- Observable Framework: elegant, but less flexible as a general site.
- Plotly: heavier output and less control over typography and the minimal style.

## Consequences
- Charts are limited to what Vega-Lite can express. Bespoke visuals (maps with custom
  projections, scrollytelling) may need a hand-written component later. That's acceptable as an
  exception, recorded in its own ADR.
- The vega runtime (~800 KB) loads on pages that have a chart, only when the chart scrolls into
  view.
- Small datasets are inlined into specs. Large ones will need URL-referenced data (future ADR).
