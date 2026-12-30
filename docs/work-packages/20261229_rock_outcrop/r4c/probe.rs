// Compare every logical inflow using the same validated rows. Time outside verification.
#![allow(dead_code)]
use openwepp_input_contract::parsers::hbp::{self, recharge};
use std::{fs, path::Path, time::Instant};
use wepp_forest_rs::{
    interchange::HillTotals,
    pass_day::{Arrivals, HillDay, INTERVALS},
};
mod base {
    use super::*;
    use wepp_forest_rs::pass_day::HillView;
    include!("base.rs");
}
mod compact {
    use super::*;
    use wepp_forest_rs::pass_day::{ForestSources, HillInflow};
    include!("candidate.rs");
}
fn loss(x: &HillTotals) -> [f64; 6] {
    [
        x.runoff,
        x.lateral,
        x.base,
        x.detached,
        x.deposited,
        x.sediment,
    ]
}
fn check(a: &base::Day, b: &compact::Day, id: (u32, i32, usize)) -> (usize, usize, usize) {
    assert_eq!(
        (loss(&a.loss), a.hours, a.recharge, a.weights()),
        (loss(&b.loss), b.hours, b.recharge, b.weights()),
        "{id:?}"
    );
    let (x, y) = (a.inflow(true), b.inflow(true));
    assert_eq!(
        (
            x.lateral, x.base, x.surface, x.peak, x.duration, x.hourly, x.classes
        ),
        (
            y.lateral, y.base, y.surface, y.peak, y.duration, y.hourly, y.classes
        ),
        "{id:?}"
    );
    assert!(x.sources.is_none() && y.sources.is_none());
    let Some(rows) = x.intervals else {
        assert!(y.intervals.is_none());
        return (0, 0, 0);
    };
    let r = y.intervals.unwrap();
    for (i, (prior, water)) in rows.iter().zip(r.water()).enumerate() {
        assert_eq!(prior[0].to_bits(), water.to_bits(), "{id:?} {i}");
        assert_eq!(prior[1..], r.classes(i), "{id:?} {i}");
    }
    let clean = matches!(r, compact::Intervals::Water(_));
    (
        1,
        usize::from(clean),
        usize::from(clean && b.loss.detached > 0.),
    )
}

fn annual(rows: Vec<recharge::Day>, h: u32, j: usize, out: &mut String, later: u128) {
    let year = 1980 + j as i32;
    let n = rows.len();
    let clock = Instant::now();
    let retained = compact::retained(&rows);
    let plan = clock.elapsed().as_nanos();
    // The diagnostic duplicates parser output only for the matched conversion.
    let copy: Vec<_> = rows
        .iter()
        .map(|r| recharge::Day {
            event: r
                .event
                .as_deref()
                .map(|e| Box::new(recharge::Event { ..*e })),
            ..*r
        })
        .collect();
    let load_a = |v: Vec<_>| {
        let t = Instant::now();
        let a: Vec<_> = v.into_iter().map(base::convert).collect();
        (a, t.elapsed().as_nanos())
    };
    let load_b = |v: Vec<_>| {
        let t = Instant::now();
        let b: Vec<_> = v.into_iter().map(compact::convert).collect();
        (b, t.elapsed().as_nanos())
    };
    let ((a, dense_ns), (b, compact_ns)) = if (h as usize + j) % 2 == 0 {
        (load_a(rows), load_b(copy))
    } else {
        let temp = load_b(rows);
        (load_a(copy), temp)
    };
    assert_eq!((a.len(), b.len()), (n, n));
    let (mut events, mut zero, mut gross) = (0, 0, 0);
    for (i, (x, y)) in a.iter().zip(&b).enumerate() {
        let (e, z, g) = check(x, y, (h, year, i + 1));
        events += e;
        zero += z;
        gross += g;
    }
    let transient = n * size_of::<recharge::Day>() + events * size_of::<recharge::Event>();
    let dense = n * size_of::<base::Day>()
        + events * (size_of::<base::Surface>() + size_of::<Arrivals>() + 96);
    let planned = n * size_of::<compact::Day>()
        + events * size_of::<compact::Surface>()
        + (events - zero) * (size_of::<Arrivals>() + 96)
        + zero * size_of::<[f64; INTERVALS]>();
    assert_eq!(planned, retained);
    out.push_str(&format!("{h},{year},{n},{events},{zero},{gross},{transient},{dense},{retained},{later},{plan},{dense_ns},{compact_ns}\n"));
}

fn run(src: &Path, dst: &Path, h: u32) {
    let bytes = fs::read(src.join(format!("{h}/pass.hbp"))).unwrap();
    let mut out = String::new();
    let mut callback = 0;
    let mut count = 0;
    let mut planned = Vec::new();
    let start = Instant::now();
    let idx = recharge::Index::scan(&bytes, h, |rows| {
        let now = Instant::now();
        assert_eq!(rows[0].year, 1980 + count);
        // Time the planner with the initial scan, including all later years.
        let clock = Instant::now();
        let bytes = compact::retained(&rows);
        planned.push((bytes, clock.elapsed().as_nanos()));
        if count == 0 {
            annual(rows, h, 0, &mut out, 0)
        } else {
            drop(rows)
        }
        count += 1;
        callback += now.elapsed().as_nanos();
    })
    .unwrap();
    let scan = start.elapsed().as_nanos() - callback;
    assert_eq!(idx.year_count(), 24);
    for j in 1..24 {
        let block = &bytes[idx.range(j).unwrap()];
        let now = Instant::now();
        let rows = idx.decode(j, block).unwrap();
        let ns = now.elapsed().as_nanos();
        annual(rows, h, j, &mut out, ns);
    }
    let mut csv = String::new();
    for (j, (row, (retained, ns))) in out.lines().zip(planned).enumerate() {
        assert_eq!(
            row.split(',').nth(8).unwrap().parse::<usize>().unwrap(),
            retained
        );
        csv.push_str(&format!(
            "{row},{},{ns},{}\n",
            if j == 0 { scan } else { 0 },
            idx.range(j).unwrap().len()
        ));
    }
    fs::write(dst.join(format!("{h}.csv")), csv).unwrap();
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    if args[3] == "carryover" {
        let mut out =
            String::from("hill,date,runoff_m3,detached_kg,deposited_kg,export_kg,recharge_m3\n");
        for (hill, date, year, julian) in
            [(10, "1984-05-12", 1984, 133), (95, "1982-05-08", 1982, 128)]
        {
            let bytes = fs::read(Path::new(&args[1]).join(format!("D0/{hill}/pass.hbp"))).unwrap();
            let row = recharge::read(&bytes, hill)
                .unwrap()
                .into_iter()
                .find(|d| d.year == year && d.julian == julian)
                .unwrap();
            let day = compact::convert(row);
            assert!(matches!(
                day.inflow(true).intervals,
                Some(compact::Intervals::Water(_))
            ));
            let v = &day.loss;
            out.push_str(&format!(
                "{hill},{date},{},{},{},{},{}\n",
                v.runoff, v.detached, v.deposited, v.sediment, day.recharge
            ));
        }
        fs::write(Path::new(&args[2]).join("results/carryover.csv"), out).unwrap();
        return;
    }
    let threads = args[3].parse::<usize>().unwrap();
    println!(
        "Day {} → {}, Surface {} → {}, parser day {}, event {}",
        size_of::<base::Day>(),
        size_of::<compact::Day>(),
        size_of::<base::Surface>(),
        size_of::<compact::Surface>(),
        size_of::<recharge::Day>(),
        size_of::<recharge::Event>()
    );
    std::thread::scope(|s| {
        for i in 0..threads {
            let args = &args;
            s.spawn(move || {
                for j in (i..1728).step_by(threads) {
                    let a = if j % 2 == 0 { "A" } else { "D0" };
                    run(
                        &Path::new(&args[1]).join(a),
                        &Path::new(&args[2]).join(a),
                        (1 + j / 2) as u32,
                    )
                }
            });
        }
    });
}
