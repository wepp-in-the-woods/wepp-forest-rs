use std::path::PathBuf;
use wepp_forest_input_contract::parsers::hbp::{HbpParseOptions, visit_hbp_days};
use wepp_forest_rs::pass_day::HillDay;
fn main() {
    let dir = PathBuf::from(std::env::args_os().nth(1).unwrap());
    println!(
        "hill,positive_events,positive_kg,below10_events,below10_kg,below100_events,below100_kg"
    );
    for id in 1..=1740 {
        let path = dir.join(format!("H{id}.hbp"));
        let bytes = std::fs::read(&path).unwrap();
        let mut n = [0u64; 3];
        let mut kg = [0.; 3];
        visit_hbp_days(
            &bytes,
            &path,
            HbpParseOptions {
                expected_hillslope_id: Some(id),
            },
            |e| {
                let (_, d) = HillDay::from_record(e).unwrap();
                let m = d.classes.iter().sum::<f64>();
                if m > 0. {
                    for (j, limit) in [f64::INFINITY, 10., 100.].into_iter().enumerate() {
                        if m < limit {
                            n[j] += 1;
                            kg[j] += m;
                        }
                    }
                }
            },
        )
        .unwrap();
        println!(
            "{id},{},{},{},{},{},{}",
            n[0], kg[0], n[1], kg[1], n[2], kg[2]
        );
    }
}
