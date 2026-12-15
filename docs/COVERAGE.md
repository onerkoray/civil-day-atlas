# When the archive changes the answer

**Research note 05 · Civil Day Atlas v0.5.0 · 14 December 2026**

[Offline reader](../release/Coverage.html) · [Protocol](COVERAGE-DATA.md) · [SQLite queries](../replication/coverage.sql) · [Query results](../checks/coverage-claims.txt) · [Source terms](../coverage/NOTICE.md)

On 17 September 1979, Inuvik A has a sampled minimum below zero under both IANA editions when we use the direct Canadian archive. The threshold switch in [study 04](WEATHER.md) depends on which series we use. This finding prompted a broader question. How much of a daily aggregation result survives a change of archive, precision or sample?

## 1. Hold the station and date fixed

We paired five Canadian station series from Meteostat / NOAA ISD Lite with Environment and Climate Change Canada (ECCC) records. Each contrast compares the **same archive** under consecutive editions of the time zone rules. Only then do we compare the two contrasts across archives. Among 7,390 candidate comparisons, ECCC supplies 7,368 complete pairs. All 743 pairs complete in the earlier archive are also complete in ECCC.

All 54,554 matched station-hours in the original extracts are whole degrees Celsius. Only 4,940 are whole degrees in ECCC. We repeated the calculation after rounding each direct observation to one degree. The table distinguishes identical signed changes from agreement on a binary question about any change.

| Direct ECCC input | Exact hourly matches | Identical mean changes out of 743 | Disagree on whether the mean changed |
|---|---:|---:|---:|
| Reported precision | 4,930 | 84 | 101 |
| Half to even | 52,295 | 672 | 19 |
| Half toward positive infinity | 52,787 | 695 | 13 |
| Half away from zero | 54,401 | 739 | 0 |

The last rule reproduces the binary outcome for every joint pair. Four mean changes still differ in magnitude or sign. We explored the rules after seeing the discrepancy. These results do not identify the provider's processing algorithm. A shared observation can cancel from a contrast while disagreeing at the hourly level.

At Inuvik A the 2022f → 2022g minimum changes from −1 to 0 °C in the earlier series and from −0.7 to −0.3 °C in ECCC. Each of the three rounding rules restores the switch. The test asks whether **any sampled value is strictly below 0 °C**. Hourly readings cannot establish the continuous minimum, surface frost or damage. Across the 743 paired cases the original series has one switch and the native direct series has none. Among the 6,625 additional complete Canadian cases there are 35 switches at reported precision.

## 2. Separate source replacement from sample composition

We added 22 candidate sites to the 25 in study 04. Only Subic Bay (64), Cartagena (4) and Cali (2) supplied new complete pairs. Of 36,772 candidates at 47 sites, 2,027 pass. Lajes accounts for 52.0% of those pairs. Removing it moves the changed share from 79.18% to 81.09% and the mean absolute change from 0.0743 to 0.0860 °C.

| Step | Complete pairs | Changed means | Pair-weighted share | Change from previous step |
|---|---:|---:|---:|---:|
| Expanded roster, original feeds | 2,027 | 1,605 | 79.18% | — |
| Replace Canadian readings only on the same pairs | 2,027 | 1,706 | 84.16% | +4.98 pp |
| Admit newly complete Canadian pairs | 8,652 | 7,871 | 90.97% | +6.81 pp |

The first step captures all source differences on shared dates. The second changes the distribution of sites and dates. This is an ordered descriptive decomposition. The order matters. No Canadian pair enters twice.

The largest individual weight falls to 17.08% after replacement, yet Canada supplies 7,368 of 8,652 pairs (85.2%). The pooled share of changed means is 90.97%, the equal-station share is 80.27%, and weighting represented regions equally and then contributing sites equally gives 78.77%. Only four regional groups contribute complete pairs. Africa has no historical cases here. Reweighting cannot recover absent places or time periods.

The historical result is especially sensitive to missingness. Across the original 36,772 expanded candidates the extreme all-unchanged and all-changed assignments for incomplete cases yield 4.36% and 98.85%. These conservative bounds allow every incomplete case to vary freely, including cases where study 04 can identify a mean difference from the edges alone.

## 3. Apply the same shift in six regions

To study geographical variation under a common intervention, we translated ordinary local-day windows in 2024 by one UTC hour later. This experiment uses observed temperatures and a **hypothetical shift**. It cannot tell us how often a rule changes in any region.

| Region | Contributing sites of 8 | Screened | Complete | Changed means | Share with equal station weights |
|---|---:|---:|---:|---:|---:|
| Africa | 7 | 2,908 | 1,436 | 1,191 | 81.40% |
| Asia | 8 | 2,912 | 2,891 | 2,345 | 81.10% |
| Europe | 8 | 2,896 | 2,758 | 2,643 | 95.86% |
| North America | 8 | 2,904 | 2,723 | 2,290 | 83.22% |
| Oceania | 7 | 2,906 | 2,437 | 2,247 | 92.40% |
| South America | 8 | 2,908 | 2,786 | 2,314 | 82.58% |

Of 17,434 targets, 15,031 have all 25 readings. Durban-Virginia and Noumea contribute no complete windows. In 13,030 cases the two edge readings differ, which suffices to change the mean. Equal weights across regions and then sites yield **86.09%** changed and **0.0723 °C** mean absolute change. Omitting one region at a time gives 84.14–87.09%. This range measures influence and has no confidence level.

A single provider label covers 12,526 complete comparisons, with 10,957 changes. Two labels occur in 2,386 comparisons, with 1,980 changes. Three occur in 119, with 93 changes. Different reporting resolutions and missingness can affect even the single-label group. At Frankfurt/Main the direct DWD and redistributed series yield identical signed changes on all 360 jointly complete cases. Both archives may share the same instruments.

## Interpretation

The strongest reproducible claim is local. A particular zero-threshold result disappears when more precise readings are used, and it returns after rounding those readings. Neither the airport-heavy roster nor the dates form a probability sample. Adjacent dates overlap, revisions cluster and the same stations recur. No estimate here represents the planet, the prevalence of frost or a causal effect of adopting a time zone. A stronger external test would fix the precision rules in advance and evaluate unseen stations and years with independent provenance.
