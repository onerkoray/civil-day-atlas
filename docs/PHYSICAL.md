# Does a wet day stay wet?

Study 07 · Civil Day Atlas 0.7.0 · 14 December 2026

[Interactive reader](../release/Measures.html) · [Methods and field guide](PHYSICAL-DATA.md) · [Queries](../replication/physical.sql) · [Results](../checks/physical-claims.txt) · [Credits and modifications](../physical/NOTICE.md)

## A count can hide a change of events

On 2,616 location-dates whose local boundaries fall on whole UTC hours, changing time zone editions moved **13 dates across the 1 mm precipitation threshold in each product**. The two sets had **zero dates in common**. This is a property of the selected locations, dates, products and cutoff. It does not establish that either product measures rainfall more accurately.

For example, on 11 May 2010 at the Nouasseur coordinates (Africa/Casablanca), the ERA5 total fell from 1.1 to 0.7 mm when the calendar changed. POWER moved from 5.50 to 5.51 mm. The first series changes category and the second stays wet. Inspect both values for every affected date in [crossings.csv](../release/physical/crossings.csv).

Weather data by [Open-Meteo.com](https://open-meteo.com/) (ERA5) and [NASA Langley POWER](https://power.larc.nasa.gov/), adapted for this study. [Source notice](../physical/NOTICE.md).

| Sample, whole hours only | Dates | Changed rain totals, POWER / ERA5 | Crossed 1 mm, POWER / ERA5 | Both crossed | Changed pressure means, POWER / ERA5 |
|---|---:|---:|---:|---:|---:|
| Study 06 locations, 2010–2019 | 2,616 | 685 / 287 | 13 / 13 | 0 | 2,562 / 2,565 |
| Additional locations, 2002–2009 | 1,971 | 1,149 / 434 | 20 / 15 | 0 | 1,920 / 1,928 |

On 252 dates in the first row, both rain totals changed. They moved in opposite directions on 70 of those dates. Their mean absolute changes across all 2,616 dates were 0.0632 and 0.0618 mm respectively. Similar average magnitudes also hide disagreement about individual events.

## What the comparison holds fixed

For each product we take one hourly series at a fixed requested location and assign its values to a local date twice. We use the last IANA edition labelled two years before the study year, then 2026f. The difference is reference minus early. We keep only dates where membership in UTC changes. The later edition is a common reference. It cannot establish how clocks were actually set or which edition users installed.

The [design record](../physical/design.md) defines the two samples and the primary threshold. It is an internal record without external preregistration. The linked sample covers all 27 qualifying station-years in study 06. The extension uses 12 other locations, two per study region, deliberately choosing the most exposed year at each location during 2002–2009. The cohorts differ in geography, time and selection. Comparing their rates cannot identify a time trend.

We found 5,494 candidate dates. The main analysis sets aside 28 year boundaries and one missing civil date. Of the 5,465 remaining dates, 4,587 have aligned windows and 878 have partial hours. Both products cover all required hours. The locations come from a station catalogue. Rain, solar energy and pressure come from gridded products. They may share upstream information and use different elevations, spatial grids and reporting precision. Each comparison counts a location-date once. Adjacent dates can share boundary observations and one location can supply many dates. No global frequency, independence assumption or population confidence interval is implied.

## Which conclusions survive further checks?

**Whole-hour rain.** Ten locations per cohort contribute whole-hour dates. In an exploratory check, dropping each linked location and all its years in turn leaves equal threshold counts in four of ten runs. The difference in counts (POWER minus ERA5) ranges from −3 to +4. In the extension it ranges from +1 to +6. At 0.5 mm, the two products flag one common date in each cohort. The absence of shared events at 1 mm is threshold-specific. The [sweep](../release/physical/sweep.csv) reports all six additional cutoffs.

**Partial hours.** Allocating precipitation uniformly within each hour yields 636 changed totals for POWER and 239 for ERA5 across the 878 dates. For every one of these product-date estimates, a zero difference remains compatible with the hourly totals. Five estimated wet-day switches in the linked group and one in the extension also fail the conservative certainty check. Users who need a definitive event list should keep these dates separate.

**Solar energy.** All 5,465 dates have positive totals under both editions in both products. The difference is exactly zero even at the extremes of the within-hour allocation bounds. A follow-up check of the 28 excluded year boundaries finds one counterexample in both products. In Pacific/Apia on 31 December 2011, the two editions start the date 25 hours apart. POWER increases from 7,454.23 to 7,705.44 Wh/m² and ERA5 from 7,341 to 7,678 Wh/m². The reference skips 30 December, so that date cannot support a paired daily result. See [all year boundaries](../release/physical/year_edges.csv).

**Pressure and temperature.** On the 893 whole-hour dates that also have a complete study 06 temperature pair, 786 sampled temperature means change. The pressure mean changes on 873 dates in POWER and 878 in ERA5. Both temperature and pressure change on 769 and 773 dates respectively. The [matched analysis](../release/physical/matched.csv) keeps another 103 partial-hour dates separate. A tiny numerical difference in a sample mean can be physically negligible.

**Timestamp and precision.** Treating ERA5 interval ends as starts changes the answer to “did total precipitation change?” on 89 linked dates and 202 extension dates. It changes the wet-switch decision on 21 and 23 dates respectively. In a separate post hoc exercise, rounding POWER rain to 0.1 mm before aggregation reduces disagreements over any change from 468 to 301 and from 779 to 565. This arithmetic exercise leaves spatial and model differences unresolved.

## Reuse

Report the cohort, alignment, product, UTC convention, calendar editions and inclusion rule alongside each estimate. For event lists also report the threshold, direction and overlap by location-date. The [replication queries](../replication/physical.sql) use the [local database](../release/physical/physical.sqlite). Preserve the [attribution notice](../physical/NOTICE.md) with derived tables.
