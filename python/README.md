# civilday

**A local date is not always 24 hours, and 24 hourly readings do not prove it was.**

`civilday` computes, for any IANA time zone and date, how long the local date lasted, which wall-clock times were skipped or repeated, which UTC intervals belong to it, and how many samples a fixed UTC schedule places on it. It also audits observed daily counts: are they possible for that zone, and is there one sampling origin that explains all of them?

Python 3.9 or later. Pure Python with type hints, no compiled dependencies. Results use the time zone data Python finds on your system; `civilday day` prints its edition. On Windows, which has no system zone files, pip installs the `tzdata` package automatically.

```sh
pip install civilday            # or: pip install ./python  from the Civil Day Atlas repository
civilday day Asia/Kathmandu 1986-01-01
civilday scan Europe/Berlin 2025-01-01 2026-01-01
civilday audit America/St_Johns counts.csv --period 3600
```

Kathmandu on 1 January 1986 lasted 23 h 45 min. An hourly UTC series still puts 24 readings on it, so a count of 24 hides the short day. Shift the sampling origin by 15 minutes and the count falls to 23.

```python
import civilday

d = civilday.day("Australia/Lord_Howe", "2025-10-05")
d.seconds, d.missing_s, d.ticks(3600)      # (84600, 1800, 23)

civilday.audit("America/St_Johns", [("1988-10-29", 26), ("1988-10-30", 25)])
# each count is possible on its own; no single sampling origin gives both
```

## What it checks

- **Duration** of the date: elapsed UTC seconds whose wall-clock date is that date.
- **Gaps and repeats** in wall-clock labels, split at midnight.
- **UTC pieces**: a date can return later in UTC, as in St. John's on 30 October 1988.
- **Samples** at `t ≡ origin (mod period)` for any period that divides a day.
- **Audit**: for each date, the set of integer-second origins compatible with the observed count, and their intersection across dates. A feasible count does not prove a sensor worked.

## Accuracy

Against the Civil Day Atlas release, `civilday` reproduces all 15,148 nonstandard dates in 312 zones for 1970–2025, including gaps, repeats, UTC components and hourly and quarter-hour counts (`python python/tests/against_release.py`, tzdata 2026e). Offsets are sampled hourly and located to the second. `scan` samples every three hours. In tzdata 2026e no zone ever kept an offset for less than 95.7 hours (Africa/Freetown, 1939), and a unit test repeats that check against the zone files installed on the machine.

Errors name the problem: an unknown zone, a date not written as YYYY-MM-DD, a duplicate date or a negative count. Tested on Linux, Windows and macOS with Python 3.9 and 3.13.

Part of Civil Day Atlas. MIT licence. Built by Koray Öner.
