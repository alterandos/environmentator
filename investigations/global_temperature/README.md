# Did global warming stop in 1998?

**Status:** pilot investigation (also the end-to-end example for the pipeline).

## Question
1998 was an exceptionally hot year (a strong El Niño). A popular argument picked it as a starting
point to claim warming had paused. Does the full record support that?

## Source
NASA GISS GISTEMP v4, global land–ocean annual mean (`J-D` column), °C anomaly vs 1951–1980.
Public domain. See `enviro.catalogue.GISTEMP_GLOBAL`.

## Method
- Keep complete calendar years only (the current year is partial and shown as `***`).
- Compare each year after 1998 with 1998's anomaly; rank all years; find the start of the
  unbroken run of years warmer than 1998.
- Ordinary least-squares trend from 1999 to the latest complete year.

## Findings (computed; see `published/global-temperature/manifest.json`)
- 1998 now ranks 21st warmest. Every year since 2012 has been warmer.
- 20 of the 27 complete years after 1998 were warmer than 1998.
- Trend since 1999: about +0.27 °C per decade.

## Caveats
- An OLS trend over ~27 noisy years has meaningful uncertainty. A future version should report
  a confidence interval (with autocorrelation-adjusted errors) and compare with the long-run
  trend.
- One dataset only. Cross-checking with HadCRUT5, Berkeley Earth and ERA5 would strengthen the
  piece. They agree closely, but the article should show that, not assert it.

## Open questions

Objections raised in the article's question boxes that deserve a fuller answer of their own
(see `docs/STYLE.md § Fair questions`).

- **Wasn't there a real slowdown in the 2000s?** The surface-warming slowdown of roughly
  1998–2012, what caused it, and ocean heat content over the same period.
