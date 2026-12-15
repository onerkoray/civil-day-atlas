"""Exact local-date exposure from the installed IANA time zone data.

Standard library only. A local date is the set of UTC instants whose wall-clock
date in the zone equals that date. Everything here follows from that rule.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date as Date
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Union
from zoneinfo import TZPATH, ZoneInfo

DateLike = Union[str, Date]
Piece = tuple[int, int, int]

DAY = 86400
_PROBE = 3600
_EPOCH = Date(1970, 1, 1)


def tzdata_version() -> str:
    """The edition of the zone files Python is using, if it can be found.

    Linux distributions ship tzdata.zi; macOS ships +VERSION. Where the operating
    system has no zone files (Windows), zoneinfo falls back to the tzdata package.
    """
    for base in TZPATH:
        zi = Path(base) / "tzdata.zi"
        if zi.is_file():
            with zi.open(encoding="utf8") as f:
                return f.readline().lstrip("# ").replace("version", "").strip()
        plus = Path(base) / "+VERSION"
        if plus.is_file():
            return plus.read_text(encoding="utf8").strip()
    try:
        import tzdata  # type: ignore[import-not-found,import-untyped,unused-ignore]

        return "tzdata package " + str(tzdata.IANA_VERSION)
    except (ImportError, AttributeError):
        return "unknown"


def load_zone(name: str) -> ZoneInfo:
    """Load a zone, with a clear message when no time zone data is installed."""
    from zoneinfo import ZoneInfoNotFoundError

    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        raise ValueError(
            f"Unknown time zone {name!r}. On Windows, install the zone data with: pip install tzdata"
        ) from None


def _state(zone: ZoneInfo, t: int) -> tuple[int, bool]:
    d = datetime.fromtimestamp(t, timezone.utc).astimezone(zone)
    offset = d.utcoffset()
    assert offset is not None
    return int(offset.total_seconds()), d.tzname() == "-00"


def regimes(zone: ZoneInfo, lo: int, hi: int, probe: int = _PROBE) -> list[tuple[int, int, int, bool]]:
    """Constant-offset UTC intervals (start, end, offset, unspecified) covering [lo, hi).

    Offsets are sampled every `probe` seconds and each change is located to the second.
    A regime shorter than `probe` can be missed.
    """
    prior, start, t = _state(zone, lo), lo, lo
    out: list[tuple[int, int, int, bool]] = []
    while t < hi:
        nxt = min(t + probe, hi)
        cur = _state(zone, nxt) if nxt < hi else prior
        if cur != prior:
            a, b = t, nxt
            while b - a > 1:
                k = (a + b) // 2
                if _state(zone, k) == prior:
                    a = k
                else:
                    b = k
            out.append((start, b, *prior))
            start, prior = b, cur
            t = b
            continue
        t = nxt
    out.append((start, hi, *prior))
    return out


@dataclass(frozen=True)
class Day:
    zone: str
    date: str
    seconds: int
    missing_s: int
    repeated_s: int
    pieces: tuple[Piece, ...] = field(repr=False)
    unspecified: bool = False

    @property
    def components(self) -> int:
        n = 0
        for i, (a, _, _) in enumerate(self.pieces):
            if i == 0 or self.pieces[i - 1][1] != a:
                n += 1
        return n

    @property
    def status(self) -> str:
        if self.unspecified:
            return "unspecified"
        if self.seconds == 0:
            return "skipped"
        if self.components > 1:
            return "split"
        if self.seconds < DAY:
            return "short"
        if self.seconds > DAY:
            return "long"
        return "ordinary"

    def ticks(self, period: int = 3600, origin: int = 0) -> int:
        """Samples at UTC instants t with t ≡ origin (mod period) that fall on this date."""
        return sum((b - 1 - origin) // period - (a - 1 - origin) // period for a, b, _ in self.pieces)

    def as_dict(self) -> dict[str, Any]:
        def iso(t: int) -> str:
            return datetime.fromtimestamp(t, timezone.utc).isoformat().replace("+00:00", "Z")

        return {
            "zone": self.zone,
            "date": self.date,
            "status": self.status,
            "seconds": self.seconds,
            "missing_s": self.missing_s,
            "repeated_s": self.repeated_s,
            "components": self.components,
            "hourly_ticks": self.ticks(3600),
            "quarter_ticks": self.ticks(900),
            "pieces": [{"start_utc": iso(a), "end_utc": iso(b), "offset_s": o} for a, b, o in self.pieces],
        }


def _date(value: DateLike) -> Date:
    try:
        return Date.fromisoformat(value) if isinstance(value, str) else value
    except ValueError:
        raise ValueError(f"Expected a date as YYYY-MM-DD, got {value!r}") from None


def day(zone: str, date: DateLike) -> Day:
    """Duration, wall-clock gaps and repeats, and UTC pieces of one local date."""
    d = _date(date)
    n = (d - _EPOCH).days
    lo, hi = (n - 3) * DAY, (n + 4) * DAY
    rs = regimes(load_zone(zone), lo, hi)
    pieces: list[Piece] = []
    unspecified = False
    for a, b, o, u in rs:
        s, e = max(a + o, n * DAY), min(b + o, (n + 1) * DAY)
        if e > s:
            pieces.append((s - o, e - o, o))
            unspecified |= u
    missing = repeated = 0
    for (_, t, o, _), (_, _, after, _) in zip(rs, rs[1:]):
        a, b = sorted((t + o, t + after))
        overlap = max(0, min(b, (n + 1) * DAY) - max(a, n * DAY))
        if after > o:
            missing += overlap
        else:
            repeated += overlap
    seconds = sum(b - a for a, b, _ in pieces)
    assert seconds == DAY - missing + repeated
    return Day(zone, d.isoformat(), seconds, missing, repeated, tuple(sorted(pieces)), unspecified)


def scan(zone: str, start: DateLike, end: DateLike) -> Iterator[Day]:
    """Yield every date in [start, end) whose day is not an ordinary 24-hour date.

    Offsets are probed every three hours. In tzdata 2026e the shortest constant-offset
    period of any zone, at any time, lasts about 95.7 hours (Africa/Freetown, 1939);
    python/tests/test_civilday.py checks this against the installed zone files.
    """
    a, b = _date(start), _date(end)
    z = load_zone(zone)
    lo, hi = ((a - _EPOCH).days - 3) * DAY, ((b - _EPOCH).days + 4) * DAY
    changes = {t for _, t, _, _ in regimes(z, lo, hi, 3 * 3600)[:-1]}
    flagged: set[Date] = set()
    for t in changes:
        for k in (-2, -1, 0, 1, 2):
            flagged.add(_EPOCH + timedelta(days=t // DAY + k))
    for d in sorted(x for x in flagged if a <= x < b):
        r = day(zone, d)
        if r.status != "ordinary":
            yield r


def _bits(x: int) -> int:
    return bin(x).count("1")


def compatible_origins(pieces: Sequence[Sequence[int]], period: int, count: int) -> int:
    """Bit mask over integer-second sampling origins in [0, period) that give `count` samples."""
    cuts = sorted({0, period} | {t % period for p in pieces for t in (p[0], p[1])})
    mask = 0
    for a, b in zip(cuts, cuts[1:]):
        n = sum((p[1] - 1 - a) // period - (p[0] - 1 - a) // period for p in pieces)
        if n == count:
            mask |= ((1 << (b - a)) - 1) << a
    return mask


def audit(zone: str, rows: Iterable[tuple[DateLike, int]], period: int = 3600) -> dict[str, Any]:
    """Check observed daily counts against every fixed UTC sampling origin.

    rows: iterable of (date, count) pairs. A count is feasible when some origin
    produces it on that date; the series is consistent when one origin fits all rows.
    """
    if period <= 0 or DAY % period:
        raise ValueError("period must divide 86400 seconds")
    full = (1 << period) - 1
    joint = full
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for value, count in rows:
        d = _date(value).isoformat()
        if d in seen:
            raise ValueError("duplicate date " + d)
        seen.add(d)
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError("counts must be nonnegative integers")
        r = day(zone, d)
        if r.unspecified:
            raise ValueError("offset unspecified on " + d)
        mask = compatible_origins(r.pieces, period, count)
        joint &= mask
        out.append(
            {
                "date": d,
                "observed": count,
                "aligned": r.ticks(period),
                "compatible_origins": _bits(mask),
                "seconds": r.seconds,
                "status": r.status,
            }
        )
    if not out:
        raise ValueError("no rows")
    bits = _bits(joint)
    return {
        "zone": zone,
        "period_s": period,
        "rows": out,
        "individually_possible": all(r["compatible_origins"] > 0 for r in out),
        "shared_origins": bits,
        "aligned_compatible": bool(joint & 1),
        "tzdata": tzdata_version(),
    }
