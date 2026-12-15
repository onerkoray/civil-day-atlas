#![forbid(unsafe_code)]
use civil_day_atlas::{DAY, DAYS, Span, measure, partition};
use std::{
    collections::BTreeMap,
    env,
    error::Error,
    fs,
    io::{BufWriter, Write},
    path::Path,
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn dates() -> Vec<String> {
    let mut dates = Vec::new();
    for y in 1970..2026 {
        let feb = if y % 4 == 0 { 29 } else { 28 }; // The only century here is 2000.
        for (i, n) in [31, feb, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
            .iter()
            .enumerate()
        {
            let m = i + 1;
            for d in 1..=*n {
                dates.push(format!("{y}-{m:02}-{d:02}"))
            }
        }
    }
    assert_eq!(dates.len(), DAYS);
    dates.push("2026-01-01".into());
    dates
}
fn load(input: &Path) -> Result<BTreeMap<String, Vec<Span>>> {
    let txt = fs::read_to_string(input.join("offsets.csv"))?;
    let mut it = txt.lines();
    if it.next() != Some("zone,start_utc_s,end_utc_s,offset_s") {
        return Err("header mismatch".into());
    }
    let mut data: BTreeMap<String, Vec<Span>> = BTreeMap::new();
    for line in it {
        let cols: Vec<_> = line.split(',').collect();
        let [z, a, b, c] = cols.as_slice() else {
            return Err("invalid row".into());
        };
        data.entry(z.to_string()).or_default().push(Span {
            start: a.parse()?,
            end: b.parse()?,
            offset: c.parse()?,
        });
    }
    let zones = fs::read_to_string(input.join("zones.txt"))?;
    if data.len() != 312 || !data.keys().map(String::as_str).eq(zones.lines()) {
        return Err("zone list mismatch".into());
    }
    Ok(data)
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    if args.len() != 3 {
        return Err("usage: civil-day-atlas INPUT_DIR NEW_OUTPUT_DIR".into());
    }
    let data = load(Path::new(&args[1]))?;
    let out = Path::new(&args[2]);
    fs::create_dir(out)?;
    let file = |name: &str| fs::File::create_new(out.join(name)).map(BufWriter::new);
    let (mut events, mut pieces, mut runs) = (
        file("exceptions.csv")?,
        file("pieces.csv")?,
        file("runs.csv")?,
    );
    writeln!(
        events,
        "zone,date,seconds,missing_s,repeated_s,components,hourly_ticks,quarter_ticks"
    )?;
    writeln!(pieces, "zone,date,piece,start_utc_s,end_utc_s,offset_s")?;
    writeln!(runs, "zone,from_date,until_date,offset_s")?;
    let dates = dates();
    let mut special = 0;
    let mut masks: BTreeMap<String, Vec<bool>> = BTreeMap::new();
    let mut excluded = file("excluded.csv")?;
    writeln!(excluded, "zone,from_date,until_date")?;
    // RFC 9636 -00. Guard the adjacent dates because an offset can cross midnight.
    let mask = fs::read_to_string(Path::new(&args[1]).join("unspecified.csv"))?;
    for line in mask.lines().skip(1) {
        let cols: Vec<_> = line.split(',').collect();
        let [z, a, b] = cols.as_slice() else {
            return Err("invalid mask".into());
        };
        let a: i64 = a.parse()?;
        let b: i64 = b.parse()?;
        if a >= b || !data.contains_key(*z) || a < civil_day_atlas::LO || b > civil_day_atlas::HI {
            return Err("bad mask bounds".into());
        }
        let first = (a.div_euclid(DAY) - 1).clamp(0, DAYS as i64) as usize;
        let last = ((b - 1).div_euclid(DAY) + 2).clamp(0, DAYS as i64) as usize;
        masks
            .entry(z.to_string())
            .or_insert_with(|| vec![false; DAYS])[first..last]
            .fill(true);
    }
    let default = vec![false; DAYS];
    for (zone, spans) in &data {
        let days = partition(spans)?;
        let mut i = 0;
        let mask = masks.get(zone).unwrap_or(&default);
        while i < DAYS {
            if mask[i] {
                let first = &dates[i];
                while i < DAYS && mask[i] {
                    i += 1;
                }
                writeln!(excluded, "{zone},{first},{}", dates[i])?;
                continue;
            }
            let p = &days[i];
            let ordinary = |r: &[Span]| r.len() == 1 && r[0].end - r[0].start == DAY;
            if ordinary(p) {
                let off = p[0].offset;
                let first = &dates[i];
                i += 1;
                while i < DAYS && !mask[i] && ordinary(&days[i]) && days[i][0].offset == off {
                    i += 1
                }
                writeln!(runs, "{zone},{first},{},{off}", dates[i])?;
                continue;
            }
            let date = &dates[i];
            let m = measure(p, i as i64);
            assert_eq!(m.duration, DAY - m.missing + m.repeated);
            writeln!(
                events,
                "{zone},{date},{},{},{},{},{},{}",
                m.duration, m.missing, m.repeated, m.components, m.hourly_ticks, m.quarter_ticks
            )?;
            for (k, v) in p.iter().enumerate() {
                writeln!(
                    pieces,
                    "{zone},{date},{},{},{},{}",
                    k + 1,
                    v.start,
                    v.end,
                    v.offset
                )?;
            }
            special += 1;
            i += 1;
        }
    }
    for f in [&mut events, &mut pieces, &mut runs, &mut excluded] {
        f.flush()?
    }
    println!(
        "{} zones, {} dates, {} zone-dates, {} exceptions",
        data.len(),
        DAYS,
        data.len() * DAYS,
        special
    );
    Ok(())
}
