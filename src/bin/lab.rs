//! Exact, paired aggregation of two date windows on the same UTC point grid.
#![forbid(unsafe_code)]
use civil_day_atlas::DAY;
use std::collections::BTreeSet;
use std::env;
use std::fs::{self, File};
use std::io::{self, BufWriter, Write};
use std::path::Path;
type Windows = Vec<(i64, i64)>;
type Grid = BTreeSet<i64>;
fn parse(s: &str) -> Windows {
    let pieces: Windows = s
        .split('|')
        .map(|part| {
            let (a, b) = part.split_once(':').expect("endpoint pair");
            (a.parse().unwrap(), b.parse().unwrap())
        })
        .collect();
    assert!(
        pieces
            .iter()
            .all(|&(a, b)| -DAY <= a && a < b && b <= 2 * DAY)
    );
    assert!(pieces.windows(2).all(|p| p[0].1 < p[1].0));
    pieces
}
fn cuts(a: &Windows, b: &Windows, p: i64) -> Vec<i64> {
    let mut cuts = BTreeSet::from([0, p]);
    for (l, r) in a.iter().chain(b) {
        cuts.insert(l.rem_euclid(p));
        cuts.insert(r.rem_euclid(p));
    }
    cuts.into_iter().collect()
}
fn points(w: &Windows, p: i64, origin: i64) -> Grid {
    // Membership of integer grid index k requires l <= k*p + origin < r.
    let ceil = |x: i64| -(origin - x).div_euclid(p);
    w.iter().flat_map(|&(a, b)| ceil(a)..ceil(b)).collect()
}
fn stats(values: impl Iterator<Item = i64>) -> [i64; 3] {
    values.fold([0, i64::MAX, i64::MIN], |[s, l, h], v| {
        [s + v, l.min(v), h.max(v)]
    })
}
fn triangle(i: i64, shift: i64, period: i64) -> i64 {
    let r = (i - shift).rem_euclid(period);
    r.min(period - r)
}
fn trials(out: &mut impl Write, id: usize, p: i64, a: &Grid, b: &Grid) -> io::Result<()> {
    let mut emit = |name: &str, phase: i64, scale: i64, signal: &dyn Fn(i64) -> i64| {
        let [sa, la, ha] = stats(a.iter().copied().map(signal));
        let [sb, lb, hb] = stats(b.iter().copied().map(signal));
        writeln!(
            out,
            "{id},{name},{phase},{scale},{sa},{la},{ha},{sb},{lb},{hb}"
        )
    };
    emit("constant", 0, 1, &|_| 1)?;
    for (name, period) in [("daily", DAY / p), ("weekly", 7 * DAY / p)] {
        for phase in 0..period {
            emit(name, phase, period / 2, &|i| triangle(i, phase, period))?;
        }
    }
    for i in a.union(b) {
        emit("pulse", *i, 1, &|j| i64::from(j == *i))?;
        emit("dip", *i, 1, &|j| i64::from(j != *i))?;
    }
    Ok(())
}
fn main() -> io::Result<()> {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(args.len(), 2, "expected path to experiment directory");
    let root = Path::new(&args[1]);
    let mut index = BufWriter::new(File::create_new(root.join("grids.csv"))?);
    let mut raw = BufWriter::new(File::create_new(root.join("trials.csv"))?);
    writeln!(
        index,
        "grid,geometry,cadence_s,start_s,until_s,old_n,new_n,shared_n,mean_bound_num,mean_bound_den,sum_bound,extreme_bound"
    )?;
    writeln!(
        raw,
        "grid,signal,phase,scale,old_sum,old_min,old_max,new_sum,new_min,new_max"
    )?;
    let input = fs::read_to_string(root.join("geometries.csv"))?;
    let mut lines = input.lines();
    assert_eq!(lines.next(), Some("geometry,old_window,new_window,weight"));
    let mut id = 0;
    for (i, row) in lines.enumerate() {
        let fields: Vec<_> = row.split(',').collect();
        assert_eq!(fields.len(), 4);
        let g = i + 1;
        assert_eq!(fields[0].parse::<usize>().unwrap(), g);
        let (a, b) = (parse(fields[1]), parse(fields[2]));
        for p in [900, 3600] {
            for bounds in cuts(&a, &b, p).windows(2) {
                id += 1;
                let (l, r) = (bounds[0], bounds[1]);
                let (x, y) = (points(&a, p, l), points(&b, p, l));
                let (m, n, c) = (x.len(), y.len(), x.intersection(&y).count());
                assert!(m > 0 && n > 0, "empty sampled set outside the trial design");
                let den = m.max(n);
                let num = den - c;
                let diff = usize::from(x != y);
                writeln!(
                    index,
                    "{id},{g},{p},{l},{r},{m},{n},{c},{num},{den},{num},{diff}"
                )?;
                trials(&mut raw, id, p, &x, &y)?;
            }
        }
    }
    index.flush()?;
    raw.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn negative_and_disconnected() {
        let w = parse("-3600:0|1:3601");
        assert_eq!(points(&w, 3600, 0), Grid::from([-1, 1]));
        assert_eq!(points(&w, 3600, 1), Grid::from([-1, 0]));
    }
    #[test]
    fn half_hour() {
        let (a, b) = (parse("41400:127800"), parse("39600:126000"));
        assert_eq!(cuts(&a, &b, 3600), [0, 1800, 3600]);
        assert_ne!(points(&a, 3600, 1799), points(&b, 3600, 1799));
        assert_eq!(points(&a, 3600, 1800), points(&b, 3600, 1800));
    }
    #[test]
    fn full_cycle() {
        for s in 0..24 {
            assert_eq!(stats((-9..15).map(|i| triangle(i, s, 24))), [144, 0, 12]);
        }
    }
    #[test]
    fn equal_count_distinct_peak() {
        let a = stats((0..24).map(|i| i64::from(i == 0)));
        let b = stats((1..25).map(|i| i64::from(i == 0)));
        assert_eq!((a, b), ([1, 0, 1], [0, 0, 0]));
    }
}
