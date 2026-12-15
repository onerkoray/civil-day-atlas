# When a reading changes days

**Research note 04 · Civil Day Atlas v0.4.0 · 14 December 2026**

[Observation reader](../release/Weather.html) · [Data and methods](WEATHER-DATA.md) · [Queries](../replication/weather.sql) · [Results](../checks/weather-claims.txt) · [Credit and reuse](../observations/NOTICE.md)

On 17 September 1979 at Inuvik, the 2022f rules assign a reading of −1 °C to the end of the labelled date. The 2022g rules remove it and bring in a reading of +1 °C at the other boundary. Each version selects 24 nominal hourly readings. The sampled mean rises by 2/24 °C, from 0.375 to approximately 0.458 °C. The minimum rises from −1 to 0 °C. A rule flagging any **sampled** value strictly below zero would switch from yes to no. This is the only such switch in the complete hourly sample. It does not establish the occurrence of physical frost.

> **Follow-up in [study 05](COVERAGE.md)** — The Inuvik switch above is specific to the Meteostat / NOAA ISD Lite extract. The direct ECCC minima are −0.7 °C and −0.3 °C. Both remain below zero. Rounding individual readings to whole degrees restores the switch in each tested scenario.

## Question and design

How much can a daily temperature summary move when the version of the time zone database changes and the input readings stay fixed? We replay the [historical changes](REVISIONS.md) on observed, provider-labelled temperature series. The [laboratory](LAB.md) supplied bounds and controlled signals. Here the values originate in a fixed extract of [Meteostat station files](https://meteostat.net/docs/data/timeseries/hourly) attributed to NOAA ISD Lite. This is an empirical application of the window comparison. The historical correctness of a particular release cannot be inferred.

We selected 25 station identifiers by matching names and time zones to places with recorded changes. The roster is purposive and was prepared after exploring availability. We include every adjacent change event for each selected zone in 1970–2019, retaining failures. A row is a station, local date and adjacent release pair. The same zone can have two stations, and a date can recur. There are 28,935 candidate rows. The prior 22,843 events covered another population with no station dimension. Our target excludes dates whose assigned UTC window never changed.

We align each scheduled sample to stored UTC hour labels. The [NOAA technical description](https://www.ncei.noaa.gov/pub/data/noaa/isd-lite/isd-lite-technical-document.pdf) describes rounding to hourly slots. A label can differ from the instrument's actual observation time. We do not recover that time. This limitation matters precisely near midnight. The test applies to researchers aggregating the distributed hourly records as timestamped. No model values are accepted. No missing observations are filled.

## Main results

A complete pair requires every scheduled reading in the union of the two windows. We give each eligible row equal weight. Differences are later minus earlier. Means are arithmetic means of sampled temperatures. Minima and maxima refer to sampled values. A raw sum of temperatures is an intermediate for the mean and has no interpretation here as an accumulated environmental quantity.

| Nominal UTC schedule | Complete pairs | Stations | Zones | Mean changed | Minimum changed | Maximum changed | Average absolute change of mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hourly | 1,957 | 10 | 10 | 1,553 | 175 | 40 | 0.07534 °C |
| Every 3 hours | 6,779 | 18 | 16 | 1,745 | 442 | 73 | 0.06956 °C |
| Every 6 hours | 7,949 | 19 | 17 | 1,750 | 736 | 130 | 0.12812 °C |

Of the 1,957 complete hourly pairs, 1,934 preserve the count while selecting different timestamps. Of those, 1,530 change the mean. The mean signed difference is +0.00237 °C across the entire complete hourly sample. The largest absolute difference is 0.58333 °C. The apparent precision comes from arithmetic with recorded values. It does not describe measurement accuracy. Changes use exact rational comparisons before rounding.

For a temperature range R across the observed union, the absolute mean change cannot exceed R × (1 − c/max(m,n)), where m and n are the two sample sizes and c is the number shared. The Rust kernel checks this bound using integers. A Python implementation verifies the same inequality with rational arithmetic. All complete pairs satisfy it. This is an implementation check on a mathematical identity.

### Holding the sample fixed

The rows in the first table correspond to different levels of availability. Restricting all schedules to the same 1,957 complete hourly cases separates this selection effect from the grid comparison. All schedules start at 00:00 UTC.

| Schedule | Different point sets | Changed means | Average absolute change of mean |
|---|---:|---:|---:|
| Hourly | 1,957 | 1,553 | 0.07534 °C |
| Every 3 hours | 1,366 | 1,073 | 0.14771 °C |
| Every 6 hours | 1,230 | 973 | 0.27850 °C |

On the matched sample, changing to a six-hour schedule reduces the number of affected means while increasing the average absolute difference. Fewer points can cross the boundary, but each contributes a greater share of the mean. This result describes three particular UTC schedules.

### An identifiable difference with missing data

Suppose two windows A and B both contain n scheduled points. The new mean minus the old mean equals the sum over B-only readings minus the sum over A-only readings, divided by n. Every shared reading cancels. A missing shared value therefore has no effect on this difference. This statement concerns the scheduled complete-data means, not a pair of available-case averages. The means themselves remain unknown. It usually does not extend to extrema.

At Cozumel on 21 October 1991, seven shared hourly readings are missing. The difference is still determined for the 2024a to 2024b comparison, at +1/24 °C. The reader leaves the two individual means blank. The algorithm accepts these contrasts only when every missing point has coefficient zero in the normalized difference. It never infers unobserved temperatures.

The hourly design yields **2,728 additional differences**, including 2,166 nonzero differences. Combined with complete pairs, 4,685 differences are identified at 14 stations in 13 zones. Of these, 3,719 are nonzero and 966 are zero. The remaining 24,250 are unresolved. Assigning all unresolved cases first to unchanged and then to changed gives conservative bounds of **12.85% to 96.66%** for the fraction of changed means among the 28,935 screened hourly pairs. These bounds illustrate the limitations of the sample. They are not a statistical confidence interval.

### Selection and sensitivity

The 1,957 hourly cases span 1977–1993. The coarser schedules extend through 2019. Lajes in the Azores contributes 1,054 hourly cases. Five Canadian sites contribute another 743. Data availability is concentrated even within a multi-region roster. Giving every contributing station the same weight yields a mean absolute difference of 0.07557 °C. Dropping one station at a time gives values from 0.06973 to 0.08924 °C. The changed-mean share in those runs ranges from 78.29% to 81.62%. This sensitivity analysis does not correct missingness or geographical selection.

The two manual assignments for Casey and Macquarie Island have no complete hourly cases. Restricting the three-hour sample to exact catalogue matches leaves 5,212 pairs, and the six-hour sample falls to 6,360. The number of changed means stays at 1,745 and 1,750 respectively. Those assignments and coverage failures remain visible in the data.

**Limits.** Source labels establish a provider path. Station moves, rounding, observer practice, harmonization and upstream quality errors remain possible. The data are clustered by station and underlying rule changes. We make no inference about a worldwide rate, measurement bias relative to a true temperature, or a climate trend. This exploratory study has not undergone external peer review. The most useful independent replication would examine the actual observation minutes around the identified boundaries.

Weather data from Meteostat and NOAA ISD Lite, selected, rescaled and reaggregated by Civil Day Atlas under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
