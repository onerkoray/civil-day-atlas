"""Replay pinned IANA and Meteostat archives without executing upstream files."""

import argparse, csv, io, json, tarfile, tempfile, re
from pathlib import Path
from snapshot import ROOT, FILES, sha, check, parse, compile_zones
from history_source import URL, manifest, PINS
from coverage_source import observations
from weather_source import HOST
from collections import Counter

D = ROOT / "depth"


def rows(path):
    with path.open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)


def write(path, obj):
    path.write_bytes((json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode())


def verify():
    check(
        manifest(D) == json.loads((D / "lock.json").read_bytes()),
        "study 06 input mismatch",
    )
    pins = json.loads((D / "iana.json").read_bytes())
    check(
        list(pins) == sorted(pins)
        and len(pins) == 219
        and all(
            re.fullmatch("20[0-9]{2}[a-z]", v) and m["url"] == URL.format(v)
            for v, m in pins.items()
        ),
        "invalid releases",
    )
    check(
        all(pins[v]["sha256"] == meta["sha256"] for v, meta in PINS.items()),
        "overlap mismatch",
    )
    return pins


def members(blob):
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        required = FILES + ["zone.tab"]
        check(all(tf.getmember(n).isfile() for n in required), "missing member")
        raw = {n: tf.extractfile(n).read() for n in required}
    identifiers = sorted(
        l.split()[2].decode("ascii")
        for l in raw["zone.tab"].splitlines()
        if l.strip() and not l.lstrip().startswith(b"#")
    )
    check(
        len(identifiers) == len(set(identifiers))
        and all(
            re.fullmatch(r"[a-zA-Z0-9_+\-]+(?:/[a-zA-Z0-9_+\-]+)+", z)
            for z in identifiers
        ),
        "zone.tab labels",
    )
    return raw, identifiers


def compatible(body):
    for line in body.splitlines(keepends=True):
        cols = line.split(b"#", 1)[0].split()
        if cols[:1] == [b"Rule"] and cols[4] != b"-":
            check(
                cols[1:4] == [b"AS", b"1990", b"1994"] and cols[4] in (b"even", b"odd"),
                "unexpected year type",
            )
            for y in range(1990, 1995):
                if y % 2 == int(cols[4] == b"odd"):
                    yield (
                        b" ".join(
                            cols[:2] + [str(y).encode(), b"only", b"-"] + cols[5:]
                        )
                        + b"\n"
                    )
        else:
            yield line


def prepare(raw, root):
    for name in FILES:
        # Compile the rule files as data. The archived tools and scripts are never run.
        (root / name).write_bytes(b"".join(compatible(raw[name])))


def extract(versions, archives, dest, validate=False):
    pins = {}
    ids = {}
    cache = {}
    with (dest / "roster.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["edition", "zone", "profile"])
        for v in versions:
            buf = (archives / (v + ".tar.gz")).read_bytes()
            if validate:
                check(sha(buf) == versions[v]["sha256"], "bad release " + v)
            raw, labels = members(buf)
            pins[v] = dict(
                url=URL.format(v),
                sha256=sha(buf),
                members={name: sha(body) for name, body in raw.items()},
                n=len(labels),
            )
            with tempfile.TemporaryDirectory() as wd:
                root = Path(wd)
                prepare(raw, root)
                compile_zones(root, root / "out")
                for zone in labels:
                    data = (root / "out" / zone).read_bytes()
                    key = sha(data)
                    if key not in cache:
                        p, m = parse(data, (b"-00\x00", b"zzz\x00", b"___\x00"))
                        profile = (tuple(map(tuple, p)), tuple(m))
                        cache[key] = ids.setdefault(profile, len(ids))
                    w.writerow([v, zone, cache[key]])
    write(dest / "iana.json", pins)
    for i, (name, cols) in enumerate([("periods", ["offset_s"]), ("masks", [])]):
        with (dest / (name + ".csv")).open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["profile", "start_utc_s", "end_utc_s", *cols])
            for profile, idx in ids.items():
                w.writerows((idx, *values) for values in profile[i])


def temperatures(folder, dest, pins=None):
    entries = []
    with (dest / "hourly.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station", "utc_hour", "temp_tenths_c"])
        for r in rows(D / "stations.csv"):
            station, year = r["station"], int(r["year"])
            fn = f"{station}-{year}.gz"
            meta = dict(file=fn, url=HOST.format(year, station))
            entries.append(meta)
            if pins is not None and pins[fn]["status"] == "404":
                meta.update(status="404", retained=0)
                continue
            b = (folder / fn).read_bytes()
            if pins is not None:
                check(sha(b) == pins[fn]["sha256"], fn)
            counts = Counter()
            a = [
                (station, h, x)
                for h, x, _ in observations(b, "historical", year, station, counts)
            ]
            check(len({h for _, h, _ in a}) == len(a), "duplicate temperature")
            w.writerows(sorted(a))
            meta.update(
                status="read",
                sha256=sha(b),
                retained=len(a),
                labels=dict(sorted(counts.items())),
            )
    write(dest / "weather.json", entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iana", type=Path)
    parser.add_argument("--weather", type=Path)
    args = parser.parse_args()
    pins = verify()
    with tempfile.TemporaryDirectory() as wd:
        out = Path(wd)
        if args.iana:
            extract(pins, args.iana, out, True)
        if args.weather:
            temperatures(
                args.weather,
                out,
                {r["file"]: r for r in json.loads((D / "weather.json").read_bytes())},
            )
        for f in out.iterdir():
            check(f.read_bytes() == (D / f.name).read_bytes(), f.name + " differs")
        print(
            "PASS study 06 manifest and overlap with 33 releases. Replayed files",
            sorted(f.name for f in out.iterdir()),
        )
