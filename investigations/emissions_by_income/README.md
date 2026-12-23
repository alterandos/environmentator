# How much more do the rich emit?

**Status:** global layer drafted. Deep dives to come (see "Next"). Article draft:
`site/src/content/articles/how-much-more-do-the-rich-emit.mdx`.

## Question
How does a person's carbon footprint change with their income, worldwide and within countries?
How much of the answer depends on contested accounting choices?

## Sources
In `enviro.catalogue`:
- `WID_ALL`: World Inequality Database bulk download, all countries. Carbon footprints by income
  group follow Chancel (2022). Variables used:
  - `lpfghg999i`: personal footprint, spending + investments (t CO₂e per person).
  - `lcfghg999i`: spending only (household consumption plus government spending on people).
  - `lifghg999i`: investments only (emissions of firms, attributed to their owners).
  - `aptinc992j`: pre-tax national income per adult, split equally between couples.
  - `npopul999i`, `xlcusp999i`, `inyixx999i`: population, PPP rate, price index.
- `CHANCEL_2022` (Reference): the paper's published 2019 shares (bottom 50% 12%, top 10% 48%) and
  its within-country share (63%). Used only as a cross-check.

## Method
1. **Country groups.** For each country and year, take WID's finest income groups (100
   percentiles, finer at the top, down to 0.001% of people). A country-year is kept only if its
   groups tile 0–100%. That leaves 170 countries, about 7.8 billion people in 2019.
2. **PPP income.** WID amounts are in constant local currency (base year 2025, where the price
   index is 1). They are divided by that year's PPP rate, giving PPP dollars at 2025 prices.
3. **World distribution.** Pool every country's groups, sort them by income, and cut by
   cumulative population. A group that straddles a cut is split by population. Group averages
   are population-weighted.
4. **Two footprint bases**, shown as tabs: spending + investments, and spending only.
5. **Within vs between.** Theil T of per-person footprints across all country groups, split into
   the between-country part (country averages) and the remainder.
6. **Growth** compares footprints at the same position in the world distribution in two years,
   in bands of 5 percentiles (single percentiles are too noisy).
7. **Emitter ranking** (for comparison only): the same pooling, sorted by footprint not income.

## Findings (computed; see `published/emissions-by-income/manifest.json`)
- People ranked by income, 2019, spending + investments: the top 10% cause about 41% of
  emissions, the top 1% about 13%, and the bottom 50% about 16%. On spending alone the figures
  are 34%, 7% and 19%.
- Footprints rise steeply at the very top: about 80 t per person for the top 1%, against about
  3 t in the middle of the world distribution. Investments make up about 61% of the top 1%'s
  footprint.
- Per dollar of income, emissions fall as income rises (about 3.1 t per $10,000 in the middle,
  1.5 t at the top 1%). The rich emit more in total because their incomes are so much larger.
- The global top 10% starts at about $61,000 of pre-tax income per adult (PPP, 2025 prices).
  Around 40–50% of people in the US, UK, Germany, France, Canada and Australia are above it,
  against 4–6% in China, India and Indonesia.
- In every country shown, the top 10% emit several times as much per person as the bottom half.
- Gaps within countries now account for most of global carbon inequality (35% in 1995, 57% in
  2019).
- Since 1995, footprints rose across most of the world distribution, fell for the upper-middle
  (about the 85th–95th percentiles) and rose again at the very top. Who is in that band changes
  over the period (more East Asians by 2019), so this is not the story of one fixed group.

## Caveats
- **WID rates these estimates "low to very low" quality.** Its metadata says so, because of poor
  data on how emissions are spread within countries. The broad pattern is robust across studies;
  individual numbers are not precise. The article says this up front.
- **The data ends in 2019.** WID's carbon series has not been extended past then.
- **A method break in 1995.** Between 1994 and 1995 several countries' group footprints jump with
  no real-world cause (e.g. US bottom 50% from 12.7 t to 14.2 t, while top 10% falls). This is
  the year WID's spending/investment split begins. All time comparisons start in 1995.
- **Income-ranked vs emitter-ranked.** The widely quoted figures (top 10% = 48%, bottom 50% = 12%)
  rank people by how much they *emit*. We rank by *income* because that is the question. Our
  emitter-ranked rebuild gives 45% and 13%, so the ranking explains most of the difference.
  The rest is probably WID data revisions since 2022 and our working from group averages. We
  don't hide the gap: a chart shows all three.
- **Our within-country share (57%) is lower than Chancel's 63%.** We treat each income group as
  equal inside, which understates within-country inequality. The direction of change is the same.
- **Investment emissions are contested.** In a footprint, every tonne is assigned to some final
  use: household spending, government spending, or investment (building factories, machines,
  housing and infrastructure). WID assigns the investment part to the people who own the
  capital, according to how much of it they own. That's a choice. The alternatives assign it to future
  consumers of what the capital produces, or spread it across everyone. The choice moves the
  top 1%'s footprint from about 31 t to about 80 t. "Spending only" simply leaves the
  investment part out, so its shares are of a smaller world total. Both are shown.
- **Price effect.** Footprints from spending models assume emissions per dollar within a category,
  so a £60k car counts as six £10k cars. That likely overstates the gap at the top in
  spending-only figures. The planned US deep dive will estimate how much.
- **Surveys miss the very top.** WID corrects for this with tax data, but the top 0.1% is still
  modelled more than measured.
- **Children** are assigned their household's position (WID's convention). Income is per adult;
  footprints are per person of all ages.
- **Taiwan** has no spending/investment split and is left out of spending-only figures.
- **WID's licence is unconfirmed.** Its terms page returned 404 (Dec 2026) and the bulk files
  carry no licence. Confirm reuse terms with WID before publishing widely.

## Next
1. US deep dive: BLS Consumer Expenditure tables by income decile × USEEIO factors. What drives the
   gradient (flights, cars, home energy, food), and a price-effect sensitivity range.
2. EU27 (Eurostat spending by quintile × EXIOBASE, cross-checked with JRC), Canada (StatCan SHS),
   UK if ONS tables allow.
3. Energy footprints by income (Oswald, Owen & Steinberger 2020).
4. Spending-based deep dives for China, India, Brazil, Japan, Indonesia, Russia, Saudi Arabia
   where survey tables are published openly.
