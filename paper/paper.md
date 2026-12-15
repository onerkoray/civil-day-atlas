---
title: 'civilday: how long a local day lasts, and whether daily sample counts agree'
tags:
  - Python
  - time zones
  - tzdata
  - daily aggregation
  - measurement error
  - meteorology
authors:
  - name: Koray Öner
    affiliation: 1
affiliations:
  - name: Independent researcher, Türkiye
    index: 1
date: 15 December 2026
bibliography: paper.bib
---

# Summary

Daily statistics are computed over local dates: daily rainfall totals, mean temperatures, energy use, visits. A local date is the set of UTC instants whose wall-clock date in a time zone equals that date. Its length and position in UTC follow from the rules in the IANA time zone database [@tzdb], and they change when the rules or the database edition change. `civilday` computes, for any IANA zone and date, how long the date lasted, which wall-clock times were skipped or repeated, which UTC intervals belong to it and how many samples a fixed UTC schedule places on it. It also audits a series of observed daily counts: whether each count is possible for some sampling origin, and whether one origin explains them all. The package is pure Python and reads the zone data available to `zoneinfo` [@pep615]; on Windows, which has no system zone files, it depends on the `tzdata` package.

`civilday` is part of Civil Day Atlas, which publishes the same quantities for 312 zone identifiers from 1970 through 2025 (6,381,648 local dates, 15,148 of them not 24 hours long), follows them through 219 database editions, and tests their effect on observed and reanalysed weather data [@hersbach2020; @smith2011; @meteostat; @power].

# Statement of need

A count of readings is the usual completeness check for a daily aggregate. It can pass when the date is wrong. Kathmandu on 1 January 1986 lasted 23 h 45 min, yet an hourly UTC series places 24 readings on it. Between IANA editions 2020a and 2026f, 22,841 zone-dates in 1970–2019 changed which UTC hours they contain, and only 231 of them changed length. On those dates an hourly series keeps 24 readings while different readings enter the daily value. In the atlas, this changed 1,553 of 1,957 complete daily mean temperatures at 10 stations, and 1.2% of eligible dates in a designed sample of ERA5 precipitation changed wet-day status.

Time zone libraries convert instants between UTC and local time; they do not report the exposure of a local date or check counts against it. Climate data practice has long corrected for the time of observation within a day [@vose2003], but not for the mapping between a local date and UTC hours itself. `civilday` fills that gap for data users who aggregate hourly or sub-hourly series to local days: climate and hydrology researchers, energy and transport analysts, and maintainers of data pipelines who need to know whether an update of the system's tzdata can change their outputs.

# State of the field

General-purpose libraries handle the instant-level problem. Python's `zoneinfo` converts between UTC and local time and disambiguates repeated wall-clock times with the `fold` attribute [@pep495]; `dateutil` can test whether a wall-clock time exists or is ambiguous. Data frame tools aggregate by local day: `pandas` [@mckinney2010] after converting timestamps to a zone, `xarray` [@hoyer2017] on labelled arrays, `lubridate` [@grolemund2011] in R. The `zdump` utility of the tz distribution lists transitions. Each of these answers a question about instants or wall-clock times. None reports how long a given local date lasted, which UTC intervals it held, or how many samples a fixed schedule places on it, and none tests a series of observed daily counts against the possible sampling origins.

These quantities could be assembled from transition lists case by case, and that is how such problems are usually handled: as an off-by-one at a daylight saving change, fixed where it is noticed. A separate package was preferred to a patch to one of these libraries for two reasons. The question is the same whatever data frame library holds the series, and the audit needs exact integer arithmetic over every sampling origin, which is outside the scope of a time conversion API.

# Software design

`civilday` treats a local date as a set of UTC intervals, not as a pair of endpoints. This is what makes split dates representable. In St. John's on 30 October 1988 clocks fell back two hours at 00:01, so the first minute of the date and the rest of it are separate UTC intervals, and its samples cannot be counted from its first and last instant.

Offsets are found by probing and bisection through the public `zoneinfo` interface, not by reading compiled zone files. This costs speed but keeps the package independent of the binary TZif format and of where the files live, so that the same code runs on Linux, macOS and Windows and on whatever tzdata edition the user has installed. Probes are hourly in `day` and every three hours in `scan`. The shortest constant-offset period of any zone in tzdata 2026e lasts 95.7 hours, and a unit test repeats that check against the installed files.

All arithmetic is in integer seconds. The number of samples at times congruent to an origin modulo a period is computed in closed form for each interval. The audit represents the set of compatible origins as a bit mask of `period` bits, so the intersection across dates is exact and costs one bitwise AND per date. Results report the tzdata edition used, because the answer depends on it.

The package is deliberately separate from the Rust engine that builds the atlas. The two share no code, and a third reference built on `zic` checks both. Errors are explicit: unknown zones, malformed dates, duplicate dates, negative or boolean counts and periods that do not divide a day raise `ValueError` with a message, and the command line turns them into an exit status.

# Functionality

- `day(zone, date)` returns duration, skipped and repeated wall-clock seconds, the UTC pieces of the date and their offsets, and the number of samples for any period that divides a day and any sampling origin.
- `scan(zone, start, end)` lists every date in a range that is not an ordinary 24-hour date: short, long, split into two UTC intervals, skipped, or of unspecified offset.
- `audit(zone, rows, period)` computes, for each observed daily count, the set of integer-second sampling origins that produce it, and the intersection across dates.
- A command line (`civilday day | scan | audit`) prints JSON or CSV and the tzdata edition used.

Against the Civil Day Atlas release, the package reproduces all 15,148 nonstandard dates for 1970–2025, including gaps, repeats, UTC components and hourly and quarter-hour counts. Unit tests run on Linux, macOS and Windows with Python 3.9 and 3.13, and the package is type-checked with `mypy --strict`.

# Research impact statement

The package has no external users or citing publications yet. Its near-term significance rests on results that can be checked now. In the atlas, an hourly count check passes on 101 dates that did not last 24 hours. Between two tzdata editions, 22,841 zone-dates in 1970–2019 changed which UTC hours they contain while only 231 changed length; on real temperatures at 10 stations, 1,553 of 1,957 complete daily means changed. In a held-out benchmark, ERA5 and NASA POWER precipitation flagged different dates as changing wet-day status, yet where both changed a daily total by at least 0.5 mm they moved it in the same direction on 97% of dates. All of these are reproduced by scripts and recorded outputs in the repository. The audit gives data maintainers a test they can run on an existing series without access to the raw readings.

# AI usage disclosure

Generative AI was used throughout the project. Claude Opus 5.5 (Anthropic) wrote and revised code, tests, documentation and this manuscript from version 1.0.1 onward, under the author's direction. [Author to complete: the AI tools and versions used for versions before 1.0.1, and for which parts.] Correctness was checked by computation, not by review of generated text alone: three independent implementations agree on every nonstandard date, the release is rebuilt byte for byte from source, and every published figure is reproduced by a recorded SQL query. [Author to confirm: the author reviewed, modified and validated the AI-generated content and made the main design decisions.]

# Acknowledgements

The work depends on the IANA time zone database and its volunteer maintainers and contributors. No financial support was received.

# References
