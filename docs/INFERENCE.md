# Which days do we represent?

Study 08 · Civil Day Atlas 0.8.0 · 14 December 2026

[Interactive dashboard](../release/Inference.html) · [Research tables](../release/inference/Tables.html) · [LaTeX](../release/inference/Tables.tex) · [Methods](INFERENCE-DATA.md) · [Data and code](../replication/inference.sql) · [Source notice](../inference/NOTICE.md)

## Finding

At a fixed set of catalogue coordinates, changing the time zone edition switches the wet-day classification on an estimated **1.196%** of eligible dates. The approximate 95% design interval is **0.906% to 1.485%**. The study counts a day as wet when precipitation reaches 1 mm. A switch can go in either direction.

The denominator matters. We studied 66,995 specific dates for which an earlier calendar and the reference assign different UTC hours. The estimate applies to one fixed coordinate per represented time zone identifier and to these affected dates. It does not measure the share of wet days worldwide, the probability that an arbitrary date is affected, or the fraction of people exposed.

Weather data by [Open-Meteo.com](https://open-meteo.com/), ERA5. Site metadata from [Meteostat](https://meteostat.net/). [Credits and modifications](../inference/NOTICE.md).

| Outcome | Observed events / 16,492 | Sample % | Weighted % | Approximate 95% interval, % | Rescaled bootstrap, % |
|---|---:|---:|---:|---:|---:|
| Wet-day switch | 195 | 1.182 | 1.196 | 0.906–1.485 | 0.915–1.498 |
| Any change to rain total | 3,969 | 24.066 | 22.894 | 18.717–27.071 | 18.815–27.102 |
| Change to day length | 198 | 1.201 | 1.187 | 1.052–1.323 | 1.053–1.326 |

In the observed sample, 92 dates crossed into the wet class and 103 left it. The 195 switches occurred in 61 of 117 sampled zone-years. The individual cases are in [switches.csv](../release/inference/switches.csv). The unweighted counts should not be extrapolated directly.

## Where the sample comes from

The [long archive](DEPTH.md) compares the last edition labelled two years before each year in 2002–2019 with IANA 2026f. Its annual matching rule also requires the later edition. Of 2,460,129 eligible zone-dates across 6,736 zone-years, 77,764 have a different UTC window. We remove 439 year edges, two skipped dates and 3,934 fractional-hour dates, leaving 73,389. Another 6,394 have no matching identifier in the coordinate catalogue. The 66,995 remaining dates span 121 identifiers and 484 zone-years.

We split the frame by identifier prefix and period. All 17 nonempty strata contribute sampled units. We drew 117 zone-years covering 73 distinct identifiers, including Antarctic, Asian, African, American, European and oceanic locations. No selected unit required replacement. The frame is global in geographical spread. Coverage is uneven by construction. Prefixes such as America and Indian follow IANA naming, so they should not be treated as national or continental classifications.

The earlier [study 07](PHYSICAL.md) deliberately sought exposed cases. The Africa prefix contributed 2,305 of 4,587 whole-hour dates (50.25%) in that analysis. It contributes 5,152 of 66,995 dates (7.69%) in the new frame. The Asia prefix contributes 195 and 24,756 respectively. The [coverage table](../release/inference/scope.csv) retains all prefixes, including those with no eligible dates. The two designs use different locations and may overlap in time. Their difference cannot identify a trend or isolate selection bias.

## Sensitivity to the denominator

The design expands event counts by inverse sampling probabilities and divides by the known number of eligible dates. Using the similarly expanded sample size instead gives a ratio estimate of 1.152% for wet switches and 22.055% for any rain change. Changing the denominator matters more for the latter outcome. The designated estimator was specified before the new weather retrieval. The [design](../inference/design.md) is a local record, without external preregistration.

## Why group the days?

A shift in the start of one local date can also move the end of its neighbour. In 16,342 available adjacent date pairs within sampled zone-years, 2,692 pairs changed both precipitation totals. In 2,114 of those pairs the changes ran in opposite directions. The analogous seven-day counts were 1,620 and 778. Different lags retain different pairs. These descriptive counts do not establish a causal effect of the lag.

The survey treats each sampled zone-year as a unit. A separate experiment on study 07 holds the two weather products together during resampling. In the linked sample the POWER minus ERA5 wet-switch rate difference is zero percentage points. Resampling ten whole locations gives a central 95% range of −0.411 to +0.618 percentage points. For any rain change the gap is 15.214 points, with a location range of 7.566 to 28.169. Resampling seven-day blocks narrows that latter range to 12.735–17.751 points. At 3,000 km only four connected groups remain in the linked cohort. Treat the [block ranges](../release/inference/sensitivity.csv) as sensitivity diagnostics for the original purposive samples.

## A check against a known value

Calendar durations are observable across the entire matched frame. Exactly 861 of 66,995 dates (1.285%) changed duration. The selected sample estimates 1.187%. Across 4,999 additional draws from the known frame, the mean estimate was 1.286% and 4,727 approximate 95% intervals contained the known value (94.56%). This control checks the sampling procedure for one outcome. It cannot validate the rainfall model or guarantee the same coverage for sparse wet-day switches.

## Limitations

Some strata have few sampled units. In two non-census strata the sample contains zero wet switches, yielding zero estimated variance contributions despite possible unseen events. The analytical and rescaled bootstrap intervals both inherit that limitation. Neither interval includes changes in station assignment, grid resolution, measurement error, alternative thresholds, future reanalysis revisions or uncertainty about actual clock use. The time zone edition comparison is counterfactual. No meteorological observation has been altered at its source.

One catalogue coordinate stands for each identifier. It has no population, catchment or land-area weight. Locations with unmatched historical zone names and dates affected by fractional hours require separate designs. The choice to keep exact matches and whole hours improves auditability while narrowing the target. Study 07 retains the fractional-hour bounds.

[Reproduce the tables](../replication/inference.sql) · [Recorded output](../checks/inference-claims.txt) · [All data terms](RIGHTS.md)
