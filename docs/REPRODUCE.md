# Reproduction protocol

Start at the root of the extracted package. The included analytical release works without rebuilding. The standard build uses only local data, the Rust standard library and the Python standard library.

[Historical source checks and field guide](HISTORY-DATA.md) describe the second study. Its full panel is part of both builds. The optional Parquet file covers the original calendar study. The history tables are available as SQLite and CSV.

The [aggregation laboratory](LAB-DATA.md) runs after verification of the historical panel. Every standard build includes a Rust simulation, integer trial tables, the browser laboratory and independent checks. The optional dense export remains specific to the calendar study.

The [observation study](WEATHER-DATA.md) uses the included provider-labelled temperature subset. The standard build computes all three schedules and the missing-data audit. The original station archives are optional for a source replay.

The [coverage study](COVERAGE-DATA.md) adds paired archive checks, a reporting precision experiment and a six-region shift. The standard build verifies the pinned inputs, calls the Rust weather kernel, produces a separate database and tests every panel row. To verify the included release directly, run `python tools/coverage_source.py` and `python tests/coverage_contract.py`.

The [archive study](DEPTH-DATA.md) uses pinned offset profiles, temperature observations and a compiler sensitivity register. The optional archive replay requires Linux and zic. The normal offline build includes the matched phase experiment, diagnostic tables and archive reader.

The [measurement study](PHYSICAL-DATA.md) checks fixed input hashes and builds an additional database. Run `python tools/physical_source.py --bundled` to replay all 98 original JSON responses offline. Run `python tests/physical_contract.py` for the independent checks on the included results. Compare [the SQL queries](../replication/physical.sql) with [the recorded output](../checks/physical-claims.txt).

The [sampling study](INFERENCE-DATA.md) replays 117 JSON responses, verifies the selected zone-years, builds the new survey and study 07 block replicates, runs the calendar control and exports the HTML and LaTeX tables. Run `python tools/survey_source.py` and `python tests/inference_contract.py` to check the included release. The optional `--catalogue` flag for the source tool requires DuckDB.

The [replication benchmark](BENCHMARK-DATA.md) adds the 42-identifier evaluation, independent clock comparisons, a Rust aggregation pass, a Python replay and the offline portal. To check the shipped edition, run the commands below from the extracted root with Python 3.12. The last check requires Linux with glibc. The ordinary reader has no Python dependency.

~~~sh
python verify.py
python tests/links.py
python tools/benchmark_source.py
python tests/benchmark_contract.py
python tests/libc_reference.py
~~~

## Offline

~~~sh
python verify.py
python tools/snapshot.py
cargo fmt --check
cargo clippy --all-targets --locked --offline -- -D warnings
python tools/build.py build
~~~

The command refuses to replace an existing output directory. It checks the input manifest, runs the Rust tests, builds the offset-based calendar and produces CSV, SQLite, JSON and nine offline readers with a shared overview, catalogue and research notes. The analytical and sample-consistency tests run automatically. The original tables and source hashes remain unchanged.

`python tests/claims.py` runs all nine replication SQL files read-only against their databases and compares every line with the recorded output in `checks/`. It needs only the Python standard library. `python tests/accessibility.py path/to/axe.min.js` audits every page in both themes against WCAG 2.2 AA rules with axe-core and Playwright (optional; see [checks/accessibility.txt](../checks/accessibility.txt)).

Open `release/atlas.sqlite` with an SQLite client and run [the claims file](../replication/claims.sql). The first query scans the logical daily view. The [recorded results](../checks/claims.txt) supply a comparison.

## Optional checks and dense panel

With the optional packages installed, use a different fresh output path.

~~~sh
python -m pip install -r requirements-optional.txt
python tools/build.py build-dense --dense
python -m playwright install chromium
python tests/browser.py build-dense/Explore.html
python tests/browser_history.py build-dense/Explore.html
python tests/browser_lab.py build-dense
python tests/browser_weather.py build-dense
python tests/browser_coverage.py build-dense
python tests/browser_archive.py build-dense
python tests/browser_measures.py build-dense
python tests/browser_inference.py build-dense
python tests/browser_portal.py build-dense
python tests/links.py build-dense
python tools/survey_source.py --catalogue
~~~

The browser test also accepts an existing Chromium executable through the CHROMIUM environment variable. No API key is used. The dense check uses DuckDB to generate Parquet and compares all keys and fields to SQLite in a separate pass. It requires free temporary space for sorting.

On Linux with `zic` in PATH, run `python tests/reference.py` against the packaged tables. The result depends on the compiler. Ubuntu glibc zic 2.39 inserts a week of UTC−05:00 into America/Ojinaga from 30 October to 6 November 2022. The 2026f source gives UTC−06:00 throughout, and the test then stops at that zone. The workflow runs this check in a Debian 13 container. `python tests/zoneinfo_cross.py` is a third method without zic. It recomputes every exception from the operating system's own zone files and prints their tzdata edition. `python python/tests/against_release.py` runs the same comparison through the `civilday` package, including skipped and repeated wall-clock seconds. Its unit tests run with `python -m unittest discover -s python/tests` on Python 3.9 or later. It compiles the local rules independently and uses Python's ZoneInfo to check the date classifications. For an optional original-file comparison use `python tools/snapshot.py --fetch` or `python tools/snapshot.py --archive PATH_TO_TARBALL`. Downloads are pinned to the original release. They are verified in memory before reading any member. The program reads only whitelisted members. A source or derived-file digest mismatch stops verification. Newer compilers can produce different data and require review.

## Recorded environment

- Linux x86-64, Rust 1.100.1, edition 2024. The source declares 1.85 as the minimum. It was tested in the second rebuild below.
- Python 3.12.16, SQLite 3.55.0, Debian glibc zic 2.41.
- Optional DuckDB 2.0.1 and Playwright 1.62.0 with Chromium.
- Browser tests covered five viewport widths, two themes, date controls, excluded dates, CSV downloads, filters and sampling origin changes.

The same-environment clean rebuild produced byte-identical release files.

A second rebuild of the 1.0.0 sources on 14 December 2026 used Ubuntu 24.04, Rust 1.97.0, Python 3.12.3 and SQLite 3.45.1. The [1.0.1 rerun log](../checks/rerun-1.0.1.txt) records the same checks on that edition. The [1.0.2 rerun log](../checks/rerun-1.0.2.txt) repeats them after the interface change. The [1.1.0 rerun log](../checks/rerun-1.1.0.txt) adds the civilday checks.

- The workflow build, the dense build and all nine browser tests passed. CSV, JSON, HTML and Parquet outputs were byte-identical to the release.
- Eight SQLite databases matched the release row for row. In `inference.sqlite`, 16 of 240,450 rows in `draws` differed in the last binary digit of one value. The CSV copies were identical.
- Rust 1.85 built the engine and passed its tests.
- `tests/reference.py` stopped at America/Ojinaga with glibc zic 2.39, as described above. `tests/zoneinfo_cross.py` reproduced all 15,148 exceptions from Ubuntu tzdata 2026e.
- All nine replication SQL files reproduced the recorded outputs in `checks/`.
- `tools/snapshot.py --fetch` matched the pinned 2026f archive.

Different versions of SQLite, DuckDB or zic may change file layout. Cross-platform reproducibility should compare the data as well as bytes. Native Windows and macOS builds were not executed.
