# CLAUDE.md

Instructions for AI agents working in this repo. **All code here is written by AI**; the owner
directs, reviews and writes the articles. These rules exist so every session produces code that
looks like it came from one careful author. Read `docs/ARCHITECTURE.md` once per session if you
are touching more than one layer.

## What this project is

Data journalism on environmental (and adjacent) questions, for regular readers. Python does the
analysis; the output is published to a website (Astro) and Substack (static images). Credibility
is the product: every number must trace to a source.

## Commands

```bash
uv sync                               # install Python deps
uv run enviro list                    # list investigations
uv run enviro run <slug> [--refresh]  # fetch → analyse → chart → publish to published/<slug>/
uv run enviro run --all
uv run enviro generate                # regenerate site CSS tokens + contract schema
uv run ruff check --fix . && uv run ruff format .
uv run pyright
uv run pytest
uv run marimo edit investigations/<name>/explore.py

cd site
pnpm install
pnpm dev                              # http://localhost:4321
pnpm check                            # generate TS types from the contract + astro check
pnpm lint && pnpm format
pnpm build
```


## Golden rules

1. **Never duplicate a fact.** Each of these lives in exactly one place:
   - colours, fonts, sizes, spacing → `design/tokens.json`
   - publication name, URLs → `design/brand.json`
   - a data source's URL, licence, citation → `packages/enviro/src/enviro/catalogue.py`
   - the Python→site data shape → `packages/enviro/src/enviro/contract.py`
   - a number quoted in an article → a `KeyFigure` in the investigation (use `<Num of=…>`)
   - a value taken from a paper → a `Reference` in `catalogue.py`
   - an explanation of a basic concept → `site/src/content/explainers/` (use `<Explain id=…>`)
   - a one- or two-sentence definition of a simple term → `site/src/content/glossary.yaml` (use `<Term id=…>`)
   - filesystem paths → `packages/enviro/src/enviro/paths.py`
2. **Generated files are never hand-edited.** `site/src/styles/tokens.generated.css` and
   `site/src/lib/contract/manifest.schema.json` come from `uv run enviro generate`; tests fail if
   they drift. `manifest.generated.ts` comes from `pnpm gen:types`.
3. **The site reads pipeline output only through `site/src/lib/published.ts`.**
4. **Run the checks before saying you're done**: ruff, pyright, pytest, and `pnpm check` if the
   site changed. Report failures honestly.
5. **Honesty over narrative.** If the data doesn't support a headline, change the headline. Chart
   titles and key figures are computed from data, never typed in. Flag caveats in the
   investigation README.

## Adding an investigation

1. `investigations/<snake_name>/` with `__init__.py`, `pipeline.py`, `test_pipeline.py`,
   `README.md` (question, sources, method, findings, caveats), optional `explore.py` (marimo).
2. New sources go in `catalogue.py` first. Check the licence allows republishing derived data.
3. `pipeline.py` subclasses `enviro.Investigation` and ends with `INVESTIGATION = MyClass()`.
   Stages: `sources()` → `analyse()` (all data science; return validated `Dataset`s with a
   pandera schema) → `charts()` (presentation only) → `key_figures()`. Never override `run()`.
4. Keep analysis logic in small pure functions at module level so tests can hit them without
   the network. Tests never fetch.
5. `uv run enviro run <slug>`, look at the PNG in `published/<slug>/charts/`, then commit the
   updated `published/` folder.

## Charts

Read `docs/CONVENTIONS.md § Charts` before writing one. In short: build with the helpers in
`enviro.charts` (extend them rather than hand-rolling encodings); leave titles off the Altair
chart (`ChartSpec` carries them); one y-axis only; 2px lines; tooltips on data marks; label
selectively; text in ink colours, never series colours; categorical colours in token order. After
generating, **open the PNG and look at it** for collisions and clipping.

## Articles

**Read `docs/STYLE.md` before writing or editing any article, explainer or glossary entry.** No
verdicts, no condescension; lay out the evidence and answer the obvious objections.

MDX in `site/src/content/articles/`. Use `<Figure chart="slug/id-or-group" />`,
`<Num of="slug/id" />`, `<Explain id="…">term</Explain>`, `<Term id="…">term</Term>`, `<StatRow of={[…]} />`,
`<Claim text="…">…</Claim>`, `<Question ask="…" article="…">…</Question>`, `<GoDeeper article="…" />`. **Never start a line
with `<Num>`, `<Explain>` or `<Term>`**: MDX splits the paragraph there. Prettier doesn't touch MDX. New article components go in
`site/src/components/` and get exported from `components/mdx.ts`.

## Decisions

Architecture decisions are recorded in `docs/adr/`. Changing one of them means writing a new ADR
that supersedes it, not silently diverging.
