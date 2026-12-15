# When the same date changes

**Research note 02 · Civil Day Atlas v0.2.0 · 14 December 2026**

If two research teams start with identical UTC readings, can changing only the time zone database alter their daily observations? We compare the sets of UTC instants assigned to the same civil date by successive IANA editions. A change in the set may be invisible in both the elapsed duration and the number of observations.

[Reader](../release/Revisions.html) · [Queries](../replication/revisions.sql) · [Results](../checks/history-claims.txt) · [Field guide](HISTORY-DATA.md)

## Study design

The [IANA archive](https://data.iana.org/time-zones/releases/) supplies 33 numbered data releases from 2020a to 2026f. The closed observation period 1970–2019 ends before the earliest release. This separates recorded revisions to historical dates from prospective rules. All releases pass through **one fixed compiler recipe**, holding the toolchain constant. We do not model the software actually installed on a researcher's computer in a given year.

Each unit is an exact identifier from `zone1970.tab` and a Gregorian date. Of 352 identifiers in the union, 307 occur in every edition. No names are bridged by conjectured equivalence. An identifier can cover different places across releases. No individual-level, geographic or population inference follows from equal identifier weights.

For each release and date, take the union of half-open UTC intervals that map into the date on a leap-free POSIX axis. Merge touching intervals, retain disconnected pieces and distinguish zero exposure from missing information. Exclude every date touched by the conservative unspecified-time guard in **any** edition. This removes 15,354 of 307 × 18,262 candidates. The fixed sample contains 5,591,080 zone-dates and 178,914,560 logical comparisons across 32 adjacent release pairs.

A duration change means the two sets have unequal lengths. A membership-only change means the sets differ while their lengths agree. A time-of-day rule, abbreviation or DST flag can change without moving a single instant across a date boundary. Such an edit is invisible to this measure. For each change we report both set differences and the intersection. A one-hour shift in a 24-hour window removes one hour and adds another. Its symmetric difference is two hours. It does not imply two hours lost.

## Results

| Quantity | Count | Denominator |
|---|---:|---:|
| Changed at least once | 22,841 | 5,591,080 zone-dates |
| Duration changed at least once | 231 | 22,841 affected zone-dates |
| Only membership changed throughout | 22,610 | 22,841 affected zone-dates |
| Final window differs from initial | 22,840 | 5,591,080 zone-dates |
| Returned to the initial window | 1 | 22,841 affected zone-dates |
| Changes counted at each transition | 22,843 | 178,914,560 comparisons |
| Changes with a duration difference | 232 | 22,843 changes |
| Changes with a different hourly point count | 231 | 22,843 changes |

Changes occur in 27 of 307 identifiers and 12 of 32 release transitions. About 99% of affected zone-dates retain the same duration throughout. The aggregate is concentrated. The largest uninterrupted block belongs to `America/Cancun`, with 4,842 dates from 4 January 1983 through 6 April 1996. In 2024a the first date starts at 05:00 UTC. In 2024b it starts at 06:00 UTC. Both windows contain 24 hourly points, 23 of them in common. The difference in the sum of hourly observations equals the entering value minus the departing value. Without observations we cannot estimate its sign or size.

### A hidden half hour and a reversal

The [first study](STUDY.md) counted nonstandard days with exactly 24 top-of-hour points. In the matched period 100 zone-dates meet that definition in every edition. One more joins in 2022b. On **20 October 1977 in Asia/Tehran**, duration rises from 24 to 24.5 hours and the count remains 24. The 2026f matched total of 101 happens to equal the original total over a wider sample.

The same identifier shows a reversal on **27 May 1979**. The date lasts 24 hours in 2020a, 23 hours starting in 2022b and 24 hours again from 2026d. The first and last windows coincide exactly. An endpoint comparison misses the intervening revision. The [2022b announcement](https://lists.iana.org/hyperkitty/list/tz-announce%40iana.org/2022/8/) and [2026d announcement](https://lists.iana.org/hyperkitty/list/tz%40iana.org/thread/L4IGHJRBUQR53F7RTEHM5IS7ZMBR3YXP/) provide upstream context. The reported windows come from computation. [Reproduce the trace](../replication/tehran.csv).

### Sensitivity to the roster

| First versus last edition | IDs | Eligible | Different UTC sets | Different duration |
|---|---:|---:|---:|---:|
| Present throughout | 307 | 5,591,080 | 22,840 | 230 |
| Present at both endpoints | 308 | 5,609,066 | 40,826 | 230 |

The additional identifier, `Antarctica/Vostok`, is absent from the representative roster in 2022b through 2023c. The two endpoint models differ by one hour across all 17,986 jointly eligible dates there. Each retains its duration. The large effect of one station shows why the all-edition and pairwise populations must remain separate. The package also supplies adjacent-pair counts including identifiers lost during other transitions. Absence from the roster does not establish that a zone stopped observing civil time.

## Validation and limits

The production path reads bounded TZif intervals and partitions them with Rust. An alternative path compiles the stripped rules for all releases in slim mode without time bounds. It reads them via Python ZoneInfo, probes at 12-hour intervals, bisects detected changes to the second and intersects each candidate day with its offset regimes. We verify the minimum offset regime in the bounded inputs exceeds the probe interval. An unobserved shorter excursion in both sources could evade this check. [Recorded check](../checks/history-reference.txt).

The pairwise algorithm walks two sequences of runs independently of the multi-edition alignment. Counts agree for their common roster in all 32 steps and at both endpoints. [Contract test](../tests/revisions_test.py). These checks share the upstream source and zic compiler. They address computational consistency. Historical accuracy, representativeness and realized effects on scientific estimates require separate evidence. Several zones share identical rules, and long blocks reflect a single change. Treating these dates as independent draws would overstate precision.

**Practical recommendation.** Record the zone identifier, database edition, time scale, interval convention and sampling origin alongside daily aggregates. Keep UTC observations where permitted so a published aggregation can be replayed.
