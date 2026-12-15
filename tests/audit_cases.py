import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from audit import audit

db = sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)


def check(x, y, period=3600):
    return audit(
        db,
        "America/St_Johns",
        period,
        [dict(date="1988-10-29", count=str(x)), dict(date="1988-10-30", count=str(y))],
    )


bad = check(26, 25)
assert bad["individually_possible"] and bad["shared_origins"] == 0
assert check(26, 24)["shared_origins"] == 3540 and check(26, 24)["aligned_compatible"]
assert check(25, 25)["shared_origins"] == 60
assert not check(24, 24)["individually_possible"]
assert check(104, 97, 900)["shared_origins"] == 0
assert check(103, 97, 900)["shared_origins"] == 60
for invalid in ["1994-01-31", "1968-02-03", "2026-01-01"]:
    try:
        audit(db, "Antarctica/Vostok", 3600, [dict(date=invalid, count="24")])
    except ValueError:
        pass
    else:
        raise AssertionError(invalid)
print("PASS · joint and marginal feasibility, both cadences, masked dates and bounds")
db.close()
