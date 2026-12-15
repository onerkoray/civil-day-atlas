//! Half-open POSIX time intervals and local date preimages. No host clock or timezone.
#![forbid(unsafe_code)]
pub const DAY: i64 = 86400;
pub const DAYS: usize = 20454;
pub const LO: i64 = -259200;
pub const HI: i64 = 1767484800;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Span {
    pub start: i64,
    pub end: i64,
    pub offset: i64,
}
#[derive(Debug, Default, PartialEq, Eq)]
pub struct Measure {
    pub duration: i64,
    pub missing: i64,
    pub repeated: i64,
    pub components: usize,
    pub hourly_ticks: i64,
    pub quarter_ticks: i64,
}

impl Span {
    pub fn ticks(&self, step: i64) -> i64 {
        // Number of integer multiples of step in [start,end), including before 1970.
        (self.end - 1).div_euclid(step) - (self.start - 1).div_euclid(step)
    }
}

pub fn validate(rows: &[Span]) -> Result<(), &'static str> {
    if rows.first().map(|r| r.start) != Some(LO) || rows.last().map(|r| r.end) != Some(HI) {
        return Err("missing guard interval");
    }
    if rows
        .iter()
        .any(|r| r.start >= r.end || r.offset.unsigned_abs() >= DAY as u64)
    {
        return Err("invalid span");
    }
    if rows
        .windows(2)
        .any(|w| w[0].end != w[1].start || w[0].offset == w[1].offset)
    {
        return Err("discontinuous or unmerged source");
    }
    Ok(())
}

/// Split each UTC offset regime at every local midnight. The same date can recur.
pub fn partition(rows: &[Span]) -> Result<Vec<Vec<Span>>, &'static str> {
    validate(rows)?;
    let mut out = vec![Vec::new(); DAYS];
    for r in rows {
        let mut u = r.start;
        while u < r.end {
            let day = (u + r.offset).div_euclid(DAY);
            let end = r.end.min((day + 1) * DAY - r.offset);
            if (0..DAYS as i64).contains(&day) {
                out[day as usize].push(Span {
                    start: u,
                    end,
                    offset: r.offset,
                });
            }
            u = end;
        }
    }
    Ok(out)
}

/// Duration is measured in UTC. Wall-clock coverage is a separate union of projections.
pub fn measure(pieces: &[Span], day: i64) -> Measure {
    let mut m = Measure::default();
    let mut labels = Vec::with_capacity(pieces.len());
    let mut prev = None;
    for p in pieces {
        assert!(p.start < p.end && prev.is_none_or(|v| v <= p.start));
        if prev != Some(p.start) {
            m.components += 1;
        }
        prev = Some(p.end);
        m.duration += p.end - p.start;
        m.hourly_ticks += p.ticks(3600);
        m.quarter_ticks += p.ticks(900);
        let (l, r) = (p.start + p.offset - day * DAY, p.end + p.offset - day * DAY);
        assert!(l >= 0 && r <= DAY);
        labels.push((l, r));
    }
    labels.sort_unstable();
    let (mut through, mut covered) = (0, 0);
    for (a, b) in labels {
        covered += (b - through.max(a)).max(0);
        through = through.max(b);
    }
    m.missing = DAY - covered;
    m.repeated = m.duration - covered;
    m
}

#[cfg(test)]
mod tests {
    use super::*;
    fn s(start: i64, end: i64, offset: i64) -> Span {
        Span { start, end, offset }
    }
    #[test]
    fn leap_calendar() {
        assert_eq!(DAYS, 56 * 365 + 14);
    }
    #[test]
    fn ordinary() {
        let m = measure(&[s(-1800, 84600, 1800)], 0);
        assert_eq!(
            (m.duration, m.hourly_ticks, m.quarter_ticks, m.components),
            (DAY, 24, 96, 1)
        );
    }
    #[test]
    fn negative_grid() {
        assert_eq!(s(-3600, 0, 0).ticks(3600), 1);
        assert_eq!(s(-3599, 0, 0).ticks(3600), 0);
        assert_eq!(s(0, 1, 0).ticks(3600), 1);
    }
    #[test]
    fn skipped() {
        let m = measure(&[], 0);
        assert_eq!((m.duration, m.missing, m.components), (0, DAY, 0));
    }
    #[test]
    fn gap() {
        let m = measure(&[s(0, 7200, 0), s(7200, 84600, 1800)], 0);
        assert_eq!((m.duration, m.missing, m.repeated), (84600, 1800, 0));
    }
    #[test]
    fn fold() {
        let m = measure(&[s(0, 7200, 0), s(7200, 90000, -3600)], 0);
        assert_eq!(
            (m.duration, m.missing, m.repeated, m.components),
            (90000, 0, 3600, 1)
        );
    }
    #[test]
    fn interrupted() {
        let m = measure(&[s(0, 60, 0), s(3600, 90000, -3600)], 0);
        assert_eq!((m.duration, m.repeated, m.components), (86460, 60, 2));
    }
    #[test]
    fn cancellation() {
        let m = measure(&[s(0, 3600, 0), s(3600, 7200, 3600), s(7200, DAY, 0)], 0);
        assert_eq!((m.duration, m.missing, m.repeated), (DAY, 3600, 3600));
    }
    #[test]
    fn guard() {
        assert!(partition(&[s(LO, 0, 0), s(1, HI, 3600)]).is_err());
        assert!(partition(&[s(LO, HI, DAY)]).is_err());
        assert!(partition(&[s(0, HI, 0)]).is_err());
    }
    #[test]
    fn end_points() {
        let p = partition(&[s(LO, HI, 19800)]).unwrap();
        assert_eq!(p[0][0].start, -19800);
        assert_eq!(p[DAYS - 1][0].end, DAYS as i64 * DAY - 19800);
    }
}
