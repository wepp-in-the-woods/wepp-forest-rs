// Read the same ten-minute delivery volumes as the watershed, on a common clock.
use openwepp_input_contract::parsers::hbp::{self, EventLayout};
use std::{env, fs, path::Path};
use wepp_forest_rs::pass_day::HillDay;

fn main() {
    let input = env::args().nth(1).unwrap();
    let path = Path::new(&input);
    hbp::visit_hbp_days_with_event_layout(
        &fs::read(path).unwrap(),
        path,
        hbp::HbpParseOptions::strict(),
        EventLayout::HourlySurfaces,
        |record| {
            let ((year, day), hill) = HillDay::decode(&record).unwrap();
            if let Some(rows) = hill.intervals.as_ref() {
                for (i, row) in rows.iter().enumerate() {
                    assert!(row.iter().all(|v| v.is_finite() && *v >= 0.));
                    let kg = row[1..].iter().sum::<f64>();
                    if row[0] > 0. || kg > 0. {
                        println!("{year:04}/{day:03} {} {} {}", i + 1, row[0], kg);
                    }
                }
            } else {
                assert_eq!(hill.surface, 0.);
            }
        },
    )
    .unwrap();
}
