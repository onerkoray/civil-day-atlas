# The nine studies

Each study answers one question with its own data, reader and research note. Samples differ between studies, so results are not additive. Start with the [overview in the README](../README.md).

## Study 01 · Original calendar study

**Can a local day contain 24 hourly readings and still last less than 24 hours?**

Yes. Kathmandu on 1 January 1986 lasted 23 hours and 45 minutes under the recorded rules. A series sampled at the top of each UTC hour still supplies 24 timestamps. Across this edition, that same count occurs on **101 zone-dates whose duration differs from 24 hours**, including both shorter and longer days.

Civil Day Atlas is an English-language research dataset and open inspection tool for daily time series. It enumerates the actual duration of each modelled local date, its missing and repeated clock labels, its UTC intervals and the counts implied by two sampling schedules. There are no customer records, sensor observations or imputed measurements.

[Open the offline explorer](../release/Explore.html) · [Read the study](STUDY.md) · [Methods](METHODS.md) · [Data dictionary](DATA.md) · [Rights](RIGHTS.md)

### Calendar coverage

14 December 2026 · IANA tzdb 2026f · Gregorian dates from 1970 through 2025

| Check | Result |
|---|---:|
| Representative zone identifiers | 312 |
| Candidate zone-dates | 6,381,648 |
| Excluded or guarded zone-dates | 15,630 |
| Eligible zone-dates | 6,366,018 |
| Dates with duration other than 24 hours | 15,148 |
| Dates split into two UTC intervals | 126 |
| Dates skipped entirely | 5 |
| Nonstandard dates with exactly 24 UTC-aligned hourly points | 101 |
| Nonstandard dates with 24 hourly points at some integer-second origin | 257 |

Each identifier receives equal weight. Counts describe the database edition. Shared histories, unequal geographical coverage and historical uncertainty preclude interpreting the totals as independent policy events or population exposure.

### Explore the calendar

1. Extract the ZIP. Open `release/Explore.html` locally in a modern browser. It includes every date, needs no account and makes no automatic network requests.
2. Choose **24 ticks**. Compare elapsed time with the hourly readings. Shift the UTC sampling grid to +15:00 min:sec. The reading count falls to 23 while duration stays fixed.
3. Choose **Split date**. Inspect the one-minute first interval and the return of the same date later in UTC.
4. For analytical work use [SQLite](../release/atlas.sqlite), [Parquet](../release/daily.parquet) or the [compact CSV tables](../release/tables/). [Queries](../replication/claims.sql) reproduce the main findings.

## Study 01 · Audit a series

The bundled example is **synthetic**. Its two counts are each compatible with some sampling origin. No common origin supports the pair. Test one zone and one fixed cadence per CSV. Include exactly the columns `date,count` with unique ISO dates and nonnegative integer counts. Omitted dates impose no constraint.

~~~sh
python tools/audit.py America/St_Johns replication/st-johns.csv
~~~

Compare with [the recorded output](../replication/result.json). Use `--period 900` for a 15-minute cadence. A feasible count does not prove that a sensor was working. See [the assumptions](STUDY.md) before using this diagnostic.

## Study 02 · Revision history

**Can changing the time zone database change the data in a published daily result?**

[Open revision history](../release/Revisions.html) · [Research note 02](REVISIONS.md) · [Historical tables](HISTORY-DATA.md) · [Source rights](RIGHTS.md)

Version 0.2.0 compares 33 IANA editions from 2020a through 2026f. On a fixed panel of 307 shared identifiers and 5,591,080 eligible dates from 1970 through 2019, **22,841 zone-dates** changed their UTC membership at least once. Only **231** changed in elapsed length. Changing an edition can replace an hourly observation while the count stays at 24.

Extract the archive and open `release/Revisions.html`. Choose **One-hour shift** to inspect the long Cancún block. Choose **Reversal** and follow the 2026d link to see why the first and final release alone can miss a change. **All releases** clears filters. CSV export includes every matching change block. For a stable or affected date, use the complete database from the package root.

~~~sh
python tools/trace.py Asia/Tehran 1979-05-27 --changes
~~~

The [historical SQLite database](../release/history/revisions.sqlite) retains unchanged blocks, exclusions and an alternative pairwise sample. [Replication SQL](../replication/revisions.sql) reproduces the reported totals. The roster sensitivity analysis is included in the same database.

## Study 03 · Controlled experiments

**What does a change in a time zone database do to a daily statistic?**

[Open the aggregation lab](../release/Lab.html) · [Research note 03](LAB.md) · [Data and CSV protocol](LAB-DATA.md) · [Rights](RIGHTS.md)

Version 0.3.0 pairs the same synthetic UTC readings across 22,843 recorded changes in civil day windows. With observations on the hour, 22,612 of those changes preserve the count while selecting different points. The laboratory measures daily sums, means, minima and maxima under five controlled signals. It also gives sharp limits for any point values in the unit interval. The results describe a finite experiment. No observed sensor series enters these findings.

### Start in the browser

1. Extract the archive. Open `release/Lab.html` locally. No web server, account or installation is needed.
2. Select **Lost peak**. The hourly count stays at 24 but the maximum falls from one to zero. Select **Daily cycle** to see the same window shift with no change in the four results.
3. Select **Half-hour shift**. Move the UTC sampling offset to 30 minutes. Both versions now select the same measurements.
4. Use **Export UTC series** for a local CSV. The lower comparison panel uses the full experiment. The [SQLite database](../release/lab/lab.sqlite) contains 110,670 paired trials. [Replication SQL](../replication/lab.sql) reproduces the reported comparisons.

### Test a local series

~~~sh
python tools/compare_day.py America/Cancun 1983-01-04 2024a 2024b replication/cancun.csv
~~~

Compare the [expected result](../replication/cancun.json). The [protocol](LAB-DATA.md) explains how to substitute a local CSV. The first three studies share one upstream rule family. Independent evidence about actual historical practice and observed effects would require a separate study.

## Study 04 · Historical weather observations

[Open weather observations](../release/Weather.html) · [Research note 04](WEATHER.md) · [Data and methods](WEATHER-DATA.md) · [Source credit](../observations/NOTICE.md)

Version 0.4.0 replays real station temperatures on revised date windows. Across 28,935 screened station-date revisions, 1,957 have every required hourly reading. Of these, 1,553 change their sampled mean. The average absolute shift is 0.0753 °C. The result is conditional on a selected sample. Lajes alone accounts for over half the complete hourly pairs.

### Explore the observations

1. Extract the ZIP and open `release/Weather.html` in a browser. The reader runs offline.
2. Start with **Inuvik**. In the ISD Lite extract the two 24-point windows disagree about whether any sample falls below zero. This finding is [sensitive to precision](COVERAGE.md).
3. Select **Cozumel**. Seven readings are missing. Shared gaps cancel in the mean difference, even though neither daily mean can be recovered. The package identifies 2,728 additional hourly contrasts by this rule.
4. Compare the schedules in the coverage table. Use the [matched analysis](../release/weather/matched_summary.csv) to hold the sample fixed. The [SQLite database](../release/weather/weather.sqlite) and [queries](../replication/weather.sql) reproduce the results.

Weather data from Meteostat and NOAA ISD Lite, subsetted, rescaled and paired by Civil Day Atlas. The station data and empirical study tables are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain [the attribution notice](../observations/NOTICE.md) when redistributing those materials. The original calendar, revision and synthetic data have separate [terms](RIGHTS.md).

## Study 05 · Coverage and robustness

[Open the offline reader](../release/Coverage.html) · [Research note 05](COVERAGE.md) · [Data and methods](COVERAGE-DATA.md) · [Queries](../replication/coverage.sql) · [Source credit](../coverage/NOTICE.md)

Extract the ZIP and open `release/Coverage.html` in a browser. No server, account or network connection is required.

1. **Reporting precision.** Compare two archives at five Canadian sites. At Inuvik, the switch across zero in study 04 disappears at reported Canadian precision. Select a rounding rule to see which conclusions return.
2. **Historical sample.** Of 47 sites examined, 13 supply at least one complete pair. Select **Replace 5 feeds** to separate the change on the same dates from the effect of adding newly complete dates. Canada then accounts for 85.2% of eligible comparisons.
3. **Six regions.** Move an ordinary 2024 day one hour later using observed readings at 48 selected sites. This hypothetical intervention yields 15,031 complete comparisons at 46 sites. Interpret the result within the selected sample.

The [SQLite release](../release/coverage/coverage.sqlite) and [CSV panel](../release/coverage/panel.csv) retain incomplete targets. The [source manifest](../coverage/sources.json) records retrieval outcomes. Keep [the study 05 notice](../coverage/NOTICE.md) with the data. It covers Meteostat and its providers, direct DWD observations and the separate Open Government Licence – Canada for direct ECCC information.

## Study 06 · Historical depth and validation

[Open the archive](../release/Archive.html) · [Research note 06](DEPTH.md) · [Data and methods](DEPTH-DATA.md) · [SQL](../replication/depth.sql) · [Attribution](../depth/NOTICE.md)

Extract the ZIP and open `release/Archive.html` locally. The readers work without a server or account.

1. **Sampling hour.** Select the six-hour interval and compare 00:00 with 03:00 UTC. On 996 complete pairs, the count of changed daily means moves from zero to 654. Cairo and Khartoum account for all 654.
2. **Revision history.** Explore 219 releases on the same 319 identifiers for 1970–1999. Among 59,840 dates revised at least once, 6,109 return to their original window. Toggle the conservative compiler exclusion.
3. **Earlier rules.** Compare early and later editions with 2026f on 2,460,129 identifier-dates from 2002–2019. Select a year to inspect the edition labels.
4. **Source checks.** Review two unresolved discrepancies in twelve documentary checks, with links to the publishers.

The [SQLite database](../release/depth/depth.sqlite) and [source register](../depth/iana.json) support replication. The expanded study uses a different roster from study 02. Its results must be interpreted separately. Credit [Meteostat and NOAA NCEI ISD Lite](../depth/NOTICE.md) when using the observations and empirical outputs. No ZIP extraction outside the project folder is needed.

## Study 07 · Rain, sunlight and pressure

[Open Measures](../release/Measures.html) · [Research note 07](PHYSICAL.md) · [Field guide](PHYSICAL-DATA.md) · [SQLite](../release/physical/physical.sqlite) · [SQL](../replication/physical.sql) · [Source and licence notice](../physical/NOTICE.md)

Extract the complete ZIP and open `release/Measures.html` locally. The study holds each hourly weather series fixed while changing the IANA edition used to assemble a day.

1. **Wet days.** On 2,616 whole-hour dates at study 06 locations, each product identifies 13 changes of wet-day status at 1 mm. None occur on the same location-date. Switch to 0.5 mm to find the shared event.
2. **Three measures.** Compare rain, shortwave energy and pressure. Check which changes survive unknown timing within an hour.
3. **Time labels.** Test the effect of assigning a total to the wrong hour and explore sensitivity to rounding.
4. **Year boundaries.** Inspect Apia on 31 December 2011. The two calendar editions assign the date to disjoint UTC intervals.

Weather data by [Open-Meteo.com](https://open-meteo.com/) (ERA5) and [NASA Langley POWER](https://power.larc.nasa.gov/). The [source register](../physical/sources.json) covers 98 bundled responses. The study uses selected sites and years. It cannot estimate a worldwide rate. Retain [the study notice](../physical/NOTICE.md) with the data and derived analyses.

## Study 08 · Sampling and inference

[Explore the sample](../release/Inference.html) · [Study 08](INFERENCE.md) · [Methods and data](INFERENCE-DATA.md) · [Research tables](../release/inference/Tables.html) · [SQLite](../release/inference/inference.sqlite) · [Queries](../replication/inference.sql)

Across 16,492 sampled dates, 195 change wet-day status when the time zone edition changes. The weighted estimate is **1.196% of 66,995 eligible dates** with an approximate 95% design interval of 0.906–1.485%. The frame represents selected calendar differences at one fixed coordinate per matched identifier. It has no population or area weights.

1. **Estimates.** Compare raw, weighted and ratio estimates using a stratified sample of 117 zone-years.
2. **Coverage.** Inspect the transition from 2,460,129 calendar comparisons to a finite weather frame.
3. **Dependence.** Resample paired products together under five grouping rules in the earlier study.
4. **Calibration.** Inspect 4,999 fresh samples for a calendar outcome with known truth.

Weather data by [Open-Meteo.com](https://open-meteo.com/) using ERA5. Location metadata from Meteostat. Study 07 contrasts also use NASA POWER. See the [study 08 attribution notice](../inference/NOTICE.md), [internal design](../inference/design.md) and [117 response records](../inference/sources.json).

## Study 09 · Replication benchmarks

[Open the interactive comparison](../release/Benchmarks.html) · [Findings](BENCHMARKS.md) · [Field guide](BENCHMARK-DATA.md) · [Plan](../benchmarks/protocol.md) · [SQLite](../release/benchmark/benchmark.sqlite) · [Queries](../replication/benchmark.sql)

The replay matched 16,492 earlier results. On 12,008 additional dates in 42 previously unused precipitation identifiers, 197 ERA5 and 207 POWER estimates crossed the 1 mm threshold. The products shared only 20 of 384 flagged dates. The new ERA5 rate fell outside the earlier design interval. The comparison is descriptive and sensitive to how locations are weighted.

