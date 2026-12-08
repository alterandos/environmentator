# 0005: Astro + MDX + React islands for the site

Date: 2026-12-08 · Status: Accepted

## Context
The site is content-first (articles), needs good SEO and speed, and needs interactivity only
for charts.

## Decision
Astro (static output) with MDX articles in a typed content collection and React only for the
chart island. Version pinned to **Astro 6**: Astro 7 requires Node ≥ 22.23.4 and the
development machine has 22.18. Upgrade to 7 when Node is upgraded.

## Consequences
- Pages ship no JS unless they contain a chart.
- Articles compose a small set of components (`Figure`, `Num`, `StatRow`, `Myth`), so every
  article shares the same structure and look.
- Hosting can be any static host.
