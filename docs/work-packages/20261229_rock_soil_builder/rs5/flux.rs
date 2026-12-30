//! Verify every water interval in the paired sediment experiment.
use openwepp_input_contract::parsers::hbp::recharge::{self, Day};
use std::{env, fs};
fn main() {
    let args: Vec<_> = env::args().collect();
    let id = args[1].parse().unwrap();
    let read = |p: &str| recharge::read(&fs::read(p).unwrap(), id).unwrap();
    let days = read(&args[2]);
    let reference = args.get(3).map(|p| read(p));
    if let Some(r) = &reference {
        assert_eq!(days.len(), r.len());
    }
    for (i, d) in days.iter().enumerate() {
        let water = |d: &Day| {
            (
                d.year,
                d.julian,
                d.lateral_m3,
                d.tile_m3,
                d.bottom_drainage_m3,
            )
        };
        if let Some(r) = &reference {
            assert_eq!(water(d), water(&r[i]));
            match (&d.event, &r[i].event) {
                (None, None) => (),
                (Some(x), Some(y)) => {
                    assert_eq!(x.surface_m3, y.surface_m3);
                    assert_eq!(x.peak_m3_s, y.peak_m3_s);
                    assert_eq!(x.water_m3, y.water_m3);
                    for (a, b) in x.intervals.iter().zip(&y.intervals) {
                        assert_eq!(a[0], b[0]);
                    }
                }
                _ => panic!("event mismatch on {},{}", d.year, d.julian),
            }
        }
        let (q, peak, det, dep, load) = d.event.as_ref().map_or((0., 0., 0., 0., 0.), |e| {
            (
                e.surface_m3,
                e.peak_m3_s,
                e.detachment_kg,
                e.deposition_kg,
                e.sediment_kg.iter().sum::<f64>(),
            )
        });
        println!(
            "{},{},{q},{peak},{det},{dep},{load},{},{}",
            d.year, d.julian, d.lateral_m3, d.bottom_drainage_m3
        );
    }
}
