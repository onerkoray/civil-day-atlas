# Historical tables and reproduction

All release identifiers sort lexically within this frozen sample. Date boundaries and UTC intervals are half-open. All text is UTF-8. Open [revisions.sqlite](../release/history/revisions.sqlite) for queries. The [CSV tables](../release/history/) carry the same names and column order. The comparison unit is one exact zone identifier and calendar date.

## Reading the files

- `panel` stores 27,467 blocks of consecutive eligible dates. Within each block all 33 relative windows are constant across dates. Use `n_dates` as weight. `start_date` is inclusive and `until_date` exclusive. `initial` and `latest` are endpoint windows. Flags `ever_changed`, `net_changed` and `ever_duration` compare window history, endpoints and duration history respectively. The `hidden_*` flags refer to duration other than 86,400 seconds with 24 top-of-hour points in every, any, first or last edition.
- `changes` has one row per changed block and adjacent pair. Join on `block` or use the SQLite view `events`. Each measure applies to **one date**. Multiply by `n_dates` to aggregate. `old_s`, `new_s`, `shared_s`, `removed_s` and `added_s` are seconds. `old_ticks` and `new_ticks` count UTC hour boundaries in the respective sets. `kind` is `duration` or `membership`, the latter reserved for equal lengths.
- The SQLite view `trajectories` carries the latest applicable window forward for each block and edition. The command below translates windows into concrete UTC instants. Stable dates also appear. An unmatched identifier, invalid date or guard returns an error.
- `steps` has every adjacent pair, including zeros. `editions` holds totals and contrasts with 2020a. `nonstandard` counts durations other than one ordinary day. `hidden` applies the aligned hourly criterion.
- `roster` records presence, edition count and absent releases. `excluded` gives guarded intervals and affected releases. Release lists use a vertical bar.
- `pairwise` holds the adjacent and endpoint comparisons under pair-specific eligibility. `outside_roster` counts changed dates outside the fixed identifier roster. `pair_zones` gives detail for zones with at least one change in each comparison. `balanced` denotes inclusion in the common roster.
- `windows.csv` is the Rust intermediate, separate from SQLite. It gives maximal constant intervals of day ordinals for each profile. Ordinal zero is 1970-01-01. `summary.json` reports fixed-cohort totals. Adjacent counts include repeat changes.

Window encoding uses signed seconds relative to 00:00 UTC on the **labelled date**. Each `left:right` interval includes left and excludes right. Vertical bars separate disjoint pieces. Negative starts and ends over 86,400 are valid. `skipped` represents an empty set. `NA` is reserved for unspecified or guarded profile dates. For example, `-12600:73800` on 1977-10-20 begins on the preceding UTC date at 20:30 and ends at 20:30 UTC on the labelled date.

## Source lineage

The root [history directory](../history/) holds source material. `sources.json` pins archive URLs and SHA-256 hashes. The index date is the displayed last-modified date in the [archive index](https://data.iana.org/time-zones/releases/). It is not used to infer official publication time. `rules.json` maps each edition to original member digests and stripped records in `objects/`. Object filenames are content hashes. Materialization recovers the nine rule and link files for each edition. `roster.csv` maps releases and identifiers to profiles. Profiles deduplicate equal bounded offset and uncertainty sequences in `periods.csv` and `masks.csv`. IDs are internal to this build. `lock.json` covers the derived input set. All source extraction follows the [rights review](RIGHTS.md).

A profile spans POSIX seconds [−259200, 1767484800), using the same guards as the main study. Only the first 18,262 local dates enter these comparisons. A `-00` interval excludes its intersected UTC dates plus one neighbouring day on both sides. In the balanced analysis we exclude each guarded date even in releases where its time is known. Pairwise masks take the union within each pair.

## Commands

From the package root, with Python 3.12 and no additional packages, run

~~~sh
python tools/history_source.py
python tests/revisions_test.py
python tools/trace.py Asia/Tehran 1979-05-27 --changes
python tools/trace.py America/Cancun 1983-01-04
~~~

The first three data rows of [the short trace](../replication/tehran.csv) show the baseline and both changes. The last command returns every edition. The [SQL examples](../replication/revisions.sql) run against the historical database. [Expected results](../checks/history-claims.txt) use unrounded counts.

The [standard build](REPRODUCE.md) includes both studies. To check the alternative compilation and original input archives on Linux with zic, use

~~~sh
python tests/history_reference.py
python tools/history_source.py --archive-dir PATH_TO_ARCHIVES
~~~

Name each local file by its release, for example `2020a.tar.gz`. Alternatively, `python tools/history_source.py --fetch` retrieves only the pinned archives over HTTPS. This optional replay requires network access. Rule objects and normalized inputs for the ordinary build are already included. A mismatching archive hash, licence, identifier, profile or derived input stops verification.
