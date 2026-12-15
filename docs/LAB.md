# When can the same UTC series give a different daily result?

**Research note 03 · Civil Day Atlas v0.3.0 · 14 December 2026**

[Interactive laboratory](../release/Lab.html) · [Replication SQL](../replication/lab.sql) · [Recorded output](../checks/lab-claims.txt) · [Data and import protocol](LAB-DATA.md)

### The experiment

Take a series with one observation on each UTC hour. On 4 January 1983, `America/Cancun` under IANA 2024a includes the 05:00 UTC reading and excludes 05:00 UTC the following day. Under 2024b those two decisions reverse. Each day holds 24 points. The difference between the two sums is exactly the entering observation minus the departing one.

For a controlled example, assign one to the departing observation and zero to all others. The daily maximum drops from one to zero, the sum drops by one and the mean falls by 1/24. A series that repeats exactly every 24 hours gives identical aggregates in these same windows. The synthetic observations in each experiment are held fixed across the two releases. The example data are [synthetic](../replication/cancun.csv).

**Estimand.** We measure the difference in a statistic when a release changes the set of UTC sample times assigned to the same date. We fix the grid, signal and statistic within each pair. The contrast is later minus earlier. We have no external truth against which to estimate empirical bias. A zero average signed contrast may coexist with large absolute differences.

## Population and conditioning

The [revision study](REVISIONS.md) records 178,914,560 logical adjacent comparisons in 307 common identifiers for 1970–2019. The laboratory conditions on all **22,843 events** where a UTC date window changed. They cover 22,841 distinct identifier-date labels. The same identifier and date may change again. We retain these repeats and weight each adjacent event once. Unchanged windows would agree identically under these paired inputs. Rates below are conditional on changed windows.

We aggregate point values by sum, arithmetic mean, minimum and maximum. A sum of points has no implicit duration factor. Neither a time integral nor the extrema of an unobserved continuous process can be inferred from it. The UTC grid has period P of 3,600 or 900 seconds. Origin o is an integer from zero through P−1. A point has index k and time kP + o relative to UTC midnight on the labelled date. Signed indices permit points on neighbouring UTC dates.

Each interval [a,b) contributes all integers k from ceil((a−o)/P) up to, but excluding, ceil((b−o)/P). The set can change only at an endpoint residue modulo P. We split the origins there and evaluate one representative per class. An origin shift within a class preserves the indices. The artificial waves are defined on those indices, so this compression is exact for the specified designs. It would require reconsideration for a signal defined on continuous absolute time.

## Five specified signals

All values lie in [0,1]. For each release pair, one signal is evaluated on the union of the two point sets. Both statistics use the same value for each shared index.

| Signal | Design | Positions evaluated |
|---|---|---|
| Constant | One at every index | One |
| Daily triangle | Discrete triangle with a 24-hour cycle | Every possible trough index modulo one day |
| Weekly triangle | Discrete triangle with a seven-day cycle | Every possible trough index modulo one week |
| Pulse | One at a single index, zero elsewhere | Each distinct index in the union |
| Dip | Zero at a single index, one elsewhere | Each distinct index in the union |

For triangle period L in samples, take r = (k − phase) mod L in [0,L). The value is min(r,L−r)/(L/2). A complete cycle has mean 1/2. Any two contiguous full-day grids of equal cadence contain every daily phase once. The weekly cycle generally lacks this cancellation. The isolated peak and dip represent a one-sample event, so their physical duration is unspecified. Pulse comparisons across cadences do not follow one fixed-width storm or outage.

First average evenly over positions for each signal and grid class. Weight that result by the number of represented events times the number of integer origins in the class. Divide by 22,843 × P. The maximum absolute contrast uses the largest value across all represented trials. The five signals have separate results. Pooling all trial rows equally would overweight designs with many positions. No simulation seeds, fitted parameters or probability model for real sensors enter the analysis.

## Results

With an hourly grid aligned to the hour, all 22,843 events change at least one timestamp. **22,612** preserve the sample count. The analogous quarter-hour figure is **22,611**. Varying the origin reveals a different pattern.

| Cadence | Event-origin pairs | Identical sets | Equal count, different sets | Different counts |
|---|---:|---:|---:|---:|
| Hourly | 82,234,800 | 5,873,400 | 75,540,600 | 820,800 |
| 15 minutes | 20,558,700 | 0 | 20,349,900 | 208,800 |

For `Pacific/Niue` on 1 January 1970, the transition from 2021a to 2021b shifts the window by 30 minutes. Hourly offsets from 0 through 1,799 seconds select 23 shared readings out of 24. Offsets from 1,800 through 3,599 seconds select identical sets. Both groups have 24 observations in each release. A half-hour change in the schedule can make the release difference invisible.

| Experimental share with a changed statistic | Hourly | 15 minutes |
|---|---:|---:|
| Constant, mean | 0% | 0% |
| Daily triangle, mean | 0.928439% | 1.028579% |
| Weekly triangle, mean | 91.764357% | 99.999974% |
| Pulse, maximum | 7.544974% | 7.556614% |
| Dip, minimum | 7.544974% | 7.556614% |

For an hourly weekly triangle the signed mean contrast averages to exactly zero over phases, while the mean absolute contrast is about 0.009649 on the unit scale. Rotating any fixed sample through all phases averages its value to one half. This explains the cancellation. The large discrepancy between the two triangular designs shows why these percentages cannot be carried over to an arbitrary series. See all 40 combinations in the [summary](../release/lab/summary.csv).

## Sharp bounds without choosing a waveform

Let A and B be the sampled sets, m and n their positive sizes, and c their intersection size. For arbitrary values in [0,1], the following are the largest possible absolute changes for each statistic considered separately.

| Statistic | Bound |
|---|---|
| Sample sum | max(m,n) − c |
| Sample mean | 1 − c / max(m,n) |
| Minimum or maximum | 0 if A = B, otherwise 1 |

For the sum, shared terms cancel. Assign one to all points exclusive to the larger set and zero elsewhere. For the mean, subtract the two uniform weight vectors on the union. The coefficients sum to zero, so their positive mass equals half their absolute mass. The overlapped probability is c / max(m,n). Assign one to positive coefficients and zero to negative coefficients to attain the bound. A peak or dip at a single exclusive index attains the extremum bound. The probability of changing the maximum in the uniform pulse experiment is the fraction of the union belonging to exactly one set.

The largest mean bound across the included windows is **0.125** at each cadence. This is a fraction of the input range. It is not a percentage error relative to a particular mean. For bounded observations in [L,H], the mean and extrema bounds scale by H−L. For an unequal-count sum, translating all values by L also adds L(n−m) to the contrast.

## Checks and limits

The Rust kernel computes exact integer statistics for 110,670 paired trials on 194 grid classes covering 88 ordered window pairs. A second Python implementation enumerates candidate timestamps, checks boundaries and all interior endpoint residues, regenerates every signal, tests the bounds, and reconstructs all 40 summaries with rational arithmetic. The browser calculates its own series and was checked on all 331 change blocks, with one selected configuration per block. [Numerical check](../checks/lab.txt) · [Browser check](../checks/browser-lab.txt).

These are deterministic consequences of one upstream rule family. The tests share the historical ledger. They cannot establish historical timekeeping practice, the frequency of these waveforms, sensor reliability or the effect on a real study. The matched sample excludes identifiers absent from any edition. The examples are selected for explanation and the experiment has not undergone independent peer review. A real-world validation would need measured series, documented timestamp semantics and a separate rights review.
