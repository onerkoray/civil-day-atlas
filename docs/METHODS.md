# Protocol and invariants

## Frame and time axis

Use the 312 identifiers in column three of zone1970.tab from [IANA 2026f](https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz). Each identifier contributes one record per Gregorian date from 1970-01-01 through 2025-12-31. An identifier can represent multiple territories. Prefixes in the explorer are labels from the identifier hierarchy. This is a retrospective reconstruction using a fixed edition, with no attempt to infer the rules known on an earlier publication date.

The analytical time axis is integer POSIX seconds from 1970-01-01T00:00:00Z with no leap seconds. All intervals include their left endpoints and exclude their right endpoints. The UTC source window is [1969-12-29, 2026-01-04), allowing three guard days at either edge. All absolute offsets must be less than one day. Adjacent constant offset periods are merged even when the abbreviation changes.

## Unspecified time

A TZif designation of `-00` indicates unspecified local time under [RFC 9636](https://www.rfc-editor.org/rfc/rfc9636.html). The raw offset field for such a period is retained only to maintain the UTC partition. We exclude every UTC date touched by an unspecified interval plus the immediately preceding and following calendar labels, clipped to the study period. This conservative rule also removes some potentially usable observations.

| Zone | First excluded date | First subsequent eligible date |
|---|---|---|
| Antarctica/Rothera | 1970-01-01 | 1976-12-02 |
| Antarctica/Troll | 1970-01-01 | 2005-02-13 |
| Antarctica/Vostok | 1994-01-30 | 1994-11-02 |

Excluded rows carry null measures. A skipped date is different. The time rules are specified and no UTC instant maps to that date. It has zero duration and zero point samples.

## Local dates as sets

For day index d, let L = 86,400d. For each UTC offset regime [a,b) with offset o seconds east of UTC, take the nonempty intersection of [a,b) with [L−o,L+86,400−o). The union of the resulting pieces is the exact preimage of that local date. Touching pieces form one UTC component. Separated pieces remain distinct even if their projections overlap.

Let T be the sum of the UTC piece lengths and U the length of the union of their projections onto local clock labels. Then

- Missing seconds = 86,400 − U.
- Repeated seconds = T − U. This counts the extra occurrences beyond the first.
- T = 86,400 − missing + repeated.

An ordinary run consists of consecutive dates with one full-day piece and a common offset. Every other eligible date is stored in the exceptions table. All exceptions in this snapshot have nonstandard duration. In principle, offset changes could cancel over a day while still affecting coverage.

## Clock grids

For a sampling period P and an integer-second grid origin r in [0,P), the observation times are r + kP for every integer k. A UTC piece [a,b) contributes

~~~text
floor((b − 1 − r) / P) − floor((a − 1 − r) / P)
~~~

Sum across pieces with the same r. For a fixed piece, membership changes only at endpoint residues modulo P. Sort those residues with 0 and P. Count at the start of each resulting interval and weight by the number of integer origins in it. This yields the histogram H(n) of origins producing n observations. Two invariants are checked for every stored histogram.

~~~text
sum H(n) = P
sum n H(n) = T
~~~

A fixed-period count converted to seconds differs from exposure by nP − T. For an integrated total divided by 24 hours, the relative rate error is 100 × (T − 86,400) / 86,400 percent for positive T and a nonzero comparison rate. A skipped date has no defined rate. The hourly and quarter-hourly counts in the data use r = 0. The explorer's slider shows a common shift in seconds. For a 15-minute grid it is taken modulo 900.

For multi-date audits, the program intersects the actual compatible origin sets. Per-date histograms alone would discard the common origin constraint. Integer seconds, a single zone, one fixed grid, no duplicates and complete observation of every submitted date are assumed.

## Verification design

The Rust engine partitions bounded UTC offset intervals. The second method compiles the preserved rules separately in slim form without the time cutoffs. Python ZoneInfo then probes the guarded UTC axis at 12-hour intervals and bisects changed intervals to the second. The test verifies that the bounded offset regimes exceed the probe spacing. It distributes skipped and repeated label intervals over dates, verifies ordinary ranges and checks point counts directly on the two UTC grids for each exceptional date. Any probe method could miss changes that reverse between probes. The transition-table comparison is a complementary check.

Brute force evaluates all origins for each distinct pattern of endpoint residues and piece lengths. The SQLite and Parquet comparison visits every date key and compares all fields, including nulls. These tests share a data source and a timezone compiler. They establish computational consistency under the stated model. They do not validate historical observance independently.
