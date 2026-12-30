// Compare every decoded event value. Inspect reporting snapshots separately.
use openwepp_input_contract::parsers::hbp::recharge::{self, Day, Index};
use std::{env, fs};
fn water(d: &Day) -> [f64; 4] {
    [
        d.event.as_ref().map_or(0., |e| e.surface_m3),
        d.lateral_m3,
        d.tile_m3,
        d.bottom_drainage_m3,
    ]
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let hill: u32 = args[1].parse().unwrap();
    let bytes = fs::read(&args[2]).unwrap();
    let mut days = Vec::new();
    let index = Index::scan(&bytes, hill, |x| days.extend(x)).unwrap();
    let mut end = days.len();
    // Start each year independently in reverse order, including leaps.
    for y in (0..index.year_count()).rev() {
        let block = index.decode(y, &bytes[index.range(y).unwrap()]).unwrap();
        assert_eq!(block, days[end - block.len()..end]);
        end -= block.len();
    }
    assert_eq!(end, 0);
    let mut changing = 0;
    let mut peak = 0_f64;
    let mut first = true;
    let mut maximum = (0, 0, 0., 0.);
    let mut ref_total = [0.; 4];
    if let Some(reference) = args.get(3) {
        let base = recharge::read(&fs::read(reference).unwrap(), hill).unwrap();
        assert_eq!(days.len(), base.len());
        for (a, b) in days.iter().zip(&base) {
            assert_eq!((a.year, a.julian), (b.year, b.julian));
            let now = water(a);
            let prior = water(b);
            for (x, y) in ref_total.iter_mut().zip(prior) {
                *x += y;
            }
            if now != prior && first {
                eprintln!(
                    "{hill} first water {},{}: {:?} vs {:?}",
                    a.year, a.julian, now, prior
                );
                first = false;
            }
            if (now[0] - prior[0]).abs() > f64::abs(maximum.2 - maximum.3) {
                maximum = (a.year, a.julian, now[0], prior[0]);
            }
            if a != b {
                changing += 1;
                for (x, y) in water(a).into_iter().zip(water(b)) {
                    peak = peak.max((x - y).abs());
                }
            }
        }
    }
    if !first {
        eprintln!(
            "{hill} largest daily surface difference {maximum:?}, reference water {ref_total:?}"
        );
    }
    let mut total = [0.; 7];
    for d in &days {
        for (x, y) in total.iter_mut().zip(water(d)) {
            *x += y;
        }
        if let Some(e) = &d.event {
            total[4] += e.detachment_kg;
            total[5] += e.deposition_kg;
            total[6] += e.sediment_kg.iter().sum::<f64>();
        }
    }
    println!(
        "{hill},{},{changing},{peak},{}",
        days.len(),
        total.map(|x| x.to_string()).join(",")
    );
}
