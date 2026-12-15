//! Finite population rescaling and paired block bootstrap, study 08.
#![forbid(unsafe_code)]
use std::{
    collections::BTreeMap,
    env,
    fs::{self, File},
    io::{BufWriter, Write},
    path::PathBuf,
};
const REPS: usize = 9999;
struct Stream(u64);
impl Stream {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn index(&mut self, n: usize) -> usize {
        assert!(n > 0);
        let m = n as u64;
        let low = m.wrapping_neg() % m;
        loop {
            let x = self.next();
            if x >= low {
                return (x % m) as usize;
            }
        }
    }
}
type Counts = [i64; 3];
#[derive(Default)]
struct Group {
    population: usize,
    rows: Vec<Counts>,
}
impl Group {
    fn draw(&self, k: usize, r: &mut Stream) -> Counts {
        let mut s = [0; 3];
        for _ in 0..k {
            let row = self.rows[r.index(self.rows.len())];
            for (v, x) in s.iter_mut().zip(row) {
                *v += x
            }
        }
        s
    }
    fn rescaled(&self, r: &mut Stream) -> [f64; 3] {
        let n = self.rows.len();
        assert!(self.population >= n && n > 0);
        let mut sums = [0_i64; 3];
        for row in &self.rows {
            for (v, x) in sums.iter_mut().zip(row) {
                *v += x
            }
        }
        if self.population == n {
            return sums.map(|x| x as f64);
        }
        assert!(n > 1);
        let boot = self.draw(n - 1, r);
        let big = self.population as f64;
        let scale = (1. - n as f64 / big).sqrt();
        std::array::from_fn(|i| {
            let mean = sums[i] as f64 / n as f64;
            big * (mean + scale * (boot[i] as f64 / (n - 1) as f64 - mean))
        })
    }
}
fn main() {
    let root = PathBuf::from(env::args().nth(1).expect("output directory"));
    let input = fs::read_to_string(root.join("blocks.csv")).unwrap();
    let mut design = BTreeMap::<String, Group>::new();
    let mut paired = BTreeMap::<String, Group>::new();
    let mut lines = input.lines();
    assert_eq!(lines.next(), Some("scheme,block,population,a,b,c"));
    for l in lines {
        let f: Vec<_> = l.split(',').collect();
        assert_eq!(f.len(), 6);
        let pop = f[2].parse().unwrap();
        let g = if pop == 0 {
            paired.entry(f[0].to_string()).or_default()
        } else {
            design.entry(f[0].to_string()).or_default()
        };
        assert!(g.rows.is_empty() || pop == g.population);
        g.population = pop;
        g.rows.push([3, 4, 5].map(|i| f[i].parse().unwrap()));
    }
    assert!(!design.is_empty() && !paired.is_empty());
    let mut r = Stream(0x436976696c446179);
    let mut out = BufWriter::new(File::create(root.join("draws.csv")).unwrap());
    writeln!(out, "scheme,replicate,a,b,c").unwrap();
    for i in 1..=REPS {
        let mut total = [0.; 3];
        for g in design.values() {
            for (v, x) in total.iter_mut().zip(g.rescaled(&mut r)) {
                *v += x
            }
        }
        writeln!(
            out,
            "survey,{i},{:.9},{:.9},{:.9}",
            total[0], total[1], total[2]
        )
        .unwrap();
    }
    for (name, g) in paired {
        for i in 1..=REPS {
            let [a, b, c] = g.draw(g.rows.len(), &mut r);
            writeln!(out, "{name},{i},{a},{b},{c}").unwrap();
        }
    }
    out.flush().unwrap();
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stream() {
        assert_eq!(Stream(0).next(), 0xe220a8397b1dcdaf)
    }
    #[test]
    fn census_one() {
        assert_eq!(
            Group {
                population: 1,
                rows: vec![[5, 6, 7]]
            }
            .rescaled(&mut Stream(1)),
            [5., 6., 7.]
        );
    }
    #[test]
    fn constant() {
        assert_eq!(
            Group {
                population: 11,
                rows: vec![[2, 5, 1]; 4]
            }
            .rescaled(&mut Stream(7)),
            [22., 55., 11.]
        );
    }
    #[test]
    fn corrected_variance() {
        let g = Group {
            population: 4,
            rows: vec![[0, 0, 0], [2, 0, 0]],
        };
        let v = g.rescaled(&mut Stream(5))[0];
        assert!(((v - 4.).powi(2) - 8.).abs() < 1e-12);
    }
    #[test]
    fn pair_preserved() {
        let g = Group {
            population: 0,
            rows: vec![[1, 2, 5], [2, 4, 6]],
        };
        let [a, b, c] = g.draw(500, &mut Stream(5));
        assert_eq!(2 * a, b);
        assert_eq!(c, a + 2000)
    }
}
