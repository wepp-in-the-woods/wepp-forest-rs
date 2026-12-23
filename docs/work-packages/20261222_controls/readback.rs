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

fn take_intervals(record: &mut Event) -> ((i32, u16), HillDay) {
    let decoded = HillDay::decode(record).unwrap();
    if let Event::EventPayload(e) = record {
        assert!(e.intervals.take().is_some());
    }
    decoded
}

fn main() {
    let mut args = env::args().skip(1);
    let before = read(args.next().unwrap());
    let after = read(args.next().unwrap());
    assert_eq!(before.len(), after.len());
    for (mut left, mut right) in before.into_iter().zip(after) {
        let ((year, day), a) = take_intervals(&mut left);
        let (_, b) = take_intervals(&mut right);
        assert_eq!(left, right);
        println!("{year:04}/{day:03}");
        if let (Some(x), Some(y)) = (a.intervals, b.intervals) {
            for (j, (old, new)) in x.iter().zip(y.iter()).enumerate() {
                assert!(old.iter().chain(new).all(|v| v.is_finite() && *v >= 0.));
                if old.iter().chain(new).any(|v| *v > 0.) {
                    print!("{}", j + 1);
                    for v in old.iter().chain(new) {
                        print!(" {v}");
                    }
                    println!();
                }
            }
        } else {
            assert_eq!(a.surface, 0.);
            assert_eq!(b.surface, 0.);
        }
    }
}
