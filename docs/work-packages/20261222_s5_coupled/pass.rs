// Standalone diagnostic for the eight isolated H1 passes.
use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
use std::{env, fs, path::Path};
use wepp_forest_rs::pass_day::HillDay;

fn read(input: String) -> Vec<Event> {
    let path = Path::new(&input);
    let mut days = Vec::new();
    hbp::visit_hbp_days_with_event_layout(
        &fs::read(path).unwrap(),
        path,
        hbp::HbpParseOptions::strict(),
        EventLayout::HourlySurfaces,
        |record| days.push(record),
    )
    .unwrap();
    days
}

// Decode both files with the real downstream contract. TCS and sediment
// fields may change. The full water record, including interval rows, may not.
fn main() {
    let mut args = env::args().skip(1);
    let prior = read(args.next().unwrap());
    let current = read(args.next().unwrap());
    assert_eq!(prior.len(), current.len());
    for (a, b) in prior.iter().zip(&current) {
        let (d, x) = HillDay::decode(a).unwrap();
        let (e, y) = HillDay::decode(b).unwrap();
        assert_eq!(d, e);
        if let (Event::EventPayload(left), Event::EventPayload(right)) = (a, b) {
            assert_eq!(left.runoff_volume_m3, right.runoff_volume_m3);
            assert_eq!(left.peak_runoff_m3_s, right.peak_runoff_m3_s);
            assert_eq!(left.duration_seconds, right.duration_seconds);
            assert_eq!(left.particle_diameter_m, right.particle_diameter_m);
            assert_eq!(left.hourly_runoff_volume_m3, right.hourly_runoff_volume_m3);
            assert_eq!(
                left.subsurface_flow_volume_m3,
                right.subsurface_flow_volume_m3
            );
            assert_eq!(left.tile_drainage_volume_m3, right.tile_drainage_volume_m3);
            assert_eq!(left.baseflow_volume_m3, right.baseflow_volume_m3);
            assert_eq!(left.deep_seepage_volume_m3, right.deep_seepage_volume_m3);
            let (xx, yy) = (x.intervals.unwrap(), y.intervals.unwrap());
            println!(
                "D {} {} {} {} {}",
                e.0,
                e.1,
                right.runoff_volume_m3,
                right.total_detachment_kg,
                right.total_deposition_kg
            );
            println!(
                "T {} {}",
                left.time_of_concentration_hours, right.time_of_concentration_hours
            );
            for k in 0..5 {
                println!(
                    "C {} {} {} {}",
                    k,
                    y.classes[k],
                    right.sediment_concentration_kg_m3[k],
                    right.particle_flow_fraction[k]
                );
            }
            for (j, (r, s)) in xx.iter().zip(yy.iter()).enumerate() {
                assert_eq!(r[0], s[0]);
                assert!(s.iter().all(|v| v.is_finite() && *v >= 0.));
                if s[1..].iter().any(|v| *v > 0.) {
                    assert!(s[0] > 0.);
                    println!("M {j} {} {} {} {} {}", s[1], s[2], s[3], s[4], s[5]);
                }
            }
            for (j, &kg) in right.hourly_sediment_mass_kg.iter().enumerate() {
                if kg != 0. {
                    println!("H {j} {kg}");
                }
            }
        } else {
            assert_eq!(a, b);
        }
    }
    println!("END {}", current.len());
}
