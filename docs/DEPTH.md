# A daily change can vanish twice

**Research note 06 · Civil Day Atlas v0.6.0 · 14 December 2026**

[Archive reader](../release/Archive.html) · [Methods and fields](DEPTH-DATA.md) · [Queries](../replication/depth.sql) · [Query results](../checks/depth-claims.txt) · [Attribution](../depth/NOTICE.md)

On the same 996 complete station-dates, six-hour observations starting at 00:00 UTC show **zero** changes in sampled daily means when the edition changes. Start three hours later, and **654** means change. A second way to overlook a change arises when inspecting only the ends of the publication history. In the long historical panel 6,109 identifier-dates change at least once and later return to their initial window. These findings come from different experiments.

## 1. How much does an endpoint comparison miss?

We held 319 exact identifiers and 10,957 dates in 1970–1999 fixed across 219 IANA archive editions labelled 2000a through 2026f. A window contains the UTC instants assigned to a given local date. We compared membership in the window, including disconnected intervals and skipped dates.

| Quantity | Count |
|---|---:|
| Identifiers with at least one revised date | 93 |
| Adjacent edition steps with any change | 57 of 218 |
| Changes counting repeated revisions to the same date | 65,982 |
| Changes preserving day length | 65,000 |
| Distinct identifier-dates changed at least once | 59,840 |
| Different in the first and last editions | 53,731 |
| Changed but identical at both endpoints | 6,109 |

The endpoint comparison hides 10.21% of the dates ever changed. This pattern is concentrated. America/Cancun alone accounts for 5,435 of the 6,109 returns. A single edit to Pacific/Fakaofo between 2012d and 2012e translates all 10,957 windows by an hour. Treating those dates as independent historical discoveries would inflate the evidence.

The underlying database can change its approximation, geographical coverage or interpretation of a rule. The edit counts cannot measure the number of legal changes or the clocks actually used by residents. A stable identifier need not denote a stable population.

## 2. How well do earlier editions anticipate the reference?

For each year from 2002 through 2019, we selected the last available edition labelled two years earlier and the last labelled two years later. Both were compared with 2026f on the same identifiers within that year. These are label-based horizons. The comparison does not assume an exact publication date or a particular deployment schedule.

| Relative to 2026f | Identifier-dates |
|---|---:|
| Compared | 2,460,129 |
| Earlier edition differs | 77,764 |
| Later edition differs | 14,797 |
| Only the earlier edition differs | 62,968 |
| Both editions differ | 14,796 |
| Only the later edition differs | 1 |

The single later-only disagreement is **Asia/Karachi on 6 October 2002**. The 2000h and 2026f windows agree. The 2004g representation adds a disconnected 60-second interval. A count of dates with a disagreement gives this case the same weight as an entire missing day.

Of 14,797 later disagreements, 6,209 arise in Antarctica/Vostok, 3,652 in Asia/Urumqi and 2,922 in Pacific/Fakaofo. The Africa prefix contributes 335,273 comparisons, 5,168 early differences and 271 later differences. Prefixes describe the IANA naming system. They do not define statistical regions or population weights. The [annual table](../release/depth/yearly.csv) uses changing matched cohorts and cannot identify a secular improvement in forecasting.

## 3. Why can a six-hour schedule miss everything?

We held each temperature series fixed while replacing its earlier window with the 2026f window. The selected 48 station-years have 3,120 dates with a window difference. After excluding year edges and skipped dates, 3,101 remain. Of these, 996 have all hourly values required by both windows. We rotated the starting hour on precisely those 996 pairs.

| Interval | First UTC hour | Pairs selecting different hours | Changed means | Mean absolute change, °C |
|---|---|---:|---:|---:|
| 1 h | 00 | 996 | 839 | 0.0572 |
| 3 h | 00 | 724 | 654 | 0.1182 |
| 3 h | 01 | 133 | 74 | 0.0152 |
| 3 h | 02 | 139 | 110 | 0.0381 |
| 6 h | 00 | 0 | 0 | 0.0000 |
| 6 h | 01 | 0 | 0 | 0.0000 |
| 6 h | 02 | 131 | 103 | 0.0740 |
| 6 h | 03 | 724 | 654 | 0.2368 |
| 6 h | 04 | 133 | 74 | 0.0304 |
| 6 h | 05 | 8 | 7 | 0.0019 |

At 00:00 UTC every six-hour pair selects the same readings under both editions. At 03:00 UTC, 724 pairs exchange at least one reading. In 70 of those comparisons the mean remains unchanged. All 654 changed six-hour means at that origin come from Cairo (470) and Khartoum (184). This concentration is central to interpreting the result.

Of 996 complete hourly pairs, 744 come from African identifiers. Cairo contributes 493, Khartoum 231 and Tripoli 20. Casablanca has 815 targets and no complete hourly pairs. Among the 744, 672 sampled means change. Complete records at other intervals are more numerous, so comparing unrestricted samples would also change the mix of dates. See [weather eligibility](../release/depth/weather.csv) and [matched phases](../release/depth/timing.csv).

## 4. What survives a change of computational method?

The main calculation uses a bounded TZif compilation and a parser for the 64-bit transition block. An alternate compilation uses unbounded slim files and Python ZoneInfo. Across 291,120 tested time points in 1,786 distinct profile and binary combinations, ten unique combination-probe discrepancies expand to 75 edition-identifier-probe records across nine identifiers. At each flagged record, ZoneInfo reading the bounded binary agrees with the main parser. That comparison isolates a difference between compilation paths at those probes. It cannot determine which representation reflects historical practice.

| Sensitivity sample | Fixed identifiers | Ever revised | Endpoint returns | Early / later differences | Hourly means changed |
|---|---:|---:|---:|---:|---:|
| Full | 319 | 59,840 | 6,109 | 77,764 / 14,797 | 839 / 996 |
| Exclude all nine flagged identifiers wherever present | 313 | 57,981 | 6,109 | 75,456 / 14,777 | 832 / 988 |

Six flagged identifiers are in the fixed cohort. The conservative exclusion also removes Fiji's eight complete hourly pairs. It leaves the number of endpoint returns unchanged. The [flags](../release/depth/probe_flags.csv) include the exact UTC seconds and three readings. They represent disagreements at selected probes. Other disagreements may fall between probes.

## 5. What do external documents support?

The [evidence register](../release/depth/evidence.csv) records twelve purposively selected numerical tests. We compared the net change in offset between two UTC noons with a documented claim. Ten agree with 2026f. Examples include Samoa's 2011 date-line move, Fiji's 2018 daylight-saving order and the absence of a new Brazilian summer-time shift in late 2019. The following two discrepancies remain visible.

* **Khartoum.** A Microsoft support article places the change on 11 November 2017. The 2026f window shows no offset change between 10 and 12 November. A separate chronology dated 1 November agrees with the earlier interval tested. Preserve the two records separately.
* **Cancún.** A Microsoft support article describes a first-Sunday-in-April daylight-saving advance in Quintana Roo. The two UTC noons around that Sunday in April 2015 have the same offset in 2026f. This test concerns the published schedule, independent of whether an update was installed.

These are external consistency checks. Some publications could draw on overlapping information, and an announced schedule can be superseded. No source is treated as legal proof or an independent sensor. Ten of twelve is a property of this register. It cannot be generalized into a database accuracy rate.

## Limits and next experiment

All observation choices were exploratory. The available series are airport-heavy and concentrated in a few sites. Matching dates solves the change of sample across schedules, while geographic imbalance, reporting precision and selective missingness remain. The next confirmatory test should freeze the station list, sampling origins and inclusion rules before inspecting a held-out time period. No such confirmation or external peer review is claimed here.
