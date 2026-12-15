"""Study 09 independent forward conversion from slim TZif files."""

from pathlib import Path
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo
import sys, io, zipfile, subprocess, tempfile
from depth_source import verify, members, prepare, FILES, sha
from draw import ROOT, rows, make, write
from holdout import D
from snapshot import check


def compile_slim(folder, archive, dest):
    versions = verify()
    want = defaultdict(set)
    for u in make(folder)[0]:
        if u["aligned"]:
            for v in [u["edition"], "2026f"]:
                want[v].add(u["zone"])
    index = []
    with zipfile.ZipFile(dest / "slim.zip", "w") as z:
        for v, regions in sorted(want.items()):
            body = (archive / (v + ".tar.gz")).read_bytes()
            check(sha(body) == versions[v]["sha256"], "edition " + v)
            raw, zones = members(body)
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                prepare(raw, tmp)
                subprocess.run(
                    ["zic", "-b", "slim", "-d", "out", *FILES], cwd=tmp, check=True
                )
                for zone in sorted(regions):
                    check(zone in zones, "unknown zone")
                    buf = (tmp / "out" / zone).read_bytes()
                    name = v + "/" + zone
                    z.writestr(
                        zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0)),
                        buf,
                        compress_type=zipfile.ZIP_DEFLATED,
                    )
                    index.append(
                        dict(
                            edition=v,
                            zone=zone,
                            file=name,
                            sha256=sha(buf),
                            archive=sha(body),
                        )
                    )
    write(dest / "clocks.csv", index)
    print("PASS", len(index), "clocks from", len(want), "pinned releases")


def decode(s):
    result = set()
    for part in s.split("|"):
        a, b = map(int, part.split(":"))
        check(a % 3600 == b % 3600 == 0 and a < b, "partial hour")
        result.update(range(a // 3600, b // 3600))
    return result


def clocks():
    tz = {}
    with zipfile.ZipFile(D / "slim.zip") as z:
        for r in rows(D / "clocks.csv"):
            data = z.read(r["file"])
            check(sha(data) == r["sha256"], "TZif")
            tz[r["edition"], r["zone"]] = ZoneInfo.from_file(io.BytesIO(data))
    return tz


def verify_grid(folder, out):
    tz = clocks()
    frame, days, _ = make(folder)
    cases = []
    for u in frame:
        if not u["aligned"]:
            continue
        z, y, v = u["zone"], u["year"], u["edition"]
        cache = {}
        for dt, a, b in days[z, y]:
            mid = (dt - date(1970, 1, 1)).days * 24
            old, new = decode(a), decode(b)
            for edition, window in [(v, old), ("2026f", new)]:
                zone = tz[edition, z]
                for h in range(-24, 48):
                    k = (edition, mid + h)
                    if k not in cache:
                        t = (mid + h) * 3600
                        cache[k] = [
                            datetime.fromtimestamp(t + x, zone).date()
                            for x in (0, 1800, 3599)
                        ]
                    hit = h in window
                    if any((d == dt) != hit for d in cache[k]):
                        raise ValueError((zone, dt, h))
            cases.append(
                dict(
                    zone=z,
                    day=dt.isoformat(),
                    edition=v,
                    early=a,
                    reference=b,
                    lost=len(old - new),
                    gained=len(new - old),
                )
            )
    write(out / "cases.csv", cases)
    print("PASS ZoneInfo", len(cases), "dates", 432 * len(cases), "membership checks")


if __name__ == "__main__":
    if sys.argv[1] == "--archives":
        compile_slim(ROOT / "release", Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        verify_grid(ROOT / "release", Path(sys.argv[1]))
