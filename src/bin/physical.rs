//! Study 07. UTC intervals and labelled pressure samples have distinct support.
#![forbid(unsafe_code)]
use std::{
    collections::HashMap,
    env, fs,
    io::{BufWriter, Write},
    path::Path,
};
const H: i64 = 3600;
type Series = HashMap<i64, [Option<i64>; 3]>;
type Span = (i64, i64);

fn parts(s: &str) -> Vec<Span> {
    let mut spans = Vec::new();
    let mut last = -86400;
    for ab in s.split('|') {
        let (a, b) = ab.split_once(':').expect("interval");
        let a = a.parse::<i64>().unwrap();
        let b = b.parse::<i64>().unwrap();
        assert!(last <= a && a < b && b <= 172800);
        spans.push((a, b));
        last = b;
    }
    spans
}
fn length(s: &[Span], h: i64) -> i64 {
    s.iter()
        .map(|&(a, b)| (b.min(h + H) - a.max(h)).max(0))
        .sum()
}
#[derive(Clone, Copy, Default)]
struct Cell {
    hour: i64,
    old: i64,
    new: i64,
    common: i64,
}
fn cells(x: &[Span], y: &[Span]) -> Vec<Cell> {
    let mut out = vec![];
    for h in -24..48 {
        let t = h * H;
        let (a, b) = (length(x, t), length(y, t));
        if a + b == 0 {
            continue;
        }
        let mut c = 0;
        for &(l, r) in x {
            for &(p, q) in y {
                c += (r.min(q).min(t + H) - l.max(p).max(t)).max(0)
            }
        }
        assert!(c <= a.min(b) && a + b - c <= H);
        out.push(Cell {
            hour: h,
            old: a,
            new: b,
            common: c,
        });
    }
    out
}
// All numerators in one row share a positive denominator. Bounds are sharp
// for nonnegative interval mass with no within-hour intensity model.
#[derive(Default, Debug)]
struct Estimate {
    missing: usize,
    old: i64,
    new: i64,
    den: i64,
    lo: i64,
    hi: i64,
    old_lo: i64,
    old_hi: i64,
    new_lo: i64,
    new_hi: i64,
}
fn total(grid: &[Cell], series: &Series, mid: i64, j: usize, lag: i64) -> Estimate {
    let mut r = Estimate {
        den: 100 * H,
        ..Default::default()
    };
    for c in grid {
        let Some(v) = series.get(&(mid + c.hour + lag)).and_then(|row| row[j]) else {
            r.missing += 1;
            continue;
        };
        assert!(v >= 0);
        let m = v * H;
        r.old += v * c.old;
        r.new += v * c.new;
        r.old_lo += m * i64::from(c.old == H);
        r.old_hi += m * i64::from(c.old > 0);
        r.new_lo += m * i64::from(c.new == H);
        r.new_hi += m * i64::from(c.new > 0);
        let loss = c.old - c.common;
        let gain = c.new - c.common;
        r.lo += m * (i64::from(gain == H) - i64::from(loss > 0));
        r.hi += m * (i64::from(gain > 0) - i64::from(loss == H));
    }
    r
}
fn pressure(x: &[Span], y: &[Span], series: &Series, mid: i64) -> Estimate {
    let mut old = 0;
    let mut new = 0;
    let mut m = 0;
    let mut n = 0;
    let mut missing = 0;
    for h in -24..48 {
        let test = |s: &[Span]| i64::from(s.iter().any(|&(a, b)| (a..b).contains(&(h * H))));
        let (a, b) = (test(x), test(y));
        if a + b == 0 {
            continue;
        }
        m += a;
        n += b;
        if let Some(v) = series.get(&(mid + h)).and_then(|row| row[2]) {
            old += a * v;
            new += b * v;
        } else {
            missing += 1
        }
    }
    assert!(m * n > 0);
    let (u, v) = (old * n, new * m);
    Estimate {
        missing,
        old: u,
        new: v,
        den: 100 * m * n,
        lo: v - u,
        hi: v - u,
        old_lo: u,
        old_hi: u,
        new_lo: v,
        new_hi: v,
    }
}
fn main() -> std::io::Result<()> {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(args.len(), 3, "expected hourly.csv and output directory");
    let folder = Path::new(&args[2]);
    let raw = fs::read_to_string(&args[1])?;
    let mut series: HashMap<(&str, &str), Series> = HashMap::new();
    let mut lines = raw.lines();
    assert_eq!(
        lines.next(),
        Some("product,site,label_hour,precip_centi_mm,solar_centi_wh_m2,pressure_centi_hpa")
    );
    for row in lines {
        let [p, s, t, a, b, c]: [&str; 6] = row.split(',').collect::<Vec<_>>().try_into().unwrap();
        assert!(matches!(p, "power" | "era5"));
        let vals = [a, b, c].map(|v| {
            if v.is_empty() {
                None
            } else {
                let i: i64 = v.parse().unwrap();
                assert!((0..=250000).contains(&i));
                Some(i)
            }
        });
        assert!(
            series
                .entry((p, s))
                .or_default()
                .insert(t.parse().unwrap(), vals)
                .is_none()
        );
    }
    let targets = fs::read_to_string(folder.join("targets.csv"))?;
    let mut lines = targets.lines();
    assert_eq!(
        lines.next(),
        Some("site,day,mid,early,old_window,new_window")
    );
    let mut w = BufWriter::new(fs::File::create_new(folder.join("estimates.csv"))?);
    writeln!(
        w,
        "product,site,day,metric,aligned,missing,old_num,new_num,den,lo_num,hi_num,old_lo,old_hi,new_lo,new_hi"
    )?;
    for row in lines {
        let [site, day, mid, _, a, b]: [&str; 6] =
            row.split(',').collect::<Vec<_>>().try_into().unwrap();
        let start: i64 = mid.parse().unwrap();
        assert_eq!(start % 24, 0);
        let (x, y) = (parts(a), parts(b));
        let aligned = i64::from(
            x.iter()
                .chain(y.iter())
                .all(|&(a, b)| a % H == 0 && b % H == 0),
        );
        let grid = cells(&x, &y);
        for p in ["power", "era5"] {
            let data = &series[&(p, site)];
            let lag = i64::from(p == "era5");
            for (metric, j, shift) in [
                ("precip", 0, lag),
                ("solar", 1, lag),
                ("pressure", 2, 0),
                ("precip_naive", 0, 0),
                ("solar_naive", 1, 0),
            ] {
                if p == "power" && metric.ends_with("_naive") {
                    continue;
                }
                let r = if j == 2 {
                    pressure(&x, &y, data, start)
                } else {
                    total(&grid, data, start, j, shift)
                };
                write!(w, "{p},{site},{day},{metric},{aligned},{}", r.missing)?;
                if r.missing != 0 {
                    writeln!(w, ",,,,,,,,,")?;
                    continue;
                }
                assert!(r.lo <= r.new - r.old && r.new - r.old <= r.hi);
                assert!(
                    r.old_lo <= r.old
                        && r.old <= r.old_hi
                        && r.new_lo <= r.new
                        && r.new <= r.new_hi
                );
                if aligned == 1 {
                    assert_eq!(r.lo, r.hi)
                }
                writeln!(
                    w,
                    ",{},{},{},{},{},{},{},{},{}",
                    r.old, r.new, r.den, r.lo, r.hi, r.old_lo, r.old_hi, r.new_lo, r.new_hi
                )?;
            }
        }
    }
    w.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    fn values() -> Series {
        (0..4).map(|i| (i, [Some((i + 1) * 100); 3])).collect()
    }
    #[test]
    fn lag_and_points() {
        let (x, y) = (parts("0:3600"), parts("3600:7200"));
        let grid = cells(&x, &y);
        let v = values();
        assert_eq!(total(&grid, &v, 0, 0, 1).old, 2 * 100 * H);
        assert_eq!(total(&grid, &v, 0, 0, 0).old, 100 * H);
        assert_eq!(pressure(&x, &y, &v, 0).old, 100);
    }
    #[test]
    fn common_fraction_cancels() {
        let a = parts("900:2700");
        let r = total(&cells(&a, &a), &values(), 0, 0, 0);
        assert_eq!((r.lo, r.hi), (0, 0));
        assert!(r.old_hi > r.old_lo)
    }
    #[test]
    fn disjoint_halves() {
        let r = total(
            &cells(&parts("0:1800"), &parts("1800:3600")),
            &values(),
            0,
            0,
            0,
        );
        assert_eq!((r.lo, r.hi, r.new - r.old), (-r.den, r.den, 0));
    }
    #[test]
    fn split_and_missing() {
        let g = cells(&parts("-3600:-900|0:3600"), &parts("0:7200"));
        assert_eq!(total(&g, &values(), 0, 0, 0).missing, 1);
        assert_eq!(total(&g, &values(), 0, 0, 1).missing, 0);
    }
    #[test]
    fn unequal_hours() {
        let r = pressure(&parts("0:3600"), &parts("0:7200"), &values(), 0);
        assert_eq!((r.den, r.new - r.old), (200, 100));
    }
}
