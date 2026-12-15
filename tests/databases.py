"""Run SQLite structural and referential integrity checks on all nine studies."""

import sqlite3
import sys
from pathlib import Path


def check(folder):
    paths = sorted(folder.rglob("*.sqlite"))
    if len(paths) != 9:
        raise ValueError(f"Expected nine databases, found {len(paths)}")
    for path in paths:
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            errors = db.execute("pragma integrity_check").fetchall()
            if errors != [("ok",)]:
                raise ValueError((path, errors))
            violations = db.execute("pragma foreign_key_check").fetchall()
            if violations:
                raise ValueError((path, violations))
            for (name,) in db.execute(
                "SELECT name FROM sqlite_schema WHERE type='view'"
            ):
                db.execute('SELECT * FROM "' + name.replace('"', '""') + '" LIMIT 0')
        finally:
            db.close()
    print(
        "PASS integrity checks, declared foreign keys and view resolution across all nine SQLite databases"
    )


if __name__ == "__main__":
    check(
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "release"
    )
