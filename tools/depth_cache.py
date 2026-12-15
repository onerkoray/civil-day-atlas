"""Optional source download or verification. The default build never calls this tool."""

import argparse, json, time, urllib.request
from pathlib import Path
from depth_source import D, verify, sha, HOST, check


def cache(directory, fetch):
    pins = verify()
    weather = json.loads((D / "weather.json").read_bytes())
    targets = [("iana", v + ".tar.gz", meta) for v, meta in pins.items()]
    for meta in weather:
        station, year = meta["file"].removesuffix(".gz").split("-")
        check(
            station.isdigit()
            and year.isdigit()
            and meta["url"] == HOST.format(year, station),
            "bad station URL",
        )
        if meta["status"] == "read":
            targets.append(("weather", meta["file"], meta))
    saved = 0
    for group, name, meta in targets:
        file = directory / group / name
        if not file.exists() and fetch:
            file.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(meta["url"], timeout=60) as r:
                buf = r.read()
            check(sha(buf) == meta["sha256"], "upstream snapshot differs " + name)
            with file.open("xb") as f:
                f.write(buf)
            saved += 1
            time.sleep(0.6)
        check(
            file.is_file() and sha(file.read_bytes()) == meta["sha256"],
            "absent or changed " + name,
        )
    print(
        f"PASS {len(targets)} pinned source responses, {saved} downloads. Recorded 404s were not queried."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--fetch", action="store_true", help="contact public sources for missing files"
    )
    args = p.parse_args()
    cache(args.directory, args.fetch)
