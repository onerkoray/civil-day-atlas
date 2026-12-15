# Study 09 methods and field guide

[Report](BENCHMARKS.md) · [Protocol](../benchmarks/protocol.md) · [Requests](../benchmarks/requests.csv) · [Response manifest](../benchmarks/sources.json) · [Rights](../benchmarks/NOTICE.md)

## Design and provenance

The [study 08 inclusion rules](INFERENCE-DATA.md) define the early edition, anchor coordinate and differing date windows in 2002–2019. We use the original catalogue projection. The split excludes every identifier that appeared in the study 07 primary roster or study 08 draw, including unsampled years of those identifiers. The remaining eligible units contribute every qualifying year. Identifiers need not correspond to geographically independent systems.

The [plan hashes](../benchmarks/plan.sha256) record the internal protocol and request list. There was no external registration. Following a workspace reset the plan and list were reconstructed and matched against their earlier digests. The 216 responses in this distribution were collected again. The release pins this retrieval. Agreement on headline results does not establish byte identity with a previous retrieval.

Each request covers the first through last eligible date of a zone-year plus one UTC day on either side. Each pair uses identical requested coordinates. Open-Meteo returns the nearest ERA5 grid series with elevation adjustment disabled. POWER supplies corrected MERRA-2 precipitation for the RE community. The products can refer to different grid cells. All 216 responses passed the source checks. There are 969,936 new hourly labels and 546,456 earlier labels, including padding and intervening dates. Archive digests and the time-zone files are pinned in the [input register](../benchmarks/lock.json).

## Independent checks

Before matching station coordinates, 73,389 differing dates in 539 zone-years and 133 identifiers pass the whole-hour and date exclusions. Of these, 6,394 lack a qualifying catalogue match. The calendar check includes these dates. Each date has an early edition and the 2026f reference. The [clock register](../benchmarks/clocks.csv) covers 672 compiled TZif files from 19 editions. Python ZoneInfo evaluates local date membership at seconds 0, 1800 and 3599 of each UTC hour from −24 through +47 relative to UTC midnight of the date. This gives 31,704,048 membership comparisons. A separate Linux glibc check tests quarter-hour labels, giving 42,272,064 comparisons. The implementations share upstream rules and compiler provenance. This checks the programs on a finite grid.

The Rust kernel sums complete hours in integer hundredths of a millimetre. For an interval starting at 05:00 UTC the ERA5 label is 06:00 and POWER uses 05:00. The shifted control uses the 05:00 ERA5 label on purpose. In the rounded control each POWER hour is rounded to 0.1 mm, with ties upward. Python independently assigns raw intervals by their midpoints and checks 64,524 pairs, comprising 16,492 original ERA5 pairs and four variants for each of the 12,008 new dates. A wet day has a total at or above the threshold. Reversing the editions reverses the sign of a switch.

## Tables

The [SQLite database](../release/benchmark/benchmark.sqlite) has matching CSV exports under `release/benchmark/`. Keys are case sensitive. All fractions use a scale from 0 to 1. Numeric precipitation fields and threshold `cut` are hundredths of a millimetre. The interface converts them to mm. The research CSV exports preserve full precision. The interface CSV exports use formatted display values.

| Table | Key and interpretation |
| --- | --- |
| cases | One row per zone and ISO day. Early and reference windows are half-open start:end intervals in seconds relative to UTC midnight. A vertical bar separates pieces. Lost and gained count outgoing and incoming UTC hours. |
| calendar | Early edition, unique zones within edition, dates and Python probe count. Identifiers can recur across editions. |
| totals | Sample, zone, day and model. Old and new totals, signed delta (new minus old) and wet_move (+1 enters, −1 leaves, 0 unchanged). |
| audit | Earlier date count, matched pairs and the study 08 design estimate with lower and upper limits. |
| paired | One new date per zone. Prefixes e, p, r and s denote ERA5, POWER, rounded POWER and shifted ERA5. Suffixes 0 and 1 denote early and reference. Moves are signed. Change flags describe any difference in totals. |
| events | Subset where either product switches at 100 hundredths. The interactive threshold control recomputes from paired totals. |
| sweep | Counts at five thresholds. Joint counts both directions. Either is the union. Same and opposite directions partition the intersection. |
| by_zone, geography, pooled | Counts by identifier, by IANA prefix and overall. Years count zone-years. Equal-zone fractions average the within-zone fractions. |
| deletions | Remaining ERA5 and POWER rates and shared fraction of the remaining union after omitting one identifier. |
| shift_rates | Unweighted results by sample, outgoing and incoming hours. POWER is unavailable for replay rows and is null there. |
| attribution | Counts of changed decisions and sums of signed and absolute diagnostic terms. |
| scorecard | Observed fractions, comparison limits and Boolean outcomes. Bounds are inclusive for transfer. The two directional differences must be positive. Joint share must be below 0.5. |

For a date let E, P and R denote signed changes in ERA5, POWER and rounded POWER. The gap P − E equals the rounding term P − R plus the residual R − E. The signed identity holds for every date. Magnitudes need not add. Raw and rounded disagreements compare indicators of a nonzero change with the ERA5 indicator. The label flip compares wet-switch indicators between correct and shifted ERA5. The decision flip compares indicators of any change.

## Reproduction

~~~sh
python tools/benchmark_source.py
python tests/benchmark_contract.py
python tests/libc_reference.py
~~~

The last command needs Linux with glibc. The [SQL queries](../replication/benchmark.sql) can be run directly against the included database. Compare the [recorded results](../checks/benchmark-claims.txt). Use the [full build guide](REPRODUCE.md) to regenerate the study. Keep the [attribution notice](../benchmarks/NOTICE.md) with extracts.
