"""Rebuild the offline edition into a fresh directory. No network access required."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from catalog import catalog
from snapshot import ROOT, verify

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--dense", action="store_true")
    a = p.parse_args()
    out = a.out.resolve()
    from history_source import verify_history
    from revisions import generate

    verify()
    verify_history()
    out.mkdir(parents=True, exist_ok=False)

    def run(cmd):
        subprocess.run(
            [str(s) for s in cmd],
            cwd=ROOT,
            check=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    run(["cargo", "test", "--locked", "--offline"])
    run(
        [
            "cargo",
            "run",
            "--offline",
            "--locked",
            "--release",
            "--",
            "input",
            out / "tables",
        ]
    )
    h = out / "history"
    h.mkdir()
    run(
        [
            "cargo",
            "run",
            "--locked",
            "--offline",
            "--release",
            "--bin",
            "revisions",
            "--",
            "history",
            h / "windows.csv",
        ]
    )
    generate(h)
    run([sys.executable, "tests/revisions_test.py", h])
    run([sys.executable, "tools/lab.py", out])
    run([sys.executable, "tests/lab_contract.py", out])
    run([sys.executable, "tests/series.py", out])
    run([sys.executable, "tools/weather.py", out])
    run([sys.executable, "tests/weather_test.py", out])
    run([sys.executable, "tools/weather_reader.py", out])
    run([sys.executable, "tools/robustness.py", out])
    run([sys.executable, "tools/depth.py", out])
    run([sys.executable, "tools/depth_audit.py", out])
    run([sys.executable, "tools/physical.py", out])
    run([sys.executable, "tools/physical_addenda.py", out])
    run([sys.executable, "tools/physical_thresholds.py", out])
    catalog(out)
    run([sys.executable, "tools/reader.py", out])
    if a.dense:
        run([sys.executable, "tools/parquet.py", out])
    run([sys.executable, "tests/release.py", out, *(["--dense"] if a.dense else [])])
    run([sys.executable, "tests/audit_cases.py", out / "atlas.sqlite"])
    run([sys.executable, "tests/coverage_contract.py", out])
    run([sys.executable, "tools/coverage_reader.py", out])
    run([sys.executable, "tests/depth_contract.py", out])
    run([sys.executable, "tools/archive_reader.py", out])
    run([sys.executable, "tests/physical_contract.py", out])
    run([sys.executable, "tools/measures_reader.py", out])
    run([sys.executable, "tools/inference.py", out])
    run([sys.executable, "tools/calibrate.py", out])
    run([sys.executable, "tests/inference_contract.py", out])
    run([sys.executable, "tools/inference_reader.py", out])
    run([sys.executable, "tools/paper_tables.py", out])
    run([sys.executable, "tools/finalize.py", out])
