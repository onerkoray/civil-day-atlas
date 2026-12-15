"""Exact histograms of observation counts over integer-second grid origins."""

from collections import Counter, defaultdict


def distribution(spans, period):
    # For each UTC component, changes in tick count occur only at endpoints modulo P.
    # Combine the components under the same phase to retain their dependence.
    cuts = sorted({0, period} | {t % period for a, b in spans for t in (a, b)})
    h = Counter()
    for phase, stop in zip(cuts, cuts[1:]):
        n = sum((b - 1 - phase) // period - (a - 1 - phase) // period for a, b in spans)
        h[n] += stop - phase
    if sum(h.values()) != period or sum(n * times for n, times in h.items()) != sum(
        b - a for a, b in spans
    ):
        raise ValueError("Phase mass or first moment failed")
    return h


def build(db):
    db.execute("""CREATE TABLE phase_counts(zone TEXT,date TEXT,period_s INTEGER,ticks INTEGER,origins INTEGER NOT NULL,
        PRIMARY KEY(zone,date,period_s,ticks), FOREIGN KEY(zone,date) REFERENCES exceptions(zone,date),
        CHECK(origins>0 AND origins<=period_s AND period_s IN (900,3600))) STRICT, WITHOUT ROWID""")
    p = defaultdict(list)
    for z, d, a, b in db.execute("SELECT zone,date,start_utc_s,end_utc_s FROM pieces"):
        p[z, d].append((a, b))
    rows = []
    for z, d in db.execute("SELECT zone,date FROM exceptions"):
        for freq in (3600, 900):
            for ticks, origins in distribution(p[z, d], freq).items():
                rows.append((z, d, freq, ticks, origins))
    db.executemany("INSERT INTO phase_counts VALUES(?,?,?,?,?)", rows)
    db.commit()
    return dict(
        phase_sensitive=db.execute(
            "SELECT count(*) FROM (SELECT zone,date FROM phase_counts WHERE period_s=3600 GROUP BY zone,date HAVING count(*)>1)"
        ).fetchone()[0],
        can_hide=db.execute(
            "SELECT count(*) FROM phase_counts WHERE period_s=3600 AND ticks=24"
        ).fetchone()[0],
    )
