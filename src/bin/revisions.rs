//! Canonical UTC membership of local dates. One calculation per distinct profile.
#![forbid(unsafe_code)]
use civil_day_atlas::{DAY, HI, LO, Span, partition};
use std::{
    env, fs,
    io::{BufWriter, Write},
    path::Path,
};
const N: usize = 18262; // [1970, 2020)
fn union(rows: &[Span], day: i64) -> String {
    let mut v: Vec<(i64, i64)> = vec![];
    for p in rows {
        let l = p.start - day * DAY;
        let r = p.end - day * DAY;
        if let Some(last) = v.last_mut() {
            assert!(last.1 <= l);
            if last.1 == l {
                last.1 = r;
                continue;
            }
        }
        v.push((l, r));
    }
    if v.is_empty() {
        return "skipped".into();
    }
    v.iter()
        .map(|(a, b)| format!("{a}:{b}"))
        .collect::<Vec<_>>()
        .join("|")
}
fn guard(mask: &mut [bool], a: i64, b: i64) {
    assert!(LO <= a && a < b && b <= HI);
    let clip = |v: i64| v.clamp(0, mask.len() as i64) as usize;
    let l = clip(a.div_euclid(DAY) - 1);
    let r = clip((b - 1).div_euclid(DAY) + 2);
    mask[l..r].fill(true);
}
fn read<const M: usize>(root: &Path, file: &str, head: &str) -> Vec<[i64; M]> {
    let body = fs::read_to_string(root.join(file)).expect("missing table");
    let mut rows = body.lines();
    assert_eq!(rows.next(), Some(head));
    rows.map(|l| {
        l.split(',')
            .map(|v| v.parse().expect("integer"))
            .collect::<Vec<_>>()
            .try_into()
            .expect("field count")
    })
    .collect()
}
fn main() -> std::io::Result<()> {
    let args: Vec<_> = env::args_os().collect();
    assert_eq!(args.len(), 3, "expected history input and new output CSV");
    let root = Path::new(&args[1]);
    let mut profiles: Vec<Vec<Span>> = vec![];
    for [i, start, end, offset] in read(
        root,
        "periods.csv",
        "profile,start_utc_s,end_utc_s,offset_s",
    ) {
        let k = usize::try_from(i).unwrap();
        if k == profiles.len() {
            profiles.push(vec![])
        }
        assert_eq!(k + 1, profiles.len());
        profiles[k].push(Span { start, end, offset });
    }
    assert!(!profiles.is_empty());
    let mut masks = vec![vec![false; N]; profiles.len()];
    for [i, a, b] in read(root, "masks.csv", "profile,start_utc_s,end_utc_s") {
        guard(&mut masks[i as usize], a, b);
    }
    let mut out = BufWriter::new(fs::File::create_new(&args[2])?);
    writeln!(out, "profile,from_day,until_day,window")?;
    for (id, rows) in profiles.iter().enumerate() {
        let days = partition(rows).expect("source continuity");
        let mut start = 0;
        let mut prev = String::new();
        for (d, pieces) in days.iter().take(N).enumerate() {
            let current = if masks[id][d] {
                "NA".into()
            } else {
                union(pieces, d as i64)
            };
            if prev != current {
                if d > 0 {
                    writeln!(out, "{id},{start},{d},{prev}")?
                }
                start = d;
                prev = current;
            }
        }
        writeln!(out, "{id},{start},{N},{prev}")?;
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn disconnected_and_touching() {
        let span = |start, end, offset| Span { start, end, offset };
        assert_eq!(
            union(&[span(-1, 3, 1), span(3, 9, 2), span(13, 20, 0)], 0),
            "-1:9|13:20"
        );
        assert_eq!(union(&[], 1), "skipped");
        assert_eq!(union(&[span(DAY, 2 * DAY, 0)], 1), "0:86400");
    }
    #[test]
    fn uncertainty_guards() {
        let mut m = [false; 5];
        guard(&mut m, -1, DAY);
        assert_eq!(m, [true, true, false, false, false]);
        guard(&mut m, 5 * DAY, 6 * DAY);
        assert_eq!(m, [true, true, false, false, true]);
    }
}
