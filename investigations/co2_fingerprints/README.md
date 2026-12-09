# How we know the extra CO₂ is from fossil fuels

**Status:** published. This is the advanced companion to `co2_rise`. Article:
`site/src/content/articles/how-we-know-its-fossil-fuels.mdx`.

## Question
`co2_rise` shows CO₂ is rising and that nature is absorbing CO₂, not adding it. Which
independent measurements point specifically to fossil fuels as the source?

## Sources
All are in `enviro.catalogue`.
- `SCRIPPS_C13_MLO`: δ¹³C of CO₂ at Mauna Loa, monthly flask (Scripps). The NOAA δ¹³C record
  ends in 2014, so Scripps is used.
- `SCRIPPS_O2_ALT`, `SCRIPPS_O2_CGO`: O₂/N₂ ratio at Alert (Canada) and Cape Grim (Australia).
- `NOAA_INSITU_BRW`, `NOAA_INSITU_SPO`: CO₂ at Utqiaġvik and the South Pole.
- `OWID_CO2`: fossil emissions (Global Carbon Budget via OWID).
- `HOT_SURFACE_CO2`: Hawaii Ocean Time-series surface carbonate system, Station ALOHA.

## Method
- **Isotopes.** Plot Scripps δ¹³C with the seasonal cycle removed (measured months only). Fit an
  OLS slope per decade.
- **Oxygen.** Use the seasonally adjusted O₂/N₂ (per meg) at both stations. The OLS slope at
  Alert is converted to ppm O₂ at 4.8 per meg per ppm.
- **North–south gap.** Take annual means (complete years only) of Utqiaġvik minus South Pole,
  then compute the Pearson correlation with that year's global fossil emissions.
- **Ocean pH.** Use calculated in-situ pH from HOT cruises and fit an OLS slope per decade.

## Findings (computed; see `published/co2-fingerprints/manifest.json`)
- δ¹³C is falling by about 0.26‰ per decade. The added carbon is isotopically light, as both
  fossil fuels and plants are.
- Oxygen is falling by about 22 per meg a year (≈4.6 ppm). That is the signature of combustion,
  and it rules out volcanoes and the ocean as the source, since neither consumes O₂.
- The Arctic–South Pole gap tracks fossil emissions (r = 0.89). Most fossil burning happens in
  the north.
- Surface ocean pH near Hawaii is falling about 0.019 per decade. The ocean is taking up CO₂,
  not releasing it.

## Caveats
- **δ¹³C alone** can't separate fossil fuels from deforestation, since both are plant-derived
  and light. Ocean or volcanic CO₂ would push δ¹³C *up*. The oxygen and north–south lines
  narrow it to fossil fuels.
- **Correlation and shared trends.** Both the gap and emissions grow over time, so part of
  r = 0.89 is a shared trend. The physical argument (sources are mostly northern, and the gap
  scales with them) does more work than the r value. The article presents it that way.
- **Oxygen conversion.** The 4.8 per meg/ppm factor is approximate, and the O₂ decline is
  larger than CO₂'s rise because burning uses more O₂ than it releases as CO₂ and the ocean
  absorbs CO₂ but not O₂. The article doesn't compare the two, or claim the decline matches a
  predicted rate. That would need a fuel-mix oxidative-ratio calculation (a future addition).
- **Hand-typed context in the article:** "about 90% of fossil fuel is burned in the north" and
  "about a year to mix across the equator" are not yet `Reference`s. Add them before
  publishing widely.
- **One ocean site.** HOT is a single open-ocean station. Other time series (BATS, ESTOC) agree,
  but this piece doesn't show them.
