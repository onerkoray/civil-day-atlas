# Laboratory protocol and data dictionary

The [experiment](LAB.md) is available locally in [Lab.html](../release/Lab.html). It runs in a browser without installation. The **Short day** preset shows the first date of a change block. The zone and block controls reach every revision in the fixed sample. Use the sampling slider to move the grid relative to UTC, and the position slider to change the signal. When a new grid or waveform is selected, check the position again. **Export UTC series** writes the union of the required timestamps for the displayed date. The lower panel reports the full experiment.

## Bring a single UTC series

To reproduce the **Lost peak** example from the package root with Python 3.12, run

~~~sh
python tools/compare_day.py America/Cancun 1983-01-04 2024a 2024b replication/cancun.csv
~~~

The output matches [the expected JSON](../replication/cancun.json). The [input](../replication/cancun.csv) contains 25 synthetic points. Both 24-point sets use the middle 23.

The positional arguments are zone, labelled local date, old release, new release and CSV path. Options `--period 900` and `--origin 300` select 15-minute point readings five minutes after grid boundaries. The defaults are 3,600 and zero seconds. The origin must be an integer from zero through period minus one. Any two distinct editions in the matched panel can be compared. The sign follows the command order. The output includes removed and added timestamps, shared count, summary values and new minus old differences. Counts are integers. Numeric statistics are exact fraction strings for the supplied decimals. Empty windows give null statistics and null changes where applicable.

The importer checks the following contract.

- Provide UTF-8 CSV with header `utc,value`, one observation per row. Use `YYYY-MM-DDTHH:MM:SSZ` at integer seconds. Leap seconds, UTC offsets and subsecond timestamps are unsupported.
- Supply the exact union of the two required point sets. Include each shared time once. No padding or unrelated dates are accepted. Use `python tools/trace.py ZONE YYYY-MM-DD` to inspect the UTC intervals. The start is included and the end excluded.
- Values are signed decimal numbers with optional leading minus, up to 30 digits before the decimal point and 24 after it. No thousands separators, exponent notation, nulls or duplicate times. The importer accepts values outside [0,1]. The laboratory's unit bounds require appropriate scaling.
- Browser exports use up to 15 decimal places for values. Repeating fractions are rounded. The integer trial tables are authoritative for the unrounded synthetic designs. The file name includes block, new version, signal, cadence, origin and slider position. The pulse and dip slider uses the zero-based rank in the sorted union. Its stored phase in the database is the corresponding signed grid index.
- Files remain local. No dataset supplied by a researcher is included in the release. The importer has no upload, imputation or automatic discovery step. Use observations whose timestamps denote points. Interval-end meter totals need a different assignment rule.

## Analytical tables

[lab.sqlite](../release/lab/lab.sqlite) and the [CSV directory](../release/lab/) hold the experiment. ISO dates are Gregorian. All time offsets are signed POSIX seconds from UTC midnight of the date label unless described as a grid index.

| Table | Key | Meaning |
|---|---|---|
| `cases` | block, version | Each historical change block, its previous and new release, zone, inclusive start, exclusive end, weight in dates and geometry key |
| `geometries` | geometry | Ordered pair of [encoded windows](HISTORY-DATA.md) and sum of represented event weights |
| `grids` | grid | Geometry, cadence and half-open integer sampling offset class [start_s, until_s). Fields old_n, new_n and shared_n give set sizes. Mean bounds use numerator and denominator, other bounds are integers |
| `trials` | grid, signal, phase | Exact integer statistics. Divide each sum, minimum and maximum by scale. For a mean divide the scaled sum by the appropriate count. Pulse and dip phase is an absolute signed grid index relative to the date, triangle phase a trough residue and constant phase zero |
| `effects` | grid, signal, measure | Position count and changed count. Divide signed_num and absolute_num by denominator and trials_n for the average. Divide peak_num only by denominator for the largest absolute difference |
| `summary` | cadence_s, signal, measure | Weighted share, mean signed difference, mean absolute difference and maximum absolute difference. Decimal fields are rounded to 12 significant digits. Exact fields are fractions or integers stored as text |

The SQLite view `exposure` joins grids and geometries. Its `mass` equals represented events times number of origins. View `paired` provides normalized signed differences for each trial. `report.json` gives sample accounting. Zero-offset rows start at zero. `extreme_bound` is also the indicator of unequal sample membership. Do not sum `mass` across the rows of a one-to-many join to trials without first averaging over positions. [Worked SQL](../replication/lab.sql) and [expected output](../checks/lab-claims.txt) are included.

## Reproduction

`python tools/build.py build` creates all laboratory outputs from the historical ledger, using a destination that does not yet exist. The function first verifies the source data, then builds history, simulations and the three readers. The project has no required external Rust crate or Python package for the compact build. For tests on the included release, use

~~~sh
python tests/lab_contract.py
python tests/series.py
~~~

With the optional browser environment from [reproduction](REPRODUCE.md), also run `python tests/browser_lab.py`. The dense build includes the baseline Parquet file. The laboratory uses SQLite and CSV in both builds.
