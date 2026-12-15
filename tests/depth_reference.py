"""Optional archive-to-offset check. Use an independent slim compilation and ZoneInfo."""

import csv, io, subprocess, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from depth_source import D, verify, members, prepare, sha, FILES
from snapshot import compile_zones
from revisions import read


def run(archive):
    if not __debug__:
        raise RuntimeError("assertions disabled")
    pins = verify()
    roster = defaultdict(dict)
    for v, z, p in read(D / "roster.csv"):
        roster[v][z] = p
    periods = defaultdict(list)
    masks = defaultdict(list)
    for p, a, b, o in read(D / "periods.csv"):
        periods[p].append((int(a), int(b), int(o)))
    for p, a, b in read(D / "masks.csv"):
        masks[p].append((int(a), int(b)))
    seen = {}
    flags = []
    n = probes = roundtrips = 0
    for v, meta in pins.items():
        body = (archive / (v + ".tar.gz")).read_bytes()
        assert sha(body) == meta["sha256"]
        raw, zones = members(body)
        assert zones == sorted(roster[v])
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            prepare(raw, root)
            subprocess.run(
                ["zic", "-b", "slim", "-d", "out", *FILES], cwd=root, check=True
            )
            for z in zones:
                p = roster[v][z]
                buf = (root / "out" / z).read_bytes()
                k = (p, sha(buf))
                n += 1
                if k in seen:
                    flags.extend((v, z, *row) for row in seen[k])
                    continue
                tz = ZoneInfo.from_file(io.BytesIO(buf))
                seen[k] = []
                for a, b, o in periods[p]:
                    times = {a, b - 1, (a + b) // 2}
                    times.update(
                        t
                        for pair in masks[p]
                        for x in pair
                        for t in (x - 1, x)
                        if a <= t < b
                    )
                    for t in sorted(times):
                        d = datetime.fromtimestamp(t, tz)
                        probes += 1
                        observed = int(d.replace(tzinfo=timezone.utc).timestamp()) - t
                        if int(d.utcoffset().total_seconds()) != observed:
                            roundtrips += 1
                        if observed != o:
                            if not (root / "bounded").exists():
                                compile_zones(root, root / "bounded")
                            fixed = ZoneInfo.from_file(
                                io.BytesIO((root / "bounded" / z).read_bytes())
                            )
                            local = datetime.fromtimestamp(t, fixed)
                            parsed = (
                                int(local.replace(tzinfo=timezone.utc).timestamp()) - t
                            )
                            seen[k].append((p, t, o, parsed, observed))
                            flags.append((v, z, p, t, o, parsed, observed))
                        assert (d.tzname() in ("-00", "zzz", "___")) == any(
                            l <= t < h for l, h in masks[p]
                        ), (v, z, t, d)
    assert set(periods) == {k[0] for k in seen}
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "edition",
            "zone",
            "profile",
            "utc_second",
            "primary_s",
            "bounded_zoneinfo_s",
            "slim_zoneinfo_s",
        ]
    )
    writer.writerows(flags)
    if len(sys.argv) == 3:
        with Path(sys.argv[2]).open("xb") as target:
            target.write(buf.getvalue().encode())
    else:
        assert buf.getvalue().encode() == (D / "probe_flags.csv").read_bytes(), (
            "different diagnostic flags"
        )
    print(
        f"{len(flags)} flagged edition-zone-probe rows across {len({x[1] for x in flags})} identifiers. {sum(r[4] != r[5] for r in flags)} bounded reader disagreements."
    )
    print(
        f"COMPLETE {len(pins)} slim zic builds, {n:,} keys, {len(seen):,} binary-profile pairs, {probes:,} offset and uncertainty probes"
    )
    print(
        f"Offset accessor discrepancies at ambiguous local times: {roundtrips}. Use UTC to wall projection directly."
    )
    print(
        "Tests use ZoneInfo on source-derived slim data. Probe set includes starts, midpoints, last seconds and mask edges. The source and zic implementation are shared."
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
