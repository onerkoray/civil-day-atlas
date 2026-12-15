"""Reconstruct the split from the earlier frame before accessing precipitation."""

from datetime import timedelta
from draw import ROOT, make, write
from pathlib import Path

D = ROOT / "benchmarks"


def split(folder):
    frame, dates, _ = make(folder)
    known = {u["zone"] for u in frame if u["prior"] or u["chosen"]}
    units = [u for u in frame if u["zone"] not in known and u["population"]]
    requests = []
    for u in units:
        z, y, a, b, s = [u[k] for k in ("zone", "year", "lat", "lon", "site")]
        days = dates[z, y]
        start = min(days)[0] - timedelta(days=1)
        end = max(days)[0] + timedelta(days=1)
        for product, url in [
            (
                "era5",
                f"https://archive-api.open-meteo.com/v1/archive?latitude={a}&longitude={b}&start_date={start}&end_date={end}&hourly=precipitation&models=era5&timezone=GMT&elevation=nan&cell_selection=nearest",
            ),
            (
                "power",
                f"https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=PRECTOTCORR&community=RE&longitude={b}&latitude={a}&start={start:%Y%m%d}&end={end:%Y%m%d}&format=JSON&time-standard=UTC",
            ),
        ]:
            requests.append(
                dict(
                    file=f"{product}-{s}-{y}.json",
                    zone=z,
                    year=str(y),
                    site=s,
                    edition=u["edition"],
                    product=product,
                    first=str(start),
                    last=str(end),
                    url=url,
                )
            )
    return units, dates, requests


if __name__ == "__main__":
    import sys

    units, dates, requests = split(ROOT / "release")
    write(Path(sys.argv[1]), requests)
    print(
        len(units), len(set(u["zone"] for u in units)), sum(u["aligned"] for u in units)
    )
