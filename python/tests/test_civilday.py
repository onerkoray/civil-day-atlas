"""Unit tests. Standard library only: python -m unittest discover -s python/tests"""

import io
import json
import struct
import sys
import unittest
import zoneinfo
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import civilday  # noqa: E402
from civilday.__main__ import main  # noqa: E402


class Days(unittest.TestCase):
    def check(self, zone, date, status, seconds, missing, repeated, components, hourly, quarter):
        d = civilday.day(zone, date)
        self.assertEqual(
            (d.status, d.seconds, d.missing_s, d.repeated_s, d.components, d.ticks(3600), d.ticks(900)),
            (status, seconds, missing, repeated, components, hourly, quarter),
        )

    def test_kathmandu_quarter_hour_shift_keeps_24_hourly_readings(self):
        self.check("Asia/Kathmandu", "1986-01-01", "short", 85500, 900, 0, 1, 24, 95)

    def test_lord_howe_half_hour_gap(self):
        self.check("Australia/Lord_Howe", "2025-10-05", "short", 84600, 1800, 0, 1, 23, 94)

    def test_apia_skipped_date(self):
        self.check("Pacific/Apia", "2011-12-30", "skipped", 0, 86400, 0, 0, 0, 0)

    def test_st_johns_split_date(self):
        self.check("America/St_Johns", "1988-10-30", "split", 86460, 0, 60, 2, 24, 97)

    def test_ordinary_day(self):
        self.check("Europe/Istanbul", "2024-06-01", "ordinary", 86400, 0, 0, 1, 24, 96)

    def test_origin_shift_changes_count_not_duration(self):
        d = civilday.day("Asia/Kathmandu", "1986-01-01")
        self.assertEqual(d.ticks(3600, origin=15 * 60), 23)
        self.assertEqual(d.seconds, 85500)


class Audit(unittest.TestCase):
    def test_st_johns_counts_have_no_common_origin(self):
        r = civilday.audit("America/St_Johns", [("1988-10-29", 26), ("1988-10-30", 25)])
        self.assertTrue(r["individually_possible"])
        self.assertEqual(r["shared_origins"], 0)
        self.assertEqual([x["compatible_origins"] for x in r["rows"]], [3540, 60])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            civilday.audit("Europe/London", [("2024-01-01", 24), ("2024-01-01", 24)])
        with self.assertRaises(ValueError):
            civilday.audit("Europe/London", [("2024-01-01", -1)])
        with self.assertRaises(ValueError):
            civilday.audit("Europe/London", [("2024-01-01", 24)], period=7)
        with self.assertRaises(ValueError):
            civilday.audit("Europe/London", [("2024-01-01", True)])
        with self.assertRaises(ValueError):
            civilday.audit("Europe/London", [])

    def test_unknown_zone_and_bad_date_explain_themselves(self):
        with self.assertRaisesRegex(ValueError, "Unknown time zone"):
            civilday.day("Mars/Olympus", "2024-01-01")
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            civilday.day("Europe/London", "01/02/2024")


def tzif_transitions(path):
    """Version 2+ TZif transition times and offsets, read without zoneinfo."""
    b = path.read_bytes()
    if b[:4] != b"TZif" or b[4:5] == b"\x00":
        return None
    counts = struct.unpack(">6l", b[20:44])
    isutc, isstd, leap, timecnt, typecnt, charcnt = counts
    o = 44 + timecnt * 5 + typecnt * 6 + charcnt + leap * 8 + isstd + isutc
    isutc, isstd, leap, timecnt, typecnt, charcnt = struct.unpack(">6l", b[o + 20 : o + 44])
    o += 44
    times = struct.unpack(f">{timecnt}q", b[o : o + 8 * timecnt])
    o += 8 * timecnt
    idx = b[o : o + timecnt]
    o += timecnt
    offsets = [struct.unpack(">l", b[o + 6 * i : o + 6 * i + 4])[0] for i in range(typecnt)]
    return times, [offsets[i] for i in idx]


class Probes(unittest.TestCase):
    def test_every_offset_period_outlasts_the_scan_probe(self):
        """scan() probes every three hours. Check that no zone ever held an offset for less."""
        base = next((Path(p) for p in zoneinfo.TZPATH if (Path(p) / "UTC").is_file()), None)
        if base is None:
            self.skipTest("no system zone files (Windows)")
        shortest, checked = None, 0
        for name in zoneinfo.available_timezones():
            path = base / name
            parsed = tzif_transitions(path) if path.is_file() else None
            if not parsed:
                continue
            checked += 1
            times, offsets = parsed
            for i in range(1, len(times) - 1):
                if offsets[i] != offsets[i - 1]:
                    span = times[i + 1] - times[i]
                    if shortest is None or span < shortest[0]:
                        shortest = (span, name, times[i])
        if not checked or shortest is None:
            self.skipTest("zone files are not version 2 TZif")
        self.assertGreater(shortest[0], 3 * 3600, shortest)

    def test_tzdata_version_is_reported(self):
        self.assertNotEqual(civilday.tzdata_version(), "unknown")


class Command(unittest.TestCase):
    def test_day_json(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["day", "Asia/Kathmandu", "1986-01-01"])
        d = json.loads(out.getvalue())
        self.assertEqual((d["seconds"], d["hourly_ticks"]), (85500, 24))

    def test_scan_lists_both_dst_dates(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["scan", "Europe/Berlin", "2025-01-01", "2026-01-01"])
        rows = out.getvalue().splitlines()
        self.assertEqual([r.split(",")[1] for r in rows[1:]], ["2025-03-30", "2025-10-26"])

    def test_errors_exit_with_a_message(self):
        with self.assertRaisesRegex(SystemExit, "civilday: Unknown time zone"):
            main(["day", "Mars/Olympus", "2024-01-01"])


if __name__ == "__main__":
    unittest.main()
