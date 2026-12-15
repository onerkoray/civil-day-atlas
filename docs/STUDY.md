# When 24 readings hide a clock change

**Research note 01 · Civil Day Atlas v0.1.0**

## Question

Can the number of timestamps prove that a daily aggregate covers 24 elapsed hours? The count depends on two clocks. The editor chooses a civil date boundary, while the instrument samples on its own grid. A grid tied to UTC can cut across a local clock change.

The estimand is the number of zone-date labels with positive or zero modelled duration other than 86,400 seconds and exactly 24 hourly point samples. The aligned design uses the top of each UTC hour. The sensitivity design allows any one of 3,600 integer-second offsets. Both assume uninterrupted point sampling. All calculations use fixed time-zone rules from a single release.

## Findings

| Test | Zone-dates | Distinct zone IDs where calculated |
|---|---:|---:|
| Duration differs from 86,400 seconds | 15,148 | 275 |
| Aligned hourly count equals 24 despite nonstandard duration | 101 | 11 |
| Some hourly origin yields 24 despite nonstandard duration | 257 | 21 |

Across all eligible dates, multiplying the aligned point count by the period fails to recover elapsed duration in 260 hourly cases and 126 quarter-hourly cases. None of the nonstandard durations in this release returns exactly 96 aligned quarter-hour points. This finding depends on the edition and cadence. A zero count on a skipped date has no exposure denominator.

The 257 cases are an envelope over possible origins. A single instrument need not realise that envelope. There is no probability model for unknown phases. The tables enumerate possibilities.

### Case 1 · A hidden quarter hour

For Asia/Kathmandu on 1986-01-01 the UTC interval runs from 1985-12-31 18:30 to 1986-01-01 18:15, end excluded. Its duration is 85,500 seconds. Of 3,600 hourly origins, 900 produce 23 samples and 2,700 produce 24. Origins in [900,1800) seconds after the hour produce 23. Phase zero produces 24.

If a constant flow of one unit per actual hour accumulates 23.75 units, dividing by 24 gives 0.989583 units per hour, about 1.04% below the actual rate. This illustration concerns an integrated total. A sum of point samples estimates a different quantity and may need a measurement model.

### Case 2 · Two counts that cannot coexist

America/St_Johns on 1988-10-30 first appears for one minute, disappears when the clock returns to the preceding date, then reappears. Its total is 86,460 seconds. The previous date lasts 93,540 seconds. A first-to-last timestamp span crosses a different local date.

The synthetic [example](../replication/st-johns.csv) supplies 26 and 25 hourly points on the two dates. The first count allows 3,540 origins. The second allows 60. These sets are disjoint. The two durations sum to 50 hours, and their UTC union is one continuous 50-hour interval. It cannot supply 51 points from a single hourly grid. Counts of 26 and 24 are jointly feasible.

This is a necessary consistency check under a specified schedule. Inconsistent counts could reflect resets, duplicates, a different timezone, rounded timestamps, interval-end labelling or changing schedules. No particular cause follows. Joint feasibility cannot by itself demonstrate completeness.

## Related work and contribution

- Daniel Ollech (2023), [Economic analysis using higher-frequency time series. Challenges for seasonal adjustment](https://doi.org/10.1007/s00181-022-02287-5), *Empirical Economics* 64, 1375–1398. The discussion of daylight saving and daily aggregation motivates separating counts, totals and rates.
- Ben Joffe (2025), [The Smoital System](https://www.marspapers.org/paper/Joffe_2025contrib.pdf#page=17), p. 17, provides illustrative terrestrial day lengths. This project computes its own date-level coverage and time-grid feasibility. No table entries were imported from that publication.
- [IANA theory](https://data.iana.org/time-zones/tzdb-2026f/theory.html) explains representative regions, names and historical limits. [RFC 9636](https://www.rfc-editor.org/rfc/rfc9636.html) specifies TZif and its unspecified-time designation.

The research contribution proposed here is the combination of dated UTC pieces, exhaustive integer-second sampling histograms and a multi-date consistency test in a reproducible release. This is a limited prior-art check. It does not establish priority.

## Boundaries and next validation

This study uses a single upstream model. The second implementation checks calculations against the same rules. Independent archival validation would be a separate undertaking. The analysis omits leap seconds, clock drift, probabilistic missingness, mobile instruments, changes in phase, subsecond sampling and timestamps attached to interval ends. No real sensor data were used. The results are deterministic for this snapshot and require no sampling-based confidence intervals.

An extension should compare independently pinned tzdb editions, isolate revised historical observations, and report how many findings survive matching the common zone population. [Research note 02](REVISIONS.md) addresses that question in version 0.2.0.
