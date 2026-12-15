"""Reconstruct the locked inputs from an official public-domain IANA release."""

import argparse
import csv
import hashlib
import io
import json
import struct
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2026f"
URL = f"https://data.iana.org/time-zones/releases/tzdata{VERSION}.tar.gz"
SHA = "01b4a91cec5167ed48c11e8ab78f2048cead78ce94b0cafcad0ae8c5a3044d3d"
FILES = "africa antarctica asia australasia europe northamerica southamerica etcetera backward".split()
LO, HI = -259200, 1767484800


def check(test, reason):
    if not test:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compile_zones(folder, out):
    subprocess.run(
        ["zic", "-b", "fat", "-r", f"@{LO}/@{HI}", "-d", str(out.resolve()), *FILES],
        cwd=folder,
        check=True,
    )


def parse(blob, unspecified=(b"-00\x00",)):
    # RFC 9636. Only the bounded, leap-free 64-bit block produced by this recipe.
    def header(pos):
        check(
            blob[pos : pos + 4] == b"TZif"
            and blob[pos + 4 : pos + 5] in (b"2", b"3", b"4"),
            "Unexpected TZif version",
        )
        return struct.unpack_from(">6I", blob, pos + 20)

    ut, std, leaps, n, k, names = header(0)
    head = 44 + ut + std + leaps * 8 + n * 5 + k * 6 + names
    _, _, leaps, n, k, _ = header(head)
    check(not leaps and k > 0 and n > 1, "Expected bounded POSIX file")
    t = head + 44
    stamps = struct.unpack_from(f">{n}q", blob, t)
    check(
        stamps[0] == LO
        and stamps[-1] == HI
        and all(a < b for a, b in zip(stamps, stamps[1:])),
        "Unbounded or unsorted transitions",
    )
    t += 8 * n
    offsets = [struct.unpack_from(">i", blob, t + n + 6 * i)[0] for i in range(k)]
    intervals = []
    unknown = []
    base = t + n + 6 * k
    for start, end, idx in zip(
        stamps[:-1], stamps[1:], blob[t : t + n - 1], strict=True
    ):
        off = offsets[idx]
        addr = base + blob[t + n + 6 * idx + 5]
        if blob[addr : addr + 4] in unspecified:
            unknown.append((start, end))
        if intervals and intervals[-1][2] == off:
            intervals[-1][1] = end
        else:
            intervals.append([start, end, off])
    return intervals, unknown


def generate(archive, out):
    check(sha(archive) == SHA, "Source hash mismatch. Refusing to refresh.")
    out.mkdir(parents=True, exist_ok=True)
    rules = out / "rules"
    rules.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tf:
        raw = {
            n: tf.extractfile(n).read()
            for n in FILES + ["LICENSE", "version", "zone1970.tab"]
        }
    check(raw["version"].decode().strip() == VERSION, "Version mismatch")
    (out / "LICENSE.iana").write_bytes(raw["LICENSE"])
    for n in FILES:
        rows = [l.split(b"#", 1)[0].rstrip() for l in raw[n].splitlines()]
        (rules / n).write_bytes(b"\n".join(l for l in rows if l) + b"\n")
    zones = sorted(
        l.split("\t")[2]
        for l in raw["zone1970.tab"].decode().splitlines()
        if l and l[0] != "#"
    )
    check(len(zones) == len(set(zones)) == 312, "Unexpected identifiers")
    (out / "zones.txt").write_bytes(("\n".join(zones) + "\n").encode())
    with (
        tempfile.TemporaryDirectory() as tmp,
        (out / "offsets.csv").open("w", encoding="utf8", newline="") as f,
    ):
        compile_zones(rules, Path(tmp))
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["zone", "start_utc_s", "end_utc_s", "offset_s"])
        with (out / "unspecified.csv").open("w", encoding="utf8", newline="") as g:
            m = csv.writer(g, lineterminator="\n")
            m.writerow(["zone", "start_utc_s", "end_utc_s"])
            for z in zones:
                periods, unknown = parse((Path(tmp) / z).read_bytes())
                for r in periods:
                    w.writerow([z, *r])
                for r in unknown:
                    m.writerow([z, *r])
    meta = dict(
        version=VERSION,
        url=URL,
        sha256=SHA,
        reference="https://data.iana.org/time-zones/tzdb-2026f/LICENSE",
        status="Public domain under the upstream notice",
        excluded=["date.c", "newstrftime.3", "strftime.c"],
        original_files={n: sha(v) for n, v in raw.items()},
        derived_files={
            p.relative_to(out).as_posix(): sha(p.read_bytes())
            for p in sorted(out.rglob("*"))
            if p.is_file()
        },
        bounds=[LO, HI],
    )
    (out / "snapshot.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode())


def verify():
    folder = ROOT / "input"
    meta = json.loads((folder / "snapshot.json").read_bytes())
    check(
        (meta["sha256"], meta["version"], meta["url"]) == (SHA, VERSION, URL),
        "Changed source record",
    )
    actual = {
        p.relative_to(folder).as_posix(): sha(p.read_bytes())
        for p in folder.rglob("*")
        if p.is_file() and p.name != "snapshot.json"
    }
    check(actual == meta["derived_files"], "Changed input or unlisted file")
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.archive or args.fetch:
        buf = (
            args.archive.read_bytes()
            if args.archive
            else urllib.request.urlopen(URL, timeout=90).read()
        )
        with tempfile.TemporaryDirectory() as tmp:
            generate(buf, Path(tmp))
            check(
                (Path(tmp) / "snapshot.json").read_bytes()
                == (ROOT / "input/snapshot.json").read_bytes(),
                "Reproduction mismatch",
            )
    verify()
    print(
        "PASS · IANA 2026f source and input checks"
        if args.archive or args.fetch
        else "PASS · offline input checks"
    )
