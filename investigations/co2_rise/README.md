# Is CO₂ rising, and is it because of us?

**Status:** published. Article: `site/src/content/articles/is-co2-rising-and-is-it-us.mdx`.
The advanced companion is `investigations/co2_fingerprints`.

## Question
Has atmospheric CO₂ risen since people started burning fossil fuels at scale? If so, is the
rise caused by humans, or could natural sources such as volcanoes explain it?

## Sources
All are in `enviro.catalogue`. **Datasets** (downloaded and hashed):
- `ICE_CORE_CO2_800K`: Antarctic ice-core composite (Bereiter et al. 2015, NOAA NCEI).
- `NOAA_MLO_ANNUAL`, `NOAA_MLO_MONTHLY`: Mauna Loa (NOAA GML / Scripps).
- `NOAA_INSITU_BRW/SMO/SPO`: NOAA in-situ monthly CO₂ at Utqiaġvik, American Samoa and the
  South Pole.
- `OWID_CO2`: Global Carbon Budget emissions as processed by Our World in Data (fossil plus
  land use).

**Literature** (`Reference`, cited values only):
- `GERLACH_2011_VOLCANIC_CO2`: volcanic CO₂, 0.26 Gt per year, range 0.13–0.44.
- `GCB_PPM_CONVERSION`: 1 ppm = 2.124 GtC; 1 GtC = 3.664 Gt CO₂.
- `GVP_ERUPTIONS`: eruption dates.

## Method
- **Long record.** Use ice-core values for years before the first Mauna Loa year, then Mauna Loa
  annual means. Time is shown as "years ago", counted from the year after the latest
  measurement. Three views: 800k years, the last 2,000 years, and "both side by side": one axis
  in two linear sections, years ago before 1850 and calendar years after, with a marked gap
  where the scale changes. (A log time axis was tried and dropped: it distorts rates for lay
  readers.)
- **Natural maximum.** The highest ice-core sample dated before 1700.
- **Pre-industrial.** The mean of ice-core samples dated 1700–1799.
- **Stations.** Monthly in-situ means at four stations, with no deseasonalising, so that the
  differences in the seasonal cycle are visible. The four eruptions are marked as context.
- **Humans vs volcanoes.** Average yearly human emissions (fossil plus land use) over the latest
  ten years, compared with the long-term average yearly volcanic estimate, drawn as bars with
  the published range. Averages on both sides, so a quiet or busy volcanic year can't skew it.
- **Budget.** Each year, emissions are converted to ppm (÷ 2.124 × 3.664 Gt CO₂ per ppm) and
  compared with the measured year-on-year rise at Mauna Loa. Averages use the last 10 years
  that have both values.

## Findings (computed; see `published/co2-rise/manifest.json`)
- Mauna Loa averaged 427 ppm in 2025. The highest natural level in 800,000 years was 299 ppm,
  and the 1700s averaged 278 ppm, so CO₂ is up 54%.
- Every station shows the same rise. None of the four marked eruptions leaves a visible step.
- Human emissions (40.5 Gt a year, 2014–2023 average) are about 156× the preferred volcanic
  estimate.
- Over 2014–2023, our emissions would have added 5.2 ppm a year, but the measured rise was 2.4
  ppm. About 53% was absorbed: nature is a net *sink*, not the source.

## Caveats
- **Resolution.** Ice cores smooth over decades to centuries, depending on the site. A short
  natural spike above 299 ppm would not show up in them. A multi-century rise like today's would.
- **Volcano estimate.** The 156× ratio uses the preferred estimate. Across the published range
  it is roughly 92× to 310×. The chart shows the range, and the article says "about".
- **Land-use emissions** carry large uncertainty (roughly ±50% in the Global Carbon Budget).
  The budget would still show uptake using fossil emissions alone.
- **Year-to-year rise is noisy** (El Niño years absorb less), so the budget compares 10-year
  averages, not single years.
- **OWID lags** by a year or more. Its latest year (2023) differs from Mauna Loa's (2025), and
  the key-figure labels name each year.
- **Volcanic CO₂** is not measured globally. It is extrapolated from measured volcanoes plus
  models of undersea degassing. Large eruptions emit ~0.01–0.05 Gt, which is negligible on an
  annual scale.

## Open questions

Objections raised in the article's question boxes that deserve a fuller answer of their own
(see `docs/STYLE.md § Fair questions`). Answered briefly inline for now.

- **How reliable is the CO₂ record?** Ice cores (dating, smoothing, gas diffusion) and the
  Mauna Loa method. Currently links to the ice-cores explainer; a full article could compare
  independent cores and the Law Dome–Mauna Loa overlap with real data.
- **Isn't Mauna Loa measuring its own volcano?** How readings are flagged, with data.
