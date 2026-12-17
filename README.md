# Civil Day Atlas

[Zenodo · 1.2.0](https://doi.org/10.5281/zenodo.25235365) · [ORCID](https://orcid.org/0009-0005-8730-3577) · [Open source directory](https://oss.korayoner.dev/#civilday) · [Research](https://research.korayoner.dev/)

**A daily statistic depends on which hours belong to the date, and the time zone database decides that. When the database changes, the hours can change while the count of readings does not.**

Between IANA editions 2020a and 2026f, 22,841 zone-dates in 1970–2019, across 307 identifiers, changed which UTC hours they contain. Only 231 of them changed length. An hourly series keeps 24 readings on such a date, so nothing in the count shows that different readings were used. On real temperatures at 10 stations, 1,553 of 1,957 complete daily means changed; the average absolute change was 0.075 °C. In a designed sample of ERA5 precipitation, 1.2% of eligible dates (95% design interval 0.9–1.5%) changed whether they count as wet.

Civil Day Atlas is a dataset, a small library and nine studies built around that mechanism. It covers 312 IANA zone identifiers from 1970 through 2025: 6,381,648 local dates, of which 15,148 do not last 24 hours.

![Civil Day Atlas overview showing the 23 hour 30 minute day on Lord Howe Island](docs/overview.jpg)

## Start

[Open the live atlas](https://civilday.korayoner.dev/) or [download the source and offline readers](https://github.com/onerkoray/civil-day-atlas/archive/refs/heads/main.zip).

**Look.** Extract the ZIP and open [index.html](index.html). The readers run offline, with no account, server or installation. Start with Lord Howe Island on 5 October 2025, a 23 h 30 min day.

**Check your own series.** The `civilday` library computes any local date in any IANA zone from the time zone data on your computer, and audits observed daily counts. Python 3.9 or later, pure Python; on Windows pip adds the `tzdata` package.

~~~sh
pip install ./python
civilday day Asia/Kathmandu 1986-01-01                 # 23 h 45 min, yet 24 hourly readings
civilday scan Europe/Berlin 2025-01-01 2026-01-01      # every date that is not 24 ordinary hours
civilday audit America/St_Johns replication/st-johns.csv
~~~

The audit asks two questions. Is each daily count possible for some fixed UTC sampling origin? Does one origin explain all of them? In the St. John's example each count is possible on its own, and no single origin gives both. See [the library](python/README.md).

**Query the data.** [SQLite](release/atlas.sqlite), [Parquet](release/daily.parquet) and [CSV tables](release/tables/) hold every date: duration, skipped and repeated wall-clock time, UTC intervals, and hourly and quarter-hour counts. [Queries](replication/claims.sql) reproduce the figures above.

## What is new here

Time zone libraries convert instants. They do not report how long a local date was, which UTC hours it held under a given edition, or whether a daily count is consistent with it. The atlas measures that quantity, follows it through 219 database editions, and tests its effect on observed weather data.

- **101 dates** last other than 24 hours yet receive exactly 24 readings on the hour. A count check cannot see them.
- **22,612 of 22,843** recorded edition changes in the laboratory keep the hourly count while swapping readings.
- **The sampling hour decides whether an edition change shows.** Moving a six-hour schedule from 00:00 to 03:00 UTC turns zero changed daily means into 654 on the same 996 dates, all in Cairo and Khartoum.
- **The switch rate does not transfer; the mechanism does.** On 42 held-out zones the ERA5 rate of changed wet days, 1.64%, fell outside the earlier design interval, and ERA5 and NASA POWER flagged only 20 of 384 dates in common. Yet where both products change a daily total by at least 0.5 mm, they move it in the same direction on 97% of dates. The flags disagree because the products rarely put the same date near the threshold.

## The nine studies

| | Question | Finding | Open |
|---|---|---|---|
| 01 | How long is a local day? | 15,148 of 6,381,648 dates are not 24 h; 101 of them still get 24 hourly readings | [Explorer](release/Explore.html) · [Note](docs/STUDY.md) |
| 02 | Can a new edition change a published daily result? | 22,841 zone-dates changed UTC hours across 33 editions; 231 changed length | [Revisions](release/Revisions.html) · [Note](docs/REVISIONS.md) |
| 03 | What does that do to a sum, mean, minimum or maximum? | Sharp bounds and five controlled signals over 110,670 paired trials | [Lab](release/Lab.html) · [Note](docs/LAB.md) |
| 04 | Does it move real temperatures? | 1,553 of 1,957 complete daily means changed; average absolute change 0.075 °C | [Weather](release/Weather.html) · [Note](docs/WEATHER.md) |
| 05 | How much depends on the archive? | At Inuvik, Canadian reporting precision removes the sign change seen in study 04 | [Coverage](release/Coverage.html) · [Note](docs/COVERAGE.md) |
| 06 | What did earlier editions miss? | Across 219 editions, 59,840 dates in 1970–1999 were revised at least once; 6,109 returned to their first window | [Archive](release/Archive.html) · [Note](docs/DEPTH.md) |
| 07 | Rain, sunlight and pressure | 13 wet-day changes per product at 1 mm, none on the same location-date | [Measures](release/Measures.html) · [Note](docs/PHYSICAL.md) |
| 08 | How often, in a designed sample? | 1.196% of 66,995 eligible dates; 95% design interval 0.906–1.485% | [Inference](release/Inference.html) · [Note](docs/INFERENCE.md) |
| 09 | Do the results replicate and transfer? | Replay exact on 16,492 dates; the rate failed to transfer, the direction of change agreed on 97% of dates | [Benchmarks](release/Benchmarks.html) · [Note](docs/BENCHMARKS.md) |

Each study defines its own sample. The empirical studies (04–09) use selected sites and years and do not estimate a worldwide rate. Details, commands and data for each study are in [the nine studies](docs/STUDIES.md). Fields are described in [the data dictionary](docs/DATA.md) and [methods](docs/METHODS.md).

## Verify and reproduce

~~~sh
python verify.py              # file hashes after extraction
python tests/links.py         # local links
python tests/claims.py        # all nine replication SQL files against the recorded output
python tests/databases.py     # SQLite integrity
python tools/build.py build   # full rebuild: Rust 1.85+ and Python 3.12, no external packages
~~~

A clean rebuild reproduces the release tables and readers byte for byte; SQLite files match row for row. Three independent methods agree on every one of the 15,148 nonstandard dates: the project's Rust engine, a zic and ZoneInfo reference, and the `civilday` library on the operating system's zone files. All nine replication SQL files reproduce [the recorded results](checks/). See [reproduction](docs/REPRODUCE.md) for optional checks, recorded environments and known compiler differences.

## Status

Version 1.2.0 · 15 December 2026 · IANA tzdb 2026f. See [the changelog](CHANGELOG.md).

This is a research release with computational checks. It has not had independent historical review or external peer review. All studies were written in a short period and have not been tested by outside users. No affiliation with IANA or a standards body is implied.

## Cite and reuse

Öner, Koray (2026). *Civil Day Atlas. Local date duration, sampling coverage and historical revisions*. Version 1.2.0. See [CITATION.cff](CITATION.cff).

Atlas 1.2.0 source code · Software Heritage [`swh:1:rev:64ee4517e5d95a953bd904cb525f9a95c38275d1`](https://archive.softwareheritage.org/swh:1:rev:64ee4517e5d95a953bd904cb525f9a95c38275d1/)

Code and documentation are MIT. The calendar, revision and synthetic data are CC0 1.0. The weather data and empirical results of studies 04–09 are CC BY 4.0 with source credits; direct Canadian observations keep the Open Government Licence – Canada. When you use a study, keep its notice: [04](observations/NOTICE.md) · [05](coverage/NOTICE.md) · [06](depth/NOTICE.md) · [07](physical/NOTICE.md) · [08](inference/NOTICE.md) · [09](benchmarks/NOTICE.md). Boundaries between IANA material, original code and derived tables are in [rights and provenance](docs/RIGHTS.md).

Built by Koray Öner.
