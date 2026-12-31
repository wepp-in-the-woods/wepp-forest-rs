// Standalone R4a diagnostic. build_scan.sh extracts the study's unchanged store conversion.
#![allow(dead_code)]
use openwepp_input_contract::parsers::hbp;
use std::{fs, path::Path, time::Instant};
use wepp_forest_rs::{
    interchange::HillTotals,
    pass_day::{Arrivals, HillDay},
};
include!("convert.rs");

fn scan(src: &Path, dest: &Path, h: u32) {
    let p = src.join(format!("H{h}.hbp"));
    let start = Instant::now();
    let bytes = fs::read(p).unwrap();
    let read = start.elapsed().as_nanos();
    let mut tags = Vec::with_capacity(8766);
    let mut years = vec![];
    let mut callback = 0;
    let start = Instant::now();
    let index = hbp::recharge::Index::scan(&bytes, h, |days| {
        let now = Instant::now();
        let mut events = 0;
        let mut zeros = 0;
        for d in &days {
            assert_eq!(d.year, 1980 + years.len() as i32);
            if let Some(e) = &d.event {
                let daily = e.concentrations.iter().any(|&m| m != 0.);
                let hourly = e.sediment_kg.iter().any(|&m| m != 0.);
                let bins = e.intervals.iter().any(|r| r[1..].iter().any(|&m| m != 0.));
                tags.push(
                    1 | (daily as u8) << 1
                        | (hourly as u8) << 2
                        | (bins as u8) << 3
                        | ((e.detachment_kg != 0.) as u8) << 4
                        | ((e.deposition_kg != 0.) as u8) << 5,
                );
                events += 1;
                zeros += usize::from(!(daily || hourly || bins));
            } else {
                tags.push(0);
            }
        }
        let n = days.len();
        let clock = Instant::now();
        let store: Vec<_> = days.into_iter().map(convert).collect();
        let convert_ns = clock.elapsed().as_nanos();
        let clock = Instant::now();
        drop(std::hint::black_box(store));
        let drop_ns = clock.elapsed().as_nanos();
        years.push((n, events, zeros, convert_ns, drop_ns));
        callback += now.elapsed().as_nanos();
    })
    .unwrap();
    let parse = start.elapsed().as_nanos() - callback;
    assert_eq!((index.year_count(), tags.len()), (24, 8766));
    fs::write(dest.join(format!("{h}.tags")), tags).unwrap();
    let mut report = String::new();
    for (j, (n, events, zeros, convert_ns, drop_ns)) in years.into_iter().enumerate() {
        let stored = index.range(j).unwrap().len();
        report.push_str(&format!(
            "{h},{},{n},{events},{zeros},{stored},{convert_ns},{drop_ns},{},{}\n",
            1980 + j,
            if j == 0 { read } else { 0 },
            if j == 0 { parse } else { 0 }
        ));
    }
    fs::write(dest.join(format!("{h}.csv")), report).unwrap();
}

fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let src = Path::new(&args[1]);
    let dest = Path::new(&args[2]);
    let threads = args[3].parse::<usize>().unwrap();
    println!(
        "Day {} Surface {} Arrivals {} hourly {}",
        size_of::<Day>(),
        size_of::<Surface>(),
        size_of::<Arrivals>(),
        size_of::<[f32; 24]>()
    );
    for a in ["D0", "A"] {
        let s = src.join("network").join(a).join("output");
        let d = dest.join(format!("scan-{a}"));
        fs::create_dir(&d).unwrap();
        std::thread::scope(|scope| {
            for worker in 0..threads {
                let (s, d) = (&s, &d);
                scope.spawn(move || {
                    for h in ((worker + 1)..=864).step_by(threads) {
                        scan(s, d, h as u32);
                    }
                });
            }
        });
    }
}
