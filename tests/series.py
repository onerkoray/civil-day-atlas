"""Contract for the user-supplied UTC series importer."""

import json
import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from compare_day import compare


def test(folder):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / "series.csv"

        def run(old="2024a", new="2024b", origin=0):
            return compare(
                "America/Cancun", date(1983, 1, 4), old, new, f, 3600, origin, folder
            )

        original = (ROOT / "replication/cancun.csv").read_text()
        f.write_text(original)
        reference = json.loads((ROOT / "replication/cancun.json").read_text())
        assert json.loads(json.dumps(run(), default=str)) == reference
        assert run("2024b", "2024a")["delta"]["max"] == 1
        tests = [
            original[:-22],
            original + original.splitlines()[1] + "\n",
            original.replace("05:00:00", "05:00:01"),
            original.replace(",1\n", ",NaN\n"),
            original.replace("Z,", "+,"),
        ]
        for body in tests:
            f.write_text(body)
            try:
                run()
            except ValueError:
                pass
            else:
                raise AssertionError("bad CSV accepted")
        f.write_text(original.replace(":00:00Z", ":30:00Z").replace(",1\n", ",-1.25\n"))
        assert run(origin=1800)["delta"]["min"] == 1.25
    print(
        "PASS fixture and reversal, decimal values, shifted grid, invalid timestamps, missing, nonfinite and duplicate inputs"
    )


if __name__ == "__main__":
    test(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release")
