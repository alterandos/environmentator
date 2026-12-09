# Conventions

Enforced by tooling where possible (ruff, pyright, ESLint, Prettier, tests). The rest is here.

## General

- **One home per fact.** See the golden rules in `CLAUDE.md`. If you're about to type a colour,
  URL, publisher name or headline number in a second place, stop and import it instead.
- **Extend, don't fork.** Missing chart layer → add it to `enviro.charts`. Missing article
  component → add it to `site/src/components` and export it from `mdx.ts`.
- Names: Python `snake_case`; investigation folders `snake_case`, slugs `kebab-case` (derived
  automatically); dataset, chart and figure ids `kebab-case`; TypeScript `camelCase`, components
  `PascalCase`.
- Small pure functions over clever classes. The `Investigation` base class is the one deliberate
  template; don't add more inheritance without an ADR.
- Comments explain *why*. Module docstrings say what the module is for and what it must not do.

## Python

- Polars, not pandas. Lazy frames for anything big.
- Every published `Dataset` has a pandera `DataFrameModel` schema with plausible-range checks.
  Validation runs before anything is written.
- Tidy data: one row per observation, explicit units in column names (`anomaly_c`, `co2_ppm`,
  `spend_gbp`).
- Tests never touch the network. Test analysis functions with small inline fixtures.
- Type hints on everything. pyright runs in standard mode (Altair's typing is too literal for
  strict).

## Data and sources

- Add sources to `catalogue.py` with an accurate licence and the publisher's requested citation.
- Raw data is cached in `data/raw/` (gitignored). Never commit it. Never edit it by hand: fix
  problems in code so they're reproducible.
- Prefer primary sources (agencies, peer-reviewed datasets) over aggregators.
- Record methodological choices and caveats in the investigation README as you make them.
- A value taken from a paper (not downloaded) is a `Reference` in `catalogue.py`. Its `note`
  says exactly which numbers are used. Put it in the `sources` of the `Dataset` that uses it.
- Parsing a format used by more than one source goes in `enviro/readers.py` (tested in
  `tests/test_readers.py`). Parsing specific to one investigation stays in its `analysis.py`.

## Charts

Based on the dataviz method this project adopted. Colour comes last.

1. **Pick the form for the data's job**: change over time → line; comparison → bars; part of
   whole → stacked bar (rarely pie); a single headline → a `KeyFigure`, not a chart.
2. **One y-axis. Never dual axes.** Different units → two charts or index to a common base.
3. **Colour by job:** identity → categorical tokens *in order* (never cycled, max 8; fold the
   rest into "Other"); magnitude → the sequential ramp; above/below a midpoint → diverging; a
   single story element → `chart.highlight` with everything else in `chart.context` grey.
4. **Marks:** 2px lines, ≥8px points with a surface-colour ring, bars ≤24px with a 4px rounded
   end. Gridlines are faint hairlines.
5. **Labels:** label selectively (endpoints, the point the story is about), never every point.
   Label text uses ink colours, never the series colour. One series → no legend. Two or more →
   legend, plus direct labels when there are four or fewer.
6. **Interaction:** every data mark gets a tooltip. The site adds a data table under every
   figure automatically.
7. **Titles state the finding** ("Every year since 2012 has been hotter than 1998"), not the
   topic ("Global temperature"). Compute any number in a title from the data.
8. **Several views of one figure** (e.g. linear vs log time): give each `ChartSpec` the same
   `group` plus a `view_label`, and the site shows them as tabs. Set `zoomable=True` on long
   time series (the site adds zoom and a "Reset view" button). Don't add Vega selection params
   yourself, because the site injects zoom.
   For a very long past plus a short recent period, use `split_axis()` (two linear sections
   with a marked break), not a log time axis: readers misjudge rates on log time.
9. **Event markers** (eruptions, policy dates): `event_markers()`, in `chart.context` grey,
   labelled in ink, given the same `XAxis` as the data. They are context, not data.
   Comparisons of yearly amounts compare like with like: averages on both sides (state the
   period), never one year against a long-term average.
10. **Look at the PNG** after every change. The checks above don't catch collisions.
11. Changing chart colours in `tokens.json` means re-validating them for colour-vision deficiency
   (dataviz skill's `validate_palette.js`).

## Site

- No raw colours or pixel sizes in CSS; use the token custom properties. If a value is missing,
  add a token.
- Pages ship no JavaScript unless they contain a chart. Charts hydrate with `client:visible`.
- Components get data by reference strings (`"slug/id"`) through `lib/published.ts`. They never
  import from `../published` directly.
- Accessibility: every chart has `alt_text` (written in the pipeline), a data table, and a static
  image fallback.

## Writing (articles)

- Audience: curious non-specialists. Plain words, short sentences, explain units.
- Lead with the answer, then the evidence, then the caveats.
- When refuting a claim, state it fairly in its strongest form first.
- Every factual number comes from `<Num>` or a figure. No hand-typed statistics.
- A term a general reader may not know gets a hover card the first time it appears. Two tiers:
  - **Glossary term** (`<Term id="…">`, `src/content/glossary.yaml`): a simple thing that one or
    two sentences settle (a place, a name, an everyday science word: Mauna Loa, ice age, El Niño).
    No page of its own; all are listed on `/glossary/`.
  - **Explainer** (`<Explain id="…">`, `src/content/explainers/`): a concept that needs a proper
    explanation (isotopes, the carbon cycle, ppm). Its own page; the card is the `summary`.
  If a glossary definition needs a third sentence, it's an explainer.
- Write for adults. Plain words, not childish ones ("rises and falls", not "zig-zags"), and no
  smug or promotional phrasing ("here's the clincher", "settles it", "rounding error"). Let the
  evidence carry the argument.
- Main articles stay simple. Detailed evidence goes in a companion article, linked with
  `<GoDeeper article="…" />`.
- **Inline components (`<Num>`, `<Explain>`, `<Term>`) never start a line.** MDX treats a line-initial
  component as a block and splits the paragraph. MDX files and the inline components are in
  `site/.prettierignore`, because Prettier reflows them into exactly that shape.

## Git

- Small commits, imperative subject lines ("Add GISTEMP source").
- Commit `published/` changes together with the pipeline change that caused them.
