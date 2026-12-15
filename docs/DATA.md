# Data dictionary

## Analytical layer

Open `release/atlas.sqlite` in SQLite 3.37 or later, or read `release/daily.parquet` with a Parquet reader. The SQLite view `daily` and the Parquet table have identical keys and measures. Dates are ISO text in SQLite and logical dates in Parquet. Use both `zone` and `date` as the key.

| Field | Meaning |
|---|---|
| zone | Exact identifier from zone1970.tab |
| date | Local calendar date |
| status | ordinary, excluded, skipped, split, short, long, or other |
| seconds | Length of the union of UTC intervals mapped to this date |
| missing_s | Local wall-clock seconds with no occurrence |
| repeated_s | Extra seconds of wall labels already seen |
| components | Number of disjoint UTC intervals after merging touching pieces |
| hourly_ticks | Point count at integer multiples of 3,600 seconds since the epoch |
| quarter_ticks | Point count at integer multiples of 900 seconds since the epoch |

Classification gives priority to excluded, skipped and split before short or long. For all positive-length dates less than 24 hours use `seconds > 0 AND seconds < 86400`. The SQLite view `audit` adds `hourly_error_s` and `quarter_error_s`, computed as ticks × period − seconds, and `fixed_rate_error_pct` as defined in [Methods](METHODS.md). A positive error describes an overstatement. Excluded measures are null.

## Compact tables

The files in `release/tables/` match the SQLite tables of the same name. All `until_date` values and interval endpoints labelled as ends are exclusive. An ending date of 2026-01-01 is valid.

| File | Grain and use |
|---|---|
| runs.csv | Ordinary dates compressed by zone, from_date, until_date, offset_s |
| excluded.csv | Guarded date ranges by zone |
| exceptions.csv | One record per exceptional date. All daily measures except status |
| pieces.csv | One UTC regime slice per exceptional date and one-based piece index. Start and end are POSIX seconds. Offset is signed seconds east of UTC. Skipped dates have no pieces |

`release/phase_counts.csv` and the SQLite table `phase_counts` have the key (zone,date,period_s,ticks). `origins` counts integer-second offsets producing that number of point observations. Only positive frequencies for exceptional dates are stored. For an ordinary date every hourly phase gives 24 points and every quarter-hourly phase gives 96. Do not infer values for excluded dates.

[By-zone summary](../release/by_zone.csv) includes all representative IDs. [Duration summary](../release/durations.csv) covers exceptions only. [Headline results](../release/results.json) include the number of dates where counts vary with hourly origin and the number where some origin gives exactly 24 readings despite nonstandard duration.

## Inputs and export conventions

`input/offsets.csv` contains a bounded partition for each zone. Always apply `input/unspecified.csv` and the guard rule. `input/zones.txt` defines coverage. `input/rules/` holds the retained rule records. The original file digests and local transformations are documented in [the source manifest](../input/snapshot.json).

Browser day exports include the baseline measures and the fields `shift_s`, `shifted_hourly_ticks` and `shifted_quarter_ticks`. The global index exports only baseline fields. Its headline totals are global and stay fixed when filtering. Each CSV uses UTF-8 and a header row. The dashboard uses ISO dates in results. The operating system may localise the date control.
