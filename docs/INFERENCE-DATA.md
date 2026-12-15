# Study 08 methods and field guide

[Report](INFERENCE.md) · [Design](../inference/design.md) · [Draw](../inference/draw.csv) · [Archive manifest](../inference/sources.json) · [Attribution](../inference/NOTICE.md)

## Frame and sampling unit

A zone-year is an exact IANA identifier and one calendar year in the [study 06 horizon panel](DEPTH-DATA.md). We retain the annual intersection rule including the late edition. The comparison uses only the early and 2026f windows. Inclusion is conditional on those windows differing. Count exclusions sequentially in this order.

1. Remove 1 January and 31 December.
2. Remove a date if either window is empty.
3. Require every endpoint to be an integral number of UTC hours.
4. Require an exact catalogue timezone match with valid coordinates. Do not bridge renamed identifiers.

The catalogue file has the same digest as the [study 05 source pin](../coverage/sources.json). The DuckDB projection keeps valid coordinates and non-null zones, sorting by timezone and station ID. Select the station with the smallest SHA-256 digest of `anchor|zone|station` using the literal prefix anchor and the exact text identifiers. Fix its coordinates for all years. This fixes the outcome universe before sampling. It does not randomize locations within a zone.

Each nonempty stratum h is one IANA prefix crossed with one period, early (2002–2009) or late (2010–2019). Within h let N be the count of eligible zone-years. Take n = min(N, max(4, ceil(N/5))). Rank units by the hexadecimal SHA-256 of the UTF-8 string `seed|zone|year` with the published [seed](../inference/design.md). Treat the keyed ordering as a pseudorandom permutation under the original seed draw. Use the first n without replacement. Every eligible date in a selected unit has probability n/N. An unselected eligible unit has the same positive probability as a selected peer. Outside the frame, the sampling probability is zero.

## Hourly support

[Weather data by Open-Meteo.com](https://open-meteo.com/) · [Historical API definitions](https://open-meteo.com/en/docs/historical-weather-api). Requests use ERA5, nearest grid cell, GMT, precipitation and `elevation=nan`. Query from one day before the first affected date to one day after the last. Supporting hours do not enter the estimand unless a window selects them. Response positions are grid coordinates. Requested positions come from the catalogue.

As in study 07, for interval [a,b) sum the hourly observations with UTC end labels a < t ≤ b. Convert decimal millimetres to integer hundredths. A wet switch occurs when exactly one of the two totals reaches 100 hundredths. A duration change compares the total number of hours. Missing required inputs halt the build. Original response bytes, URLs, response coordinates, digests and normalized value hashes are included.

## Estimators

Let y be the event count in one zone-year and d its eligible date count. Let D = 66,995 be the known number of eligible dates. Use the [standard stratified sample total and finite population variance](https://online.stat.psu.edu/stat506/Lesson06) divided by the fixed denominator and its square respectively.

- Estimated total T = sum over strata of N times the sample mean of y.
- Primary rate = T / D. Design variance = sum over strata of N(N − n) times the within-stratum sample variance of y divided by n, all divided by D². Census strata contribute zero, including singleton strata.
- Design interval = estimate plus or minus 1.959964 standard errors. This normal approximation has no exact finite-sample guarantee. Neither estimate nor interval is clipped.
- The raw rate uses unweighted sample events and dates. The ratio estimate divides T by the analogous expanded estimate of D. It need not be design-unbiased.

The design treats potential outcomes as fixed. Independent selections within distinct strata and sampling without replacement within a stratum determine the variance. No weather independence assumption across dates is required for this finite-frame calculation. Weather measurement error, station choice and model revisions remain outside the variance.

## Resampling and diagnostic checks

The [Rust engine](../src/bin/resample.rs) uses SplitMix64 with starting state `0x436976696c446179`, rejection sampling to avoid modulo bias and lexicographic group iteration. For each of 9,999 survey replicates, draw n−1 complete units with replacement among the n sampled in each non-census stratum. Use the same picks for all three outcomes. If m is the observed sample mean and b the replicate mean, the rescaled stratum contribution is

~~~text
N × [m + sqrt(1 − n/N) × (b − m)]
~~~

The conditional variance of b is the sample variance divided by n for a draw of size n−1 from the empirical distribution. The correction therefore reproduces the analytical design variance. Census contributions stay fixed. Divide summed contributions by D. The rescaled totals can be fractional. Report central percentiles using linear interpolation at (B−1)p. These intervals share the design's sparse-stratum limitations.

The separate study 07 sensitivity calculation holds product pairs together and reuses the whole-hour sample. Form fixed non-overlapping 7- or 30-day blocks per location starting from Gregorian ordinal 1, whole locations, or connected components linking locations at spherical distances up to 1,500 or 3,000 km (radius 6,371 km). Keep only represented dates. Resample as many whole blocks as observed with replacement. Recompute (POWER events − ERA5 events) / sampled dates in every draw. Report the leave-one-block-out extrema separately. Time blocks can split sequences across boundaries. Spatial groups can chain. These are illustrative ranges on selected locations.

The calendar control repeats the sample design 4,999 times using SHA-256 orderings of `calendar-check|replicate|zone|year`, beginning at 1. Calculate duration totals and intervals without new weather requests. Coverage is the fraction containing 861 / 66,995. Sampling variation in that check alone is roughly 0.32 percentage points of conventional Monte Carlo standard error. Lag diagnostics compare dates in the same selected zone-year separated by exactly 1, 7 or 30 days.

## Output dictionary

Read [inference.sqlite](../release/inference/inference.sqlite) or the CSV of the same relation name. Rates are proportions unless a display converts them. Preserve text IDs and the [notice](../inference/NOTICE.md).

| Relation | Fields and unit |
|---|---|
| `frame` | All 6,736 matched zone-years. `diff` covers early disagreements. `edge`, `empty`, `partial` and `aligned` partition that count. `prior` flags study 07 zone-years. `population` and `draws` are N and n, zero outside the frame. `position` is the within-stratum rank |
| `scope` | Stratum totals. `previous` counts prior whole-hour dates and `eligible` counts current matched dates |
| `daily` | Selected site and date, early and reference window endpoints in seconds relative to midnight UTC. Separate spans use a vertical bar. `old_centi` and `new_centi` are precipitation totals in hundredths of a millimetre |
| `switches` | Crossing dates with expansion factors given by `population / draws` |
| `clusters`, `components` | Sampled unit event counts and stratum contributions. `variance` is on the total scale |
| `estimates` | Design estimate, standard error, normal and rescaled limits, denominator diagnostics and known control when available |
| `blocks`, `draws` | For the survey, a, b and c are wet-switch, rain-change and duration-change counts. For study 07 these fields are POWER events, ERA5 events and dates. `population=0` in blocks identifies the study 07 diagnostic |
| `membership`, `sensitivity` | Connected component membership by site, contrast summaries and deletion ranges |
| `calibration`, `validation`, `lag_pairs` | Repeated calendar samples, summary and separate exact-lag counts |

## Reproduction

~~~sh
python verify.py
python tools/survey_source.py
python tests/inference_contract.py
~~~

The optional `python tools/survey_source.py --catalogue` checks the Parquet projection with DuckDB. For the full build follow [the reproduction protocol](REPRODUCE.md). The standard build needs no network. The [contract test](../tests/inference_contract.py) sums the raw end labels independently of the primary interval implementation, computes exact rational variances using pairwise squared differences and compares the released CSV and SQLite records. [Replication SQL](../replication/inference.sql) and [recorded output](../checks/inference-claims.txt) reproduce the findings. To include the [LaTeX tables](../release/inference/Tables.tex), load booktabs and graphicx and use an input command. Preserve the full attribution notice with exported tables.
