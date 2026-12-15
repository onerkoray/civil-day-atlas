# When does a clock revision change a wet day?

Study 09 · Civil Day Atlas 1.0.0 · 14 December 2026

[Interactive results](../release/Benchmarks.html) · [Methods](BENCHMARK-DATA.md) · [Evaluation plan](../benchmarks/protocol.md) · [Replication queries](../replication/benchmark.sql) · [Source credits](../benchmarks/NOTICE.md)

## A worked example

For the fixed grid request associated with `America/Mexico_City` on 14 October 2003, edition 2001d starts the local date at 06:00 UTC. Edition 2026f starts it at 05:00 UTC. Both dates last 24 hours. One hour at the start enters the total and one at the end drops out. The ERA5 sum falls from 1.30 to 0.60 mm. The NASA POWER sum falls from 1.03 to 0.90 mm. Both cross the 1 mm threshold. The identifier names a time zone. The request used 21.3333° N, 98.6667° W, away from the city centre.

The hourly values stay fixed within each product. The exercise measures the sensitivity of a reconstructed daily statistic to the edition used for aggregation. It cannot establish which rules people followed at the time.

## What replicated?

The replay matched all **16,492** earlier ERA5 date pairs and their threshold decisions. We then examined all **12,008** eligible dates from 108 zone-years in 42 identifiers absent from both earlier precipitation samples. Each date receives equal weight in the primary comparison. A switch means a date meets the threshold in exactly one of the two editions.

| Planned comparison | Observed result | Outcome |
| --- | --- | --- |
| New ERA5 switch fraction inside the earlier 0.906–1.485% interval | 197 / 12,008 or 1.641% | Outside |
| POWER changes more totals than ERA5 | 7,255 versus 3,259 | Met |
| The difference persists after rounding POWER hours to 0.1 mm | 4,247 versus 3,259 | Met |
| Both products flag fewer than half the dates in the union | 20 / 384 or 5.208% | Met |

The old 1.196% estimate and design interval refer to the 66,995 dates in the [study 08 frame](INFERENCE-DATA.md). The new identifiers form a subset of that frame selected by exclusion from earlier samples. The interval does not provide prediction coverage for this subset. The missed benchmark is descriptive. It is insufficient evidence to reject the survey design.

## Similar counts conceal different dates

NASA POWER flags 207 dates. Of the 384 distinct dates with a switch, 177 are exclusive to ERA5, 187 exclusive to POWER and 20 shared. All 20 shared switches have the same direction. Agreement on the numerous dates with no switch would mask this difference. At 0.5 mm, one shared switch goes in opposite directions.

| Threshold in mm | ERA5 | POWER | Both | Either |
| --- | --- | --- | --- | --- |
| 0.5 | 214 | 205 | 20 | 399 |
| 1 | 197 | 207 | 20 | 384 |
| 2 | 174 | 161 | 18 | 317 |
| 5 | 126 | 111 | 15 | 222 |
| 10 | 73 | 56 | 8 | 121 |

## The products agree on the change, not on the threshold

**Addendum, version 1.2.0.** The 20 shared switches are 5.9 times the 3.4 expected if the two sets of flags were independent. The low overlap therefore does not mean that the products disagree about what the edition change does to a day.

The change itself, the new total minus the old, is a better comparison than the switch flag. Where both products change a date's total by at least 0.5 mm, they move it in the same direction on 608 of 624 dates (97.4%). At 1 mm the figure is 234 of 239 (97.9%). Over all 12,008 dates the two changes correlate at r = 0.49. A change depends on rain in a few exchanged hours, so it correlates less than the daily totals themselves (r = 0.69).

A switch also needs the daily total to lie near 1 mm in that product, and the two products seldom put the same date near the threshold. On the 177 dates flagged only by ERA5, POWER moved the same way on 142 but stayed wet on 111 and dry on 66. On the 187 dates flagged only by POWER, ERA5 stayed below 1 mm in both editions on 137 and left the total exactly unchanged on 104. There, ERA5 has no rain, or equal rain, in the exchanged hours.

| Both products change the total by at least | Dates | Same direction |
| --- | --- | --- |
| 0.01 mm | 3,040 | 84.57% |
| 0.1 mm | 2,011 | 90.10% |
| 0.5 mm | 624 | 97.44% |
| 1 mm | 239 | 97.91% |

The switch rate depends on the product's rainfall distribution near the threshold as well as on the calendar. A transfer test of switch rates across products or zones mixes the two. A test of the direction and size of the change separates them. These comparisons were added after the planned evaluation and are exploratory.

## How much depends on the sample?

Giving every identifier equal weight changes the two rates to 1.274% and 1.155%, reversing their order. Of 42 single-identifier exclusions, only removing `Antarctica/Casey` brings ERA5 inside the earlier interval, at 1.321%. Casey contributes 56 ERA5 and 82 POWER switches across 1,335 dates. All 1,325 observations exchanging three hours in each direction come from that identifier. We retain it in the main estimate. The separate effects of location and a three-hour change cannot be identified here.

On dates exchanging exactly one hour in each direction, ERA5 switches on 131 of 10,042 new dates and 173 of 15,499 earlier ones. These unweighted comparisons are exploratory. The identifier prefixes are unevenly represented, with only one African and one Pacific identifier in the new sample. Adjacent dates can share weather systems. The rates have no area, country or population interpretation.

## What data handling changes

Rounding POWER before summing reduces disagreement over whether the daily amount changed from 4,434 to 2,560 dates. A deliberately incorrect ERA5 timestamp convention changes the wet-switch decision on 294 dates. This compares flags date by date. Differences in net counts can be much smaller.

Rounding is one diagnostic. Product grids, model physics and precipitation estimates also differ. Neither series provides observed ground truth. The results measure sensitivity of these archived estimates to aggregation and precision.

[Addendum queries](../replication/benchmark.sql) · [Inspect the 384 events](../release/benchmark/events.csv) · [Recorded SQL output](../checks/benchmark-claims.txt) · [Reproduction guide](REPRODUCE.md)
