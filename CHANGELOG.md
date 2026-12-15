# Changelog

All dates are 2026. Versions before 1.0.1 carry the date of their research note.

## 1.2.0 · 15 December

- **Study 09 addendum.** The transfer test compared switch rates. Comparing the change itself shows that the products agree on the mechanism: where both change a daily total by at least 0.5 mm, they move it in the same direction on 608 of 624 dates (97.4%), and the 20 shared switches are 5.9 times the overlap expected by chance. The low overlap comes from the threshold, not the calendar. Four new queries in `replication/benchmark.sql`, recorded in `checks/benchmark-claims.txt`. Exploratory, added after the planned evaluation.
- **Automatic claims check.** `tests/claims.py` runs all nine replication SQL files read-only and compares every line with `checks/`. It replaces a manual step and runs in CI.
- **Accessibility.** An axe-core audit of all 35 pages in both themes (WCAG 2.2 AA) found text below 4.5:1 contrast on five pages, links in running text distinguished by colour alone on 31 pages and a scrollable table without keyboard access. All fixed; the audit script is `tests/accessibility.py` and its output `checks/accessibility.txt`.
- **civilday 1.2.0.** Installs `tzdata` automatically on Windows, which has no system zone files. Reads the macOS `+VERSION` file. Unknown zones and malformed dates give a clear message and exit status instead of a traceback; boolean counts are rejected. Typed (`py.typed`, `mypy --strict`), linted with ruff, wheel and sdist checked with twine. A unit test confirms against the installed zone files that no zone ever kept an offset for less than the three-hour `scan` probe (shortest in tzdata 2026e: 95.7 hours, Africa/Freetown, 1939).
- **Integrity.** `SHA256SUMS` had not been extended since 1.0.0, so 41 files added later, including the `civilday` package, the bundled fonts and the newer tests, were not covered. It now lists every packaged file, and `verify.py` fails when a file is present but unlisted.
- **CI.** Package tests on Linux, Windows and macOS with Python 3.9 and 3.13; a lint job; hash verification and the claims check in the reproduction job. Action pins annotated with their release tags.
- **JOSS draft.** Restructured to the current required sections: state of the field, software design, research impact statement and AI usage disclosure (two sentences are left for the author to complete).

No data value changed. Every study table and database is identical to 1.1.0 except where a version string is stored.

## 1.1.0 · 14 December

- `civilday`, a standard-library Python package in [python/](python/README.md), computes duration, wall-clock gaps and repeats, UTC pieces and sample counts for any IANA zone and date from the installed time zone data. It also audits daily counts against fixed UTC sampling origins. Python 3.9 or later.
- `python/tests/against_release.py` shows that the package reproduces all 15,148 nonstandard dates in the release, including gaps, repeats and both sample counts.
- The README leads with the main finding and a table of the nine studies. The per-study instructions moved to [docs/STUDIES.md](docs/STUDIES.md).
- Paper draft for the Journal of Open Source Software in [paper/](paper/paper.md), Zenodo metadata in `.zenodo.json`, contribution notes in [CONTRIBUTING.md](CONTRIBUTING.md).
- The research notes load the bundled fonts in Firefox as well.

No data value changed.

## 1.0.2 · 14 December

- Interface moved to the korayoner.dev project family: top bar, palette, Inter and JetBrains Mono bundled offline, family footer.
- The theme follows the system until a reader chooses one.

## 1.0.1 · 14 December

- Second rebuild on Ubuntu 24.04 with Rust 1.97, Python 3.12.3 and SQLite 3.45.1 reproduced the release.
- `tests/zoneinfo_cross.py` recomputes every exception from the operating system's zone files.
- `tests/reference.py` names its zic compiler; the workflow runs it on Debian 13. Ubuntu's glibc zic 2.39 adds a spurious week of UTC−05:00 to America/Ojinaga in 2022.
- Accessible names for the two sliders in the aggregation lab. The overview counts zone-dates.
- Rust 1.85, the declared minimum, tested.

## 1.0.0 · 14 December

- Study 09: replication and transfer benchmark on 42 held-out identifiers with ERA5 and NASA POWER.

## 0.8.0 · 14 December

- Study 08: stratified sample of 117 zone-years and design-based estimates of wet-day changes.

## 0.7.0 · 14 December

- Study 07: precipitation, shortwave radiation and surface pressure from ERA5 and NASA POWER.

## 0.6.0 · 14 December

- Study 06: 219 archived IANA editions, sampling-hour experiment and documentary checks.

## 0.5.0 · 14 December

- Study 05: archive coverage, reporting precision and a six-region shift.

## 0.4.0 · 14 December

- Study 04: station temperatures from Meteostat and NOAA ISD Lite on revised date windows.

## 0.3.0 · 14 December

- Study 03: aggregation laboratory with five controlled signals and sharp bounds.

## 0.2.0 · 14 December

- Study 02: 33 IANA editions from 2020a to 2026f on a fixed panel of 307 identifiers.

## 0.1.0

- Study 01: duration, gaps, repeats, UTC intervals and sample counts for 312 identifiers, 1970–2025.
