"""Verify the matched release series offline. Optionally replay pinned archives."""

import argparse
import csv
import io
import json
import re
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from snapshot import FILES, ROOT, check, compile_zones, parse, sha

H = ROOT / "history"
URL = "https://data.iana.org/time-zones/releases/tzdata{}.tar.gz"
PINS = json.loads((H / "sources.json").read_bytes())
NOTICE = (ROOT / "input/LICENSE.iana").read_bytes()
check(
    len(PINS) == 33
    and list(PINS) == sorted(PINS)
    and all(
        re.fullmatch(r"20[0-9]{2}[a-z]", v) and p["url"] == URL.format(v)
        for v, p in PINS.items()
    ),
    "unexpected release list",
)


def manifest(folder):
    return {
        f.relative_to(folder).as_posix(): sha(f.read_bytes())
        for f in sorted(folder.rglob("*"))
        if f.is_file() and f.name != "lock.json"
    }


def verify_history():
    check(
        manifest(H) == json.loads((H / "lock.json").read_bytes()),
        "historical input digest mismatch",
    )
    refs = json.loads((H / "rules.json").read_bytes())
    check(
        list(refs) == list(PINS)
        and all(r["members"]["LICENSE"] == sha(NOTICE) for r in refs.values()),
        "notice or edition mismatch",
    )
    return refs


def materialize(store, refs, folder):
    for n in FILES:
        key = refs["rules"][n]
        check(re.fullmatch("[a-f0-9]{64}", key), "invalid object id")
        body = (store / "objects" / key).read_bytes()
        check(sha(body) == key, "invalid rule content")
        (folder / n).write_bytes(body)


def derive(dest, directory):
    (dest / "sources.json").write_bytes((H / "sources.json").read_bytes())
    (dest / "objects").mkdir()
    refs = {}
    profiles = {}
    with (dest / "roster.csv").open("w", newline="", encoding="ascii") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["release", "zone", "profile"])
        for v, pin in PINS.items():
            if directory is not None:
                buf = (directory / (v + ".tar.gz")).read_bytes()
            else:
                with urllib.request.urlopen(pin["url"], timeout=60) as response:
                    buf = response.read()
            check(sha(buf) == pin["sha256"], "archive digest mismatch " + v)
            with tarfile.open(fileobj=io.BytesIO(buf), mode="r:gz") as ar:
                names = FILES + ["LICENSE", "version", "zone1970.tab"]
                check(
                    all(ar.getmember(n).isfile() for n in names),
                    "expected regular files",
                )
                raw = {n: ar.extractfile(n).read() for n in names}
            check(
                raw["LICENSE"] == NOTICE and raw["version"].strip() == v.encode(),
                "review required " + v,
            )
            zones = sorted(
                l.split("\t")[2]
                for l in raw["zone1970.tab"].decode().splitlines()
                if l and not l.startswith("#")
            )
            check(
                zones
                and len(zones) == len(set(zones))
                and all(
                    re.fullmatch(r"[a-zA-Z0-9_+\-]+(?:/[a-zA-Z0-9_+\-]+)+", z)
                    for z in zones
                ),
                "invalid roster",
            )
            item = refs[v] = dict(members={n: sha(raw[n]) for n in names}, rules={})
            for n in FILES:
                lines = (
                    line.split(b"#", 1)[0].rstrip() for line in raw[n].splitlines()
                )
                body = b"\n".join(line for line in lines if line) + b"\n"
                item["rules"][n] = sha(body)
                (dest / "objects" / sha(body)).write_bytes(body)
            with tempfile.TemporaryDirectory() as tmp:
                cwd = Path(tmp)
                materialize(dest, item, cwd)
                compile_zones(cwd, cwd / "out")
                for z in zones:
                    periods, unknown = parse((cwd / "out" / z).read_bytes())
                    key = (tuple(map(tuple, periods)), tuple(unknown))
                    table.writerow([v, z, profiles.setdefault(key, len(profiles))])
    for idx, (name, header) in enumerate([("periods", ["offset_s"]), ("masks", [])]):
        with (dest / (name + ".csv")).open("w", newline="", encoding="ascii") as f:
            table = csv.writer(f, lineterminator="\n")
            table.writerow(["profile", "start_utc_s", "end_utc_s", *header])
            for key, i in profiles.items():
                table.writerows((i, *r) for r in key[idx])
    (dest / "rules.json").write_bytes((json.dumps(refs, indent=2) + "\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--archive-dir", type=Path)
    g.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    verify_history()
    if args.fetch or args.archive_dir:
        with tempfile.TemporaryDirectory() as tmp:
            derive(Path(tmp), args.archive_dir)
            check(manifest(Path(tmp)) == manifest(H), "history reproduction mismatch")
        print("PASS all 33 pinned archive replays")
    print("PASS offline history fingerprints and licence identity")
