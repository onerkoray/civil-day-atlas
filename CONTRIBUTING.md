# Contributing

Corrections are most useful when they name a zone, a date and a source.

- **A date looks wrong.** Run `civilday day ZONE DATE` and note the tzdata edition it prints. Open an issue with the zone, the date, the expected duration or UTC interval and the source for it. If the rules themselves are wrong, report them to the IANA tz project as well.
- **A study result looks wrong.** Each study has a replication SQL file in `replication/` and recorded output in `checks/`. Include the query and the difference you see.
- **Code changes.** Run the checks in [reproduction](docs/REPRODUCE.md) before a pull request: `cargo fmt --check`, `cargo clippy`, `python tools/build.py build`, `python -m unittest discover -s python/tests` and the browser tests if you change a reader. A change that alters a released number needs a note in the changelog.
- **Data and rights.** Do not add data without its licence and source notice. See [rights and provenance](docs/RIGHTS.md).

Contributions are accepted under the licence of the part they change: MIT for code and documentation, CC0 1.0 for calendar data.
