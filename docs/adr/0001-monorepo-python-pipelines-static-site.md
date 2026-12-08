# 0001: Monorepo with Python pipelines feeding a static site

Date: 2026-12-08 · Status: Accepted

## Context
The work is data analysis (Python's strength) whose results are published as articles with charts
on a website and Substack. Analysis and presentation change together.

## Decision
One repository: `packages/enviro` (shared Python library), `investigations/*` (one question
each), `published/` (outputs), `site/` (Astro), `design/` (tokens and brand). Python is managed
as a uv workspace and the site with pnpm.

## Consequences
- A pipeline change and its effect on articles land in one commit and one review.
- Two toolchains (uv, pnpm) live in one repo. CI runs both.
- Substack is a downstream consumer (images + links), not a system we integrate with via API.
