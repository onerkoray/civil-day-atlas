//! Compare the same source-labelled UTC temperatures under two civil-date windows.
#![forbid(unsafe_code)]
use std::collections::{BTreeSet, HashMap};
use std::{
    env, fs,
    io::{self, BufWriter, Write},
    path::Path,
};
type Grid = BTreeSet<i64>;
fn select(s: &str, step: i64) -> Grid {
    assert!(matches!(step, 1 | 3 | 6));
    let mut result = Grid::new();
    for pair in s.split('|') {
        let (lo, hi) = pair.split_once(':').expect("interval");
        let (l, h) = (lo.parse::<i64>().unwrap(), hi.parse::<i64>().unwrap());
        assert!(-86400 <= l && l < h && h <= 172800);
        for hour in -24..48 {
            if hour % step == 0 && (l..h).contains(&(hour * 3600)) {
                assert!(result.insert(hour));
            }
        }
    }
    assert!(!result.is_empty());
    result
}
fn aggregate(grid: &Grid, data: &HashMap<i64, i64>, base: i64) -> Option<[i64; 3]> {
    let (mut sum, mut low, mut high) = (0, i64::MAX, i64::MIN);
    for h in grid {
        let t = *data.get(&(base + h))?;
        sum += t;
        low = low.min(t);
        high = high.max(t);
    }
    Some([sum, low, high])
}
fn main() -> io::Result<()> {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(
        args.len(),
        3,
        "expected observation CSV and experiment folder"
    );
    let dir = Path::new(&args[2]);
    let data = fs::read_to_string(&args[1])?;
    let mut rows = data.lines();
    assert_eq!(rows.next(), Some("station,utc_hour,temp_tenths_c"));
    let mut records = HashMap::<&str, HashMap<i64, i64>>::new();
    for row in rows {
        let [station, h, t]: [&str; 3] = row.split(',').collect::<Vec<_>>().try_into().unwrap();
        let hour = h.parse().unwrap();
        let temp = t.parse().unwrap();
        assert!((-900..=600).contains(&temp));
        assert!(
            records
                .entry(station)
                .or_default()
                .insert(hour, temp)
                .is_none(),
            "duplicate UTC reading"
        );
    }
    let events = fs::read_to_string(dir.join("targets.csv"))?;
    let mut lines = events.lines();
    assert_eq!(
        lines.next(),
        Some("station,day,base_hour,block,previous,version,old_window,new_window")
    );
    let mut out = BufWriter::new(fs::File::create_new(dir.join("pairs.csv"))?);
    writeln!(
        out,
        "station,day,version,step_h,old_n,new_n,shared_n,missing_n,old_sum,old_min,old_max,new_sum,new_min,new_max,delta_num,delta_den"
    )?;
    let empty = HashMap::new();
    for row in lines {
        let [station, day, base, _, _, version, left, right]: [&str; 8] =
            row.split(',').collect::<Vec<_>>().try_into().unwrap();
        let start: i64 = base.parse().unwrap();
        assert_eq!(start % 24, 0);
        let values = records.get(station).unwrap_or(&empty);
        for step in [1, 3, 6] {
            let a = select(left, step);
            let b = select(right, step);
            let (m, n, c) = (a.len() as i64, b.len() as i64, a.intersection(&b).count());
            let missing = a
                .union(&b)
                .filter(|&&h| !values.contains_key(&(start + h)))
                .count();
            write!(
                out,
                "{station},{day},{version},{step},{m},{n},{c},{missing}"
            )?;
            if missing > 0 {
                writeln!(out, ",,,,,,,,")?;
                continue;
            }
            let [s, l, h] = aggregate(&a, values, start).unwrap();
            let [t, j, k] = aggregate(&b, values, start).unwrap();
            let (num, den) = (t * m - s * n, 10 * m * n);
            let bound = (m.max(n) - c as i64) * (h.max(k) - l.min(j));
            assert!(num.abs() * m.max(n) <= bound * m * n);
            writeln!(out, ",{s},{l},{h},{t},{j},{k},{num},{den}")?;
        }
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn half_hour_and_negative_time() {
        assert_eq!(select("-12600:73800", 1).first(), Some(&-3));
        assert_eq!(select("-16200:72000", 1).last(), Some(&19));
        assert_eq!(select("0:86400", 3).len(), 8);
    }
    #[test]
    fn missing_is_not_zero() {
        let d = HashMap::from([(0, -40), (1, 0), (2, 41)]);
        assert_eq!(aggregate(&Grid::from([0, 1, 2]), &d, 0), Some([1, -40, 41]));
        assert_eq!(aggregate(&Grid::from([1, 2, 3]), &d, 0), None);
    }
    #[test]
    fn coarse_grid_can_miss_change() {
        assert_ne!(select("14400:100800", 1), select("18000:104400", 1));
        assert_eq!(select("14400:100800", 3), select("18000:104400", 3));
    }
}
