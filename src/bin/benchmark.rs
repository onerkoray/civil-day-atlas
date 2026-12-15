//! Study 09. Independently aggregate original UTC labels in hundredths of mm.
#![forbid(unsafe_code)]
use std::{
    env,
    fs::File,
    io::{BufRead, BufReader, BufWriter, Write},
    path::PathBuf,
};
fn hours(w: &str) -> Vec<i64> {
    let mut slots = Vec::new();
    for ab in w.split('|') {
        let (a, b) = ab.split_once(':').unwrap();
        let (a, b) = (a.parse::<i64>().unwrap(), b.parse::<i64>().unwrap());
        assert!(a < b && a >= -86400 && b <= 172800 && a % 3600 == 0 && b % 3600 == 0);
        if let Some(&last) = slots.last() {
            assert!(last < a / 3600);
        }
        slots.extend(a / 3600..b / 3600);
    }
    slots
}
fn sum(data: &[i64], offset: i64, labels: &[i64], rounded: bool) -> i64 {
    labels
        .iter()
        .map(|h| {
            let x = data[usize::try_from(offset + h).unwrap()];
            assert!((0..=100000).contains(&x));
            if rounded { ((x + 5) / 10) * 10 } else { x }
        })
        .sum()
}
fn movement(a: i64, b: i64) -> i64 {
    i64::from(b >= 100) - i64::from(a >= 100)
}
fn main() {
    let dir = PathBuf::from(env::args().nth(1).unwrap());
    let mut output = BufWriter::new(File::create(dir.join("totals.csv")).unwrap());
    writeln!(
        output,
        "sample,zone,day,model,old_centi,new_centi,wet_move,delta"
    )
    .unwrap();
    let mut data = Vec::new();
    let mut first = 0;
    let mut model = String::new();
    for row in BufReader::new(File::open(dir.join("series.txt")).unwrap()).lines() {
        let line = row.unwrap();
        let mut f = line.split_ascii_whitespace();
        match f.next().unwrap() {
            "S" => {
                model = f.next().unwrap().to_owned();
                first = f.next().unwrap().parse::<i64>().unwrap();
                data = f.map(|v| v.parse::<i64>().unwrap()).collect();
            }
            "D" => {
                let sample = f.next().unwrap();
                let zone = f.next().unwrap();
                let day = f.next().unwrap();
                let mid = f.next().unwrap().parse::<i64>().unwrap();
                let a = hours(f.next().unwrap());
                let b = hours(f.next().unwrap());
                assert_ne!(a, b);
                let methods = match model.as_str() {
                    "power" => [("power", 0, false), ("rounded", 0, true)],
                    "era5" => [("era5", 1, false), ("shifted", 0, false)],
                    _ => panic!("invalid source"),
                };
                for (name, shift, round) in methods {
                    if sample == "replay" && name != "era5" {
                        continue;
                    }
                    let old = sum(&data, mid - first + shift, &a, round);
                    let new = sum(&data, mid - first + shift, &b, round);
                    writeln!(
                        output,
                        "{sample},{zone},{day},{name},{old},{new},{},{}",
                        movement(old, new),
                        new - old
                    )
                    .unwrap();
                }
            }
            _ => panic!("bad record"),
        }
    }
    output.flush().unwrap();
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn split() {
        assert_eq!(hours("-3600:0|3600:10800"), [-1, 1, 2])
    }
    #[test]
    fn hour_end() {
        assert_eq!(sum(&[1, 4, 5], 1, &[0, 1], false), 9)
    }
    #[test]
    fn round_first() {
        assert_eq!(sum(&[5, 5, 4], 0, &[0, 1, 2], true), 20)
    }
    #[test]
    fn inclusive() {
        assert_eq!(
            [movement(99, 100), movement(100, 99), movement(100, 101)],
            [1, -1, 0]
        )
    }
    #[test]
    #[should_panic]
    fn partial() {
        hours("0:1");
    }
    #[test]
    #[should_panic]
    fn overlap() {
        hours("0:3600|0:7200");
    }
    #[test]
    #[should_panic]
    fn guard() {
        sum(&[1], 1, &[0], false);
    }
}
